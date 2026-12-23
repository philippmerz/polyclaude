#!/usr/bin/env python3
"""
Hyperliquid Paper Logger 1 — Pre-Unlock Cliff Shorts ([-7d, 0d], 1:1 BTC hedged).
Zero-capital, read-only public API logger (NO private keys, NO trading, NO LLM).

Usage:
  .venv/bin/python3 scripts/hl_unlock_paper.py start
  .venv/bin/python3 scripts/hl_unlock_paper.py once
  .venv/bin/python3 scripts/hl_unlock_paper.py status
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hl_paper_common as C

STATE_PATH = C.PAPER_LOG_DIR / "unlock_state.json"
SNAPSHOTS_PATH = C.PAPER_LOG_DIR / "unlock_snapshots.jsonl"
TRADES_PATH = C.PAPER_LOG_DIR / "unlock_trades.jsonl"
FUNDING_PATH = C.PAPER_LOG_DIR / "unlock_funding.jsonl"

BAD_SLUGS = {"velodrome-v3"}

# Audited slug -> Hyperliquid perp ticker overrides from 01_fetch_unlocks_and_match.py
MANUAL_MAP: Dict[str, str] = {
    "celestia": "TIA",
    "arbitrum": "ARB",
    "optimism": "OP",
    "starknet": "STRK",
    "sui": "SUI",
    "aptos": "APT",
    "dydx": "DYDX",
    "ethena": "ENA",
    "eigencloud": "EIGEN",
    "ether.fi": "ETHFI",
    "worldcoin": "WLD",
    "pyth-network": "PYTH",
    "jupiter": "JUP",
    "jito": "JTO",
    "wormhole": "W",
    "layerzero": "ZRO",
    "zksync": "ZK",
    "blast": "BLAST",
    "sei": "SEI",
    "ondo-finance": "ONDO",
    "pendle": "PENDLE",
    "hyperliquid": "HYPE",
    "movement": "MOVE",
    "berachain": "BERA",
    "story": "IP",
    "kaia": "KAIA",
    "sonic": "S",
    "fantom": "FTM",
    "polygon": "MATIC",
    "render": "RNDR",
    "sky": "MKR",
    "frax-share": "FXS",
    "apecoin": "APE",
    "blur": "BLUR",
    "immutable-x": "IMX",
    "immutable": "IMX",
    "avalanche": "AVAX",
    "solana": "SOL",
    "near": "NEAR",
    "injective-orderbook": "INJ",
    "injective": "INJ",
    "polkadot": "DOT",
    "polkadot-treasury": "DOT",
    "cosmos": "ATOM",
    "filecoin": "FIL",
    "the-graph": "GRT",
    "chainlink": "LINK",
    "aave": "AAVE",
    "uniswap": "UNI",
    "lido": "LDO",
    "curve-dex": "CRV",
    "gmx": "GMX",
    "synthetix": "SNX",
    "makerdao": "MKR",
    "compound-finance": "COMP",
    "sushi": "SUSHI",
    "1inch-network": "1INCH",
    "dodo": "DODO",
    "stepn": "GMT",
    "axelar": "AXL",
    "manta-network": "MANTA",
    "altlayer": "ALT",
    "pixels": "PIXEL",
    "portal": "PORTAL",
    "aevo": "AEVO",
    "saga": "SAGA",
    "omni-network": "OMNI",
    "rez": "REZ",
    "renzo": "REZ",
    "notcoin": "NOT",
    "io.net": "IO",
    "taiko": "TAIKO",
    "lista-dao": "LISTA",
    "bouncebit": "BB",
    "zetachain": "ZETA",
    "arkham": "ARKM",
    "cyberconnect": "CYBER",
    "space-id": "ID",
    "galxe": "GAL",
    "mav": "MAV",
    "maverick-protocol": "MAV",
    "stargate-finance": "STG",
    "radiant": "RDNT",
    "magic": "MAGIC",
    "treasure": "MAGIC",
    "gala": "GALA",
    "sandbox": "SAND",
    "decentraland": "MANA",
    "axie-infinity": "AXS",
    "illuvium": "ILV",
    "beam": "BEAM",
    "pancakeswap": "CAKE",
    "raydium": "RAY",
    "orca": "ORCA",
    "meteora": "MET",
    "pump.fun": "PUMP",
    "monad": "MON",
    "aster": "ASTER",
    "lighter": "LIT",
    "megaeth": "MEGA",
    "zora": "ZORA",
    "somnia": "SOMI",
    "sahara": "SAHARA",
    "newton": "NEWT",
    "succinct": "PROVE",
    "wlfi": "WLFI",
    "world-liberty-financial": "WLFI",
    "plasma": "XPL",
    "avantis": "AVNT",
    "0g": "0G",
    "hemi": "HEMI",
    "apex": "APEX",
    "stable": "STABLE",
    "falcon-finance": "FF",
    "canton": "CC",
    "aerodrome-slipstream": "AERO",
}

REFRESH_TTL_SEC = 24 * 3600
LOOP_SLEEP_SEC = 600  # 10 min between full cycles
HEARTBEAT_SEC = 60    # write heartbeat every 60s & detect box suspend/resume wall-clock jumps
MAX_ENTRY_CATCHUP_DAYS = 1  # catch up missed entry_date if box slept all of T-7d UTC day (strictly tagged)
MAX_SLOTS = 5
LEG_PCT = 0.10
PILOT_LEG_PCT = 0.05

_STOP = False


def _handle_sig(signum: int, _frame: Any) -> None:
    global _STOP
    _STOP = True
    log(f"Received signal {signum}, shutting down cleanly.")


def log(msg: str) -> None:
    print(f"[{C.utc_iso()}] [hl_unlock_paper] {msg}", flush=True)


def _new_portfolio() -> Dict[str, Any]:
    return {
        "equity_usd": 1000.0,
        "pilot_equity_usd": 1000.0,
        "open_positions": {},  # event_key -> position dict
        "entered_event_keys": [],
        "closed_trades": 0,
        "wins": 0,
        "cum_net_pnl_usd": 0.0,
        "cum_pilot_pnl_usd": 0.0,
    }


def load_state() -> Dict[str, Any]:
    if STATE_PATH.exists():
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "created_at": C.utc_iso(),
        "spec_sha256": C.sha256_file(C.SPEC_PATH) if C.SPEC_PATH.exists() else None,
        "last_heartbeat": None,
        "last_dl_refresh_epoch": 0,
        "last_dl_refresh_iso": None,
        "last_schedule_sha256": None,
        "last_schedule_map": {},
        "upcoming_events": [],
        "schedule_diffs_detected": 0,
        "portfolios": {
            "primary_5pct": _new_portfolio(),
            "secondary_3pct": _new_portfolio(),
        },
    }


def _fetch_dl_slug_cached(slug: str, max_age_sec: int = REFRESH_TTL_SEC) -> Tuple[str, Optional[Dict[str, Any]]]:
    cache_path = C.DL_CACHE_DIR / f"{slug}.json"
    now = time.time()
    if cache_path.exists() and (now - cache_path.stat().st_mtime) < max_age_sec and cache_path.stat().st_size > 10:
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return slug, json.load(f)
        except Exception:
            pass
    try:
        data = C.http_get_json(C.DL_EMISSIONS_ITEM_URL.format(slug=slug), retries=4, timeout=20.0)
        if data is not None:
            C.atomic_write_json(cache_path, data)
        return slug, data
    except Exception:
        if cache_path.exists() and cache_path.stat().st_size > 10:
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    return slug, json.load(f)
            except Exception:
                pass
        return slug, None


def extract_cliff_events_from_dl(
    slug: str,
    hl_coin: str,
    data: Dict[str, Any],
    min_pct: float = 3.0,
    window_start_date: Optional[str] = None,
    window_end_date: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Parse DefiLlama emissions JSON and return same-day aggregated cliff unlocks
    with strict ex-ante pre_unlocked (T-1d) and pct_unlocked >= min_pct.
    """
    dd = (data.get("documentedData") or {}).get("data") or []
    meta = data.get("metadata") or {}
    events = meta.get("events") or []

    ts_totals: Dict[int, float] = {}
    max_supply_est = 0.0
    for b in dd:
        bdata = b.get("data") or []
        if not bdata:
            continue
        max_b = max(float(pt.get("unlocked") or 0.0) for pt in bdata)
        max_supply_est += max_b
        for pt in bdata:
            ts = int(pt["timestamp"])
            day_ts = (ts // 86400) * 86400
            ts_totals[day_ts] = ts_totals.get(day_ts, 0.0) + float(pt.get("unlocked") or 0.0)

    if not ts_totals:
        return []

    sorted_days = sorted(ts_totals.keys())

    def get_unlocked_before(ev_ts: int) -> float:
        ev_day = (int(ev_ts) // 86400) * 86400
        target = ev_day - 86400
        lo, hi = 0, len(sorted_days)
        while lo < hi:
            mid = (lo + hi) // 2
            if sorted_days[mid] <= target:
                lo = mid + 1
            else:
                hi = mid
        idx = lo - 1
        if idx < 0:
            return 0.0
        return float(ts_totals[sorted_days[idx]])

    by_day: Dict[str, Dict[str, Any]] = {}
    for ev in events:
        ev_ts = ev.get("timestamp")
        if ev_ts is None:
            continue
        ev_ts = int(ev_ts)
        utype = (ev.get("unlockType") or "").lower()
        if utype != "cliff":
            continue
        no_tok = ev.get("noOfTokens") or []
        if not no_tok:
            continue
        tok = float(no_tok[0] or 0.0)
        if tok <= 0:
            continue
        ev_date = datetime.fromtimestamp(ev_ts, tz=timezone.utc).strftime("%Y-%m-%d")
        if window_start_date and ev_date < window_start_date:
            continue
        if window_end_date and ev_date > window_end_date:
            continue
        pre_unlocked = get_unlocked_before(ev_ts)
        if pre_unlocked <= 0:
            continue
        cat = (ev.get("category") or "uncategorized").lower()
        desc = (ev.get("description") or "")[:160]
        rec = by_day.get(ev_date)
        if rec is None:
            by_day[ev_date] = {
                "event_key": f"{hl_coin}:{ev_date}",
                "hl_coin": hl_coin,
                "slug": slug,
                "event_date": ev_date,
                "event_ts": ev_ts,
                "tokens": tok,
                "pre_unlocked": pre_unlocked,
                "max_supply": max_supply_est,
                "categories": [cat],
                "descriptions": [desc] if desc else [],
            }
        else:
            rec["tokens"] += tok
            if cat not in rec["categories"]:
                rec["categories"].append(cat)
            if desc and desc not in rec["descriptions"]:
                rec["descriptions"].append(desc)

    out: List[Dict[str, Any]] = []
    for ev_date, rec in sorted(by_day.items()):
        pct = rec["tokens"] / rec["pre_unlocked"] * 100.0
        if pct < min_pct:
            continue
        rec["pct_unlocked"] = round(pct, 4)
        rec["pct_max_supply"] = round(rec["tokens"] / rec["max_supply"] * 100.0, 4) if rec["max_supply"] > 0 else None
        rec["tier"] = "primary_5pct" if pct >= 5.0 else "secondary_3pct"
        ev_d = date.fromisoformat(ev_date)
        rec["entry_date"] = (ev_d - timedelta(days=7)).isoformat()
        rec["shadow_exit_date"] = (ev_d - timedelta(days=1)).isoformat()
        rec["exit_date"] = ev_date
        out.append(rec)
    return out


def refresh_defillama_schedules(state: Dict[str, Any], hl_univ: Dict[str, Dict[str, Any]], force: bool = False) -> None:
    now_epoch = time.time()
    if not force and (now_epoch - float(state.get("last_dl_refresh_epoch") or 0)) < REFRESH_TTL_SEC:
        return

    log("Refreshing DefiLlama emissions schedules...")
    t0 = time.time()
    active_hl = {c for c, info in hl_univ.items() if not info["is_delisted"]}
    hl_norm_to_coin: Dict[str, str] = {}
    for c in active_hl:
        hl_norm_to_coin[c.upper()] = c
        if c.startswith("k") and len(c) > 1 and c[1:].isupper():
            hl_norm_to_coin[c[1:]] = c

    dl_protocols = C.http_get_json(C.DL_PROTOCOLS_URL, retries=4, timeout=25.0) or []
    pid_to_sym: Dict[str, str] = {}
    gecko_to_sym: Dict[str, str] = {}
    name_to_sym: Dict[str, str] = {}
    slug_to_sym: Dict[str, str] = {}
    for p in dl_protocols:
        sym = (p.get("symbol") or "").strip().upper()
        if not sym or sym == "-":
            continue
        if p.get("id"):
            pid_to_sym[str(p["id"])] = sym
        if p.get("gecko_id"):
            gecko_to_sym[str(p["gecko_id"]).lower()] = sym
        if p.get("name"):
            name_to_sym[str(p["name"]).lower().strip()] = sym
        if p.get("slug"):
            slug_to_sym[str(p["slug"]).lower().strip()] = sym

    slugs: List[str] = C.http_get_json(C.DL_EMISSIONS_LIST_URL, retries=4, timeout=25.0) or []
    slugs = [s for s in slugs if s not in BAD_SLUGS]

    all_dl: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(_fetch_dl_slug_cached, s, REFRESH_TTL_SEC) for s in slugs]
        for fut in as_completed(futs):
            slug, data = fut.result()
            if data is not None:
                all_dl[slug] = data

    matched: List[Tuple[str, str, int]] = []
    for slug, d in all_dl.items():
        meta = d.get("metadata") or {}
        name = (d.get("name") or slug).strip()
        gecko_id = (d.get("gecko_id") or "").lower().strip()
        if not gecko_id and isinstance(meta.get("token"), str) and meta["token"].startswith("coingecko:"):
            gecko_id = meta["token"].split(":", 1)[1].lower().strip()
        pids = [str(x) for x in (d.get("defillamaIds") or meta.get("protocolIds") or [])]

        cand_syms: List[str] = []
        if slug in MANUAL_MAP:
            cand_syms.append(MANUAL_MAP[slug])
        for pid in pids:
            if pid in pid_to_sym:
                cand_syms.append(pid_to_sym[pid])
        if gecko_id in gecko_to_sym:
            cand_syms.append(gecko_to_sym[gecko_id])
        if slug.lower() in slug_to_sym:
            cand_syms.append(slug_to_sym[slug.lower()])
        if name.lower() in name_to_sym:
            cand_syms.append(name_to_sym[name.lower()])
        cand_syms.append(slug.upper().replace("-", ""))

        hl_coin = None
        for s in cand_syms:
            if s in active_hl:
                hl_coin = s
                break
            if s.upper() in hl_norm_to_coin:
                hl_coin = hl_norm_to_coin[s.upper()]
                break
        if hl_coin:
            matched.append((slug, hl_coin, len(meta.get("events") or [])))

    best_by_coin: Dict[str, Tuple[str, int]] = {}
    for slug, coin, nev in matched:
        prev = best_by_coin.get(coin)
        if prev is None or nev > prev[1]:
            best_by_coin[coin] = (slug, nev)

    today = C.utc_now().date()
    win_start = (today - timedelta(days=2)).isoformat()
    win_end = (today + timedelta(days=90)).isoformat()

    upcoming: List[Dict[str, Any]] = []
    for coin, (slug, _nev) in sorted(best_by_coin.items()):
        evs = extract_cliff_events_from_dl(
            slug=slug,
            hl_coin=coin,
            data=all_dl[slug],
            min_pct=3.0,
            window_start_date=win_start,
            window_end_date=win_end,
        )
        upcoming.extend(evs)

    upcoming.sort(key=lambda x: (x["event_date"], -x["pct_unlocked"], x["hl_coin"]))

    new_map: Dict[str, Dict[str, Any]] = {
        e["event_key"]: {
            "slug": e["slug"],
            "hl_coin": e["hl_coin"],
            "event_date": e["event_date"],
            "pct_unlocked": e["pct_unlocked"],
            "tokens": round(e["tokens"], 4),
            "pre_unlocked": round(e["pre_unlocked"], 4),
            "tier": e["tier"],
        }
        for e in upcoming
    }
    prev_map: Dict[str, Dict[str, Any]] = state.get("last_schedule_map") or {}
    diffs: List[Dict[str, Any]] = []
    if prev_map:
        audit_end = (today + timedelta(days=60)).isoformat()
        audit_start = today.isoformat()
        for k, v in new_map.items():
            if not (audit_start <= v["event_date"] <= audit_end):
                continue
            if k not in prev_map:
                diffs.append({"kind": "added", "event_key": k, "new": v})
            else:
                old = prev_map[k]
                if abs(float(v["pct_unlocked"]) - float(old["pct_unlocked"])) > 0.10:
                    diffs.append({"kind": "pct_changed", "event_key": k, "old": old, "new": v})
        for k, old in prev_map.items():
            if not (audit_start <= old["event_date"] <= audit_end):
                continue
            if k not in new_map:
                diffs.append({"kind": "removed", "event_key": k, "old": old})

    sched_sha = C.sha256_obj(new_map)
    snap_rec = {
        "snapshot_ts": C.utc_iso(),
        "elapsed_sec": round(time.time() - t0, 2),
        "dl_slugs_fetched": len(all_dl),
        "matched_active_hl_coins": len(best_by_coin),
        "n_upcoming_90d_3pct": len(upcoming),
        "n_upcoming_90d_5pct": sum(1 for e in upcoming if e["pct_unlocked"] >= 5.0),
        "schedule_sha256": sched_sha,
        "n_diffs": len(diffs),
        "diffs": diffs,
        "events": upcoming,
    }
    C.append_jsonl(SNAPSHOTS_PATH, snap_rec)

    state["last_dl_refresh_epoch"] = now_epoch
    state["last_dl_refresh_iso"] = C.utc_iso()
    state["last_schedule_sha256"] = sched_sha
    state["last_schedule_map"] = new_map
    state["upcoming_events"] = upcoming
    state["matched_active_hl_coins"] = len(best_by_coin)
    state["schedule_diffs_detected"] = int(state.get("schedule_diffs_detected") or 0) + len(diffs)
    log(
        f"DefiLlama refresh done in {snap_rec['elapsed_sec']}s: "
        f"{len(best_by_coin)} matched active HL coins, "
        f"{snap_rec['n_upcoming_90d_3pct']} upcoming >=3% ({snap_rec['n_upcoming_90d_5pct']} >=5%), "
        f"diffs={len(diffs)}"
    )


def export_active_windows(state: Dict[str, Any]) -> None:
    """Export currently active and T-8d..T+1d unlock-short coins for Logger 2."""
    today = C.utc_now().date()
    windows: List[Dict[str, Any]] = []
    coins_all = set()
    coins_5pct = set()

    for ev in state.get("upcoming_events") or []:
        ev_d = date.fromisoformat(ev["event_date"])
        days_to_unlock = (ev_d - today).days
        if -1 <= days_to_unlock <= 8:
            windows.append({
                "event_key": ev["event_key"],
                "coin": ev["hl_coin"],
                "event_date": ev["event_date"],
                "days_to_unlock": days_to_unlock,
                "pct_unlocked": ev["pct_unlocked"],
                "tier": ev["tier"],
            })
            coins_all.add(ev["hl_coin"])
            if ev["pct_unlocked"] >= 5.0:
                coins_5pct.add(ev["hl_coin"])

    for p_name, port in (state.get("portfolios") or {}).items():
        for pos in (port.get("open_positions") or {}).values():
            coins_all.add(pos["coin"])
            if p_name == "primary_5pct":
                coins_5pct.add(pos["coin"])

    payload = {
        "updated_at": C.utc_iso(),
        "window_rule": "T-8d..T+1d or open unlock-short position",
        "active_coins": sorted(coins_all),
        "active_coins_5pct": sorted(coins_5pct),
        "windows": windows,
    }
    C.atomic_write_json(C.UNLOCK_ACTIVE_WINDOWS_PATH, payload)


def _accrue_position_funding(pos: Dict[str, Any], now_ms: int, portfolio_name: str, force: bool = False) -> None:
    last_coin = int(pos.get("last_funding_ms_coin", pos["entry_ms"]))
    last_btc = int(pos.get("last_funding_ms_btc", pos["entry_ms"]))
    if not force and (now_ms - min(last_coin, last_btc)) < 3600_000:
        return

    coin = pos["coin"]
    coin_rows = C.fetch_funding_history(coin, last_coin, now_ms)
    btc_rows = C.fetch_funding_history("BTC", last_btc, now_ms)

    c_rate, c_usd_100, c_hrs, new_last_c = C.compute_funding_pnl("short", pos["notional_100"], coin_rows, last_coin, now_ms)
    b_rate, b_usd_100, b_hrs, new_last_b = C.compute_funding_pnl("long", pos["notional_100"], btc_rows, last_btc, now_ms)

    if c_hrs > 0 or b_hrs > 0:
        pos["coin_fund_rate"] = float(pos.get("coin_fund_rate", 0.0)) + c_rate
        pos["btc_fund_rate"] = float(pos.get("btc_fund_rate", 0.0)) + b_rate
        pos["fund_hours_coin"] = int(pos.get("fund_hours_coin", 0)) + c_hrs
        pos["fund_hours_btc"] = int(pos.get("fund_hours_btc", 0)) + b_hrs
        pos["last_funding_ms_coin"] = new_last_c
        pos["last_funding_ms_btc"] = new_last_b
        C.append_jsonl(FUNDING_PATH, {
            "ts": C.utc_iso(),
            "portfolio": portfolio_name,
            "event_key": pos["event_key"],
            "coin": coin,
            "coin_hours": c_hrs,
            "btc_hours": b_hrs,
            "delta_coin_fund_rate": round(c_rate, 8),
            "delta_btc_fund_rate": round(b_rate, 8),
            "delta_net_fund_usd_100": round(c_usd_100 + b_usd_100, 6),
            "cum_net_fund_rate": round(pos["coin_fund_rate"] + pos["btc_fund_rate"], 8),
        })


def _compute_exit_metrics(
    pos: Dict[str, Any],
    coin_exit_snap: Dict[str, Any],
    btc_exit_snap: Dict[str, Any],
    fallback_coin_px: Optional[float] = None,
    fallback_btc_px: Optional[float] = None,
) -> Dict[str, Any]:
    e_coin = pos["entry_coin_snap"]
    e_btc = pos["entry_btc_snap"]

    c_mid_in = float(e_coin["mid"])
    b_mid_in = float(e_btc["mid"])
    c_mid_out = float(coin_exit_snap.get("mid") or fallback_coin_px or c_mid_in)
    b_mid_out = float(btc_exit_snap.get("mid") or fallback_btc_px or b_mid_in)

    def _vwap(snap: Dict[str, Any], key: str, fallback: float) -> float:
        f = (snap.get("fills") or {}).get(key) or {}
        return float(f["vwap"]) if f.get("ok") else fallback

    c_100_in = _vwap(e_coin, "100", c_mid_in)
    b_100_in = _vwap(e_btc, "100", b_mid_in)
    c_100_out = _vwap(coin_exit_snap, "100", c_mid_out)
    b_100_out = _vwap(btc_exit_snap, "100", b_mid_out)

    c_50_in = _vwap(e_coin, "50", c_mid_in)
    b_50_in = _vwap(e_btc, "50", b_mid_in)
    c_50_out = _vwap(coin_exit_snap, "50", c_mid_out)
    b_50_out = _vwap(btc_exit_snap, "50", b_mid_out)

    c_ret_mid = C.compute_leg_price_return("short", c_mid_in, c_mid_out)
    b_ret_mid = C.compute_leg_price_return("long", b_mid_in, b_mid_out)
    gross_mid = c_ret_mid + b_ret_mid

    c_ret_100 = C.compute_leg_price_return("short", c_100_in, c_100_out)
    b_ret_100 = C.compute_leg_price_return("long", b_100_in, b_100_out)
    gross_100 = c_ret_100 + b_ret_100

    c_ret_50 = C.compute_leg_price_return("short", c_50_in, c_50_out)
    b_ret_50 = C.compute_leg_price_return("long", b_50_in, b_50_out)
    gross_50 = c_ret_50 + b_ret_50

    net_fund_rate = float(pos.get("coin_fund_rate", 0.0)) + float(pos.get("btc_fund_rate", 0.0))
    taker_fee_rate = 4.0 * (C.TAKER_FEE_BPS / 10000.0)
    maker_fee_rate = 4.0 * (C.MAKER_FEE_BPS / 10000.0)

    net_taker_100 = gross_100 + net_fund_rate - taker_fee_rate
    net_taker_50 = gross_50 + net_fund_rate - taker_fee_rate
    net_maker_shadow = gross_mid + net_fund_rate - maker_fee_rate

    return {
        "coin_mid_out": c_mid_out,
        "btc_mid_out": b_mid_out,
        "coin_ret_mid": round(c_ret_mid, 6),
        "btc_ret_mid": round(b_ret_mid, 6),
        "gross_hedged_ret_mid": round(gross_mid, 6),
        "gross_hedged_ret_taker_100": round(gross_100, 6),
        "gross_hedged_ret_taker_50": round(gross_50, 6),
        "coin_fund_rate": round(float(pos.get("coin_fund_rate", 0.0)), 6),
        "btc_fund_rate": round(float(pos.get("btc_fund_rate", 0.0)), 6),
        "net_fund_rate": round(net_fund_rate, 6),
        "taker_fee_rate": round(taker_fee_rate, 6),
        "maker_fee_rate": round(maker_fee_rate, 6),
        "net_taker_ret_100": round(net_taker_100, 6),
        "net_taker_ret_50_pilot": round(net_taker_50, 6),
        "net_maker_shadow_ret": round(net_maker_shadow, 6),
        "pnl_usd_100": round(pos["notional_100"] * net_taker_100, 4),
        "pnl_usd_50_pilot": round(pos["notional_50"] * net_taker_50, 4),
        "fund_hours_coin": int(pos.get("fund_hours_coin", 0)),
        "fund_hours_btc": int(pos.get("fund_hours_btc", 0)),
    }


def step_portfolios(state: Dict[str, Any], hl_univ: Dict[str, Dict[str, Any]]) -> None:
    now = C.utc_now()
    now_ms = C.utc_ms(now)
    today_str = now.date().isoformat()

    for p_name, min_pct in (("primary_5pct", 5.0), ("secondary_3pct", 3.0)):
        port = state["portfolios"][p_name]
        open_pos: Dict[str, Dict[str, Any]] = port["open_positions"]

        to_close: List[Tuple[str, str]] = []
        for ev_key, pos in list(open_pos.items()):
            coin = pos["coin"]
            coin_info = hl_univ.get(coin)
            is_delisted = (coin_info is None) or bool(coin_info.get("is_delisted", False))

            shadow_dt = datetime.fromisoformat(pos["shadow_exit_date"] + "T23:50:00+00:00")
            exit_dt = datetime.fromisoformat(pos["exit_date"] + "T23:50:00+00:00")

            _accrue_position_funding(pos, now_ms, p_name, force=(now >= exit_dt or is_delisted))

            if pos.get("shadow_t_minus_1") is None and now >= shadow_dt and not is_delisted:
                c_snap = C.fetch_l2_snapshot(coin, "buy", (50.0, 100.0))
                b_snap = C.fetch_l2_snapshot("BTC", "sell", (50.0, 100.0))
                metrics = _compute_exit_metrics(pos, c_snap, b_snap)
                pos["shadow_t_minus_1"] = {"ts": C.utc_iso(now), **metrics}
                C.append_jsonl(TRADES_PATH, {
                    "action": "shadow_exit_t_minus_1",
                    "ts": C.utc_iso(now),
                    "portfolio": p_name,
                    "event_key": ev_key,
                    "coin": coin,
                    "pct_unlocked": pos["pct_unlocked"],
                    **metrics,
                })
                log(f"[{p_name}] Shadow T-1d exit logged for {ev_key}: net_100={metrics['net_taker_ret_100']*100:+.2f}%")

            if is_delisted:
                to_close.append((ev_key, "delisted"))
            elif now >= exit_dt:
                to_close.append((ev_key, "scheduled_t0_exit"))

        for ev_key, reason in to_close:
            pos = open_pos.pop(ev_key)
            coin = pos["coin"]
            coin_info = hl_univ.get(coin) or {}
            btc_info = hl_univ.get("BTC") or {}
            try:
                c_snap = C.fetch_l2_snapshot(coin, "buy", (50.0, 100.0))
            except Exception:
                c_snap = {"ok": False}
            b_snap = C.fetch_l2_snapshot("BTC", "sell", (50.0, 100.0))
            metrics = _compute_exit_metrics(
                pos,
                c_snap,
                b_snap,
                fallback_coin_px=coin_info.get("mark_px"),
                fallback_btc_px=btc_info.get("mark_px"),
            )
            port["equity_usd"] = round(float(port["equity_usd"]) + metrics["pnl_usd_100"], 4)
            port["pilot_equity_usd"] = round(float(port["pilot_equity_usd"]) + metrics["pnl_usd_50_pilot"], 4)
            port["closed_trades"] = int(port["closed_trades"]) + 1
            if metrics["net_taker_ret_100"] > 0:
                port["wins"] = int(port["wins"]) + 1
            port["cum_net_pnl_usd"] = round(float(port["cum_net_pnl_usd"]) + metrics["pnl_usd_100"], 4)
            port["cum_pilot_pnl_usd"] = round(float(port["cum_pilot_pnl_usd"]) + metrics["pnl_usd_50_pilot"], 4)
            C.append_jsonl(TRADES_PATH, {
                "action": "exit",
                "ts": C.utc_iso(now),
                "portfolio": p_name,
                "reason": reason,
                "event_key": ev_key,
                "coin": coin,
                "event_date": pos["event_date"],
                "pct_unlocked": pos["pct_unlocked"],
                "entry_ts": pos["entry_ts"],
                "notional_100": pos["notional_100"],
                "notional_50": pos["notional_50"],
                "shadow_t_minus_1": pos.get("shadow_t_minus_1"),
                **metrics,
            })
            log(
                f"[{p_name}] EXIT {ev_key} ({reason}): "
                f"net_100={metrics['net_taker_ret_100']*100:+.2f}% (USD {metrics['pnl_usd_100']:+.2f}), "
                f"fund={metrics['net_fund_rate']*100:+.2f}%, eq=USD {port['equity_usd']:.2f}"
            )

        entered_keys = set(port.get("entered_event_keys") or [])
        open_coins = {p["coin"] for p in open_pos.values()}
        missed_logged = set(port.get("missed_entry_keys") or [])
        candidates = []
        for e in (state.get("upcoming_events") or []):
            if e["pct_unlocked"] < min_pct or e["event_key"] in entered_keys or e["hl_coin"] in open_coins:
                continue
            ev_entry_d = date.fromisoformat(e["entry_date"])
            ev_exit_d = date.fromisoformat(e["exit_date"])
            today_d = now.date()
            if ev_entry_d <= today_d <= ev_entry_d + timedelta(days=MAX_ENTRY_CATCHUP_DAYS) and today_d < ev_exit_d:
                candidates.append(e)
            elif today_d > ev_entry_d + timedelta(days=MAX_ENTRY_CATCHUP_DAYS) and today_d <= ev_exit_d and e["event_key"] not in missed_logged:
                missed_logged.add(e["event_key"])
                log(f"[{p_name}] WARN: missed entry window for {e['event_key']} (entry_date={e['entry_date']}, today={today_str})")
        port["missed_entry_keys"] = sorted(missed_logged)
        candidates.sort(key=lambda x: -x["pct_unlocked"])

        for ev in candidates:
            if len(open_pos) >= MAX_SLOTS:
                break
            coin = ev["hl_coin"]
            info = hl_univ.get(coin)
            if not info or info["is_delisted"]:
                continue
            c_snap = C.fetch_l2_snapshot(coin, "sell", (50.0, 100.0))
            b_snap = C.fetch_l2_snapshot("BTC", "buy", (50.0, 100.0))
            if not c_snap.get("ok") or not b_snap.get("ok"):
                log(f"[{p_name}] Skipping entry {ev['event_key']}: L2 book fill not ok")
                continue

            sched_entry_dt = datetime.fromisoformat(ev["entry_date"] + "T00:00:00+00:00")
            entry_delay_sec = round(max(0.0, (now - sched_entry_dt).total_seconds()), 1)
            if today_str == ev["entry_date"] and entry_delay_sec <= 3600.0:
                entry_mode = "on_time"
            elif today_str == ev["entry_date"]:
                entry_mode = "same_day_delayed"
            else:
                entry_mode = "late_catchup"

            notional_100 = round(float(port["equity_usd"]) * LEG_PCT, 2)
            notional_50 = round(float(port["pilot_equity_usd"]) * PILOT_LEG_PCT, 2)
            pos = {
                "event_key": ev["event_key"],
                "coin": coin,
                "slug": ev["slug"],
                "event_date": ev["event_date"],
                "entry_date": ev["entry_date"],
                "shadow_exit_date": ev["shadow_exit_date"],
                "exit_date": ev["exit_date"],
                "pct_unlocked": ev["pct_unlocked"],
                "tier": ev["tier"],
                "entry_ts": C.utc_iso(now),
                "entry_ms": now_ms,
                "scheduled_entry_iso": ev["entry_date"] + "T00:00:00Z",
                "entry_delay_sec": entry_delay_sec,
                "entry_mode": entry_mode,
                "notional_100": notional_100,
                "notional_50": notional_50,
                "entry_coin_snap": c_snap,
                "entry_btc_snap": b_snap,
                "last_funding_ms_coin": now_ms,
                "last_funding_ms_btc": now_ms,
                "coin_fund_rate": 0.0,
                "btc_fund_rate": 0.0,
                "fund_hours_coin": 0,
                "fund_hours_btc": 0,
                "shadow_t_minus_1": None,
            }
            open_pos[ev["event_key"]] = pos
            open_coins.add(coin)
            port["entered_event_keys"].append(ev["event_key"])
            C.append_jsonl(TRADES_PATH, {
                "action": "entry",
                "ts": C.utc_iso(now),
                "scheduled_entry_iso": ev["entry_date"] + "T00:00:00Z",
                "entry_delay_sec": entry_delay_sec,
                "entry_mode": entry_mode,
                "portfolio": p_name,
                "event_key": ev["event_key"],
                "coin": coin,
                "event_date": ev["event_date"],
                "pct_unlocked": ev["pct_unlocked"],
                "notional_100": notional_100,
                "notional_50": notional_50,
                "coin_mid": c_snap["mid"],
                "coin_spread_bps": round(c_snap["spread_bps"], 3),
                "coin_slip_100_bps": round(c_snap["fills"]["100"]["slip_bps"], 3),
                "btc_mid": b_snap["mid"],
                "btc_spread_bps": round(b_snap["spread_bps"], 3),
            })
            log(
                f"[{p_name}] ENTER SHORT {coin} / LONG BTC ({ev['event_key']}, mode={entry_mode}, delay={entry_delay_sec}s, "
                f"pct_unlocked={ev['pct_unlocked']:.2f}%, notional=USD {notional_100:.2f}, "
                f"coin_spr={c_snap['spread_bps']:.1f}bps)"
            )


def run_cycle(force_refresh: bool = False) -> Dict[str, Any]:
    C.ensure_dirs()
    state = load_state()
    state["last_heartbeat"] = C.utc_iso()
    C.atomic_write_json(STATE_PATH, state)
    hl_univ = C.fetch_hl_universe()
    refresh_defillama_schedules(state, hl_univ, force=force_refresh)
    step_portfolios(state, hl_univ)
    export_active_windows(state)
    state["last_heartbeat"] = C.utc_iso()
    C.atomic_write_json(STATE_PATH, state)
    return state


def print_status() -> None:
    if not STATE_PATH.exists():
        print("hl_unlock_paper: no state file yet")
        return
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        s = json.load(f)
    print(f"Heartbeat: {s.get('last_heartbeat')} | Last DL refresh: {s.get('last_dl_refresh_iso')}")
    print(f"Spec SHA256: {s.get('spec_sha256')} | Matched active HL coins: {s.get('matched_active_hl_coins')}")
    print(f"Schedule SHA256: {s.get('last_schedule_sha256')} | Diffs detected: {s.get('schedule_diffs_detected')}")
    for p_name, port in (s.get("portfolios") or {}).items():
        print(
            f"  Portfolio {p_name}: eq=USD {port['equity_usd']:.2f} (pilot=USD {port['pilot_equity_usd']:.2f}), "
            f"open={len(port['open_positions'])}, closed={port['closed_trades']}, wins={port['wins']}"
        )
    upcoming = s.get("upcoming_events") or []
    print(f"Upcoming cliff unlocks >=3% (next 90d, total={len(upcoming)}):")
    for e in upcoming[:15]:
        print(
            f"  {e['event_date']} (enter {e['entry_date']}) {e['hl_coin']:8s} "
            f"pct={e['pct_unlocked']:6.2f}% [{e['tier']}] slug={e['slug']}"
        )


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd in ("status", "--status"):
        print_status()
        return
    if cmd in ("once", "--once"):
        force = "--force-refresh" in sys.argv[2:]
        run_cycle(force_refresh=force)
        print_status()
        return
    if cmd == "start":
        signal.signal(signal.SIGTERM, _handle_sig)
        signal.signal(signal.SIGINT, _handle_sig)
        log("Starting hl_unlock_paper daemon (zero-capital read-only logger).")
        last_cycle_wall = 0.0
        last_cycle_day = None
        while not _STOP:
            now_wall = time.time()
            today_day = C.utc_now().date().isoformat()
            wall_jump = (last_cycle_wall > 0.0) and ((now_wall - last_cycle_wall) >= LOOP_SLEEP_SEC)
            day_changed = (last_cycle_day is not None) and (today_day != last_cycle_day)
            if last_cycle_wall == 0.0 or wall_jump or day_changed:
                if day_changed:
                    log(f"UTC day rollover detected ({last_cycle_day} -> {today_day}); running cycle immediately.")
                try:
                    run_cycle(force_refresh=False)
                    last_cycle_wall = time.time()
                    last_cycle_day = C.utc_now().date().isoformat()
                except Exception as e:
                    log(f"ERROR in cycle: {e!r}")
                    last_cycle_wall = time.time()
            # Sleep in 1s ticks; detect box suspend/resume wall-clock jump >30s and update heartbeat every 60s
            prev_tick = time.time()
            for tick in range(HEARTBEAT_SEC):
                if _STOP:
                    break
                time.sleep(1)
                cur_tick = time.time()
                if (cur_tick - prev_tick) > 30.0:
                    log(f"Box resume / clock jump detected (+{cur_tick - prev_tick:.1f}s); waking cycle check.")
                    last_cycle_wall = 0.0
                    break
                prev_tick = cur_tick
            if not _STOP and last_cycle_wall > 0.0:
                try:
                    st = load_state()
                    st["last_heartbeat"] = C.utc_iso()
                    C.atomic_write_json(STATE_PATH, st)
                except Exception as e:
                    log(f"ERROR updating heartbeat: {e!r}")
        log("Stopped cleanly.")
        return
    print("Usage: hl_unlock_paper.py {start|once|status}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
