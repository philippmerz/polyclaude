#!/usr/bin/env python3
"""
Shared read-only public-API utilities for Hyperliquid zero-capital paper loggers.
NO private keys, NO trading endpoints, NO VPN required, NO LLM in the loop.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
PAPER_LOG_DIR = REPO_ROOT / "research" / "2026-12-22-sub1k-crypto" / "paper_logs"
DL_CACHE_DIR = PAPER_LOG_DIR / "dl_cache"
SPEC_PATH = REPO_ROOT / "notes" / "hl_paper_spec.json"
UNLOCK_ACTIVE_WINDOWS_PATH = PAPER_LOG_DIR / "unlock_active_windows.json"

HL_INFO_URL = "https://api.hyperliquid.xyz/info"
DL_EMISSIONS_LIST_URL = "https://defillama-datasets.llama.fi/emissionsProtocolsList"
DL_EMISSIONS_ITEM_URL = "https://defillama-datasets.llama.fi/emissions/{slug}"
DL_PROTOCOLS_URL = "https://api.llama.fi/protocols"

USER_AGENT = "polyclaude-hl-paper-logger/1.0"
TAKER_FEE_BPS = 4.5
MAKER_FEE_BPS = 1.5
BARS_PER_YEAR_4H = 6 * 365  # 2190


def ensure_dirs() -> None:
    PAPER_LOG_DIR.mkdir(parents=True, exist_ok=True)
    DL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (REPO_ROOT / "logs").mkdir(parents=True, exist_ok=True)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_iso(dt: Optional[datetime] = None) -> str:
    d = dt or utc_now()
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_ms(dt: Optional[datetime] = None) -> int:
    d = dt or utc_now()
    return int(d.timestamp() * 1000)


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, str(path))
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_obj(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def hl_post(payload: Dict[str, Any], retries: int = 10, timeout: float = 20.0) -> Any:
    """Read-only POST to Hyperliquid /info endpoint with exponential backoff."""
    last_err: Any = None
    for i in range(retries):
        try:
            r = requests.post(
                HL_INFO_URL,
                json=payload,
                timeout=timeout,
                headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            )
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                last_err = f"HTTP {r.status_code}"
                wait = min(30.0, 1.0 * (1.7 ** i)) + random.uniform(0.2, 0.9)
                time.sleep(wait)
                continue
            raise RuntimeError(f"HL HTTP {r.status_code}: {r.text[:200]}")
        except Exception as e:
            last_err = e
            wait = min(20.0, 0.8 * (1.6 ** i)) + random.uniform(0.1, 0.4)
            time.sleep(wait)
    raise RuntimeError(f"HL request failed after {retries} retries ({payload.get('type')}): {last_err}")


def http_get_json(url: str, retries: int = 6, timeout: float = 25.0) -> Any:
    last_err: Optional[Exception] = None
    for i in range(retries):
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(20.0, 0.8 * (1.7 ** i)) + random.uniform(0.1, 0.5)
                time.sleep(wait)
                continue
            raise RuntimeError(f"GET HTTP {r.status_code} for {url}: {r.text[:200]}")
        except Exception as e:
            last_err = e
            wait = min(15.0, 0.7 * (1.6 ** i)) + random.uniform(0.05, 0.3)
            time.sleep(wait)
    raise RuntimeError(f"GET failed after {retries} retries ({url}): {last_err}")


def fetch_hl_universe() -> Dict[str, Dict[str, Any]]:
    """Fetch metaAndAssetCtxs and return dict keyed by coin symbol."""
    raw = hl_post({"type": "metaAndAssetCtxs"})
    univ = raw[0]["universe"]
    ctxs = raw[1]
    out: Dict[str, Dict[str, Any]] = {}
    for u, c in zip(univ, ctxs):
        coin = u["name"]
        out[coin] = {
            "coin": coin,
            "is_delisted": bool(u.get("isDelisted", False)),
            "max_leverage": int(u.get("maxLeverage") or 0),
            "mark_px": float(c.get("markPx") or 0.0),
            "mid_px": float(c.get("midPx") or c.get("markPx") or 0.0),
            "day_ntl_vlm": float(c.get("dayNtlVlm") or 0.0),
            "open_interest": float(c.get("openInterest") or 0.0),
            "funding": float(c.get("funding") or 0.0),
        }
    return out


def walk_l2_book(book: Dict[str, Any], side: str, notional_usd: float) -> Dict[str, Any]:
    """
    Simulate an exact taker fill walking Hyperliquid's live l2Book.
    side: "buy" (walks asks, levels[1]) or "sell" (walks bids, levels[0]).
    Returns mid, best_bid, best_ask, spread_bps, vwap, slip_bps (positive = adverse cost vs mid), ok.
    """
    if side not in ("buy", "sell"):
        raise ValueError(f"Invalid side: {side}")
    levels = (book or {}).get("levels") or []
    if len(levels) < 2 or not levels[0] or not levels[1]:
        return {"ok": False, "error": "empty_book"}
    bids = levels[0]
    asks = levels[1]
    best_bid = float(bids[0]["px"])
    best_ask = float(asks[0]["px"])
    if best_bid <= 0 or best_ask <= 0:
        return {"ok": False, "error": "nonpositive_quote"}
    mid = 0.5 * (best_bid + best_ask)
    spread_bps = (best_ask - best_bid) / mid * 10000.0

    book_side = asks if side == "buy" else bids
    rem = float(notional_usd)
    filled_usd = 0.0
    qty = 0.0
    for lv in book_side:
        px = float(lv["px"])
        sz = float(lv["sz"])
        if px <= 0 or sz <= 0:
            continue
        lv_usd = px * sz
        take = min(rem, lv_usd)
        filled_usd += take
        qty += take / px
        rem -= take
        if rem <= 1e-9:
            break

    if qty <= 0 or rem > 1e-6:
        return {
            "ok": False,
            "error": "insufficient_depth",
            "mid": mid,
            "best_bid": best_bid,
            "best_ask": best_ask,
            "spread_bps": spread_bps,
            "filled_usd": filled_usd,
            "unfilled_usd": max(0.0, rem),
        }

    vwap = filled_usd / qty
    # Positive slip_bps always means adverse execution cost relative to mid.
    if side == "buy":
        slip_bps = (vwap - mid) / mid * 10000.0
    else:
        slip_bps = (mid - vwap) / mid * 10000.0

    return {
        "ok": True,
        "mid": mid,
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread_bps": spread_bps,
        "half_spread_bps": spread_bps * 0.5,
        "vwap": vwap,
        "slip_bps": slip_bps,
        "filled_usd": filled_usd,
        "unfilled_usd": 0.0,
    }


def fetch_l2_snapshot(coin: str, side: str, notionals: Iterable[float] = (50.0, 100.0)) -> Dict[str, Any]:
    """Fetch live HL l2Book for coin and compute fills for each notional."""
    book = hl_post({"type": "l2Book", "coin": coin})
    out: Dict[str, Any] = {"coin": coin, "side": side, "ts": utc_iso(), "fills": {}}
    first_meta: Optional[Dict[str, Any]] = None
    for n in notionals:
        res = walk_l2_book(book, side, float(n))
        key = str(int(n)) if float(n).is_integer() else str(n)
        out["fills"][key] = res
        if first_meta is None and "mid" in res:
            first_meta = res
    if first_meta:
        out["mid"] = first_meta["mid"]
        out["best_bid"] = first_meta["best_bid"]
        out["best_ask"] = first_meta["best_ask"]
        out["spread_bps"] = first_meta["spread_bps"]
        out["ok"] = all(v.get("ok", False) for v in out["fills"].values())
    else:
        out["ok"] = False
    return out


def fetch_funding_history(coin: str, start_ms: int, end_ms: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Paginate HL hourly fundingHistory for [start_ms, end_ms].
    Returns deduplicated, time-sorted rows with int time, float fundingRate, float premium.
    """
    end_t = int(end_ms if end_ms is not None else utc_ms())
    cur = int(start_ms)
    seen: Dict[int, Dict[str, Any]] = {}
    for _ in range(30):
        if cur > end_t:
            break
        rows = hl_post({
            "type": "fundingHistory",
            "coin": coin,
            "startTime": cur,
            "endTime": end_t,
        })
        if not rows:
            break
        max_t = cur
        for r in rows:
            t = int(r["time"])
            if t < start_ms or t > end_t:
                continue
            seen[t] = {
                "time": t,
                "fundingRate": float(r["fundingRate"]),
                "premium": float(r.get("premium") or 0.0),
            }
            if t > max_t:
                max_t = t
        if len(rows) < 500 or max_t <= cur:
            break
        cur = max_t + 1
        time.sleep(0.08)
    return [seen[t] for t in sorted(seen.keys())]


def compute_funding_pnl(
    side: str,
    notional_usd: float,
    funding_rows: List[Dict[str, Any]],
    since_ms: int,
    until_ms: int,
) -> Tuple[float, float, int, int]:
    """
    Compute exact Hyperliquid funding PnL for rows with since_ms < time <= until_ms.
    On Hyperliquid, fundingRate > 0 means longs pay shorts.
      - side == "long":  pnl_rate = -fundingRate
      - side == "short": pnl_rate = +fundingRate
    Returns (total_rate_pnl, total_usd_pnl, n_hours, last_time_ms).
    """
    if side not in ("long", "short"):
        raise ValueError(f"Invalid side: {side}")
    sign = -1.0 if side == "long" else 1.0
    tot_rate = 0.0
    n_hours = 0
    last_t = since_ms
    for r in funding_rows:
        t = int(r["time"])
        if t <= since_ms or t > until_ms:
            continue
        tot_rate += sign * float(r["fundingRate"])
        n_hours += 1
        if t > last_t:
            last_t = t
    return tot_rate, tot_rate * float(notional_usd), n_hours, last_t


def compute_leg_price_return(side: str, entry_px: float, exit_px: float) -> float:
    """Simple price return for a long or short leg."""
    if entry_px <= 0 or exit_px <= 0:
        return 0.0
    if side == "long":
        return (exit_px / entry_px) - 1.0
    if side == "short":
        return (entry_px - exit_px) / entry_px
    raise ValueError(f"Invalid side: {side}")


def load_unlock_active_windows() -> Dict[str, Any]:
    """Load the exported active unlock-short window state from Logger 1."""
    if not UNLOCK_ACTIVE_WINDOWS_PATH.exists():
        return {"updated_at": None, "active_coins": [], "windows": []}
    try:
        with open(UNLOCK_ACTIVE_WINDOWS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"updated_at": None, "active_coins": [], "windows": []}
