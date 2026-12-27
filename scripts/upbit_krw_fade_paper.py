#!/usr/bin/env python3
"""Upbit KRW listing-fade zero-capital paper logger (log-only).

Frozen spec: notes/upbit_krw_fade_paper_spec.json
Research:    research/2026-12-27-cex-listing-fade/REPORT.md (Section 5)

Rule (primary_d12_h168): when Upbit adds a new KRW-<SYM> spot market whose symbol maps to an
active Hyperliquid perp, passes the 0.80..1.25 price-parity guard and had pre-event 7d HL ADV
>= $250k, paper-short the alt perp and paper-long BTC (equal notional) at T_detect + 12h and
exit at T_entry + 168h, with a 50% pair stop-loss. shadow_d4_h168 is identical but enters at +4h.

Public read-only endpoints only (Upbit REST, Hyperliquid /info). No keys, no orders.
Usage: upbit_krw_fade_paper.py {once|status}
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "notes" / "upbit_krw_fade_paper_spec.json"
LOG_DIR = REPO_ROOT / "research" / "2026-12-27-cex-listing-fade" / "paper_logs"
STATE_PATH = LOG_DIR / "state.json"
EVENTS_PATH = LOG_DIR / "events.jsonl"
TRADES_PATH = LOG_DIR / "trades.jsonl"
POLLS_PATH = LOG_DIR / "polls.jsonl"
LOCK_PATH = LOG_DIR / "logger.lock"

UPBIT_MARKETS_URL = "https://api.upbit.com/v1/market/all?isDetails=false"
UPBIT_TICKER_URL = "https://api.upbit.com/v1/ticker"
HL_INFO_URL = "https://api.hyperliquid.xyz/info"
USER_AGENT = "polyclaude-upbit-krw-fade-paper/1.0"

HOUR_MS = 3600 * 1000
DAY_MS = 24 * HOUR_MS

# Frozen parameters (mirrored in the spec file).
PARITY_LO = 0.80
PARITY_HI = 1.25
MIN_PRE_ADV_USD = 250_000.0
MIN_PRE_ADV_BARS = 5
TAKER_FEE = 4.5 / 10000.0
LEG_FRACTION = 0.25
MAX_CONCURRENT = 3
MIN_LEG_NOTIONAL = 10.0
STOP_LOSS = 0.50
HOLD_H = 168
PARITY_RETRY_H = 24
ENTRY_GRACE_H = 2
PORTFOLIOS = {"primary_d12_h168": 12, "shadow_d4_h168": 4}
BOOKS = {"ref_1000": 1000.0, "shadow_120": 120.0}
FX_MARKETS = ("BTC", "ETH", "SOL")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_iso(ms: Optional[int] = None) -> str:
    d = utc_now() if ms is None else datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def now_ms() -> int:
    return int(time.time() * 1000)


def log(msg: str) -> None:
    print(f"[{utc_iso()}] [upbit_krw_fade_paper] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, str(path))
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def append_jsonl(path: Path, rec: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
        f.flush()


# --------------------------------------------------------------------------------------
# Public API client (injectable for tests)
# --------------------------------------------------------------------------------------
class PublicClient:
    def __init__(self, retries: int = 4, timeout: float = 20.0) -> None:
        self.retries = retries
        self.timeout = timeout

    def _request(self, method: str, url: str, **kw: Any) -> Any:
        last: Any = None
        for i in range(self.retries):
            try:
                r = requests.request(method, url, timeout=self.timeout,
                                     headers={"User-Agent": USER_AGENT}, **kw)
                if r.status_code == 200:
                    return r.json()
                last = f"HTTP {r.status_code}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"{method} {url} -> {last}: {r.text[:150]}")
            except RuntimeError:
                raise
            except Exception as e:  # network error
                last = repr(e)
            time.sleep(min(10.0, 1.0 * (2 ** i)))
        raise RuntimeError(f"{method} {url} failed after {self.retries} tries: {last}")

    def upbit_markets(self) -> List[str]:
        data = self._request("GET", UPBIT_MARKETS_URL)
        return [m["market"] for m in data if str(m.get("market", "")).startswith("KRW-")]

    def upbit_tickers(self, markets: List[str]) -> Dict[str, float]:
        out: Dict[str, float] = {}
        # one market per request: Upbit errors the whole batch if one market is unknown
        for mk in markets:
            try:
                data = self._request("GET", UPBIT_TICKER_URL + "?markets=" + mk)
            except RuntimeError:
                continue
            for t in data or []:
                px = float(t.get("trade_price") or 0.0)
                if px > 0:
                    out[t["market"]] = px
        return out

    def hl_meta(self) -> Dict[str, Dict[str, Any]]:
        raw = self._request("POST", HL_INFO_URL, json={"type": "metaAndAssetCtxs"})
        out: Dict[str, Dict[str, Any]] = {}
        for u, c in zip(raw[0]["universe"], raw[1]):
            mid = c.get("midPx") or c.get("markPx")
            out[u["name"]] = {
                "is_delisted": bool(u.get("isDelisted", False)),
                "mid": float(mid) if mid else 0.0,
            }
        return out

    def hl_daily_candles(self, coin: str, start_ms: int, end_ms: int) -> List[Dict[str, Any]]:
        return self._request("POST", HL_INFO_URL, json={
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1d", "startTime": int(start_ms), "endTime": int(end_ms)},
        }) or []

    def hl_l2(self, coin: str) -> Dict[str, Any]:
        return self._request("POST", HL_INFO_URL, json={"type": "l2Book", "coin": coin})

    def hl_funding(self, coin: str, start_ms: int, end_ms: int) -> List[Dict[str, Any]]:
        seen: Dict[int, float] = {}
        cur = int(start_ms)
        for _ in range(10):
            rows = self._request("POST", HL_INFO_URL, json={
                "type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": int(end_ms)}) or []
            mx = cur
            for r in rows:
                t = int(r["time"])
                if start_ms <= t <= end_ms:
                    seen[t] = float(r["fundingRate"])
                mx = max(mx, t)
            if len(rows) < 500 or mx <= cur:
                break
            cur = mx + 1
        return [{"time": t, "fundingRate": seen[t]} for t in sorted(seen)]


# --------------------------------------------------------------------------------------
# Pure helpers
# --------------------------------------------------------------------------------------
def walk_book_notional(book: Dict[str, Any], side: str, notional: float) -> Dict[str, Any]:
    """Taker fill of notional USD. side buy -> asks, sell -> bids. Returns vwap, qty, mid."""
    lv = (book or {}).get("levels") or []
    if len(lv) < 2 or not lv[0] or not lv[1]:
        return {"ok": False, "error": "empty_book"}
    bb, ba = float(lv[0][0]["px"]), float(lv[1][0]["px"])
    mid = 0.5 * (bb + ba)
    rem, usd, qty = float(notional), 0.0, 0.0
    for l in (lv[1] if side == "buy" else lv[0]):
        px, sz = float(l["px"]), float(l["sz"])
        if px <= 0 or sz <= 0:
            continue
        take = min(rem, px * sz)
        usd += take
        qty += take / px
        rem -= take
        if rem <= 1e-9:
            break
    if qty <= 0 or rem > 1e-6:
        return {"ok": False, "error": "insufficient_depth", "mid": mid}
    return {"ok": True, "vwap": usd / qty, "qty": qty, "usd": usd, "mid": mid,
            "best_bid": bb, "best_ask": ba}


def walk_book_qty(book: Dict[str, Any], side: str, qty_target: float) -> Dict[str, Any]:
    """Taker fill of qty_target base units. side buy -> asks, sell -> bids."""
    lv = (book or {}).get("levels") or []
    if len(lv) < 2 or not lv[0] or not lv[1]:
        return {"ok": False, "error": "empty_book"}
    bb, ba = float(lv[0][0]["px"]), float(lv[1][0]["px"])
    mid = 0.5 * (bb + ba)
    rem, usd, qty = float(qty_target), 0.0, 0.0
    for l in (lv[1] if side == "buy" else lv[0]):
        px, sz = float(l["px"]), float(l["sz"])
        if px <= 0 or sz <= 0:
            continue
        take = min(rem, sz)
        usd += take * px
        qty += take
        rem -= take
        if rem <= 1e-12:
            break
    if qty <= 0 or rem > 1e-9 * max(1.0, qty_target):
        return {"ok": False, "error": "insufficient_depth", "mid": mid}
    return {"ok": True, "vwap": usd / qty, "qty": qty, "usd": usd, "mid": mid,
            "best_bid": bb, "best_ask": ba}


def book_mid(book: Dict[str, Any]) -> Optional[float]:
    lv = (book or {}).get("levels") or []
    if len(lv) < 2 or not lv[0] or not lv[1]:
        return None
    bb, ba = float(lv[0][0]["px"]), float(lv[1][0]["px"])
    if bb <= 0 or ba <= 0:
        return None
    return 0.5 * (bb + ba)


def hl_candidates(sym: str, meta: Dict[str, Dict[str, Any]]) -> List[Tuple[str, float]]:
    """Active HL perps matching Upbit symbol: exact first, then k-prefixed (1000x units)."""
    out: List[Tuple[str, float]] = []
    m = meta.get(sym)
    if m is not None and not m["is_delisted"]:
        out.append((sym, 1.0))
    k = "k" + sym
    mk = meta.get(k)
    if mk is not None and not mk["is_delisted"] and k != sym:
        out.append((k, 1000.0))
    return out


def implied_usd_krw(upbit_px: Dict[str, float], meta: Dict[str, Dict[str, Any]]) -> Tuple[Optional[float], Dict[str, float]]:
    rates: Dict[str, float] = {}
    for c in FX_MARKETS:
        up = upbit_px.get("KRW-" + c)
        hl = (meta.get(c) or {}).get("mid") or 0.0
        if up and hl > 0:
            rates[c] = up / hl
    if len(rates) >= 2:
        return float(statistics.median(rates.values())), rates
    usdt = upbit_px.get("KRW-USDT")
    if usdt:
        rates["USDT_fallback"] = usdt
        return float(usdt), rates
    return None, rates


def parity_ratio(upbit_krw: float, fx: float, hl_mid: float, factor: float) -> Optional[float]:
    if fx <= 0 or hl_mid <= 0 or factor <= 0:
        return None
    return (upbit_krw / fx) / (hl_mid / factor)


def parity_ok(ratio: Optional[float]) -> bool:
    return ratio is not None and PARITY_LO <= ratio <= PARITY_HI


def pre_event_adv(candles: List[Dict[str, Any]], t_detect_ms: int) -> Tuple[float, int]:
    """Mean daily USD volume over 1d candles with open t in [T-8d, T-24h)."""
    lo, hi = t_detect_ms - 8 * DAY_MS, t_detect_ms - DAY_MS
    vals = []
    for c in candles:
        t = int(c["t"])
        if lo <= t < hi and int(c.get("T", t + DAY_MS - 1)) < t_detect_ms:
            vals.append(float(c["v"]) * float(c["c"]))
    if not vals:
        return 0.0, 0
    return sum(vals) / len(vals), len(vals)


def funding_pnl_usd(side: str, entry_notional: float, rows: List[Dict[str, Any]],
                    entry_ms: int, exit_ms: int) -> Tuple[float, float, int]:
    """HL funding: rate > 0 => longs pay shorts. Payments with entry < time <= exit.
    short: +rate, long: -rate. Returns (sum_signed_rate, usd, n_hours)."""
    sign = 1.0 if side == "short" else -1.0
    tot, n = 0.0, 0
    for r in rows:
        t = int(r["time"])
        if entry_ms < t <= exit_ms:
            tot += sign * float(r["fundingRate"])
            n += 1
    return tot, tot * entry_notional, n


def pair_price_return(alt_entry: float, alt_now: float, btc_entry: float, btc_now: float) -> float:
    return (alt_entry - alt_now) / alt_entry + (btc_now - btc_entry) / btc_entry

# --------------------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------------------
def new_state(spec_sha: str) -> Dict[str, Any]:
    return {
        "spec_sha256": spec_sha,
        "created_at": utc_iso(),
        "seeded_at": None,
        "known_krw_markets": [],
        "events": {},
        "portfolios": {
            name: {
                "delay_h": d,
                "books": {b: {"start_equity": e, "equity": e, "peak": e, "max_dd": 0.0} for b, e in BOOKS.items()},
                "pending": [],
                "open": [],
                "closed": [],
                "skipped": [],
            } for name, d in PORTFOLIOS.items()
        },
        "last_poll": None,
        "last_heartbeat": None,
        "poll_count": 0,
        "error_count": 0,
    }


def load_state() -> Optional[Dict[str, Any]]:
    if not STATE_PATH.exists():
        return None
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------------------
# Engine
# --------------------------------------------------------------------------------------
class Engine:
    def __init__(self, client: Any, state: Dict[str, Any], clock: Callable[[], int] = now_ms,
                 emit: bool = True) -> None:
        self.c = client
        self.s = state
        self.clock = clock
        self.emit = emit
        self.errors: List[str] = []

    def ev(self, path: Path, rec: Dict[str, Any]) -> None:
        if self.emit:
            append_jsonl(path, rec)

    # ---- detection -------------------------------------------------------------------
    def detect(self, t: int, markets: List[str]) -> List[str]:
        krw = sorted(set(m for m in markets if m.startswith("KRW-")))
        if not krw:
            raise RuntimeError("Upbit returned zero KRW markets; refusing to update state")
        if self.s.get("seeded_at") is None:
            self.s["known_krw_markets"] = krw
            self.s["seeded_at"] = utc_iso(t)
            self.ev(EVENTS_PATH, {"ts": utc_iso(t), "type": "seed", "n_krw_markets": len(krw)})
            log(f"Seeded baseline: {len(krw)} existing KRW markets, no trades opened.")
            return []
        known = set(self.s["known_krw_markets"])
        new = [m for m in krw if m not in known]
        for m in new:
            known.add(m)
            self.s["events"][m] = {
                "market": m, "sym": m[4:], "t_detect_ms": t, "t_detect": utc_iso(t),
                "status": "pending_checks", "checks": [],
            }
            self.ev(EVENTS_PATH, {"ts": utc_iso(t), "type": "new_krw_market", "market": m})
            log(f"NEW Upbit KRW market detected: {m}")
        # markets removed from Upbit stay known forever (no re-trigger on relisting)
        self.s["known_krw_markets"] = sorted(known)
        return new

    def record_fx(self) -> None:
        """Snapshot the Upbit-implied KRW per USD rate each poll (diagnostics only)."""
        try:
            meta = self.c.hl_meta()
            fx_px = self.c.upbit_tickers(["KRW-BTC", "KRW-ETH", "KRW-SOL", "KRW-USDT"])
            fx, parts = implied_usd_krw(fx_px, meta)
            if fx is not None:
                self.s["last_usd_krw"] = round(fx, 4)
                self.s["last_usd_krw_parts"] = {k: round(v, 4) for k, v in parts.items()}
                if fx_px.get("KRW-USDT"):
                    self.s["last_upbit_krw_usdt"] = fx_px["KRW-USDT"]
        except Exception as e:
            self.errors.append(f"fx snapshot: {e}")

    # ---- eligibility -----------------------------------------------------------------
    def check_pending(self, t: int) -> None:
        pend = [e for e in self.s["events"].values() if e["status"] == "pending_checks"]
        if not pend:
            return
        try:
            meta = self.c.hl_meta()
        except Exception as e:
            self.errors.append(f"hl_meta: {e}")
            return
        try:
            fx_px = self.c.upbit_tickers(["KRW-BTC", "KRW-ETH", "KRW-SOL", "KRW-USDT"])
        except Exception as e:
            self.errors.append(f"upbit fx tickers: {e}")
            fx_px = {}
        fx, fx_parts = implied_usd_krw(fx_px, meta)
        self.s["last_usd_krw"] = None if fx is None else round(fx, 4)
        self.s["last_usd_krw_parts"] = {k: round(v, 4) for k, v in fx_parts.items()}
        for e in pend:
            self._check_event(t, e, meta, fx, fx_parts)

    def _reject(self, t: int, e: Dict[str, Any], reason: str, **info: Any) -> None:
        e["status"] = "rejected"
        e["reject_reason"] = reason
        e.update(info)
        self.ev(EVENTS_PATH, {"ts": utc_iso(t), "type": "rejected", "market": e["market"], "reason": reason, **info})
        log(f"Rejected {e['market']}: {reason} {info}")

    def _check_event(self, t: int, e: Dict[str, Any], meta: Dict[str, Any], fx: Optional[float],
                     fx_parts: Dict[str, float]) -> None:
        td = int(e["t_detect_ms"])
        expired = t > td + PARITY_RETRY_H * HOUR_MS
        cands = hl_candidates(e["sym"], meta)
        if not cands:
            self._reject(t, e, "no_active_hl_perp")
            return
        if fx is None:
            if expired:
                self._reject(t, e, "unresolved_fx_unavailable")
            return
        try:
            px = self.c.upbit_tickers([e["market"]]).get(e["market"])
        except Exception as ex:
            self.errors.append(f"upbit ticker {e['market']}: {ex}")
            px = None
        if not px:
            e["checks"].append({"ts": utc_iso(t), "note": "upbit_ticker_unavailable"})
            if expired:
                self._reject(t, e, "unresolved_upbit_ticker_unavailable")
            return
        ratios = []
        chosen = None
        for coin, factor in cands:
            mid = meta[coin]["mid"]
            r = parity_ratio(px, fx, mid, factor)
            ratios.append({"hl_coin": coin, "price_factor": factor, "hl_mid": mid,
                           "ratio": None if r is None else round(r, 6), "pass": parity_ok(r)})
            if chosen is None and parity_ok(r):
                chosen = (coin, factor, mid, r)
        e["parity"] = {"upbit_krw": px, "usd_krw": round(fx, 4),
                       "fx_parts": {k: round(v, 4) for k, v in fx_parts.items()},
                       "candidates": ratios}
        if chosen is None:
            self._reject(t, e, "ticker_collision_or_parity_fail")
            return
        coin, factor, mid, r = chosen
        e["hl_coin"], e["price_factor"] = coin, factor
        try:
            candles = self.c.hl_daily_candles(coin, td - 10 * DAY_MS, td)
        except Exception as ex:
            self.errors.append(f"candles {coin}: {ex}")
            return  # retry next poll
        adv, nb = pre_event_adv(candles, td)
        e["pre_adv_usd"], e["pre_adv_bars"] = round(adv, 2), nb
        if nb < MIN_PRE_ADV_BARS:
            self._reject(t, e, "insufficient_pre_event_history")
            return
        if adv < MIN_PRE_ADV_USD:
            self._reject(t, e, "pre_event_adv_below_250k")
            return
        e["status"] = "eligible"
        self.ev(EVENTS_PATH, {"ts": utc_iso(t), "type": "eligible", "market": e["market"], "hl_coin": coin,
                              "parity_ratio": round(r, 6), "pre_adv_usd": round(adv, 2)})
        log(f"Eligible {e['market']} -> HL {coin}: parity={r:.4f}, pre_adv=${adv:,.0f}")
        for pname, pf in self.s["portfolios"].items():
            pf["pending"].append({
                "market": e["market"], "hl_coin": coin, "t_detect_ms": td,
                "t_entry_sched_ms": td + int(pf["delay_h"]) * HOUR_MS,
            })

    # ---- entries ---------------------------------------------------------------------
    def process_entries(self, t: int) -> None:
        for pname, pf in self.s["portfolios"].items():
            still: List[Dict[str, Any]] = []
            for p in sorted(pf["pending"], key=lambda x: (x["t_entry_sched_ms"], x["market"])):
                if t < p["t_entry_sched_ms"]:
                    still.append(p)
                    continue
                if t > p["t_entry_sched_ms"] + ENTRY_GRACE_H * HOUR_MS:
                    self._skip(t, pname, pf, p, "missed_entry")
                    continue
                if p["hl_coin"] in {x["hl_coin"] for x in pf["open"]}:
                    self._skip(t, pname, pf, p, "same_coin_already_open")
                    continue
                if len(pf["open"]) >= MAX_CONCURRENT:
                    self._skip(t, pname, pf, p, "skipped_max_concurrent")
                    continue
                pos = self._open_position(t, pname, pf, p)
                if pos is None:
                    still.append(p)  # transient failure, retry within grace
                elif pos.get("_skipped"):
                    pass
                else:
                    pf["open"].append(pos)
            pf["pending"] = still

    def _skip(self, t: int, pname: str, pf: Dict[str, Any], p: Dict[str, Any], reason: str) -> None:
        rec = dict(p, portfolio=pname, reason=reason, ts=utc_iso(t))
        pf["skipped"].append(rec)
        self.ev(TRADES_PATH, dict(rec, type="skip"))
        log(f"[{pname}] skip {p['market']}: {reason}")

    def _open_position(self, t: int, pname: str, pf: Dict[str, Any], p: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        books_to_open: Dict[str, float] = {}
        for b, bk in pf["books"].items():
            n = bk["equity"] * LEG_FRACTION
            if n >= MIN_LEG_NOTIONAL:
                books_to_open[b] = n
        if not books_to_open:
            self._skip(t, pname, pf, p, "below_min_notional_all_books")
            return {"_skipped": True}
        ref_n = max(books_to_open.values())
        try:
            alt_book = self.c.hl_l2(p["hl_coin"])
            btc_book = self.c.hl_l2("BTC")
        except Exception as e:
            self.errors.append(f"l2 entry {p['hl_coin']}: {e}")
            return None
        alt = walk_book_notional(alt_book, "sell", ref_n)
        btc = walk_book_notional(btc_book, "buy", ref_n)
        if not alt.get("ok") or not btc.get("ok"):
            self.errors.append(f"entry book not fillable {p['hl_coin']}: alt={alt.get('error')} btc={btc.get('error')}")
            return None
        pos: Dict[str, Any] = {
            "portfolio": pname, "market": p["market"], "hl_coin": p["hl_coin"],
            "t_detect_ms": p["t_detect_ms"], "t_entry_sched_ms": p["t_entry_sched_ms"],
            "t_entry_ms": t, "t_entry": utc_iso(t), "t_exit_sched_ms": t + HOLD_H * HOUR_MS,
            "entry_delay_min": round((t - p["t_detect_ms"]) / 60000.0, 1),
            "alt_entry_vwap": alt["vwap"], "alt_entry_mid": alt["mid"],
            "btc_entry_vwap": btc["vwap"], "btc_entry_mid": btc["mid"],
            "last_alt_mid": alt["mid"], "last_btc_mid": btc["mid"],
            "books": {}, "worst_pair_ret": 0.0,
        }
        for b in pf["books"]:
            if b not in books_to_open:
                pos["books"][b] = {"skipped": "below_min_notional"}
                continue
            n = books_to_open[b]
            pos["books"][b] = {
                "leg_notional": n,
                "alt_qty": n / alt["vwap"],
                "btc_qty": n / btc["vwap"],
                "equity_at_entry": pf["books"][b]["equity"],
            }
        self.ev(TRADES_PATH, dict(pos, type="entry", ts=utc_iso(t)))
        log(f"[{pname}] PAPER ENTRY short {p['hl_coin']} @ {alt['vwap']} / long BTC @ {btc['vwap']}")
        return pos

    # ---- monitoring / exits ----------------------------------------------------------
    def process_open(self, t: int) -> None:
        meta: Optional[Dict[str, Any]] = None
        for pname, pf in self.s["portfolios"].items():
            keep = []
            for pos in pf["open"]:
                reason = None
                fallback = False
                try:
                    alt_book = self.c.hl_l2(pos["hl_coin"])
                    btc_book = self.c.hl_l2("BTC")
                    am, bm = book_mid(alt_book), book_mid(btc_book)
                except Exception as e:
                    self.errors.append(f"l2 monitor {pos['hl_coin']}: {e}")
                    alt_book = btc_book = None
                    am = bm = None
                if am is None or bm is None:
                    if meta is None:
                        try:
                            meta = self.c.hl_meta()
                        except Exception:
                            meta = {}
                    m = meta.get(pos["hl_coin"])
                    if m is not None and m.get("is_delisted"):
                        reason, fallback = "alt_delisted", True
                    elif t >= pos["t_exit_sched_ms"] + 24 * HOUR_MS:
                        reason, fallback = "exit_book_unavailable_forced", True
                    else:
                        keep.append(pos)
                        continue
                else:
                    pos["last_alt_mid"], pos["last_btc_mid"] = am, bm
                    pr = pair_price_return(pos["alt_entry_vwap"], am, pos["btc_entry_vwap"], bm)
                    pos["worst_pair_ret"] = min(pos["worst_pair_ret"], pr)
                    pos["last_pair_ret"] = pr
                    if pr <= -STOP_LOSS:
                        reason = "stop_loss_50pct"
                    elif t >= pos["t_exit_sched_ms"]:
                        reason = "time_exit_168h"
                if reason is None:
                    keep.append(pos)
                    continue
                done = self._close_position(t, pname, pf, pos, reason, alt_book, btc_book, fallback)
                if not done:
                    keep.append(pos)
            pf["open"] = keep

    def _close_position(self, t: int, pname: str, pf: Dict[str, Any], pos: Dict[str, Any], reason: str,
                        alt_book: Any, btc_book: Any, fallback: bool) -> bool:
        try:
            fa = self.c.hl_funding(pos["hl_coin"], pos["t_entry_ms"], t)
            fb = self.c.hl_funding("BTC", pos["t_entry_ms"], t)
        except Exception as e:
            self.errors.append(f"funding {pos['hl_coin']}: {e}")
            return False
        results: Dict[str, Any] = {}
        for b, leg in pos["books"].items():
            if leg.get("skipped"):
                results[b] = {"skipped": leg["skipped"]}
                continue
            btc_entry_notional = leg["btc_qty"] * pos["btc_entry_vwap"]
            if fallback:
                alt_exit, btc_exit = pos["last_alt_mid"], pos["last_btc_mid"]
                alt_exit_usd = leg["alt_qty"] * alt_exit
                btc_exit_usd = leg["btc_qty"] * btc_exit
            else:
                xa = walk_book_qty(alt_book, "buy", leg["alt_qty"])
                xb = walk_book_qty(btc_book, "sell", leg["btc_qty"])
                if not xa.get("ok") or not xb.get("ok"):
                    self.errors.append(f"exit book not fillable {pos['hl_coin']} ({b})")
                    return False
                alt_exit, btc_exit = xa["vwap"], xb["vwap"]
                alt_exit_usd, btc_exit_usd = xa["usd"], xb["usd"]
            n = leg["leg_notional"]
            price_pnl = leg["alt_qty"] * (pos["alt_entry_vwap"] - alt_exit) + leg["btc_qty"] * (btc_exit - pos["btc_entry_vwap"])
            alt_fr, alt_fu, na = funding_pnl_usd("short", n, fa, pos["t_entry_ms"], t)
            btc_fr, btc_fu, nb = funding_pnl_usd("long", btc_entry_notional, fb, pos["t_entry_ms"], t)
            fees = TAKER_FEE * (n + btc_entry_notional + alt_exit_usd + btc_exit_usd)
            net = price_pnl + alt_fu + btc_fu - fees
            bk = pf["books"][b]
            bk["equity"] += net
            bk["peak"] = max(bk["peak"], bk["equity"])
            bk["max_dd"] = min(bk["max_dd"], bk["equity"] / bk["peak"] - 1.0)
            results[b] = {
                "leg_notional": round(n, 6), "alt_exit_vwap": alt_exit, "btc_exit_vwap": btc_exit,
                "price_pnl_usd": round(price_pnl, 6),
                "alt_funding_rate_sum": alt_fr, "alt_funding_usd": round(alt_fu, 6),
                "btc_funding_rate_sum": btc_fr, "btc_funding_usd": round(btc_fu, 6),
                "funding_hours": [na, nb],
                "fees_usd": round(fees, 6), "net_pnl_usd": round(net, 6),
                "net_ret_on_leg": net / n, "equity_after": round(bk["equity"], 6),
            }
        rec = {k: v for k, v in pos.items() if k != "books"}
        rec.update({"type": "exit", "ts": utc_iso(t), "t_exit_ms": t, "exit_reason": reason,
                    "fallback_price": fallback, "books": results})
        pf["closed"].append(rec)
        self.ev(TRADES_PATH, rec)
        ref = results.get("ref_1000", {})
        log(f"[{pname}] PAPER EXIT {pos['hl_coin']} reason={reason} net_ret_ref={ref.get('net_ret_on_leg')}")
        return True

    # ---- one poll --------------------------------------------------------------------
    def poll(self) -> Dict[str, Any]:
        t = self.clock()
        self.errors = []
        summary: Dict[str, Any] = {"ts": utc_iso(t), "type": "poll"}
        try:
            markets = self.c.upbit_markets()
            new = self.detect(t, markets)
            summary["n_krw_markets"] = len([m for m in markets if m.startswith("KRW-")])
            summary["new_markets"] = new
        except Exception as e:
            self.errors.append(f"upbit markets: {e}")
        if self.s.get("seeded_at") is not None:
            self.record_fx()
            # exits before entries so a slot freed this poll can be reused
            self.process_open(t)
            self.check_pending(t)
            self.process_entries(t)
        self.s["last_poll"] = utc_iso(t)
        self.s["last_heartbeat"] = utc_iso(t)
        self.s["poll_count"] = int(self.s.get("poll_count", 0)) + 1
        self.s["error_count"] = int(self.s.get("error_count", 0)) + len(self.errors)
        summary["errors"] = list(self.errors)
        summary["seeded"] = self.s.get("seeded_at") is not None
        summary["known_krw"] = len(self.s["known_krw_markets"])
        summary["open"] = {k: len(v["open"]) for k, v in self.s["portfolios"].items()}
        summary["pending"] = {k: len(v["pending"]) for k, v in self.s["portfolios"].items()}
        self.ev(POLLS_PATH, summary)
        return summary


def run_once() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    spec_sha = sha256_file(SPEC_PATH)
    lock_f = open(LOCK_PATH, "a+")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("Another run holds the lock; skipping this tick.")
        return 0
    try:
        state = load_state()
        if state is None:
            state = new_state(spec_sha)
        elif state.get("spec_sha256") != spec_sha:
            log(f"SPEC HASH MISMATCH: state={state.get('spec_sha256')} file={spec_sha}; refusing to run.")
            return 3
        eng = Engine(PublicClient(), state)
        summ = eng.poll()
        atomic_write_json(STATE_PATH, state)
        log("poll " + json.dumps(summ, sort_keys=True))
        return 1 if summ["errors"] else 0
    finally:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        lock_f.close()


def print_status() -> None:
    spec_sha = sha256_file(SPEC_PATH)
    st = load_state()
    print(f"spec: {SPEC_PATH.relative_to(REPO_ROOT)} sha256={spec_sha}")
    if st is None:
        print("state: none (not seeded yet)")
        return
    print(f"state spec sha256={st.get('spec_sha256')} match={st.get('spec_sha256') == spec_sha}")
    print(f"seeded_at={st.get('seeded_at')} known_krw_markets={len(st.get('known_krw_markets', []))} "
          f"polls={st.get('poll_count')} errors_total={st.get('error_count')}")
    print(f"last_poll={st.get('last_poll')} last_heartbeat={st.get('last_heartbeat')}")
    if st.get("last_usd_krw") is not None:
        print(f"last implied USD/KRW={st.get('last_usd_krw')} parts={st.get('last_usd_krw_parts')}")
    evs = st.get("events", {})
    by: Dict[str, int] = {}
    for e in evs.values():
        key = e["status"] + (":" + e.get("reject_reason", "") if e["status"] == "rejected" else "")
        by[key] = by.get(key, 0) + 1
    print(f"new-listing events since seed: {len(evs)} {by}")
    for m, e in sorted(evs.items()):
        print(f"  {m} detected={e['t_detect']} status={e['status']} {e.get('reject_reason', '')} hl={e.get('hl_coin')}")
    for pname, pf in st["portfolios"].items():
        books = ", ".join(f"{b}=${v['equity']:.2f} (maxDD {v['max_dd'] * 100:.2f}%)" for b, v in pf["books"].items())
        print(f"{pname}: pending={len(pf['pending'])} open={len(pf['open'])} closed={len(pf['closed'])} "
              f"skipped={len(pf['skipped'])} | {books}")
        for p in pf["pending"]:
            print(f"  pending {p['market']} entry_at={utc_iso(p['t_entry_sched_ms'])}")
        for p in pf["open"]:
            print(f"  open {p['hl_coin']} entry={p['t_entry']} exit_at={utc_iso(p['t_exit_sched_ms'])} "
                  f"pair_ret={p.get('last_pair_ret')}")
        rets = [c["books"].get("ref_1000", {}).get("net_ret_on_leg") for c in pf["closed"]]
        rets = [r for r in rets if r is not None]
        if rets:
            print(f"  closed net mean (ref_1000) = {sum(rets) / len(rets) * 100:+.2f}% over n={len(rets)}")


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd in ("once", "--once"):
        return run_once()
    if cmd in ("status", "--status"):
        print_status()
        return 0
    print("Usage: upbit_krw_fade_paper.py {once|status}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
