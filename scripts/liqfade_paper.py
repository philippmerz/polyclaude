#!/usr/bin/env python3
"""Read-only forward paper logger for the Lighter liquidation-cascade overshoot fade.

Frozen spec: research/2027-01-02-liquidation-hip4-review/LIQFADE_SPEC.md
No orders, signatures, wallet access, or funds. Public data only:
  - Hyperliquid liquidations feed: https://test.hypurrscan.io/liquidations
  - Lighter mainnet public API: https://mainnet.zklighter.elliot.ai/api/v1

Usage:
  liqfade_paper.py once     # one poll/management cycle
  liqfade_paper.py start    # blocking read-only logger loop
  liqfade_paper.py status   # state/log summary
"""
from __future__ import annotations

import bisect
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import signal
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "research" / "2027-01-02-liquidation-hip4-review" / "LIQFADE_SPEC.md"
DEFAULT_LOG_DIR = REPO_ROOT / "logs" / "paper" / "liqfade"

HYPURR_URL = "https://test.hypurrscan.io/liquidations"
LIGHTER_BASE = "https://mainnet.zklighter.elliot.ai/api/v1"
USER_AGENT = "polyclaude-liqfade-paper/1.0"

BAR_MS = 300_000
HOUR_MS = 3_600_000
QUIET_MS = 120_000
MIN_NOTIONAL_USD = 100_000.0
MIN_USERS = 3
OVERSHOOT_MAX_BP = -75.0
BOOK_RT_MAX_BP = 5.0
NOTIONAL_USD = 100.0
MAX_OPEN = 3
ENTRY_BOUNDARY_LAG_MS = 10_000
EXIT_GRACE_MS = 60_000
FEED_LOOKBACK_MS = 300_000
TOP_LEVELS_LOG = 5

# Fixed HL coin -> Lighter perp map from the frozen spec. Do not add/drop markets.
COIN_MAP: Dict[str, Dict[str, Any]] = {
    "BTC": {"market_id": 1, "symbol": "BTC"},
    "ETH": {"market_id": 0, "symbol": "ETH"},
    "ZEC": {"market_id": 90, "symbol": "ZEC"},
    "SOL": {"market_id": 2, "symbol": "SOL"},
    "HYPE": {"market_id": 24, "symbol": "HYPE"},
    "PUMP": {"market_id": 45, "symbol": "PUMP"},
    "XRP": {"market_id": 7, "symbol": "XRP"},
    "ONDO": {"market_id": 38, "symbol": "ONDO"},
    "NEAR": {"market_id": 10, "symbol": "NEAR"},
    "ENA": {"market_id": 29, "symbol": "ENA"},
    "kPEPE": {"market_id": 4, "symbol": "1000PEPE"},
    "STRK": {"market_id": 104, "symbol": "STRK"},
}


# --------------------------------------------------------------------------------------
# Small utilities
# --------------------------------------------------------------------------------------
def utc_iso(ms: Optional[int] = None) -> str:
    if ms is None:
        return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt.datetime.fromtimestamp(ms / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_day(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m-%d")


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
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True, separators=(",", ":"), default=str) + "\n")
        f.flush()


def next_bar_strictly_after(ms: int) -> int:
    return (ms // BAR_MS + 1) * BAR_MS


def reference_bar_start(burst_start_ms: int) -> int:
    target = burst_start_ms - BAR_MS
    return (target // BAR_MS) * BAR_MS


def log(msg: str) -> None:
    print(f"[{utc_iso()}] [liqfade_paper] {msg}", flush=True)


def make_paths(log_dir: Path) -> Dict[str, Path]:
    log_dir = Path(log_dir)
    return {
        "dir": log_dir,
        "state": log_dir / "state.json",
        "lock": log_dir / "logger.lock",
        "raw": log_dir / "liquidations_raw.jsonl",
        "bursts": log_dir / "bursts.jsonl",
        "signals": log_dir / "signals.jsonl",
        "trades": log_dir / "trades.jsonl",
        "daily_meta": log_dir / "daily_meta.jsonl",
        "feed": log_dir / "feed_polls.jsonl",
        "events": log_dir / "events.jsonl",
    }


# --------------------------------------------------------------------------------------
# Pure book/walk/math helpers
# --------------------------------------------------------------------------------------
def aggregate_levels(rows: Iterable[Tuple[float, float]], reverse: bool) -> List[List[float]]:
    by_px: Dict[float, float] = {}
    for px, sz in rows:
        if px <= 0 or sz <= 0 or not math.isfinite(px) or not math.isfinite(sz):
            continue
        by_px[px] = by_px.get(px, 0.0) + sz
    levels = [[px, sz] for px, sz in by_px.items()]
    levels.sort(key=lambda x: x[0], reverse=reverse)
    return levels


def parse_lighter_book(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict) or int(payload.get("code", 0)) != 200:
        return {"ok": False, "error": "bad_payload"}
    bids = aggregate_levels(
        ((float(x["price"]), float(x["remaining_base_amount"])) for x in payload.get("bids") or []),
        reverse=True,
    )
    asks = aggregate_levels(
        ((float(x["price"]), float(x["remaining_base_amount"])) for x in payload.get("asks") or []),
        reverse=False,
    )
    if not bids or not asks:
        return {"ok": False, "error": "empty_book", "bids": bids, "asks": asks}
    best_bid, best_ask = bids[0][0], asks[0][0]
    if best_bid <= 0 or best_ask <= 0 or best_ask <= best_bid:
        return {"ok": False, "error": "bad_book", "bids": bids, "asks": asks}
    mid = 0.5 * (best_bid + best_ask)
    return {
        "ok": True,
        "bids": bids,
        "asks": asks,
        "best_bid": best_bid,
        "best_ask": best_ask,
        "mid": mid,
        "spread_bp": (best_ask - best_bid) / mid * 10_000.0,
        "bids_top5": bids[:TOP_LEVELS_LOG],
        "asks_top5": asks[:TOP_LEVELS_LOG],
    }


def walk_notional(book: Dict[str, Any], side: str, notional_usd: float) -> Dict[str, Any]:
    """Taker walk of notional USD. side='buy' walks asks, 'sell' walks bids."""
    if not book.get("ok"):
        return {"ok": False, "error": book.get("error", "bad_book")}
    if side not in ("buy", "sell"):
        raise ValueError(f"invalid side: {side}")
    levels = book["asks"] if side == "buy" else book["bids"]
    if not levels:
        return {"ok": False, "error": "empty_side"}
    rem = float(notional_usd)
    base = 0.0
    quote = 0.0
    for px, sz in levels:
        if rem <= 1e-9:
            break
        lv_usd = px * sz
        take_usd = min(rem, lv_usd)
        take_base = take_usd / px
        quote += take_usd
        base += take_base
        rem -= take_usd
    if base <= 0 or rem > 1e-6:
        return {
            "ok": False,
            "error": "insufficient_depth",
            "filled_usd": quote,
            "unfilled_usd": max(0.0, rem),
        }
    vwap = quote / base
    mid = book["mid"]
    slip_bp = (vwap - mid) / mid * 10_000.0 if side == "buy" else (mid - vwap) / mid * 10_000.0
    return {
        "ok": True,
        "vwap": vwap,
        "qty": base,
        "quote_usd": quote,
        "notional_usd": float(notional_usd),
        "slip_bp": slip_bp,
        "levels_used": len(levels),
    }


def walk_qty(book: Dict[str, Any], side: str, qty_target: float) -> Dict[str, Any]:
    """Taker walk of a base quantity. side='buy' walks asks, 'sell' walks bids."""
    if not book.get("ok"):
        return {"ok": False, "error": book.get("error", "bad_book")}
    if side not in ("buy", "sell"):
        raise ValueError(f"invalid side: {side}")
    levels = book["asks"] if side == "buy" else book["bids"]
    if not levels:
        return {"ok": False, "error": "empty_side"}
    rem = float(qty_target)
    base = 0.0
    quote = 0.0
    for px, sz in levels:
        if rem <= 1e-12:
            break
        take = min(rem, sz)
        quote += take * px
        base += take
        rem -= take
    if base <= 0 or rem > 1e-9:
        return {
            "ok": False,
            "error": "insufficient_depth",
            "filled_qty": base,
            "unfilled_qty": max(0.0, rem),
        }
    vwap = quote / base
    mid = book["mid"]
    slip_bp = (vwap - mid) / mid * 10_000.0 if side == "buy" else (mid - vwap) / mid * 10_000.0
    return {
        "ok": True,
        "vwap": vwap,
        "qty": base,
        "quote_usd": quote,
        "slip_bp": slip_bp,
        "levels_used": len(levels),
    }


def book_diagnostics(book: Dict[str, Any], sizes: Iterable[float] = (50.0, 100.0, 300.0)) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for n in sizes:
        b = walk_notional(book, "buy", float(n))
        s = walk_notional(book, "sell", float(n))
        rt = None
        if b.get("ok") and s.get("ok"):
            rt = (b["vwap"] - s["vwap"]) / book["mid"] * 10_000.0
        out[str(int(n))] = {
            "buy_vwap": b.get("vwap") if b.get("ok") else None,
            "sell_vwap": s.get("vwap") if s.get("ok") else None,
            "buy_ok": bool(b.get("ok")),
            "sell_ok": bool(s.get("ok")),
            "round_trip_bp": rt,
            "buy_error": b.get("error"),
            "sell_error": s.get("error"),
        }
    return out


# --------------------------------------------------------------------------------------
# Public read-only client
# --------------------------------------------------------------------------------------
class PublicClient:
    def __init__(self, timeout: float = 20.0, retries: int = 4) -> None:
        self.timeout = timeout
        self.retries = retries
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url: str, params: Optional[Dict[str, Any]] = None) -> Any:
        last: Any = None
        for i in range(self.retries):
            try:
                r = self.session.get(url, params=params, timeout=self.timeout)
                if r.status_code == 200:
                    return r.json()
                last = f"HTTP {r.status_code}: {r.text[:160]}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    raise RuntimeError(last)
            except RuntimeError:
                raise
            except Exception as e:
                last = repr(e)
            time.sleep(min(15.0, 0.7 * (1.8 ** i)))
        raise RuntimeError(f"GET {url} failed after {self.retries} tries: {last}")

    def fetch_liquidations(
        self,
        *,
        start_ms: Optional[int] = None,
        end_ms: Optional[int] = None,
        cursor: Optional[str] = None,
        limit: int = 1000,
        order: str = "asc",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"limit": int(limit), "order": order}
        if cursor is not None:
            params["cursor"] = cursor
        else:
            if start_ms is not None:
                params["start_time"] = int(start_ms)
            if end_ms is not None:
                params["end_time"] = int(end_ms)
        return self._get(HYPURR_URL, params=params)

    def fetch_order_book_details(self) -> List[Dict[str, Any]]:
        data = self._get(f"{LIGHTER_BASE}/orderBookDetails")
        if not isinstance(data, dict) or int(data.get("code", 0)) != 200:
            raise RuntimeError(f"orderBookDetails bad response: {str(data)[:160]}")
        rows = data.get("order_book_details")
        if not isinstance(rows, list):
            raise RuntimeError("orderBookDetails missing order_book_details")
        return rows

    def fetch_order_book(self, market_id: int, limit: int = 100) -> Dict[str, Any]:
        return self._get(
            f"{LIGHTER_BASE}/orderBookOrders",
            {"market_id": int(market_id), "limit": int(limit)},
        )

    def fetch_candles(
        self,
        market_id: int,
        resolution: str,
        start_ms: int,
        end_ms: int,
        count_back: int = 20,
    ) -> List[Dict[str, Any]]:
        data = self._get(
            f"{LIGHTER_BASE}/candles",
            {
                "market_id": int(market_id),
                "resolution": resolution,
                "start_timestamp": int(start_ms),
                "end_timestamp": int(end_ms),
                "count_back": int(count_back),
            },
        )
        if isinstance(data, dict) and int(data.get("code", 0)) == 200:
            rows = data.get("c") or data.get("candles") or []
            return rows if isinstance(rows, list) else []
        raise RuntimeError(f"candles bad response: {str(data)[:160]}")

    def fetch_funding(
        self,
        market_id: int,
        start_ms: int,
        end_ms: int,
        resolution: str = "1h",
        count_back: int = 50,
    ) -> List[Dict[str, Any]]:
        data = self._get(
            f"{LIGHTER_BASE}/fundings",
            {
                "market_id": int(market_id),
                "resolution": resolution,
                "start_timestamp": int(start_ms),
                "end_timestamp": int(end_ms),
                "count_back": int(count_back),
            },
        )
        if isinstance(data, dict) and int(data.get("code", 0)) == 200:
            rows = data.get("fundings") or []
            return rows if isinstance(rows, list) else []
        raise RuntimeError(f"fundings bad response: {str(data)[:160]}")

    def fetch_recent_trades(self, market_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        data = self._get(
            f"{LIGHTER_BASE}/recentTrades",
            {"market_id": int(market_id), "limit": int(limit)},
        )
        if isinstance(data, dict) and int(data.get("code", 0)) == 200:
            rows = data.get("trades") or []
            return rows if isinstance(rows, list) else []
        raise RuntimeError(f"recentTrades bad response: {str(data)[:160]}")


# --------------------------------------------------------------------------------------
# Engine
# --------------------------------------------------------------------------------------
class Engine:
    def __init__(
        self,
        client: PublicClient,
        state: Dict[str, Any],
        log_dir: Path = DEFAULT_LOG_DIR,
        clock_ms: Optional[Any] = None,
        spec_sha: Optional[str] = None,
    ) -> None:
        self.c = client
        self.s = state
        self.paths = make_paths(Path(log_dir))
        self.clock = clock_ms or (lambda: int(time.time() * 1000))
        self.spec_sha = spec_sha or (sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None)
        for p in self.paths.values():
            if p != self.paths["dir"]:
                p.parent.mkdir(parents=True, exist_ok=True)
        self.paths["dir"].mkdir(parents=True, exist_ok=True)
        self._stop = False

    # ---- logging helpers -------------------------------------------------------------
    def _event(self, kind: str, **fields: Any) -> None:
        rec = {"ts": utc_iso(self.clock()), "type": kind}
        rec.update(fields)
        append_jsonl(self.paths["events"], rec)

    # ---- metadata --------------------------------------------------------------------
    def ensure_meta(self, now_ms: int) -> Dict[str, Any]:
        day = utc_day(now_ms)
        if self.s.get("meta_checked_day") == day and self.s.get("meta"):
            return {"ok": True, "cached": True, "day": day}
        try:
            rows = self.c.fetch_order_book_details()
        except Exception as e:
            self.s["meta_last_error"] = f"{utc_iso(now_ms)}: {e}"
            self._event("meta_refresh_error", error=str(e))
            return {"ok": False, "error": str(e)}
        by_symbol = {str(r.get("symbol")): r for r in rows if isinstance(r, dict)}
        meta: Dict[str, Any] = {}
        violations: List[str] = []
        for coin, spec in COIN_MAP.items():
            sym = spec["symbol"]
            r = by_symbol.get(sym)
            if not r:
                meta[coin] = {"ok": False, "error": "missing_symbol", "expected_market_id": spec["market_id"], "symbol": sym}
                violations.append(f"{coin}:missing_symbol")
                continue
            try:
                market_id = int(r.get("market_id"))
                taker = float(r.get("taker_fee"))
                maker = float(r.get("maker_fee"))
                ok = (
                    market_id == int(spec["market_id"])
                    and r.get("market_type") == "perp"
                    and r.get("status") == "active"
                    and taker == 0.0
                    and maker == 0.0
                )
                reason = None
                if market_id != int(spec["market_id"]):
                    reason = f"market_id_mismatch:{market_id}"
                elif r.get("market_type") != "perp":
                    reason = f"not_perp:{r.get('market_type')}"
                elif r.get("status") != "active":
                    reason = f"status:{r.get('status')}"
                elif taker != 0.0 or maker != 0.0:
                    reason = f"fees_not_zero:{taker}/{maker}"
                meta[coin] = {
                    "ok": ok,
                    "reason": reason,
                    "market_id": market_id,
                    "symbol": sym,
                    "market_type": r.get("market_type"),
                    "status": r.get("status"),
                    "taker_fee": taker,
                    "maker_fee": maker,
                    "is_taker_fee_enabled": r.get("is_taker_fee_enabled"),
                    "is_maker_fee_enabled": r.get("is_maker_fee_enabled"),
                    "min_quote_amount": r.get("min_quote_amount"),
                    "checked_ms": now_ms,
                }
                if not ok:
                    violations.append(f"{coin}:{reason}")
            except Exception as e:
                meta[coin] = {"ok": False, "error": repr(e), "symbol": sym}
                violations.append(f"{coin}:parse_error")
        self.s["meta"] = meta
        self.s["meta_checked_day"] = day
        self.s["meta_last_refresh_ms"] = now_ms
        self.s["meta_last_error"] = None
        append_jsonl(
            self.paths["daily_meta"],
            {
                "ts": utc_iso(now_ms),
                "day": day,
                "markets": meta,
                "violations": violations,
                "meta_checked_day": day,
            },
        )
        return {"ok": True, "cached": False, "violations": violations}

    def _meta_ok(self, coin: str) -> Tuple[bool, Optional[str]]:
        m = (self.s.get("meta") or {}).get(coin)
        if not m:
            return False, "metadata_unavailable"
        if not m.get("ok"):
            return False, f"metadata_violation:{m.get('reason') or m.get('error') or 'unknown'}"
        return True, None

    def _market_id(self, coin: str) -> int:
        m = (self.s.get("meta") or {}).get(coin)
        if m and isinstance(m.get("market_id"), int):
            return int(m["market_id"])
        return int(COIN_MAP[coin]["market_id"])

    # ---- reference candle -------------------------------------------------------------
    def fetch_reference(self, coin: str, burst_start_ms: int) -> Dict[str, Any]:
        t_ref = reference_bar_start(burst_start_ms)
        market_id = self._market_id(coin)
        result: Dict[str, Any] = {
            "bar_start_ms": t_ref,
            "bar_start_iso": utc_iso(t_ref),
            "target_ms": burst_start_ms - BAR_MS,
            "market_id": market_id,
            "ok": False,
        }
        try:
            rows = self.c.fetch_candles(
                market_id, "5m", t_ref - BAR_MS, t_ref + BAR_MS, count_back=10
            )
        except Exception as e:
            result["error"] = f"candles_fetch_error:{e}"
            return result
        eligible: List[Dict[str, Any]] = []
        for r in rows:
            try:
                t = int(r.get("t"))
                close = float(r.get("c"))
            except Exception:
                continue
            if close > 0 and t <= t_ref:
                eligible.append(r)
        exact = next((r for r in eligible if int(r.get("t")) == t_ref), None)
        pick = exact or (max(eligible, key=lambda r: int(r.get("t"))) if eligible else None)
        if not pick:
            result["error"] = "no_completed_candle_at_or_before_target"
            result["rows_seen"] = len(rows)
            return result
        t_pick = int(pick["t"])
        close = float(pick["c"])
        if t_pick + BAR_MS > burst_start_ms:
            result["error"] = "candle_not_completed_before_burst"
            return result
        result.update(
            {
                "ok": True,
                "bar_start_ms": t_pick,
                "bar_start_iso": utc_iso(t_pick),
                "reference_price": close,
                "candle": {
                    "t": t_pick,
                    "o": float(pick.get("o", 0.0)),
                    "h": float(pick.get("h", 0.0)),
                    "l": float(pick.get("l", 0.0)),
                    "c": close,
                    "v": float(pick.get("v", 0.0)),
                },
                "exact_bar": exact is not None,
            }
        )
        return result

    # ---- feed / bursts ----------------------------------------------------------------
    def _row_key(self, row: Dict[str, Any]) -> str:
        return "|".join(
            str(row.get(k))
            for k in ("hash", "block_number", "event_index", "leg_index", "tid", "liquidated_user")
        )

    def _prune_recent_keys(self, now_ms: int) -> None:
        cutoff = now_ms - 30 * 60 * 1000
        rk = self.s.get("recent_keys") or {}
        stale = [k for k, ts in rk.items() if int(ts) < cutoff]
        for k in stale:
            rk.pop(k, None)
        self.s["recent_keys"] = rk

    def poll_feed(self, now_ms: int) -> Dict[str, Any]:
        feed = self.s.setdefault("feed", {})
        self._prune_recent_keys(now_ms)
        initialized = bool(feed.get("initialized"))
        last_ts = feed.get("last_row_ts_ms")
        if not initialized:
            start = int(now_ms - FEED_LOOKBACK_MS)
            end = int(now_ms)
        else:
            overlap_start = int((last_ts or now_ms) - 2000)
            start = max(0, min(overlap_start, int(now_ms - 1000)))
            end = int(now_ms)
        pages = 0
        total_rows = 0
        native_rows = 0
        duplicate_rows = 0
        cursor: Optional[str] = None
        last_response_cursor: Optional[str] = None
        try:
            while pages < 20:
                if pages == 0:
                    resp = self.c.fetch_liquidations(
                        start_ms=start, end_ms=end, limit=1000, order="asc"
                    )
                else:
                    resp = self.c.fetch_liquidations(cursor=cursor, limit=1000, order="asc")
                pages += 1
                rows = resp.get("liquidations") if isinstance(resp, dict) else None
                if not isinstance(rows, list):
                    raise RuntimeError("bad liquidations payload")
                last_response_cursor = resp.get("next_cursor") if isinstance(resp, dict) else None
                total_rows += len(rows)
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    try:
                        any_ts_ms = int(row.get("timestamp_ms"))
                    except Exception:
                        any_ts_ms = None
                    if any_ts_ms is not None:
                        if isinstance(feed.get("last_row_ts_ms"), int):
                            feed["last_row_ts_ms"] = max(int(feed["last_row_ts_ms"]), any_ts_ms)
                        else:
                            feed["last_row_ts_ms"] = any_ts_ms
                    coin = row.get("coin")
                    side = row.get("side")
                    if coin not in COIN_MAP or side not in ("A", "B"):
                        continue
                    try:
                        ts_ms = int(row.get("timestamp_ms"))
                    except Exception:
                        continue
                    key = self._row_key(row)
                    rk = self.s.setdefault("recent_keys", {})
                    if key in rk:
                        duplicate_rows += 1
                        continue
                    rk[key] = ts_ms
                    native_rows += 1
                    row_rec = dict(row)
                    row_rec["_received_ms"] = now_ms
                    row_rec["_received_iso"] = utc_iso(now_ms)
                    append_jsonl(self.paths["raw"], row_rec)
                    self._ingest_row(row, ts_ms, now_ms)
                cursor = last_response_cursor
                if not cursor or len(rows) < 1000:
                    break
            feed.update(
                {
                    "initialized": True,
                    "last_poll_ms": now_ms,
                    "last_success_ms": now_ms,
                    "last_cursor": last_response_cursor,
                    "last_error": None,
                    "consecutive_errors": 0,
                    "requested_start_ms": start,
                    "requested_end_ms": end,
                    "pages_last": pages,
                    "rows_last": total_rows,
                    "native_rows_last": native_rows,
                }
            )
            append_jsonl(
                self.paths["feed"],
                {
                    "ts": utc_iso(now_ms),
                    "start_ms": start,
                    "end_ms": end,
                    "pages": pages,
                    "rows": total_rows,
                    "native_rows": native_rows,
                    "duplicates": duplicate_rows,
                    "next_cursor": last_response_cursor,
                },
            )
            self.finalize_stale_bursts(now_ms)
            return {"ok": True, "rows": total_rows, "native_rows": native_rows, "pages": pages}
        except Exception as e:
            feed["last_poll_ms"] = now_ms
            feed["last_error"] = f"{utc_iso(now_ms)}: {e}"
            feed["consecutive_errors"] = int(feed.get("consecutive_errors") or 0) + 1
            feed["error_count"] = int(feed.get("error_count") or 0) + 1
            feed["initialized"] = initialized
            append_jsonl(
                self.paths["feed"],
                {
                    "ts": utc_iso(now_ms),
                    "start_ms": start,
                    "end_ms": end,
                    "error": str(e),
                    "page": pages,
                },
            )
            self._event("feed_error", error=str(e), page=pages)
            # Still finalize any burst whose quiet period ended using rows already seen.
            self.finalize_stale_bursts(now_ms)
            return {"ok": False, "error": str(e), "page": pages}

    def _ingest_row(self, row: Dict[str, Any], ts_ms: int, now_ms: int) -> None:
        coin = str(row["coin"])
        side = str(row["side"])
        user = str(row.get("liquidated_user") or row.get("user") or "")
        notional = float(row.get("notional") or 0.0)
        key = f"{coin}|{side}"
        bursts = self.s.setdefault("bursts", {})
        b = bursts.get(key)
        if b is not None and ts_ms - int(b["last_fill_ms"]) > QUIET_MS:
            self.finalize_burst(key, b, now_ms)
            b = None
        if b is None:
            b = {
                "burst_id": f"{coin}:{side}:{ts_ms}:{row.get('event_index', 0)}",
                "coin": coin,
                "side": side,
                "direction": 1 if side == "A" else -1,
                "start_ms": ts_ms,
                "last_fill_ms": ts_ms,
                "notional": 0.0,
                "users": [],
                "legs": 0,
                "first_event_index": row.get("event_index"),
            }
            bursts[key] = b
        else:
            if ts_ms < int(b["start_ms"]):
                b["start_ms"] = ts_ms
            if ts_ms > int(b["last_fill_ms"]):
                b["last_fill_ms"] = ts_ms
        b["notional"] = float(b["notional"]) + notional
        if user and user not in b["users"]:
            b["users"].append(user)
        b["legs"] = int(b["legs"]) + 1

    def finalize_stale_bursts(self, now_ms: int) -> None:
        for key, b in list((self.s.get("bursts") or {}).items()):
            if now_ms - int(b["last_fill_ms"]) >= QUIET_MS:
                self.finalize_burst(key, b, now_ms)

    def finalize_burst(self, key: str, b: Dict[str, Any], detected_ms: int) -> None:
        bursts = self.s.setdefault("bursts", {})
        bursts.pop(key, None)
        burst_id = f"{b['coin']}:{b['side']}:{b['start_ms']}:{b['last_fill_ms']}:{b['legs']}"
        seen = self.s.setdefault("seen_burst_ids", [])
        if burst_id in seen:
            return
        seen.append(burst_id)
        if len(seen) > 5000:
            del seen[:-5000]
        users_n = len(set(b.get("users") or []))
        notional = float(b.get("notional") or 0.0)
        signal_ms = int(b["last_fill_ms"]) + QUIET_MS
        qualified = notional >= MIN_NOTIONAL_USD and users_n >= MIN_USERS
        rec = {
            "ts": utc_iso(detected_ms),
            "burst_id": burst_id,
            "coin": b["coin"],
            "side": b["side"],
            "direction": int(b["direction"]),
            "start_ms": int(b["start_ms"]),
            "start_iso": utc_iso(int(b["start_ms"])),
            "last_fill_ms": int(b["last_fill_ms"]),
            "last_fill_iso": utc_iso(int(b["last_fill_ms"])),
            "signal_ms": signal_ms,
            "signal_iso": utc_iso(signal_ms),
            "detected_ms": detected_ms,
            "detected_iso": utc_iso(detected_ms),
            "detection_latency_ms": max(0, detected_ms - signal_ms),
            "notional": notional,
            "users": users_n,
            "legs": int(b.get("legs") or 0),
            "qualified": qualified,
        }
        if not qualified:
            rec["status"] = "below_threshold"
            append_jsonl(self.paths["bursts"], rec)
            return
        boundary = next_bar_strictly_after(max(signal_ms, detected_ms))
        rec["status"] = "qualified"
        rec["entry_boundary_ms"] = boundary
        rec["entry_boundary_iso"] = utc_iso(boundary)
        append_jsonl(self.paths["bursts"], rec)
        ref = self.fetch_reference(str(b["coin"]), int(b["start_ms"]))
        sig = {
            "signal_id": burst_id,
            "status": "pending",
            "coin": str(b["coin"]),
            "side": str(b["side"]),
            "direction": int(b["direction"]),
            "burst_start_ms": int(b["start_ms"]),
            "burst_start_iso": utc_iso(int(b["start_ms"])),
            "last_fill_ms": int(b["last_fill_ms"]),
            "signal_ms": signal_ms,
            "signal_iso": utc_iso(signal_ms),
            "detected_ms": detected_ms,
            "detected_iso": utc_iso(detected_ms),
            "detection_latency_ms": max(0, detected_ms - signal_ms),
            "notional": notional,
            "users": users_n,
            "legs": int(b.get("legs") or 0),
            "entry_boundary_ms": boundary,
            "entry_boundary_iso": utc_iso(boundary),
            "reference": ref,
        }
        self.s.setdefault("pending", []).append(sig)
        append_jsonl(
            self.paths["signals"],
            {
                "ts": utc_iso(detected_ms),
                "type": "signal_scheduled",
                "signal_id": burst_id,
                "coin": sig["coin"],
                "side": sig["side"],
                "direction": sig["direction"],
                "burst_notional_usd": notional,
                "burst_users": users_n,
                "burst_legs": sig["legs"],
                "signal_ms": signal_ms,
                "signal_iso": utc_iso(signal_ms),
                "detected_ms": detected_ms,
                "entry_boundary_ms": boundary,
                "entry_boundary_iso": utc_iso(boundary),
                "reference": ref,
            },
        )

    # ---- entry evaluation -------------------------------------------------------------
    def _fetch_live_book(self, coin: str, now_ms: int) -> Dict[str, Any]:
        market_id = self._market_id(coin)
        t0 = self.clock()
        try:
            raw = self.c.fetch_order_book(market_id, 100)
            t1 = self.clock()
        except Exception as e:
            return {
                "ok": False,
                "error": f"book_fetch_error:{e}",
                "fetch_start_ms": t0,
                "fetch_end_ms": self.clock(),
                "market_id": market_id,
            }
        book = parse_lighter_book(raw)
        book["fetch_start_ms"] = t0
        book["fetch_end_ms"] = t1
        book["local_receipt_ms"] = t1
        # Lighter orderBookOrders has no exchange timestamp field; use local receipt and log that.
        book["book_ts_ms"] = t1
        book["book_ts_source"] = "local_receipt_no_exchange_ts"
        book["stale_ms"] = max(0, now_ms - t1)
        if book.get("ok") and book["stale_ms"] > ENTRY_BOUNDARY_LAG_MS:
            book["ok"] = False
            book["error"] = "stale_book"
        return book

    def process_pending(self, now_ms: int) -> Dict[str, Any]:
        pending = self.s.setdefault("pending", [])
        if not pending:
            return {"evaluated": 0, "entered": 0}
        due = [p for p in pending if int(p["entry_boundary_ms"]) <= now_ms]
        if not due:
            return {"evaluated": 0, "entered": 0}
        evaluated = 0
        entered = 0
        boundaries = sorted({int(p["entry_boundary_ms"]) for p in due})
        for boundary in boundaries:
            group = [p for p in pending if int(p.get("entry_boundary_ms", -1)) == boundary]
            if now_ms - boundary > ENTRY_BOUNDARY_LAG_MS:
                for sig in group:
                    self._skip_signal(sig, "missed_entry_boundary", boundary_lag_ms=now_ms - boundary)
                    pending.remove(sig)
                continue
            book_cache: Dict[str, Dict[str, Any]] = {}
            evals: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
            for sig in group:
                coin = str(sig["coin"])
                if coin in self.s.get("open_positions", {}):
                    res = {"qualifies": False, "reason": "coin_already_open"}
                else:
                    meta_ok, meta_reason = self._meta_ok(coin)
                    if not meta_ok:
                        res = {"qualifies": False, "reason": meta_reason}
                    else:
                        if coin not in book_cache:
                            book_cache[coin] = self._fetch_live_book(coin, now_ms)
                        book = book_cache[coin]
                        res = self._evaluate_entry(sig, book, now_ms)
                evaluated += 1
                rec = {
                    "ts": utc_iso(now_ms),
                    "type": "entry_eval",
                    "signal_id": sig["signal_id"],
                    "coin": coin,
                    "side": sig["side"],
                    "boundary_ms": boundary,
                    "boundary_iso": utc_iso(boundary),
                    "boundary_lag_ms": now_ms - boundary,
                    **{k: v for k, v in res.items() if k not in ("book",)},
                }
                if "book" in res and isinstance(res["book"], dict):
                    b = res["book"]
                    rec["book"] = {
                        "ok": b.get("ok"),
                        "error": b.get("error"),
                        "fetch_start_ms": b.get("fetch_start_ms"),
                        "fetch_end_ms": b.get("fetch_end_ms"),
                        "book_ts_ms": b.get("book_ts_ms"),
                        "book_ts_source": b.get("book_ts_source"),
                        "stale_ms": b.get("stale_ms"),
                        "best_bid": b.get("best_bid"),
                        "best_ask": b.get("best_ask"),
                        "mid": b.get("mid"),
                        "bids_top5": b.get("bids_top5"),
                        "asks_top5": b.get("asks_top5"),
                    }
                append_jsonl(self.paths["signals"], rec)
                sim = {"qualifies": res.get("qualifies"), "reason": res.get("reason")}
                evals.append((sig, {**res, **sim}))
            # Allocate slots to qualifying signals by largest burst notional first.
            quals = [x for x in evals if x[1].get("qualifies")]
            quals.sort(key=lambda x: (-float(x[0].get("notional") or 0.0), str(x[0]["signal_id"])))
            open_positions = self.s.setdefault("open_positions", {})
            for sig, res in evals:
                if not res.get("qualifies"):
                    self._skip_signal(sig, str(res.get("reason") or "not_qualified"))
                    pending.remove(sig)
                    continue
                coin = str(sig["coin"])
                if len(open_positions) >= MAX_OPEN:
                    self._skip_signal(sig, "max_concurrent_open", open_count=len(open_positions))
                    pending.remove(sig)
                    continue
                if coin in open_positions:
                    self._skip_signal(sig, "coin_already_open")
                    pending.remove(sig)
                    continue
                # Execute paper entry using the already-fetched book.
                book_cache.setdefault(coin, res.get("book") or {})
                pos = self._open_position(sig, res, now_ms)
                if pos is None:
                    pending.remove(sig)
                    continue
                open_positions[coin] = pos
                entered += 1
                pending.remove(sig)
        self.s["pending"] = pending
        return {"evaluated": evaluated, "entered": entered}

    def _evaluate_entry(self, sig: Dict[str, Any], book: Dict[str, Any], now_ms: int) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "qualifies": False,
            "reason": None,
            "book": book,
            "reference": sig.get("reference"),
            "entry_boundary_ms": sig["entry_boundary_ms"],
        }
        # Retry a failed reference fetch before the boundary if possible.
        ref = sig.get("reference") or {}
        if not ref.get("ok"):
            ref = self.fetch_reference(str(sig["coin"]), int(sig["burst_start_ms"]))
            sig["reference"] = ref
            out["reference"] = ref
        if not ref.get("ok") or not ref.get("reference_price"):
            out["reason"] = f"reference_unavailable:{ref.get('error')}"
            return out
        if not book.get("ok"):
            out["reason"] = str(book.get("error") or "bad_book")
            return out
        direction = int(sig["direction"])  # +1 long (side A forced sell), -1 short (side B forced buy)
        entry_side = "buy" if direction == 1 else "sell"
        entry = walk_notional(book, entry_side, NOTIONAL_USD)
        if not entry.get("ok"):
            out["reason"] = f"entry_{entry.get('error')}"
            out["entry_walk"] = entry
            return out
        rt_walk_side = "sell" if direction == 1 else "buy"
        rt_walk = walk_notional(book, rt_walk_side, NOTIONAL_USD)
        diag = book_diagnostics(book)
        out["entry_walk"] = entry
        out["round_trip_walk"] = rt_walk
        out["book_diagnostics"] = diag
        if not rt_walk.get("ok"):
            out["reason"] = f"round_trip_depth_{rt_walk.get('error')}"
            return out
        mid = book["mid"]
        rt_bp = (entry["vwap"] - rt_walk["vwap"]) / mid * 10_000.0 if direction == 1 else (rt_walk["vwap"] - entry["vwap"]) / mid * 10_000.0
        # General round-trip = buy VWAP minus sell VWAP over mid (both $100 walks).
        buy_vwap = entry["vwap"] if entry_side == "buy" else rt_walk["vwap"]
        sell_vwap = rt_walk["vwap"] if entry_side == "buy" else entry["vwap"]
        rt_bp = (buy_vwap - sell_vwap) / mid * 10_000.0
        out["entry_vwap"] = entry["vwap"]
        out["entry_side"] = entry_side
        out["round_trip_bp"] = rt_bp
        ref_px = float(ref["reference_price"])
        overshoot_bp = direction * (entry["vwap"] / ref_px - 1.0) * 10_000.0
        out["reference_price"] = ref_px
        out["overshoot_bp"] = overshoot_bp
        if rt_bp > BOOK_RT_MAX_BP:
            out["reason"] = "round_trip_cost_above_5bp"
            return out
        if overshoot_bp > OVERSHOOT_MAX_BP:
            out["reason"] = "overshoot_not_deep_enough"
            return out
        out["qualifies"] = True
        out["reason"] = "qualified"
        return out

    def _skip_signal(self, sig: Dict[str, Any], reason: str, **fields: Any) -> None:
        rec = {
            "ts": utc_iso(self.clock()),
            "type": "signal_skipped",
            "signal_id": sig.get("signal_id"),
            "coin": sig.get("coin"),
            "side": sig.get("side"),
            "reason": reason,
        }
        rec.update(fields)
        append_jsonl(self.paths["signals"], rec)
        self._event("signal_skipped", signal_id=sig.get("signal_id"), reason=reason, **fields)

    def _open_position(self, sig: Dict[str, Any], ev: Dict[str, Any], now_ms: int) -> Optional[Dict[str, Any]]:
        entry_vwap = float(ev["entry_vwap"])
        if entry_vwap <= 0:
            self._skip_signal(sig, "bad_entry_vwap")
            return None
        qty = NOTIONAL_USD / entry_vwap
        book = ev.get("book") or {}
        coin = str(sig["coin"])
        market_id = self._market_id(coin)
        # Optional recent trades reference (never used as fill).
        recent_trades = None
        try:
            trades = self.c.fetch_recent_trades(market_id, 5)
            recent_trades = [
                {
                    "trade_id": t.get("trade_id"),
                    "price": t.get("price"),
                    "size": t.get("size"),
                    "timestamp": t.get("timestamp"),
                }
                for t in trades[:5]
            ]
        except Exception as e:
            recent_trades = {"error": str(e)}
        pos = {
            "position_id": f"{sig['signal_id']}:entry{sig['entry_boundary_ms']}",
            "status": "open",
            "coin": coin,
            "market_id": market_id,
            "side": sig["side"],
            "direction": int(sig["direction"]),
            "burst_id": sig["signal_id"],
            "burst_notional_usd": sig.get("notional"),
            "burst_users": sig.get("users"),
            "burst_start_ms": sig["burst_start_ms"],
            "signal_ms": sig["signal_ms"],
            "detected_ms": sig["detected_ms"],
            "entry_boundary_ms": sig["entry_boundary_ms"],
            "entry_boundary_iso": utc_iso(sig["entry_boundary_ms"]),
            "entry_book_ts_ms": book.get("book_ts_ms"),
            "entry_book_ts_source": book.get("book_ts_source"),
            "entry_struct": "marketable_limit_style_taker_walk_paper",
            "entry_side": ev["entry_side"],
            "entry_vwap": entry_vwap,
            "entry_notional_usd": NOTIONAL_USD,
            "qty": qty,
            "reference": ev.get("reference"),
            "overshoot_bp": ev.get("overshoot_bp"),
            "entry_round_trip_bp": ev.get("round_trip_bp"),
            "entry_book_diagnostics": ev.get("book_diagnostics"),
            "entry_top5": {
                "bids": book.get("bids_top5"),
                "asks": book.get("asks_top5"),
                "best_bid": book.get("best_bid"),
                "best_ask": book.get("best_ask"),
                "mid": book.get("mid"),
            },
            "entry_recent_trades": recent_trades,
            "entry_ms": now_ms,
            "entry_iso": utc_iso(now_ms),
            "exit_due_ms": int(sig["entry_boundary_ms"]) + BAR_MS,
            "exit_due_iso": utc_iso(int(sig["entry_boundary_ms"]) + BAR_MS),
            "fees_assumed_usd": 0.0,
        }
        append_jsonl(
            self.paths["signals"],
            {
                "ts": utc_iso(now_ms),
                "type": "entry",
                "signal_id": sig["signal_id"],
                **pos,
            },
        )
        return pos

    # ---- exits ------------------------------------------------------------------------
    def _fetch_funding_details(self, coin: str, entry_ms: int, exit_ms: int) -> Dict[str, Any]:
        market_id = self._market_id(coin)
        start_ms = (entry_ms // HOUR_MS) * HOUR_MS - HOUR_MS
        end_ms = ((exit_ms // HOUR_MS) + 2) * HOUR_MS
        result: Dict[str, Any] = {
            "ok": False,
            "funding_payment_bp": 0.0,
            "details": [],
            "missing_boundaries_ms": [],
            "hour_boundaries_crossed": 0,
        }
        expected: List[int] = []
        t = (entry_ms // HOUR_MS + 1) * HOUR_MS
        while t <= exit_ms:
            expected.append(t)
            t += HOUR_MS
        result["expected"] = expected
        result["hour_boundaries_crossed"] = len(expected)
        try:
            rows = self.c.fetch_funding(market_id, start_ms, end_ms, resolution="1h", count_back=50)
        except Exception as e:
            result["error"] = f"funding_fetch_error:{e}"
            result["missing_boundaries_ms"] = expected
            return result
        by_ms: Dict[int, Dict[str, Any]] = {}
        for r in rows:
            try:
                ts_ms = int(r["timestamp"]) * 1000
                rate_pct = float(r["rate"])
                direction = str(r["direction"])
            except Exception:
                continue
            signed_rate_bp = (1.0 if direction == "long" else -1.0) * rate_pct * 100.0
            by_ms[ts_ms] = {
                "timestamp_ms": ts_ms,
                "timestamp_iso": utc_iso(ts_ms),
                "rate_pct": rate_pct,
                "direction": direction,
                "signed_rate_bp_positive_long_pays": signed_rate_bp,
                "raw": r,
            }
        result["ok"] = True
        return {"ok": True, "expected": expected, "by_ms": by_ms}

    def _funding_for_position(self, pos: Dict[str, Any], exit_ms: int) -> Dict[str, Any]:
        entry_ms = int(pos["entry_ms"])
        data = self._fetch_funding_details(str(pos["coin"]), entry_ms, exit_ms)
        expected = data.get("expected") or []
        by_ms = data.get("by_ms") or {}
        payment_bp = 0.0
        details: List[Dict[str, Any]] = []
        missing: List[int] = []
        if not data.get("ok"):
            missing = expected
            return {
                "ok": False,
                "error": data.get("error"),
                "funding_payment_bp": 0.0,
                "funding_usd": 0.0,
                "details": [],
                "missing_boundaries_ms": missing,
                "hour_boundaries_crossed": len(expected),
            }
        position_dir = int(pos["direction"])
        for t in expected:
            row = by_ms.get(t)
            if row is None:
                missing.append(t)
                details.append({"missing_timestamp_ms": t, "missing_timestamp_iso": utc_iso(t)})
                continue
            signed_rate_bp = float(row["signed_rate_bp_positive_long_pays"])
            # Payment to position: long pays when signed rate > 0.
            payment = -position_dir * signed_rate_bp
            payment_bp += payment
            details.append(
                {
                    "timestamp_ms": t,
                    "timestamp_iso": utc_iso(t),
                    "signed_rate_bp_positive_long_pays": signed_rate_bp,
                    "position_direction": position_dir,
                    "payment_bp": payment,
                    "raw": row.get("raw"),
                }
            )
        funding_usd = payment_bp / 10_000.0 * NOTIONAL_USD
        return {
            "ok": len(missing) == 0,
            "funding_payment_bp": payment_bp,
            "funding_usd": funding_usd,
            "details": details,
            "missing_boundaries_ms": missing,
            "hour_boundaries_crossed": len(expected),
        }

    def _disaster_stop_diagnostic(self, pos: Dict[str, Any], exit_ms: int) -> Dict[str, Any]:
        """1% stop diagnostic from 1m candles only; never used in primary net."""
        coin = str(pos["coin"])
        market_id = self._market_id(coin)
        entry_ms = int(pos["entry_ms"])
        try:
            rows = self.c.fetch_candles(
                market_id, "1m", entry_ms - 60_000, exit_ms + 60_000, count_back=20
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}
        bars = []
        for r in rows:
            try:
                t = int(r["t"])
                if entry_ms - 60_000 <= t < exit_ms:
                    bars.append({"t": t, "o": float(r["o"]), "h": float(r["h"]), "l": float(r["l"]), "c": float(r["c"])})
            except Exception:
                continue
        if not bars:
            return {"ok": False, "error": "no_1m_bars"}
        bars.sort(key=lambda b: b["t"])
        entry_vwap = float(pos["entry_vwap"])
        direction = int(pos["direction"])
        qty = float(pos["qty"])
        stop_px = entry_vwap * (0.99 if direction == 1 else 1.01)
        worst_px = min(b["l"] for b in bars) if direction == 1 else max(b["h"] for b in bars)
        adverse_bp = max(0.0, direction * (entry_vwap - worst_px) / entry_vwap * 10_000.0)
        triggered = worst_px <= stop_px if direction == 1 else worst_px >= stop_px
        diag_net_usd = None
        if triggered:
            # Assume stop fills exactly at threshold; diagnostic only, no fees/funding.
            diag_net_usd = direction * (stop_px - entry_vwap) * qty
        return {
            "ok": True,
            "bars": len(bars),
            "worst_px": worst_px,
            "adverse_excursion_bp": adverse_bp,
            "stop_1pct_triggered": bool(triggered),
            "stop_1pct_diagnostic_net_usd": diag_net_usd,
            "note": "diagnostic only; primary exit is fixed 5-minute boundary",
        }

    def process_open_positions(self, now_ms: int) -> Dict[str, Any]:
        open_positions = self.s.setdefault("open_positions", {})
        closed = 0
        for coin, pos in list(open_positions.items()):
            due_ms = int(pos["exit_due_ms"])
            if now_ms < due_ms:
                continue
            book = self._fetch_live_book(coin, now_ms)
            if not book.get("ok"):
                delay = now_ms - due_ms
                append_jsonl(
                    self.paths["signals"],
                    {
                        "ts": utc_iso(now_ms),
                        "type": "exit_retry",
                        "position_id": pos.get("position_id"),
                        "coin": coin,
                        "delay_ms": delay,
                        "error": book.get("error"),
                        "book": {
                            "fetch_start_ms": book.get("fetch_start_ms"),
                            "fetch_end_ms": book.get("fetch_end_ms"),
                            "stale_ms": book.get("stale_ms"),
                        },
                    },
                )
                continue
            direction = int(pos["direction"])
            exit_side = "sell" if direction == 1 else "buy"
            qty = float(pos["qty"])
            ex = walk_qty(book, exit_side, qty)
            if not ex.get("ok"):
                append_jsonl(
                    self.paths["signals"],
                    {
                        "ts": utc_iso(now_ms),
                        "type": "exit_retry",
                        "position_id": pos.get("position_id"),
                        "coin": coin,
                        "delay_ms": now_ms - due_ms,
                        "error": f"exit_{ex.get('error')}",
                        "exit_walk": ex,
                    },
                )
                continue
            exit_vwap = float(ex["vwap"])
            exit_notional = float(ex["quote_usd"])
            price_pnl_usd = direction * (exit_vwap - float(pos["entry_vwap"])) * qty
            funding = self._funding_for_position(pos, now_ms)
            funding_usd = float(funding.get("funding_usd") or 0.0)
            fees_usd = 0.0
            fee_violation = None
            meta = (self.s.get("meta") or {}).get(coin)
            if meta and meta.get("ok"):
                taker = float(meta.get("taker_fee") or 0.0)
                maker = float(meta.get("maker_fee") or 0.0)
                if taker != 0.0 or maker != 0.0:
                    fee_violation = f"metadata_fees_changed:{taker}/{maker}"
                    # Conservative taker fee on both legs if the zero-fee regime changed.
                    fees_usd = max(taker, maker) * (NOTIONAL_USD + exit_notional)
            elif meta is not None:
                fee_violation = f"metadata_invalid:{meta.get('reason') or meta.get('error')}"
            net_usd = price_pnl_usd + funding_usd - fees_usd
            net_bp = net_usd / NOTIONAL_USD * 10_000.0
            delay_ms = max(0, now_ms - due_ms)
            disaster = self._disaster_stop_diagnostic(pos, now_ms)
            recent_trades = None
            try:
                trades = self.c.fetch_recent_trades(int(pos["market_id"]), 5)
                recent_trades = [
                    {
                        "trade_id": t.get("trade_id"),
                        "price": t.get("price"),
                        "size": t.get("size"),
                        "timestamp": t.get("timestamp"),
                    }
                    for t in trades[:5]
                ]
            except Exception as e:
                recent_trades = {"error": str(e)}
            trade = dict(pos)
            trade.update(
                {
                    "type": "exit",
                    "status": "closed",
                    "exit_ms": now_ms,
                    "exit_iso": utc_iso(now_ms),
                    "exit_delay_ms": delay_ms,
                    "exit_beyond_60s_grace": delay_ms > EXIT_GRACE_MS,
                    "exit_side": exit_side,
                    "exit_vwap": exit_vwap,
                    "exit_qty": float(ex["qty"]),
                    "exit_notional_usd": exit_notional,
                    "exit_slippage_vs_mid_bp": ex.get("slip_bp"),
                    "exit_book_ts_ms": book.get("book_ts_ms"),
                    "exit_book_ts_source": book.get("book_ts_source"),
                    "exit_book_stale_ms": book.get("stale_ms"),
                    "exit_top5": {
                        "bids": book.get("bids_top5"),
                        "asks": book.get("asks_top5"),
                        "best_bid": book.get("best_bid"),
                        "best_ask": book.get("best_ask"),
                        "mid": book.get("mid"),
                    },
                    "exit_book_diagnostics": book_diagnostics(book),
                    "exit_recent_trades": recent_trades,
                    "price_pnl_usd": price_pnl_usd,
                    "funding": funding,
                    "funding_usd": funding_usd,
                    "fees_usd": fees_usd,
                    "fee_violation": fee_violation,
                    "net_usd": net_usd,
                    "net_bp": net_bp,
                    "disaster_stop_diagnostic": disaster,
                }
            )
            append_jsonl(self.paths["trades"], trade)
            append_jsonl(
                self.paths["signals"],
                {
                    "ts": utc_iso(now_ms),
                    "type": "exit",
                    "position_id": pos.get("position_id"),
                    "signal_id": pos.get("burst_id"),
                    "coin": coin,
                    "exit_vwap": exit_vwap,
                    "net_usd": net_usd,
                    "net_bp": net_bp,
                    "exit_beyond_60s_grace": delay_ms > EXIT_GRACE_MS,
                },
            )
            open_positions.pop(coin, None)
            self.s["closed_count"] = int(self.s.get("closed_count") or 0) + 1
            closed += 1
            log(
                f"closed {coin} dir={direction} entry={pos['entry_vwap']:.6g} "
                f"exit={exit_vwap:.6g} net={net_usd:+.4f} USD ({net_bp:+.2f} bp)"
            )
        return {"closed": closed, "open": len(open_positions)}

    # ---- top-level cycle --------------------------------------------------------------
    def poll_once(self) -> Dict[str, Any]:
        now_ms = int(self.clock())
        summary: Dict[str, Any] = {"ts": utc_iso(now_ms), "ts_ms": now_ms}
        meta_res = self.ensure_meta(now_ms)
        summary["meta"] = meta_res
        exits = self.process_open_positions(now_ms)
        summary["exits"] = exits
        entries = self.process_pending(now_ms)
        summary["entries"] = entries
        feed = self.poll_feed(now_ms)
        summary["feed"] = feed
        # finalize any bursts whose quiet period elapsed during this cycle
        self.finalize_stale_bursts(self.clock())
        self.s["last_heartbeat"] = utc_iso(self.clock())
        self.s["last_heartbeat_ms"] = int(self.clock())
        self.s["poll_count"] = int(self.s.get("poll_count") or 0) + 1
        self.s["last_scan_summary"] = {
            "ts": summary["ts"],
            "feed": {k: v for k, v in feed.items() if k != "rows"},
            "entries": entries,
            "exits": exits,
            "pending": len(self.s.get("pending") or []),
            "open": len(self.s.get("open_positions") or {}),
            "bursts_active": len(self.s.get("bursts") or {}),
        }
        return summary


# --------------------------------------------------------------------------------------
# State + CLI
# --------------------------------------------------------------------------------------
def new_state(spec_sha: Optional[str], now_ms: int) -> Dict[str, Any]:
    return {
        "spec_sha256": spec_sha,
        "created_at": utc_iso(now_ms),
        "created_at_ms": now_ms,
        "last_heartbeat": None,
        "last_heartbeat_ms": None,
        "poll_count": 0,
        "closed_count": 0,
        "feed": {
            "initialized": False,
            "last_poll_ms": None,
            "last_success_ms": None,
            "last_cursor": None,
            "last_row_ts_ms": None,
            "last_error": None,
            "error_count": 0,
            "consecutive_errors": 0,
            "requested_start_ms": None,
            "requested_end_ms": None,
            "pages_last": 0,
            "rows_last": 0,
            "native_rows_last": 0,
        },
        "recent_keys": {},
        "bursts": {},
        "seen_burst_ids": [],
        "pending": [],
        "open_positions": {},
        "meta": {},
        "meta_checked_day": None,
        "meta_last_refresh_ms": None,
        "meta_last_error": None,
        "last_scan_summary": {},
    }


def load_state(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def print_status(paths: Dict[str, Path], state: Optional[Dict[str, Any]]) -> None:
    print(f"spec: {SPEC_PATH.relative_to(REPO_ROOT)} sha256={sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None}")
    if not state:
        print(f"state: none ({paths['state']})")
        return
    print(f"state: {paths['state']}")
    print(f"spec_sha256_match={state.get('spec_sha256') == (sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None)}")
    print(
        f"created={state.get('created_at')} last_heartbeat={state.get('last_heartbeat')} "
        f"polls={state.get('poll_count')} feed_errors={state.get('feed', {}).get('error_count')}"
    )
    feed = state.get("feed") or {}
    print(
        f"feed: initialized={feed.get('initialized')} last_success={utc_iso(feed.get('last_success_ms')) if feed.get('last_success_ms') else None} "
        f"last_row_ts={feed.get('last_row_ts_ms')} rows_last={feed.get('rows_last')} native_last={feed.get('native_rows_last')} "
        f"last_error={feed.get('last_error')}"
    )
    print(
        f"pending={len(state.get('pending') or [])} active_bursts={len(state.get('bursts') or {})} "
        f"open_positions={len(state.get('open_positions') or {})} closed_count={state.get('closed_count')}"
    )
    for coin, pos in (state.get("open_positions") or {}).items():
        print(
            f"  open {coin} dir={pos.get('direction')} entry_vwap={pos.get('entry_vwap')} "
            f"qty={pos.get('qty')} entry={pos.get('entry_iso')} due={pos.get('exit_due_iso')}"
        )
    trades_path = paths["trades"]
    if trades_path.exists():
        nets: List[float] = []
        with open(trades_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    nets.append(float(rec["net_bp"]))
                except Exception:
                    continue
        if nets:
            print(
                f"closed trades n={len(nets)} mean_net_bp={statistics.mean(nets):+.2f} "
                f"median_net_bp={statistics.median(nets):+.2f} "
                f"wins={sum(1 for x in nets if x > 0)}"
            )


def run_once(paths: Dict[str, Path]) -> int:
    paths["dir"].mkdir(parents=True, exist_ok=True)
    lock_f = open(paths["lock"], "a+")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("another liqfade_paper process holds the lock; skipping once")
        return 0
    try:
        spec_sha = sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None
        now_ms = int(time.time() * 1000)
        state = load_state(paths["state"])
        if state is None:
            state = new_state(spec_sha, now_ms)
        elif spec_sha and state.get("spec_sha256") != spec_sha:
            log(f"SPEC HASH MISMATCH state={state.get('spec_sha256')} file={spec_sha}; refusing to run")
            return 3
        engine = Engine(PublicClient(), state, log_dir=paths["dir"], spec_sha=spec_sha)
        summary = engine.poll_once()
        atomic_write_json(paths["state"], state)
        log(
            f"once ts={summary['ts']} feed_ok={summary['feed'].get('ok')} "
            f"rows={summary['feed'].get('rows')} native={summary['feed'].get('native_rows')} "
            f"entries={summary['entries']} exits={summary['exits']}"
        )
        return 0 if summary["feed"].get("ok", True) else 1
    finally:
        try:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        finally:
            lock_f.close()


def run_start(paths: Dict[str, Path]) -> int:
    paths["dir"].mkdir(parents=True, exist_ok=True)
    lock_f = open(paths["lock"], "a+")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("another liqfade_paper process holds the lock; exiting start")
        return 0
    stop = {"flag": False}

    def _handle(signum: int, _frame: Any) -> None:
        stop["flag"] = True
        log(f"received signal {signum}; shutting down cleanly")

    signal.signal(signal.SIGTERM, _handle)
    signal.signal(signal.SIGINT, _handle)
    spec_sha = sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None
    now_ms = int(time.time() * 1000)
    state = load_state(paths["state"])
    if state is None:
        state = new_state(spec_sha, now_ms)
    elif spec_sha and state.get("spec_sha256") != spec_sha:
        log(f"SPEC HASH MISMATCH state={state.get('spec_sha256')} file={spec_sha}; refusing to start")
        return 3
    engine = Engine(PublicClient(), state, log_dir=paths["dir"], spec_sha=spec_sha)
    log("starting read-only liqfade paper logger (no orders/wallet/signing)")
    last_save = 0.0
    try:
        while not stop["flag"]:
            t0 = time.time()
            try:
                summary = engine.poll_once()
                now_wall = time.time()
                if now_wall - last_save >= 2.0 or summary["entries"].get("entered") or summary["exits"].get("closed"):
                    atomic_write_json(paths["state"], state)
                    last_save = now_wall
                if summary["entries"].get("entered") or summary["exits"].get("closed"):
                    log(
                        f"cycle ts={summary['ts']} feed_ok={summary['feed'].get('ok')} "
                        f"entries={summary['entries']} exits={summary['exits']} "
                        f"open={len(state.get('open_positions') or {})}"
                    )
            except Exception as e:
                log(f"ERROR in loop: {e!r}")
                try:
                    atomic_write_json(paths["state"], state)
                except Exception:
                    pass
            elapsed = time.time() - t0
            # Poll every ~2s so signals finalize promptly and 5m boundaries are hit within 10s.
            sleep_s = max(0.0, 2.0 - elapsed)
            while sleep_s > 0 and not stop["flag"]:
                time.sleep(min(0.25, sleep_s))
                sleep_s -= 0.25
    finally:
        try:
            atomic_write_json(paths["state"], state)
        except Exception:
            pass
        try:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        finally:
            lock_f.close()
        log("stopped")
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    paths = make_paths(DEFAULT_LOG_DIR)
    if cmd in ("status", "--status"):
        print_status(paths, load_state(paths["state"]))
        return 0
    if cmd in ("once", "--once"):
        return run_once(paths)
    if cmd in ("start", "--start"):
        return run_start(paths)
    print("Usage: liqfade_paper.py {once|start|status}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
