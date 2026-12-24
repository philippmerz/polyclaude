#!/usr/bin/env python3
"""
Hyperliquid Paper Logger 2 — Pillar 1B BTC-Hedged Negative-Funding Longs.
Zero-capital, read-only public API logger (NO private keys, NO trading, NO LLM).

Evaluates at every 4h UTC bar close (00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC):
  - Universe: active HL alt-perps (excl. BTC, ETH, SOL), trailing 7d vol >= $200k/day,
    live L2 spread <= 15 bps.
  - Primary capped:   -200% <= ann_f4h <= -75%/yr (both unlock-filtered & raw)
  - Shadow uncapped:  ann_f4h <= -75%/yr          (both unlock-filtered & raw)
  - Entry: Long Alt + Short BTC equal notional at 5% equity per leg ($50 on $1k), max 10 slots.
  - Exit: First 4h close where ann_f4h > 0%/yr, OR 168h (42 bars) max hold, OR delisting.

Usage:
  .venv/bin/python3 scripts/hl_negfund_paper.py start
  .venv/bin/python3 scripts/hl_negfund_paper.py once
  .venv/bin/python3 scripts/hl_negfund_paper.py status
"""
from __future__ import annotations

import json
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hl_paper_common as C

STATE_PATH = C.PAPER_LOG_DIR / "negfund_state.json"
BARS_PATH = C.PAPER_LOG_DIR / "negfund_bars.jsonl"
TRADES_PATH = C.PAPER_LOG_DIR / "negfund_trades.jsonl"

EXCLUDED_MAJORS = {"BTC", "ETH", "SOL"}
MIN_TRAIL_7D_VOL_USD = 200_000.0
MAX_SPREAD_BPS = 15.0
LEG_PCT = 0.05
MAX_SLOTS = 10
MAX_HOLD_BARS = 42  # 168h
BAR_MS = 4 * 3600 * 1000
VOL_CACHE_TTL_SEC = 24 * 3600  # day-aligned UTC cache; refreshed once per UTC day or when incomplete
LIVE_GRACE_SEC = 600.0  # <=10 min past bar close counts as "live"; otherwise "delayed" or "backfill"
MAX_CATCHUP_BARS = 18   # cap missed-bar catchup at 72h to avoid hammering API after long outages
BACKFILL_EXIT_SLIP_BPS = 5.0  # conservative per-leg slip proxy for historical candle_backfill exits
FUNDING_BOUNDARY_MS = 5000    # HL prints funding at HH:00:00.0xxZ; skip prior bar boundary print

VARIANTS: Dict[str, Dict[str, Any]] = {
    "primary_capped_filtered": {"min_ann": -2.00, "max_ann": -0.75, "exclude_unlock": True},
    "primary_capped_raw": {"min_ann": -2.00, "max_ann": -0.75, "exclude_unlock": False},
    "shadow_uncapped_filtered": {"min_ann": None, "max_ann": -0.75, "exclude_unlock": True},
    "shadow_uncapped_raw": {"min_ann": None, "max_ann": -0.75, "exclude_unlock": False},
}

_STOP = False


def _handle_sig(signum: int, _frame: Any) -> None:
    global _STOP
    _STOP = True
    log(f"Received signal {signum}, shutting down cleanly.")


def log(msg: str) -> None:
    print(f"[{C.utc_iso()}] [hl_negfund_paper] {msg}", flush=True)


def _new_variant_state() -> Dict[str, Any]:
    return {
        "equity_usd": 1000.0,
        "open_positions": {},  # coin -> pos dict
        "closed_trades": 0,
        "wins": 0,
        "cum_net_pnl_usd": 0.0,
        "cum_price_pnl_usd": 0.0,
        "cum_fund_pnl_usd": 0.0,
        "cum_cost_usd": 0.0,
    }


def load_state() -> Dict[str, Any]:
    if STATE_PATH.exists():
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "created_at": C.utc_iso(),
        "spec_sha256": C.sha256_file(C.SPEC_PATH) if C.SPEC_PATH.exists() else None,
        "last_heartbeat": None,
        "last_bar_end_ms": 0,
        "last_bar_end_iso": None,
        "vol7d_cache_epoch": 0,
        "vol7d_cache_day": None,
        "vol7d_cache_complete": False,
        "vol7d_failed_coins": [],
        "vol7d_cache": {},
        "last_scan_summary": {},
        "variants": {k: _new_variant_state() for k in VARIANTS},
    }


def last_completed_4h_bar_end_ms(now_ms: Optional[int] = None) -> int:
    t = now_ms if now_ms is not None else C.utc_ms()
    return (t // BAR_MS) * BAR_MS


def get_pending_bar_ends(last_bar_end_ms: int, latest_bar_end_ms: int) -> List[int]:
    """Return BAR_MS-aligned bar closes in (last_bar_end_ms, latest_bar_end_ms], oldest first."""
    if latest_bar_end_ms <= last_bar_end_ms:
        return []
    if last_bar_end_ms <= 0:
        return [latest_bar_end_ms]
    # Align start to the next 4h boundary strictly after last_bar_end_ms
    first = ((last_bar_end_ms // BAR_MS) + 1) * BAR_MS
    bars: List[int] = []
    cur = first
    while cur <= latest_bar_end_ms:
        bars.append(cur)
        cur += BAR_MS
    if len(bars) > MAX_CATCHUP_BARS:
        bars = bars[-MAX_CATCHUP_BARS:]
    return bars


def _fetch_bar_close_px(coin: str, bar_end_ms: int) -> Optional[float]:
    """Fetch historical 1h candle close at/immediately before bar_end_ms (for backfill exits only)."""
    try:
        rows = C.hl_post({
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1h", "startTime": bar_end_ms - 3 * 3600 * 1000, "endTime": bar_end_ms + 60_000},
        }, retries=4, timeout=15.0)
        if not rows:
            return None
        # Pick the last candle whose close time <= bar_end_ms + 60s (or open time < bar_end_ms)
        eligible = [r for r in rows if int(r.get("t", 0)) < bar_end_ms]
        pick = eligible[-1] if eligible else rows[-1]
        px = float(pick.get("c") or 0.0)
        return px if px > 0 else None
    except Exception:
        return None


def _fetch_coin_7d_avg_vol(coin: str, day_start_ms: int, pause_sec: float = 0.22) -> Tuple[str, float, bool]:
    """Fetch trailing 7 COMPLETED UTC daily candles (t < day_start_ms). Returns (coin, avg_usd_vol, ok)."""
    time.sleep(pause_sec)
    start_ms = day_start_ms - 8 * 86400 * 1000
    try:
        rows = C.hl_post({
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1d", "startTime": start_ms, "endTime": day_start_ms},
        }, retries=5, timeout=20.0)
        if not isinstance(rows, list):
            return coin, 0.0, False
        # Deterministic: strictly completed UTC days (open timestamp < today's 00:00Z)
        completed = [r for r in rows if int(r.get("t") or 0) < day_start_ms]
        if not completed:
            return coin, 0.0, True
        vols = []
        for r in completed[-7:]:
            v_base = float(r.get("v") or 0.0)
            c_px = float(r.get("c") or 0.0)
            vols.append(v_base * c_px)
        return coin, (sum(vols) / len(vols)) if vols else 0.0, True
    except Exception:
        return coin, 0.0, False


def refresh_vol7d_cache(state: Dict[str, Any], hl_univ: Dict[str, Dict[str, Any]], bar_end_ms: int) -> Tuple[Dict[str, float], Dict[str, Any]]:
    """Deterministic UTC-day-aligned vol7d cache. Never overwrites valid cached values with failed fetches."""
    bar_dt = datetime.fromtimestamp(bar_end_ms / 1000.0, tz=timezone.utc)
    day_str = bar_dt.strftime("%Y-%m-%d")
    day_start_ms = int(datetime(bar_dt.year, bar_dt.month, bar_dt.day, tzinfo=timezone.utc).timestamp() * 1000)

    prev_cache: Dict[str, float] = dict(state.get("vol7d_cache") or {})
    prev_day = state.get("vol7d_cache_day")
    prev_failed: List[str] = list(state.get("vol7d_failed_coins") or [])
    prev_complete = bool(state.get("vol7d_cache_complete", False))

    # Already cleanly refreshed for this UTC day (and complete) -> reuse deterministically
    if prev_cache and prev_day == day_str and prev_complete:
        meta = {"vol7d_day": day_str, "vol7d_complete": True, "vol7d_failed": 0, "vol7d_cached_reuse": True}
        return prev_cache, meta

    open_coins: Set[str] = set()
    for v in (state.get("variants") or {}).values():
        open_coins.update((v.get("open_positions") or {}).keys())

    all_candidates = sorted([
        c for c, info in hl_univ.items()
        if not info["is_delisted"]
        and c not in EXCLUDED_MAJORS
        and (info["day_ntl_vlm"] >= 50_000.0 or c in open_coins or c in prev_cache)
    ])

    # If same UTC day but prior refresh was incomplete, only retry previously failed/missing coins
    if prev_day == day_str and prev_cache and not prev_complete:
        to_fetch = sorted(set(prev_failed) | {c for c in all_candidates if c not in prev_cache})
    else:
        to_fetch = all_candidates

    new_cache: Dict[str, float] = dict(prev_cache)
    failed: List[str] = []

    if to_fetch:
        with ThreadPoolExecutor(max_workers=2) as ex:
            futs = [ex.submit(_fetch_coin_7d_avg_vol, c, day_start_ms, 0.22) for c in to_fetch]
            for fut in as_completed(futs):
                coin, avg_v, ok = fut.result()
                if ok:
                    new_cache[coin] = round(avg_v, 2)
                else:
                    failed.append(coin)

        # Gentle sequential retry pass for any transient rate-limit failures
        if failed:
            still_failed: List[str] = []
            for coin in sorted(failed):
                time.sleep(0.6)
                c_out, avg_v, ok = _fetch_coin_7d_avg_vol(coin, day_start_ms, pause_sec=0.0)
                if ok:
                    new_cache[c_out] = round(avg_v, 2)
                else:
                    still_failed.append(coin)
            failed = still_failed

    complete = len(failed) == 0
    state["vol7d_cache"] = new_cache
    state["vol7d_cache_epoch"] = time.time()
    state["vol7d_cache_day"] = day_str
    state["vol7d_cache_complete"] = complete
    state["vol7d_failed_coins"] = sorted(failed)
    if failed:
        log(f"WARN: vol7d refresh for {day_str} incomplete: {len(failed)} failed coins ({failed[:8]}); preserving prior values & will retry next bar.")
    meta = {
        "vol7d_day": day_str,
        "vol7d_complete": complete,
        "vol7d_failed": len(failed),
        "vol7d_fetched": len(to_fetch),
        "vol7d_cached_reuse": False,
    }
    return new_cache, meta


def _fetch_bar_funding(coin: str, bar_start_ms: int, bar_end_ms: int) -> Tuple[str, Optional[float], int, List[Dict[str, Any]]]:
    """
    Fetch hourly funding prints in (bar_start_ms, bar_end_ms] (inclusive of bar_end_ms if printed at top of hour).
    Note: Hyperliquid prints hourly funding at HH:00:00.000Z. A 4h bar ending at bar_end_ms
    contains the 4 hourly prints strictly after bar_start_ms and <= bar_end_ms (or [bar_start_ms, bar_end_ms)).
    To match HL convention cleanly, we fetch [bar_start_ms + 1, bar_end_ms + 60_000] and take up to the 4 prints
    with bar_start_ms < time <= bar_end_ms + 1000.
    """
    time.sleep(0.12)
    try:
        rows = C.fetch_funding_history(coin, bar_start_ms + FUNDING_BOUNDARY_MS, bar_end_ms + FUNDING_BOUNDARY_MS)
        bar_rows = [r for r in rows if (bar_start_ms + FUNDING_BOUNDARY_MS) < r["time"] <= (bar_end_ms + FUNDING_BOUNDARY_MS)]
        if not bar_rows:
            return coin, None, 0, []
        f4h = sum(r["fundingRate"] for r in bar_rows)
        # If only 3 prints arrived (rare API lag), scale proportionally? Better: require >= 3 and scale to 4h
        if len(bar_rows) < 3:
            return coin, None, len(bar_rows), bar_rows
        if len(bar_rows) != 4:
            f4h = f4h * (4.0 / len(bar_rows))
        ann = f4h * C.BARS_PER_YEAR_4H
        return coin, ann, len(bar_rows), bar_rows
    except Exception:
        return coin, None, 0, []


def signal_matches_variant(ann_f4h: float, v_cfg: Dict[str, Any], in_unlock_window: bool) -> bool:
    if v_cfg["exclude_unlock"] and in_unlock_window:
        return False
    if ann_f4h > v_cfg["max_ann"]:
        return False
    if v_cfg["min_ann"] is not None and ann_f4h < v_cfg["min_ann"]:
        return False
    return True


def _accrue_funding_for_pos(
    pos: Dict[str, Any],
    alt_rows: List[Dict[str, Any]],
    btc_rows: List[Dict[str, Any]],
    until_ms: int,
) -> None:
    last_a = int(pos.get("last_funding_ms_alt", pos["entry_ms"]))
    last_b = int(pos.get("last_funding_ms_btc", pos["entry_ms"]))
    a_rate, _a_usd, a_hrs, new_a = C.compute_funding_pnl("long", pos["notional_usd"], alt_rows, last_a, until_ms)
    b_rate, _b_usd, b_hrs, new_b = C.compute_funding_pnl("short", pos["notional_usd"], btc_rows, last_b, until_ms)
    if a_hrs > 0:
        pos["alt_fund_rate"] = float(pos.get("alt_fund_rate", 0.0)) + a_rate
        pos["fund_hours_alt"] = int(pos.get("fund_hours_alt", 0)) + a_hrs
        pos["last_funding_ms_alt"] = new_a
    if b_hrs > 0:
        pos["btc_fund_rate"] = float(pos.get("btc_fund_rate", 0.0)) + b_rate
        pos["fund_hours_btc"] = int(pos.get("fund_hours_btc", 0)) + b_hrs
        pos["last_funding_ms_btc"] = new_b


def evaluate_bar(
    state: Dict[str, Any],
    bar_end_ms: int,
    dry_skip_if_done: bool = True,
    is_backfill: bool = False,
) -> Dict[str, Any]:
    if dry_skip_if_done and int(state.get("last_bar_end_ms") or 0) >= bar_end_ms:
        return state

    t0 = time.time()
    bar_start_ms = bar_end_ms - BAR_MS
    bar_end_iso = datetime.fromtimestamp(bar_end_ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now = C.utc_now()
    now_ms = C.utc_ms(now)
    delay_sec = round(max(0.0, (now_ms - bar_end_ms) / 1000.0), 1)
    if is_backfill:
        bar_mode = "backfill"
    elif delay_sec <= LIVE_GRACE_SEC:
        bar_mode = "live"
    else:
        bar_mode = "delayed"
    # Accrue funding strictly up to bar close on backfill bars so subsequent bars don't double-count/skip
    accrue_until_ms = (bar_end_ms + FUNDING_BOUNDARY_MS) if is_backfill else now_ms

    # Keep heartbeat fresh before potentially long API scan
    state["last_heartbeat"] = C.utc_iso(now)
    C.atomic_write_json(STATE_PATH, state)

    hl_univ = C.fetch_hl_universe()
    vol7d, vol_meta = refresh_vol7d_cache(state, hl_univ, bar_end_ms)
    unlock_info = C.load_unlock_active_windows()
    unlock_coins: Set[str] = set(unlock_info.get("active_coins") or [])

    # Qualifying universe: active, non-major, 7d avg vol >= $200k/day
    qualifying = sorted([
        c for c, avg_v in vol7d.items()
        if avg_v >= MIN_TRAIL_7D_VOL_USD
        and c in hl_univ
        and not hl_univ[c]["is_delisted"]
        and c not in EXCLUDED_MAJORS
    ])

    # Also include any currently open coins across any variant so we can evaluate exits
    open_coins_all: Set[str] = set()
    for v_st in state["variants"].values():
        open_coins_all.update(v_st["open_positions"].keys())
    coins_to_query = sorted(set(qualifying) | open_coins_all | {"BTC"})

    # Fetch 4h funding for all coins_to_query in a polite thread pool
    ann_map: Dict[str, float] = {}
    rows_map: Dict[str, List[Dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(_fetch_bar_funding, c, bar_start_ms, bar_end_ms) for c in coins_to_query]
        for fut in as_completed(futs):
            coin, ann, _n, rows = fut.result()
            if ann is not None:
                ann_map[coin] = ann
            rows_map[coin] = rows

    btc_rows = rows_map.get("BTC") or []

    # Cache live L2 snapshots for coins that actually enter or exit this bar (avoid redundant calls across variants)
    l2_cache: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def get_l2(coin: str, side: str) -> Dict[str, Any]:
        key = (coin, side)
        if key not in l2_cache:
            l2_cache[key] = C.fetch_l2_snapshot(coin, side, (50.0,))
        return l2_cache[key]

    # Pre-identify entry candidates (ann_f4h <= -0.75) in qualifying universe
    raw_entry_cands = [
        (c, ann_map[c]) for c in qualifying
        if c in ann_map and ann_map[c] <= -0.75
    ]
    # Sort by most attractive moderate negative funding (closest to -75%.. or most negative? Backtest iterates deterministically;
    # sorting by most negative within variant bounds prioritizes strongest funding carry).
    raw_entry_cands.sort(key=lambda x: x[1])

    # Check L2 spread <= 15 bps for entry candidates once (skipped on historical backfill bars)
    cand_l2_ok: Dict[str, Dict[str, Any]] = {}
    if not is_backfill:
        for c, _ann in raw_entry_cands:
            snap = get_l2(c, "buy")
            if snap.get("ok") and float(snap.get("spread_bps") or 999.0) <= MAX_SPREAD_BPS:
                cand_l2_ok[c] = snap

    # Process each variant portfolio
    entries_this_bar: List[Dict[str, Any]] = []
    exits_this_bar: List[Dict[str, Any]] = []

    for v_name, v_cfg in VARIANTS.items():
        v_st = state["variants"][v_name]
        open_pos: Dict[str, Dict[str, Any]] = v_st["open_positions"]

        # 1. Accrue funding & check exits for open positions
        to_close: List[Tuple[str, str]] = []
        for coin, pos in list(open_pos.items()):
            pos["bars_held"] = int(pos.get("bars_held", 0)) + 1
            # Fetch full funding from last_funding_ms to accrue_until_ms if needed (in case of downtime), else use bar rows
            alt_r = rows_map.get(coin) or []
            if accrue_until_ms - int(pos.get("last_funding_ms_alt", pos["entry_ms"])) > BAR_MS + 3600_000:
                alt_r = C.fetch_funding_history(coin, int(pos["last_funding_ms_alt"]), accrue_until_ms)
            btc_r = btc_rows
            if accrue_until_ms - int(pos.get("last_funding_ms_btc", pos["entry_ms"])) > BAR_MS + 3600_000:
                btc_r = C.fetch_funding_history("BTC", int(pos["last_funding_ms_btc"]), accrue_until_ms)
            _accrue_funding_for_pos(pos, alt_r, btc_r, accrue_until_ms)

            info = hl_univ.get(coin)
            is_delisted = (info is None) or bool(info.get("is_delisted", False))
            ann_now = ann_map.get(coin)

            if is_delisted:
                to_close.append((coin, "delisted"))
            elif ann_now is not None and ann_now > 0.0:
                to_close.append((coin, "funding_positive"))
            elif pos["bars_held"] >= MAX_HOLD_BARS:
                to_close.append((coin, "max_hold_168h"))

        for coin, reason in to_close:
            pos = open_pos.pop(coin)
            info = hl_univ.get(coin) or {}
            btc_info = hl_univ.get("BTC") or {}

            a_mid_in = float(pos["entry_alt_snap"]["mid"])
            b_mid_in = float(pos["entry_btc_snap"]["mid"])

            def _vwap50(snap: Dict[str, Any], fb: float) -> float:
                f = (snap.get("fills") or {}).get("50") or {}
                return float(f["vwap"]) if f.get("ok") else fb

            a_in_50 = _vwap50(pos["entry_alt_snap"], a_mid_in)
            b_in_50 = _vwap50(pos["entry_btc_snap"], b_mid_in)

            if is_backfill:
                # Historical missed-bar exit: use exact 1h candle close at bar_end_ms + conservative slip proxy
                a_px = _fetch_bar_close_px(coin, bar_end_ms)
                b_px = _fetch_bar_close_px("BTC", bar_end_ms)
                a_mid_out = float(a_px or info.get("mark_px") or a_mid_in)
                b_mid_out = float(b_px or btc_info.get("mark_px") or b_mid_in)
                slip_frac = BACKFILL_EXIT_SLIP_BPS / 10000.0
                # Selling long alt -> worse price down; buying short BTC -> worse price up
                a_out_50 = a_mid_out * (1.0 - slip_frac)
                b_out_50 = b_mid_out * (1.0 + slip_frac)
                exit_fill_source = "candle_backfill"
            else:
                try:
                    a_out = get_l2(coin, "sell")
                except Exception:
                    a_out = {"ok": False}
                b_out = get_l2("BTC", "buy")
                a_mid_out = float(a_out.get("mid") or info.get("mark_px") or a_mid_in)
                b_mid_out = float(b_out.get("mid") or btc_info.get("mark_px") or b_mid_in)
                a_out_50 = _vwap50(a_out, a_mid_out)
                b_out_50 = _vwap50(b_out, b_mid_out)
                exit_fill_source = "live_l2"

            # Long Alt + Short BTC
            a_ret_mid = C.compute_leg_price_return("long", a_mid_in, a_mid_out)
            b_ret_mid = C.compute_leg_price_return("short", b_mid_in, b_mid_out)
            gross_mid = a_ret_mid + b_ret_mid

            a_ret_50 = C.compute_leg_price_return("long", a_in_50, a_out_50)
            b_ret_50 = C.compute_leg_price_return("short", b_in_50, b_out_50)
            gross_50 = a_ret_50 + b_ret_50

            net_fund = float(pos.get("alt_fund_rate", 0.0)) + float(pos.get("btc_fund_rate", 0.0))
            taker_fee = 4.0 * (C.TAKER_FEE_BPS / 10000.0)
            maker_fee = 4.0 * (C.MAKER_FEE_BPS / 10000.0)
            net_taker = gross_50 + net_fund - taker_fee
            net_maker = gross_mid + net_fund - maker_fee

            notional = float(pos["notional_usd"])
            pnl_usd = notional * net_taker
            price_pnl_usd = notional * gross_mid
            fund_pnl_usd = notional * net_fund
            cost_usd = notional * ((gross_mid - gross_50) + taker_fee)

            v_st["equity_usd"] = round(float(v_st["equity_usd"]) + pnl_usd, 4)
            v_st["closed_trades"] = int(v_st["closed_trades"]) + 1
            if net_taker > 0:
                v_st["wins"] = int(v_st["wins"]) + 1
            v_st["cum_net_pnl_usd"] = round(float(v_st["cum_net_pnl_usd"]) + pnl_usd, 4)
            v_st["cum_price_pnl_usd"] = round(float(v_st["cum_price_pnl_usd"]) + price_pnl_usd, 4)
            v_st["cum_fund_pnl_usd"] = round(float(v_st["cum_fund_pnl_usd"]) + fund_pnl_usd, 4)
            v_st["cum_cost_usd"] = round(float(v_st["cum_cost_usd"]) + cost_usd, 4)

            rec = {
                "action": "exit",
                "ts": C.utc_iso(now),
                "bar_end_iso": bar_end_iso,
                "bar_mode": bar_mode,
                "delay_sec": delay_sec,
                "fill_source": exit_fill_source,
                "backfill_slip_bps": BACKFILL_EXIT_SLIP_BPS if is_backfill else 0.0,
                "variant": v_name,
                "coin": coin,
                "reason": reason,
                "bars_held": pos["bars_held"],
                "entry_ann_f4h": pos["entry_ann_f4h"],
                "exit_ann_f4h": round(ann_map[coin], 6) if coin in ann_map else None,
                "in_unlock_window_at_entry": pos["in_unlock_window"],
                "notional_usd": notional,
                "gross_mid_ret": round(gross_mid, 6),
                "gross_taker_ret": round(gross_50, 6),
                "alt_fund_rate": round(float(pos.get("alt_fund_rate", 0.0)), 6),
                "btc_fund_rate": round(float(pos.get("btc_fund_rate", 0.0)), 6),
                "net_fund_rate": round(net_fund, 6),
                "net_taker_ret": round(net_taker, 6),
                "net_taker_bps": round(net_taker * 10000.0, 2),
                "net_maker_shadow_bps": round(net_maker * 10000.0, 2),
                "pnl_usd": round(pnl_usd, 4),
            }
            C.append_jsonl(TRADES_PATH, rec)
            exits_this_bar.append(rec)

        # 2. Check entries (skipped on historical backfill bars to keep live L2 OOS entries pure)
        if is_backfill:
            continue
        for coin, ann_val in raw_entry_cands:
            if len(open_pos) >= MAX_SLOTS:
                break
            if coin in open_pos:
                continue
            if coin not in cand_l2_ok:
                continue
            in_ul = coin in unlock_coins
            if not signal_matches_variant(ann_val, v_cfg, in_ul):
                continue

            a_snap = cand_l2_ok[coin]
            b_snap = get_l2("BTC", "sell")
            if not b_snap.get("ok"):
                continue

            notional = round(float(v_st["equity_usd"]) * LEG_PCT, 2)
            pos = {
                "coin": coin,
                "entry_ts": C.utc_iso(now),
                "entry_ms": now_ms,
                "entry_bar_end_ms": bar_end_ms,
                "entry_bar_mode": bar_mode,
                "entry_delay_sec": delay_sec,
                "entry_fill_source": "live_l2",
                "entry_ann_f4h": round(ann_val, 6),
                "in_unlock_window": in_ul,
                "notional_usd": notional,
                "bars_held": 0,
                "entry_alt_snap": a_snap,
                "entry_btc_snap": b_snap,
                "last_funding_ms_alt": now_ms,
                "last_funding_ms_btc": now_ms,
                "alt_fund_rate": 0.0,
                "btc_fund_rate": 0.0,
                "fund_hours_alt": 0,
                "fund_hours_btc": 0,
            }
            open_pos[coin] = pos
            rec = {
                "action": "entry",
                "ts": C.utc_iso(now),
                "bar_end_iso": bar_end_iso,
                "bar_mode": bar_mode,
                "delay_sec": delay_sec,
                "fill_source": "live_l2",
                "variant": v_name,
                "coin": coin,
                "ann_f4h": round(ann_val, 6),
                "in_unlock_window": in_ul,
                "notional_usd": notional,
                "alt_mid": a_snap["mid"],
                "alt_spread_bps": round(a_snap["spread_bps"], 3),
                "alt_slip_50_bps": round(a_snap["fills"]["50"]["slip_bps"], 3),
                "btc_mid": b_snap["mid"],
                "btc_spread_bps": round(b_snap["spread_bps"], 3),
                "vol_7d_avg_usd": vol7d.get(coin),
            }
            C.append_jsonl(TRADES_PATH, rec)
            entries_this_bar.append(rec)

    # Record bar scan summary
    signals_summary = [
        {
            "coin": c,
            "ann_f4h_pct": round(ann * 100.0, 2),
            "in_capped_band": (-2.00 <= ann <= -0.75),
            "in_unlock_window": (c in unlock_coins),
            "spread_bps": round(l2_cache[(c, "buy")]["spread_bps"], 2) if (c, "buy") in l2_cache and "spread_bps" in l2_cache[(c, "buy")] else None,
            "passed_spread": (c in cand_l2_ok) if not is_backfill else None,
            "skipped_entry_backfill": is_backfill,
            "vol_7d_avg_usd": vol7d.get(c),
        }
        for c, ann in raw_entry_cands
    ]
    bar_rec = {
        "ts": C.utc_iso(now),
        "bar_end_ms": bar_end_ms,
        "bar_end_iso": bar_end_iso,
        "bar_mode": bar_mode,
        "delay_sec": delay_sec,
        "elapsed_sec": round(time.time() - t0, 2),
        "qualifying_universe": len(qualifying),
        **vol_meta,
        "funding_fetched": len(ann_map),
        "unlock_window_coins": sorted(unlock_coins),
        "n_signals_le_neg75": len(raw_entry_cands),
        "n_signals_capped": sum(1 for _, a in raw_entry_cands if -2.00 <= a <= -0.75),
        "n_entries": len(entries_this_bar),
        "n_exits": len(exits_this_bar),
        "signals": signals_summary,
    }
    C.append_jsonl(BARS_PATH, bar_rec)

    state["last_bar_end_ms"] = bar_end_ms
    state["last_bar_end_iso"] = bar_end_iso
    state["last_heartbeat"] = C.utc_iso()
    state["last_scan_summary"] = bar_rec
    C.atomic_write_json(STATE_PATH, state)

    log(
        f"Bar {bar_end_iso} [{bar_mode}, delay={delay_sec}s] done in {bar_rec['elapsed_sec']}s: "
        f"univ={len(qualifying)} (vol_ok={vol_meta.get('vol7d_complete')}, fail={vol_meta.get('vol7d_failed', 0)}), "
        f"sigs<= -75%={len(raw_entry_cands)} (capped={bar_rec['n_signals_capped']}), "
        f"entries={len(entries_this_bar)}, exits={len(exits_this_bar)}"
    )
    return state


def run_once() -> Dict[str, Any]:
    C.ensure_dirs()
    state = load_state()
    bar_end_ms = last_completed_4h_bar_end_ms()
    return evaluate_bar(state, bar_end_ms, dry_skip_if_done=False)


def print_status() -> None:
    if not STATE_PATH.exists():
        print("hl_negfund_paper: no state file yet")
        return
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        s = json.load(f)
    print(f"Heartbeat: {s.get('last_heartbeat')} | Last 4h bar: {s.get('last_bar_end_iso')}")
    print(f"Spec SHA256: {s.get('spec_sha256')}")
    summary = s.get("last_scan_summary") or {}
    print(
        f"Last scan: mode={summary.get('bar_mode', 'legacy')}, delay={summary.get('delay_sec')}s, "
        f"qualifying_univ={summary.get('qualifying_universe')} (vol_day={s.get('vol7d_cache_day')}, "
        f"vol_complete={s.get('vol7d_cache_complete')}, vol_fail={len(s.get('vol7d_failed_coins') or [])}), "
        f"sigs<=-75%={summary.get('n_signals_le_neg75')} (capped={summary.get('n_signals_capped')})"
    )
    for v_name, v_st in (s.get("variants") or {}).items():
        open_list = sorted((v_st.get("open_positions") or {}).keys())
        print(
            f"  Variant {v_name:26s}: eq=USD {v_st['equity_usd']:.2f}, "
            f"open={len(open_list)} {open_list}, closed={v_st['closed_trades']}, wins={v_st['wins']}"
        )
    sigs = summary.get("signals") or []
    if sigs:
        print("Signals on last 4h bar:")
        for sg in sigs:
            print(
                f"  {sg['coin']:8s} ann_f4h={sg['ann_f4h_pct']:+7.1f}% "
                f"capped={sg['in_capped_band']} unlock_conflict={sg['in_unlock_window']} "
                f"spr={sg['spread_bps']}bps pass={sg['passed_spread']}"
            )
    _print_mode_audit()


def _print_mode_audit() -> None:
    """Read-only breakdown separating live vs delayed vs backfill vs legacy bars & trades."""
    if not BARS_PATH.exists():
        return
    bar_mode_by_iso: Dict[str, str] = {}
    bar_delay_by_iso: Dict[str, Optional[float]] = {}
    bar_counts: Dict[str, int] = {}
    with open(BARS_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            b = json.loads(line)
            iso = str(b.get("bar_end_iso") or "")
            mode = str(b.get("bar_mode") or "legacy_untagged")
            bar_mode_by_iso[iso] = mode
            bar_delay_by_iso[iso] = b.get("delay_sec")
            bar_counts[mode] = bar_counts.get(mode, 0) + 1
    total_bars = sum(bar_counts.values())
    parts = [f"{k}={bar_counts[k]}" for k in ("live", "delayed", "backfill", "legacy_untagged") if k in bar_counts]
    print(f"Bar mode audit (total={total_bars}): " + ", ".join(parts))
    if not TRADES_PATH.exists():
        return
    entry_mode_by_key: Dict[Tuple[str, str], str] = {}
    entries_by_mode: Dict[str, int] = {}
    exits_by_class: Dict[str, List[Tuple[float, float]]] = {}
    with open(TRADES_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            t = json.loads(line)
            if t.get("variant") != "primary_capped_filtered":
                continue
            iso = str(t.get("bar_end_iso") or "")
            mode = bar_mode_by_iso.get(iso, "unknown")
            coin = str(t.get("coin") or "")
            key = (str(t.get("variant")), coin)
            if t.get("action") == "entry":
                entry_mode_by_key[key] = mode
                entries_by_mode[mode] = entries_by_mode.get(mode, 0) + 1
            elif t.get("action") == "exit":
                e_mode = entry_mode_by_key.get(key, "unknown")
                cls = "pure_live" if (e_mode == "live" and mode == "live") else f"{e_mode}->{mode}"
                pnl = float(t.get("pnl_usd") or 0.0)
                bps = float(t.get("net_taker_bps") or 0.0)
                exits_by_class.setdefault(cls, []).append((pnl, bps))
    e_parts = [f"{k}={v}" for k, v in sorted(entries_by_mode.items())]
    print("  primary_capped_filtered entries by bar_mode: " + (", ".join(e_parts) if e_parts else "none"))
    if exits_by_class:
        print("  primary_capped_filtered closed trades by entry->exit mode:")
        for cls in sorted(exits_by_class):
            rows = exits_by_class[cls]
            pnls = [r[0] for r in rows]
            bps_list = [r[1] for r in rows]
            wins = sum(1 for x in pnls if x > 0)
            print(f"    {cls:32s}: n={len(rows):2d} wins={wins} pnl=USD {sum(pnls):+.4f} (avg {sum(pnls)/len(rows):+.4f}, {sum(bps_list)/len(rows):+.1f}bps)")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd in ("status", "--status"):
        print_status()
        return
    if cmd in ("once", "--once"):
        run_once()
        print_status()
        return
    if cmd == "start":
        signal.signal(signal.SIGTERM, _handle_sig)
        signal.signal(signal.SIGINT, _handle_sig)
        log("Starting hl_negfund_paper daemon (zero-capital read-only logger).")
        C.ensure_dirs()
        while not _STOP:
            try:
                state = load_state()
                now_ms = C.utc_ms()
                latest_bar_end_ms = last_completed_4h_bar_end_ms(now_ms)
                last_done_ms = int(state.get("last_bar_end_ms") or 0)
                pending = get_pending_bar_ends(last_done_ms, latest_bar_end_ms)
                # Wait 45s past the newest bar close so HL hourly funding print is finalized
                if pending and (pending[-1] < latest_bar_end_ms or (now_ms - latest_bar_end_ms) >= 45_000):
                    if len(pending) > 1:
                        log(f"Detected {len(pending) - 1} missed 4h bar(s) after suspend/outage; catching up oldest-first.")
                    for idx, b_ms in enumerate(pending):
                        if _STOP:
                            break
                        is_bf = (b_ms < latest_bar_end_ms)
                        evaluate_bar(state, b_ms, dry_skip_if_done=True, is_backfill=is_bf)
                else:
                    # Update heartbeat every loop so supervisor/status knows daemon is alive
                    state["last_heartbeat"] = C.utc_iso()
                    C.atomic_write_json(STATE_PATH, state)
            except Exception as e:
                log(f"ERROR in daemon loop: {e!r}")
            for _ in range(60):
                if _STOP:
                    break
                time.sleep(1)
        log("Stopped cleanly.")
        return
    print("Usage: hl_negfund_paper.py {start|once|status}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
