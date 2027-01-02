#!/usr/bin/env python3
"""Read-only forward paper logger for HIP-4 cross-deployer binary basis.

Frozen spec: research/2027-01-02-hip4-cross-venue-review/HIP4_SPEC.md
No orders, signatures, wallet access, or funds. Public Hyperliquid mainnet /info only.

Usage:
  hip4_basis_paper.py once     # one metadata/book scan + settlement pass
  hip4_basis_paper.py start    # blocking read-only logger loop (~3.5s cadence)
  hip4_basis_paper.py status   # state/log summary
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import re
import signal
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "research" / "2027-01-02-hip4-cross-venue-review" / "HIP4_SPEC.md"
DEFAULT_LOG_DIR = REPO_ROOT / "logs" / "paper" / "hip4_basis"

HL_INFO_URL = "https://api.hyperliquid.xyz/info"
USER_AGENT = "polyclaude-hip4-basis-paper/1.0"

MAX_ENTRY_USD = 50.0
MAX_AGGREGATE_USD = 150.0
TARGET_META_INTERVAL_MS = 60_000
MIN_CYCLE_MS = 3_000
BOOK_BUDGET_WEIGHT_PER_MIN = 1_040  # leaves room for meta + settlement/direct calls under 1200/min IP budget
SETTLE_RETRY_MS = 300_000
SETTLE_INITIAL_DELAY_MS = 15_000
PRICE_TOL = 1e-9
TOP_LEVELS_LOG = 5
CONSERVATIVE_SETTLE_FEE_RATE = 0.0014  # 0.07% base * (1 + max(1,1)) = 0.14% of payout
BASE_OUTCOME_FEE_RATE = 0.0007


# --------------------------------------------------------------------------------------
# Utilities
# --------------------------------------------------------------------------------------
def utc_iso(ms: Optional[int] = None) -> str:
    if ms is None:
        return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt.datetime.fromtimestamp(ms / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
            json.dump(data, f, indent=2, sort_keys=True, default=str)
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


def log(msg: str) -> None:
    print(f"[{utc_iso()}] [hip4_basis_paper] {msg}", flush=True)


def make_paths(log_dir: Path) -> Dict[str, Path]:
    log_dir = Path(log_dir)
    return {
        "dir": log_dir,
        "raw_dir": log_dir / "raw",
        "state": log_dir / "state.json",
        "lock": log_dir / "logger.lock",
        "scans": log_dir / "scans.jsonl",
        "snapshots": log_dir / "snapshots.jsonl",
        "signals": log_dir / "signals.jsonl",
        "positions": log_dir / "positions.jsonl",
        "settlements": log_dir / "settlements.jsonl",
        "windows": log_dir / "windows.jsonl",
        "events": log_dir / "events.jsonl",
        "outcome_meta": log_dir / "outcomeMeta_latest.json",
        "meta_events": log_dir / "meta_refresh.jsonl",
    }


# --------------------------------------------------------------------------------------
# Pure parsing / math helpers
# --------------------------------------------------------------------------------------
def parse_expiry_ms(expiry: str) -> int:
    d = dt.datetime.strptime(expiry, "%Y%m%d-%H%M").replace(tzinfo=dt.timezone.utc)
    return int(d.timestamp() * 1000)


def parse_binary_perp_outcome(o: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Parse one outcomeMeta row into a strict crypto-perp 60s binaryPrice descriptor."""
    if not isinstance(o, dict):
        return None
    if o.get("name") != "template:binaryPrice":
        return None
    if o.get("quoteToken") != "USDC":
        return None
    d = str(o.get("description") or "")
    m_perp = re.search(r"(?:^|\|)perp:([^|]+)", d)
    m_sec = re.search(r"(?:^|\|)seconds:(\d+)", d)
    m_thr = re.search(r"(?:^|\|)threshold:([0-9]+(?:\.[0-9]+)?)", d)
    m_time = re.search(r"(?:^|\|)time:(\d{8}-\d{4})(?:\||$)", d)
    if not (m_perp and m_sec and m_thr and m_time):
        return None
    asset = m_perp.group(1)
    seconds = int(m_sec.group(1))
    threshold = float(m_thr.group(1))
    expiry = m_time.group(1)
    # Crypto perps only: plain ticker, no HIP-3/equity/commodity colon namespaces.
    if not re.fullmatch(r"[A-Za-z0-9]+", asset):
        return None
    if seconds != 60:
        return None
    try:
        expiry_ms = parse_expiry_ms(expiry)
    except Exception:
        return None
    side_specs = o.get("sideSpecs")
    if not isinstance(side_specs, list) or len(side_specs) != 2:
        return None
    venue = o.get("venue")
    if not venue:
        return None
    outcome_id = o.get("outcome")
    if not isinstance(outcome_id, int):
        return None
    scale_raw = o.get("deployerFeeScale")
    scale_known = False
    scale_val: Optional[float] = None
    if scale_raw is not None:
        try:
            scale_val = float(scale_raw)
            scale_known = math.isfinite(scale_val) and scale_val >= 0
        except Exception:
            scale_known = False
            scale_val = None
    return {
        "asset": asset,
        "seconds": seconds,
        "threshold": threshold,
        "expiry": expiry,
        "expiry_ms": expiry_ms,
        "description": d,
        "outcome": outcome_id,
        "venue": str(venue),
        "name": o.get("name"),
        "quoteToken": o.get("quoteToken"),
        "sideSpecs": side_specs,
        "fee_scale_raw": scale_raw,
        "fee_scale_known": scale_known,
        "fee_scale": scale_val,
    }


def discover_pairs(outcome_meta: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    outcomes = outcome_meta.get("outcomes") if isinstance(outcome_meta, dict) else None
    if not isinstance(outcomes, list):
        return [], {"error": "missing_outcomes"}
    groups: Dict[Tuple[str, int, str, float], List[Dict[str, Any]]] = {}
    skipped: Dict[str, int] = {}
    for o in outcomes:
        if not isinstance(o, dict):
            skipped["non_dict"] = skipped.get("non_dict", 0) + 1
            continue
        name = o.get("name")
        if name != "template:binaryPrice":
            skipped[f"name:{name}"] = skipped.get(f"name:{name}", 0) + 1
            continue
        parsed = parse_binary_perp_outcome(o)
        if parsed is None:
            skipped["invalid_binaryPrice"] = skipped.get("invalid_binaryPrice", 0) + 1
            continue
        key = (parsed["asset"], parsed["seconds"], parsed["expiry"], parsed["threshold"])
        groups.setdefault(key, []).append(parsed)
    pairs: List[Dict[str, Any]] = []
    inconsistent_groups = 0
    for key, rows in sorted(groups.items(), key=lambda kv: str(kv[0])):
        venues = [r["venue"] for r in rows]
        if len(set(venues)) != len(venues):
            # Duplicate venue in one strict group is a metadata inconsistency; skip it.
            inconsistent_groups += 1
            continue
        if len(rows) < 2:
            continue
        rows_sorted = sorted(rows, key=lambda r: r["venue"])
        for i in range(len(rows_sorted)):
            for j in range(i + 1, len(rows_sorted)):
                a, b = rows_sorted[i], rows_sorted[j]
                if a["venue"] == b["venue"]:
                    continue
                pair_id = (
                    f"{key[0]}|{key[2]}|{key[3]:g}|"
                    f"{a['venue']}-{b['venue']}|{a['outcome']}-{b['outcome']}"
                )
                pairs.append(
                    {
                        "pair_id": pair_id,
                        "key": {
                            "asset": key[0],
                            "seconds": key[1],
                            "expiry": key[2],
                            "expiry_ms": rows[0]["expiry_ms"],
                            "threshold": key[3],
                        },
                        "venue_pair": f"{a['venue']}-{b['venue']}",
                        "a": a,
                        "b": b,
                    }
                )
    meta_summary = {
        "outcomes_total": len(outcomes),
        "eligible_single_outcomes": sum(len(v) for v in groups.values()),
        "strict_groups": len(groups),
        "pairs": len(pairs),
        "inconsistent_groups": inconsistent_groups,
        "skipped_counts": skipped,
        "global_feeScale": outcome_meta.get("feeScale") if isinstance(outcome_meta, dict) else None,
    }
    return pairs, meta_summary


def parse_hl_book(raw: Any, local_recv_ms: int) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        return {"ok": False, "error": "missing_or_null_book", "local_recv_ms": local_recv_ms}
    levels = raw.get("levels")
    if not isinstance(levels, list) or len(levels) != 2:
        return {"ok": False, "error": "bad_levels", "local_recv_ms": local_recv_ms}
    bids_raw, asks_raw = levels[0], levels[1]
    if not isinstance(bids_raw, list) or not isinstance(asks_raw, list):
        return {"ok": False, "error": "bad_levels", "local_recv_ms": local_recv_ms}
    bids: List[Dict[str, Any]] = []
    asks: List[Dict[str, Any]] = []
    for row in bids_raw[:TOP_LEVELS_LOG]:
        try:
            bids.append({"px": float(row["px"]), "sz": float(row["sz"]), "n": row.get("n")})
        except Exception:
            pass
    for row in asks_raw[:TOP_LEVELS_LOG]:
        try:
            asks.append({"px": float(row["px"]), "sz": float(row["sz"]), "n": row.get("n")})
        except Exception:
            pass
    bids.sort(key=lambda x: x["px"], reverse=True)
    asks.sort(key=lambda x: x["px"])
    if not bids or not asks:
        return {"ok": False, "error": "empty_side", "time": raw.get("time"), "local_recv_ms": local_recv_ms}
    try:
        t = int(raw.get("time"))
    except Exception:
        t = None
    if t is None:
        return {"ok": False, "error": "missing_exchange_time", "local_recv_ms": local_recv_ms}
    return {
        "ok": True,
        "time": t,
        "local_recv_ms": local_recv_ms,
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["px"],
        "best_ask": asks[0]["px"],
        "top_bid": bids[0],
        "top_ask": asks[0],
    }


def outcome_coin(outcome_id: int, side: int = 0) -> str:
    return f"#{10 * int(outcome_id) + int(side)}"


def fee_metadata_for_leg(leg: Dict[str, Any]) -> Dict[str, Any]:
    known = bool(leg.get("fee_scale_known"))
    scale = leg.get("fee_scale")
    clean = known and scale is not None and math.isfinite(float(scale)) and 0.0 <= float(scale) <= 1.0
    reasons: List[str] = []
    if not known or scale is None:
        reasons.append("fee_scale_missing")
    elif float(scale) > 1.0:
        reasons.append(f"fee_scale_gt_1:{scale}")
    if known and scale is not None and float(scale) > 1.0:
        computed_rate = BASE_OUTCOME_FEE_RATE * (float(scale) + max(float(scale), 1.0))
        fee_rate = max(CONSERVATIVE_SETTLE_FEE_RATE, computed_rate)
    else:
        fee_rate = CONSERVATIVE_SETTLE_FEE_RATE
    return {
        "fee_scale_known": known,
        "fee_scale_raw": leg.get("fee_scale_raw"),
        "fee_scale": scale,
        "fee_metadata_clean": clean,
        "fee_unclean_reasons": reasons,
        "settlement_fee_rate_used": fee_rate,
        "settlement_fee_rule": "conservative 0.14% winning payout (base 0.07% x (scale+max(scale,1)) at scale=1) until authenticated userFees/preview",
    }


def quote_orientation(
    pair: Dict[str, Any],
    orientation: str,
    books_by_coin: Dict[str, Dict[str, Any]],
    now_ms: int,
) -> Dict[str, Any]:
    """Evaluate one orientation using YES books (NO ask = 1 - YES bid, merged mirror)."""
    if orientation == "a_yes_b_no":
        yes_leg, no_leg = pair["a"], pair["b"]
    elif orientation == "b_yes_a_no":
        yes_leg, no_leg = pair["b"], pair["a"]
    else:
        raise ValueError(f"unknown orientation: {orientation}")
    key = pair["key"]
    base: Dict[str, Any] = {
        "key": key,
        "pair_id": pair["pair_id"],
        "venue_pair": pair["venue_pair"],
        "orientation": orientation,
        "position_key": f"{key['asset']}|{key['expiry']}|{key['threshold']:g}|{pair['venue_pair']}|{orientation}",
        "yes_venue": yes_leg["venue"],
        "no_venue": no_leg["venue"],
        "yes_outcome": yes_leg["outcome"],
        "no_outcome": no_leg["outcome"],
        "yes_description": yes_leg["description"],
        "no_description": no_leg["description"],
        "yes_coin": outcome_coin(yes_leg["outcome"], 0),
        "no_coin_yes_side": outcome_coin(no_leg["outcome"], 0),
        "direct_no_coin": outcome_coin(no_leg["outcome"], 1),
        "yes_leg": yes_leg,
        "no_leg": no_leg,
        "valid": False,
        "error": None,
        "is_candidate": False,
        "scan_ts_ms": now_ms,
    }
    b_yes = books_by_coin.get(base["yes_coin"]) or {}
    b_no_yes = books_by_coin.get(base["no_coin_yes_side"]) or {}
    if not b_yes.get("ok"):
        base["error"] = f"yes_book:{b_yes.get('error', 'missing')}"
        return base
    if not b_no_yes.get("ok"):
        base["error"] = f"no_book:{b_no_yes.get('error', 'missing')}"
        return base
    dt_ms = abs(int(b_yes["time"]) - int(b_no_yes["time"]))
    base["book_time_diff_ms"] = dt_ms
    base["yes_book_time"] = int(b_yes["time"])
    base["no_book_time"] = int(b_no_yes["time"])
    base["yes_book_top5"] = {"bids": b_yes["bids"], "asks": b_yes["asks"]}
    base["no_underlying_yes_book_top5"] = {"bids": b_no_yes["bids"], "asks": b_no_yes["asks"]}
    if dt_ms > 2000:
        base["error"] = "book_timestamp_skew_gt_2000ms"
        return base
    yes_ask_px = float(b_yes["top_ask"]["px"])
    yes_ask_sz = float(b_yes["top_ask"]["sz"])
    yes_bid_px = float(b_yes["top_bid"]["px"])
    no_bid_px = float(b_no_yes["top_bid"]["px"])
    no_bid_sz = float(b_no_yes["top_bid"]["sz"])
    no_ask_px = 1.0 - no_bid_px
    if yes_ask_px <= 0 or no_ask_px <= 0 or yes_ask_px >= 1 or no_ask_px >= 1:
        base["error"] = "bad_quote_prices"
        return base
    cost = yes_ask_px + no_ask_px
    min_depth = min(yes_ask_sz, no_bid_sz)
    shares = min(
        int(math.floor(yes_ask_sz + 1e-9)),
        int(math.floor(no_bid_sz + 1e-9)),
        int(math.floor(MAX_ENTRY_USD / cost + 1e-9)),
    )
    base.update(
        {
            "valid": True,
            "yes_ask": yes_ask_px,
            "yes_ask_size": yes_ask_sz,
            "yes_bid": yes_bid_px,
            "no_bid_underlying_yes": no_bid_px,
            "no_ask_mirror": no_ask_px,
            "no_ask_size_mirror": no_bid_sz,
            "cost_per_share_mirror": cost,
            "min_top_depth_shares": min_depth,
            "shares_at_50usd_mirror": max(0, shares),
            "is_candidate_mirror": bool(cost < 1.0 - PRICE_TOL and shares >= 1),
        }
    )
    return base


# --------------------------------------------------------------------------------------
# Read-only client
# --------------------------------------------------------------------------------------
class HLClient:
    def __init__(self, timeout: float = 15.0, retries: int = 4) -> None:
        self.timeout = timeout
        self.retries = retries
        self.http = httpx.Client(
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_connections=64, max_keepalive_connections=64),
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        )

    def post(self, payload: Dict[str, Any]) -> Any:
        last: Any = None
        for i in range(self.retries):
            try:
                r = self.http.post(HL_INFO_URL, json=payload)
                if r.status_code == 200:
                    return r.json()
                last = f"HTTP {r.status_code}: {r.text[:160]}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    raise RuntimeError(last)
            except RuntimeError:
                raise
            except Exception as e:
                last = repr(e)
            time.sleep(min(12.0, 0.5 * (2.0 ** i)))
        raise RuntimeError(f"HL info failed after {self.retries} tries: {last}")

    def outcome_meta(self) -> Dict[str, Any]:
        return self.post({"type": "outcomeMeta"})

    def l2_book(self, coin: str) -> Any:
        return self.post({"type": "l2Book", "coin": coin})

    def l2_books(self, coins: List[str], max_workers: int = 16) -> Dict[str, Any]:
        uniq = sorted(set(coins))
        out: Dict[str, Any] = {}
        if not uniq:
            return out
        with ThreadPoolExecutor(max_workers=min(max_workers, len(uniq))) as ex:
            futs = {ex.submit(self.l2_book, c): c for c in uniq}
            for fut, coin in futs.items():
                try:
                    out[coin] = fut.result()
                except Exception as e:
                    out[coin] = {"error": str(e)}
        return out

    def settled_outcome(self, outcome_id: int) -> Any:
        return self.post({"type": "settledOutcome", "outcome": int(outcome_id)})

    def close(self) -> None:
        self.http.close()


# --------------------------------------------------------------------------------------
# Engine
# --------------------------------------------------------------------------------------
class Engine:
    def __init__(
        self,
        client: HLClient,
        state: Dict[str, Any],
        log_dir: Path = DEFAULT_LOG_DIR,
        clock_ms: Optional[Any] = None,
        spec_sha: Optional[str] = None,
    ) -> None:
        self.c = client
        self.s = state
        self.paths = make_paths(Path(log_dir))
        self.paths["dir"].mkdir(parents=True, exist_ok=True)
        self.paths["raw_dir"].mkdir(parents=True, exist_ok=True)
        self.clock = clock_ms or (lambda: int(time.time() * 1000))
        self.spec_sha = spec_sha or (sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None)
        self._stop = False

    def _event(self, kind: str, **fields: Any) -> None:
        rec = {"ts": utc_iso(self.clock()), "type": kind}
        rec.update(fields)
        append_jsonl(self.paths["events"], rec)

    # ---- metadata / pairs -------------------------------------------------------------
    def refresh_meta(self, now_ms: int) -> Dict[str, Any]:
        try:
            meta = self.c.outcome_meta()
            if not isinstance(meta, dict):
                raise RuntimeError("outcomeMeta not a dict")
        except Exception as e:
            self.s["meta_last_error"] = f"{utc_iso(now_ms)}: {e}"
            self.s["meta_refresh_error_count"] = int(self.s.get("meta_refresh_error_count") or 0) + 1
            append_jsonl(
                self.paths["meta_events"],
                {"ts": utc_iso(now_ms), "ok": False, "error": str(e)},
            )
            self._event("meta_refresh_error", error=str(e))
            return {"ok": False, "error": str(e)}
        pairs, summary = discover_pairs(meta)
        sig = hashlib.sha256(
            json.dumps([p["pair_id"] for p in pairs], sort_keys=True).encode()
        ).hexdigest()
        changed = sig != self.s.get("pair_signature")
        self.s["pairs"] = pairs
        self.s["pair_signature"] = sig
        self.s["meta_summary"] = summary
        self.s["last_meta_refresh_ms"] = now_ms
        self.s["meta_refresh_count"] = int(self.s.get("meta_refresh_count") or 0) + 1
        self.s["meta_last_error"] = None
        meta_hash = hashlib.sha256(
            json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        if changed or not self.paths["outcome_meta"].exists() or (
            now_ms - int(self.s.get("last_meta_saved_ms") or 0) >= 600_000
        ):
            atomic_write_json(self.paths["outcome_meta"], meta)
            self.s["last_meta_saved_ms"] = now_ms
        append_jsonl(
            self.paths["meta_events"],
            {
                "ts": utc_iso(now_ms),
                "ok": True,
                "changed": changed,
                "pair_signature": sig,
                "meta_sha256": meta_hash,
                "summary": summary,
            },
        )
        if changed:
            self._event("pairs_changed", pair_signature=sig, summary=summary)
        return {"ok": True, "changed": changed, "summary": summary}

    def desired_cycle_ms(self) -> int:
        pairs = self.s.get("pairs") or []
        n_books = max(2, len(pairs) * 2)
        # each l2Book costs weight 2; stay under BOOK_BUDGET_WEIGHT_PER_MIN
        needed = math.ceil(n_books * 2 * 60_000 / BOOK_BUDGET_WEIGHT_PER_MIN)
        return max(MIN_CYCLE_MS, needed)

    # ---- windows ----------------------------------------------------------------------
    def _update_windows(self, current_candidates: Dict[str, Dict[str, Any]], now_ms: int) -> Dict[str, Any]:
        active = self.s.setdefault("active_windows", {})
        opened = 0
        closed = 0
        updated = 0
        for key, q in current_candidates.items():
            w = active.get(key)
            if w is None:
                w = {
                    "position_key": key,
                    "pair_id": q["pair_id"],
                    "key": q["key"],
                    "venue_pair": q["venue_pair"],
                    "orientation": q["orientation"],
                    "first_seen_ms": now_ms,
                    "first_seen_iso": utc_iso(now_ms),
                    "last_seen_ms": now_ms,
                    "last_seen_iso": utc_iso(now_ms),
                    "snapshots": 0,
                    "min_cost": q["cost_per_share_mirror"],
                    "max_cost": q["cost_per_share_mirror"],
                    "min_depth": q["min_top_depth_shares"],
                    "max_depth": q["min_top_depth_shares"],
                    "entered": False,
                }
                active[key] = w
                opened += 1
                append_jsonl(
                    self.paths["windows"],
                    {"ts": utc_iso(now_ms), "type": "window_open", **w},
                )
            w["last_seen_ms"] = now_ms
            w["last_seen_iso"] = utc_iso(now_ms)
            w["snapshots"] += 1
            w["min_cost"] = min(float(w["min_cost"]), float(q["cost_per_share_mirror"]))
            w["max_cost"] = max(float(w["max_cost"]), float(q["cost_per_share_mirror"]))
            w["min_depth"] = min(float(w["min_depth"]), float(q["min_top_depth_shares"]))
            w["max_depth"] = max(float(w["max_depth"]), float(q["min_top_depth_shares"]))
            w["last_cost"] = q["cost_per_share_mirror"]
            w["last_depth"] = q["min_top_depth_shares"]
            updated += 1
        # Close windows no longer below 1 / no longer valid.
        for key in list(active.keys()):
            if key not in current_candidates:
                w = active.pop(key)
                duration_s = max(0.0, (int(w["last_seen_ms"]) - int(w["first_seen_ms"])) / 1000.0)
                rec = {
                    "ts": utc_iso(now_ms),
                    "type": "window_close",
                    **w,
                    "duration_sec": duration_s,
                    "close_ts_ms": now_ms,
                    "close_ts_iso": utc_iso(now_ms),
                }
                append_jsonl(self.paths["windows"], rec)
                closed += 1
        return {"opened": opened, "closed": closed, "updated": updated, "active": len(active)}

    # ---- candidate / entry ------------------------------------------------------------
    def _consume_key(self, key: str, status: str, now_ms: int, extra: Optional[Dict[str, Any]] = None) -> None:
        rec = {"ts": utc_iso(now_ms), "status": status}
        if extra:
            rec.update(extra)
        self.s.setdefault("consumed_keys", {})[key] = rec

    def _handle_candidate(
        self,
        q: Dict[str, Any],
        now_ms: int,
        raw_books: Dict[str, Any],
    ) -> Dict[str, Any]:
        key = q["position_key"]
        if key in (self.s.get("consumed_keys") or {}):
            return {"action": "already_consumed", "position_key": key}
        # Direct side-1 NO book confirmation before paper entry.
        direct_coin = q["direct_no_coin"]
        local_recv_ms = self.clock()
        try:
            direct_raw = self.c.l2_book(direct_coin)
        except Exception as e:
            rec = {
                "ts": utc_iso(now_ms),
                "type": "candidate_rejected",
                "position_key": key,
                "reason": "direct_no_book_fetch_error",
                "error": str(e),
            }
            append_jsonl(self.paths["signals"], rec)
            return {"action": "rejected", "reason": rec["reason"]}
        direct_book = parse_hl_book(direct_raw, local_recv_ms)
        if not direct_book.get("ok"):
            rec = {
                "ts": utc_iso(now_ms),
                "type": "candidate_rejected",
                "position_key": key,
                "reason": f"direct_no_book:{direct_book.get('error')}",
            }
            append_jsonl(self.paths["signals"], rec)
            return {"action": "rejected", "reason": rec["reason"]}
        yes_book_time = int(q["yes_book_time"])
        direct_no_time = int(direct_book["time"])
        direct_dt_ms = abs(yes_book_time - direct_no_time)
        if direct_dt_ms > 2000:
            rec = {
                "ts": utc_iso(now_ms),
                "type": "candidate_rejected",
                "position_key": key,
                "reason": "direct_no_book_timestamp_skew_gt_2000ms",
                "direct_time_diff_ms": direct_dt_ms,
            }
            append_jsonl(self.paths["signals"], rec)
            return {"action": "rejected", "reason": rec["reason"]}
        yes_ask_px = float(q["yes_ask"])
        yes_ask_sz = float(q["yes_ask_size"])
        no_ask_px = float(direct_book["top_ask"]["px"])
        no_ask_sz = float(direct_book["top_ask"]["sz"])
        cost = yes_ask_px + no_ask_px
        shares = min(
            int(math.floor(yes_ask_sz + 1e-9)),
            int(math.floor(no_ask_sz + 1e-9)),
            int(math.floor(MAX_ENTRY_USD / cost + 1e-9)) if cost > 0 else 0,
        )
        candidate_rec: Dict[str, Any] = {
            "ts": utc_iso(now_ms),
            "type": "candidate",
            "position_key": key,
            "pair_id": q["pair_id"],
            "key": q["key"],
            "venue_pair": q["venue_pair"],
            "orientation": q["orientation"],
            "yes_venue": q["yes_venue"],
            "yes_outcome": q["yes_outcome"],
            "no_venue": q["no_venue"],
            "no_outcome": q["no_outcome"],
            "yes_ask": yes_ask_px,
            "yes_ask_size": yes_ask_sz,
            "no_ask_direct": no_ask_px,
            "no_ask_size_direct": no_ask_sz,
            "no_ask_mirror": q.get("no_ask_mirror"),
            "cost_per_share": cost,
            "min_top_depth": min(yes_ask_sz, no_ask_sz),
            "shares": shares,
            "entry_cost_usd": shares * cost if shares > 0 else 0.0,
            "book_time_diff_ms": q.get("book_time_diff_ms"),
            "direct_no_time_diff_ms": direct_dt_ms,
            "yes_book_time": q.get("yes_book_time"),
            "direct_no_book_time": direct_no_time,
            "yes_book_top5": q.get("yes_book_top5"),
            "direct_no_book_top5": {"bids": direct_book["bids"], "asks": direct_book["asks"]},
        }
        if cost >= 1.0 - PRICE_TOL or shares < 1:
            candidate_rec["action"] = "rejected"
            candidate_rec["reason"] = "direct_cost_not_below_1" if cost >= 1.0 - PRICE_TOL else "depth_below_1_share"
            append_jsonl(self.paths["signals"], candidate_rec)
            return {"action": "rejected", "reason": candidate_rec["reason"]}
        # Save raw books reference for executable candidates.
        raw_name = f"signal_{q['key']['asset']}_{q['key']['expiry']}_{str(q['key']['threshold']).replace('.', 'p')}_{q['venue_pair']}_{q['orientation']}_{now_ms}.json"
        raw_path = self.paths["raw_dir"] / raw_name
        atomic_write_json(
            raw_path,
            {
                "ts": utc_iso(now_ms),
                "position_key": key,
                "pair_id": q["pair_id"],
                "quote": {k: v for k, v in q.items() if k not in ("yes_leg", "no_leg")},
                "yes_raw": raw_books.get(q["yes_coin"]),
                "no_underlying_yes_raw": raw_books.get(q["no_coin_yes_side"]),
                "direct_no_raw": direct_raw,
            },
        )
        candidate_rec["raw_response_file"] = str(raw_path.relative_to(REPO_ROOT)) if raw_path.is_relative_to(REPO_ROOT) else str(raw_path)
        candidate_rec["direct_confirmation"] = True

        fee_yes = fee_metadata_for_leg(q["yes_leg"])
        fee_no = fee_metadata_for_leg(q["no_leg"])
        unclean_reasons: List[str] = []
        if not fee_yes["fee_metadata_clean"]:
            unclean_reasons.extend([f"yes_leg:{r}" for r in fee_yes["fee_unclean_reasons"]])
        if not fee_no["fee_metadata_clean"]:
            unclean_reasons.extend([f"no_leg:{r}" for r in fee_no["fee_unclean_reasons"]])
        fee_clean = len(unclean_reasons) == 0
        if not fee_clean:
            # Still log the executable paper candidate and continue with conservative deduction.
            pass
        entry_cost = shares * cost
        open_positions = self.s.setdefault("positions", {})
        agg_open = sum(float(p.get("entry_cost_usd") or 0.0) for p in open_positions.values())
        candidate_rec["fee_metadata_clean"] = fee_clean
        candidate_rec["fee_unclean_reasons"] = unclean_reasons
        candidate_rec["fee_yes"] = fee_yes
        candidate_rec["fee_no"] = fee_no
        if agg_open + entry_cost > MAX_AGGREGATE_USD + 1e-9:
            candidate_rec["action"] = "skipped"
            candidate_rec["reason"] = "aggregate_cap_150usd"
            candidate_rec["aggregate_open_usd"] = agg_open
            append_jsonl(self.paths["signals"], candidate_rec)
            self._consume_key(key, "skipped_aggregate_cap", now_ms, {"entry_cost_usd": entry_cost})
            return {"action": "skipped", "reason": candidate_rec["reason"]}
        expiry_ms = int(q["key"]["expiry_ms"])
        position = {
            "position_id": f"{key}@{now_ms}",
            "status": "open",
            "position_key": key,
            "pair_id": q["pair_id"],
            "asset": q["key"]["asset"],
            "threshold": q["key"]["threshold"],
            "expiry": q["key"]["expiry"],
            "expiry_ms": expiry_ms,
            "venue_pair": q["venue_pair"],
            "orientation": q["orientation"],
            "yes_venue": q["yes_venue"],
            "yes_outcome": q["yes_outcome"],
            "yes_description": q["yes_description"],
            "no_venue": q["no_venue"],
            "no_outcome": q["no_outcome"],
            "no_description": q["no_description"],
            "shares": shares,
            "cost_per_share": cost,
            "entry_cost_usd": entry_cost,
            "yes_ask": yes_ask_px,
            "yes_ask_size": yes_ask_sz,
            "no_ask_direct": no_ask_px,
            "no_ask_size_direct": no_ask_sz,
            "no_ask_mirror_at_scan": q.get("no_ask_mirror"),
            "min_top_depth_shares": min(yes_ask_sz, no_ask_sz),
            "book_time_diff_ms": q.get("book_time_diff_ms"),
            "direct_no_time_diff_ms": direct_dt_ms,
            "entry_ts_ms": now_ms,
            "entry_ts_iso": utc_iso(now_ms),
            "raw_response_file": candidate_rec.get("raw_response_file"),
            "fee_metadata_clean": fee_clean,
            "fee_unclean_reasons": unclean_reasons,
            "fee_yes": fee_yes,
            "fee_no": fee_no,
            "opening_fee_usd": 0.0,
            "settlement_fee_rate_used": {
                "yes_leg": fee_yes["settlement_fee_rate_used"],
                "no_leg": fee_no["settlement_fee_rate_used"],
            },
            "settle_next_check_ms": expiry_ms + SETTLE_INITIAL_DELAY_MS,
            "settle_attempts": 0,
        }
        open_positions[key] = position
        candidate_rec["action"] = "entered"
        candidate_rec["position_id"] = position["position_id"]
        append_jsonl(self.paths["signals"], candidate_rec)
        append_jsonl(self.paths["positions"], position)
        self._consume_key(key, "entered", now_ms, {"position_id": position["position_id"], "entry_cost_usd": entry_cost})
        self._event(
            "paper_entry",
            position_id=position["position_id"],
            position_key=key,
            shares=shares,
            cost_per_share=cost,
            entry_cost_usd=entry_cost,
            fee_metadata_clean=fee_clean,
            unclean_reasons=unclean_reasons,
        )
        return {"action": "entered", "position_id": position["position_id"]}

    # ---- settlement -------------------------------------------------------------------
    def _settle_position(self, key: str, pos: Dict[str, Any], now_ms: int) -> Dict[str, Any]:
        yes_id = int(pos["yes_outcome"])
        no_id = int(pos["no_outcome"])
        try:
            yes_resp = self.c.settled_outcome(yes_id)
            no_resp = self.c.settled_outcome(no_id)
        except Exception as e:
            pos["settle_attempts"] = int(pos.get("settle_attempts") or 0) + 1
            pos["settle_next_check_ms"] = now_ms + SETTLE_RETRY_MS
            append_jsonl(
                self.paths["events"],
                {"ts": utc_iso(now_ms), "type": "settlement_error", "position_key": key, "error": str(e)},
            )
            return {"status": "error"}
        if not isinstance(yes_resp, dict) or not isinstance(no_resp, dict):
            pos["settle_attempts"] = int(pos.get("settle_attempts") or 0) + 1
            pos["settle_next_check_ms"] = now_ms + SETTLE_RETRY_MS
            append_jsonl(
                self.paths["events"],
                {
                    "ts": utc_iso(now_ms),
                    "type": "settlement_pending",
                    "position_key": key,
                    "yes_settled": isinstance(yes_resp, dict),
                    "no_settled": isinstance(no_resp, dict),
                },
            )
            return {"status": "pending"}
        try:
            f_yes = float(yes_resp["settleFraction"])
            f_no = float(no_resp["settleFraction"])
        except Exception as e:
            pos["settle_attempts"] = int(pos.get("settle_attempts") or 0) + 1
            pos["settle_next_check_ms"] = now_ms + SETTLE_RETRY_MS
            append_jsonl(
                self.paths["events"],
                {
                    "ts": utc_iso(now_ms),
                    "type": "settlement_parse_error",
                    "position_key": key,
                    "error": str(e),
                },
            )
            return {"status": "parse_error"}
        shares = float(pos["shares"])
        payout_yes = shares * f_yes
        payout_no = shares * (1.0 - f_no)
        total_payout = payout_yes + payout_no
        fee_rate_yes = float(pos["fee_yes"]["settlement_fee_rate_used"])
        fee_rate_no = float(pos["fee_no"]["settlement_fee_rate_used"])
        fee_yes = payout_yes * fee_rate_yes
        fee_no = payout_no * fee_rate_no
        total_fee = fee_yes + fee_no
        entry_cost = float(pos["entry_cost_usd"])
        net_usd = total_payout - entry_cost - total_fee
        net_bp = net_usd / entry_cost * 10_000.0 if entry_cost > 0 else None
        mismatch = abs(f_yes - f_no) > 1e-9
        settled = dict(pos)
        settled.update(
            {
                "type": "settlement",
                "status": "settled",
                "settled_ts_ms": now_ms,
                "settled_ts_iso": utc_iso(now_ms),
                "settle_yes_a": f_yes,
                "settle_no_b_underlying_yes": f_no,
                "yes_leg_settle_fraction": f_yes,
                "no_leg_settle_fraction": 1.0 - f_no,
                "payout_yes_usd": payout_yes,
                "payout_no_usd": payout_no,
                "total_payout_usd": total_payout,
                "settlement_fee_yes_usd": fee_yes,
                "settlement_fee_no_usd": fee_no,
                "settlement_fee_total_usd": total_fee,
                "opening_fee_usd": 0.0,
                "net_usd": net_usd,
                "net_bp": net_bp,
                "mismatch": mismatch,
                "mismatch_detail": {
                    "settle_yes_venue": f_yes,
                    "settle_no_venue_underlying_yes": f_no,
                    "both_win": f_yes > 0.5 and f_no > 0.5,
                    "both_lose": f_yes < 0.5 and f_no < 0.5,
                    "signed_mismatch_vs_1usd_par": total_payout - shares,
                },
                "clean_signal": bool(pos.get("fee_metadata_clean")),
                "yes_settlement_raw": yes_resp,
                "no_settlement_raw": no_resp,
            }
        )
        append_jsonl(self.paths["settlements"], settled)
        append_jsonl(
            self.paths["signals"],
            {
                "ts": utc_iso(now_ms),
                "type": "settlement",
                "position_key": key,
                "position_id": pos["position_id"],
                "mismatch": mismatch,
                "total_payout_usd": total_payout,
                "total_fee_usd": total_fee,
                "net_usd": net_usd,
                "net_bp": net_bp,
                "clean_signal": settled["clean_signal"],
            },
        )
        self.s.setdefault("positions", {}).pop(key, None)
        self.s["closed_count"] = int(self.s.get("closed_count") or 0) + 1
        self._event(
            "paper_settlement",
            position_key=key,
            net_usd=net_usd,
            net_bp=net_bp,
            mismatch=mismatch,
            clean_signal=settled["clean_signal"],
        )
        return {"status": "settled", "net_usd": net_usd, "net_bp": net_bp, "mismatch": mismatch}

    def process_settlements(self, now_ms: int) -> Dict[str, Any]:
        positions = self.s.setdefault("positions", {})
        due = [
            (k, p)
            for k, p in positions.items()
            if now_ms >= int(p["expiry_ms"]) and now_ms >= int(p.get("settle_next_check_ms") or 0)
        ]
        results = []
        for key, pos in due:
            res = self._settle_position(key, pos, now_ms)
            results.append({"position_key": key, **res})
        return {"checked": len(due), "results": results, "open": len(positions)}

    # ---- scan cycle -------------------------------------------------------------------
    def scan_once(self, force_meta: bool = False) -> Dict[str, Any]:
        now_ms = int(self.clock())
        last_meta = self.s.get("last_meta_refresh_ms")
        if force_meta or last_meta is None or now_ms - int(last_meta) >= TARGET_META_INTERVAL_MS or not self.s.get("pairs"):
            meta_res = self.refresh_meta(now_ms)
        else:
            meta_res = {"ok": True, "cached": True}
        pairs = self.s.get("pairs") or []
        # Pre-fetch books for every outcome YES side (mirrored book property), rate-budgeted cadence.
        coins = []
        for p in pairs:
            coins.append(outcome_coin(p["a"]["outcome"], 0))
            coins.append(outcome_coin(p["b"]["outcome"], 0))
        local_recv_ms = self.clock()
        raw_books = self.c.l2_books(coins) if coins else {}
        books_by_coin = {c: parse_hl_book(raw, local_recv_ms) for c, raw in raw_books.items()}
        quotes: List[Dict[str, Any]] = []
        current_candidates: Dict[str, Dict[str, Any]] = {}
        for pair in pairs:
            for orientation in ("a_yes_b_no", "b_yes_a_no"):
                q = quote_orientation(pair, orientation, books_by_coin, now_ms)
                quotes.append(q)
                if q.get("is_candidate_mirror"):
                    key = q["position_key"]
                    current_candidates[key] = q
        # Handle candidate entries first (up to aggregate cap); windows track duration below 1.
        actions: List[Dict[str, Any]] = []
        for key, q in sorted(current_candidates.items()):
            if key in (self.s.get("consumed_keys") or {}):
                continue
            act = self._handle_candidate(q, now_ms, raw_books)
            actions.append({"position_key": key, **act})
            if act.get("action") == "entered":
                # mark active window entered flag
                if key in (self.s.get("active_windows") or {}):
                    self.s["active_windows"][key]["entered"] = True
        win_summary = self._update_windows(current_candidates, now_ms)
        for act in actions:
            if act.get("action") == "entered":
                w = (self.s.get("active_windows") or {}).get(act["position_key"])
                if w is not None:
                    w["entered"] = True
        settle_summary = self.process_settlements(now_ms)
        valid_quotes = [q for q in quotes if q.get("valid")]
        min_cost = min((q["cost_per_share_mirror"] for q in valid_quotes), default=None)
        near = sorted(valid_quotes, key=lambda q: q["cost_per_share_mirror"])[:8]
        scan_rec = {
            "ts": utc_iso(now_ms),
            "scan_ts_ms": now_ms,
            "pairs": len(pairs),
            "outcomes_fetched": len(coins),
            "valid_quotes": len(valid_quotes),
            "invalid_quotes": len(quotes) - len(valid_quotes),
            "min_cost": min_cost,
            "n_cost_lt_1": sum(1 for q in valid_quotes if q["cost_per_share_mirror"] < 1.0 - PRICE_TOL),
            "candidates": len(current_candidates),
            "actions": actions,
            "windows": win_summary,
            "settlements": settle_summary,
            "near": [
                {
                    "position_key": q["position_key"],
                    "cost": q["cost_per_share_mirror"],
                    "yes_venue": q["yes_venue"],
                    "no_venue": q["no_venue"],
                    "yes_ask": q["yes_ask"],
                    "no_ask_mirror": q["no_ask_mirror"],
                    "min_depth": q["min_top_depth_shares"],
                }
                for q in near
            ],
        }
        append_jsonl(self.paths["scans"], scan_rec)
        # Periodic full compact snapshots and near-cross snapshots.
        last_snap = int(self.s.get("last_snapshot_ms") or 0)
        if now_ms - last_snap >= 60_000 or current_candidates or (min_cost is not None and min_cost < 1.05):
            snap = {
                "ts": utc_iso(now_ms),
                "scan_ts_ms": now_ms,
                "quotes": [
                    {
                        "position_key": q["position_key"],
                        "valid": q.get("valid"),
                        "error": q.get("error"),
                        "cost": q.get("cost_per_share_mirror"),
                        "yes_ask": q.get("yes_ask"),
                        "yes_ask_size": q.get("yes_ask_size"),
                        "no_ask_mirror": q.get("no_ask_mirror"),
                        "no_ask_size_mirror": q.get("no_ask_size_mirror"),
                        "book_time_diff_ms": q.get("book_time_diff_ms"),
                        "shares_at_50usd": q.get("shares_at_50usd_mirror"),
                    }
                    for q in quotes
                ],
            }
            append_jsonl(self.paths["snapshots"], snap)
            self.s["last_snapshot_ms"] = now_ms
        self.s["scan_count"] = int(self.s.get("scan_count") or 0) + 1
        self.s["last_heartbeat"] = utc_iso(now_ms)
        self.s["last_heartbeat_ms"] = now_ms
        self.s["last_scan_summary"] = {
            "ts": scan_rec["ts"],
            "pairs": scan_rec["pairs"],
            "valid_quotes": scan_rec["valid_quotes"],
            "min_cost": min_cost,
            "candidates": len(current_candidates),
            "actions": actions,
            "open_positions": len(self.s.get("positions") or {}),
            "active_windows": len(self.s.get("active_windows") or {}),
            "settlements_checked": settle_summary.get("checked"),
        }
        return {"ts": utc_iso(now_ms), "meta": meta_res, "scan": scan_rec, "cycle_ms": self.desired_cycle_ms()}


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
        "scan_count": 0,
        "closed_count": 0,
        "last_meta_refresh_ms": None,
        "meta_refresh_count": 0,
        "meta_last_error": None,
        "meta_refresh_error_count": 0,
        "last_meta_saved_ms": None,
        "last_snapshot_ms": None,
        "pairs": [],
        "pair_signature": None,
        "meta_summary": {},
        "active_windows": {},
        "consumed_keys": {},
        "positions": {},
        "last_scan_summary": {},
    }


def load_state(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def print_status(paths: Dict[str, Path], state: Optional[Dict[str, Any]]) -> None:
    spec_sha = sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None
    print(f"spec: {SPEC_PATH.relative_to(REPO_ROOT)} sha256={spec_sha}")
    if not state:
        print(f"state: none ({paths['state']})")
        return
    print(f"state: {paths['state']}")
    print(f"spec_sha256_match={state.get('spec_sha256') == spec_sha}")
    print(
        f"created={state.get('created_at')} last_heartbeat={state.get('last_heartbeat')} "
        f"scans={state.get('scan_count')} pairs={len(state.get('pairs') or [])} "
        f"meta_refreshes={state.get('meta_refresh_count')} meta_error={state.get('meta_last_error')}"
    )
    summary = state.get("meta_summary") or {}
    print(
        f"meta: outcomes={summary.get('outcomes_total')} strict_groups={summary.get('strict_groups')} "
        f"pairs={summary.get('pairs')} global_feeScale={summary.get('global_feeScale')}"
    )
    print(
        f"active_windows={len(state.get('active_windows') or {})} "
        f"consumed_keys={len(state.get('consumed_keys') or {})} "
        f"open_positions={len(state.get('positions') or {})} closed_count={state.get('closed_count')}"
    )
    for key, pos in (state.get("positions") or {}).items():
        print(
            f"  open {key} shares={pos.get('shares')} cost/share={pos.get('cost_per_share')} "
            f"cost=${pos.get('entry_cost_usd'):.4f} expiry={pos.get('expiry')} "
            f"clean={pos.get('fee_metadata_clean')} reasons={pos.get('fee_unclean_reasons')}"
        )
    sp = paths["settlements"]
    if sp.exists():
        rows = []
        with open(sp, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
        if rows:
            nets = [float(r["net_bp"]) for r in rows if r.get("net_bp") is not None]
            clean = [r for r in rows if r.get("clean_signal")]
            clean_nets = [float(r["net_bp"]) for r in clean if r.get("net_bp") is not None]
            print(
                f"settlements n={len(rows)} mean_net_bp={statistics.mean(nets):+.2f} "
                f"median={statistics.median(nets):+.2f} mismatches={sum(1 for r in rows if r.get('mismatch'))} "
                f"clean_n={len(clean)}"
                + (f" clean_mean_bp={statistics.mean(clean_nets):+.2f}" if clean_nets else "")
            )


def run_once(paths: Dict[str, Path], force_meta: bool = False) -> int:
    paths["dir"].mkdir(parents=True, exist_ok=True)
    paths["raw_dir"].mkdir(parents=True, exist_ok=True)
    lock_f = open(paths["lock"], "a+")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("another hip4_basis_paper process holds the lock; skipping once")
        return 0
    client = HLClient()
    try:
        spec_sha = sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None
        now_ms = int(time.time() * 1000)
        state = load_state(paths["state"])
        if state is None:
            state = new_state(spec_sha, now_ms)
        elif spec_sha and state.get("spec_sha256") != spec_sha:
            log(f"SPEC HASH MISMATCH state={state.get('spec_sha256')} file={spec_sha}; refusing to run")
            return 3
        engine = Engine(client, state, log_dir=paths["dir"], spec_sha=spec_sha)
        res = engine.scan_once(force_meta=force_meta)
        atomic_write_json(paths["state"], state)
        sc = res["scan"]
        log(
            f"once ts={res['ts']} pairs={sc['pairs']} valid={sc['valid_quotes']} "
            f"min_cost={sc['min_cost']} candidates={sc['candidates']} actions={sc['actions']}"
        )
        return 0
    finally:
        client.close()
        try:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        finally:
            lock_f.close()


def run_start(paths: Dict[str, Path]) -> int:
    paths["dir"].mkdir(parents=True, exist_ok=True)
    paths["raw_dir"].mkdir(parents=True, exist_ok=True)
    lock_f = open(paths["lock"], "a+")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("another hip4_basis_paper process holds the lock; exiting start")
        return 0
    stop = {"flag": False}

    def _handle(signum: int, _frame: Any) -> None:
        stop["flag"] = True
        log(f"received signal {signum}; shutting down cleanly")

    signal.signal(signal.SIGTERM, _handle)
    signal.signal(signal.SIGINT, _handle)
    client = HLClient()
    spec_sha = sha256_file(SPEC_PATH) if SPEC_PATH.exists() else None
    now_ms = int(time.time() * 1000)
    state = load_state(paths["state"])
    if state is None:
        state = new_state(spec_sha, now_ms)
    elif spec_sha and state.get("spec_sha256") != spec_sha:
        log(f"SPEC HASH MISMATCH state={state.get('spec_sha256')} file={spec_sha}; refusing to start")
        client.close()
        return 3
    engine = Engine(client, state, log_dir=paths["dir"], spec_sha=spec_sha)
    log("starting read-only hip4 basis paper logger (no orders/wallet/signing)")
    last_save = 0.0
    try:
        while not stop["flag"]:
            t0 = time.time()
            cycle_ms = engine.desired_cycle_ms()
            try:
                res = engine.scan_once()
                cycle_ms = int(res.get("cycle_ms") or cycle_ms)
                now_wall = time.time()
                if now_wall - last_save >= 2.0 or res["scan"].get("actions") or res["scan"].get("settlements", {}).get("checked"):
                    atomic_write_json(paths["state"], state)
                    last_save = now_wall
                if res["scan"].get("actions") or res["scan"].get("settlements", {}).get("checked"):
                    log(
                        f"cycle ts={res['ts']} pairs={res['scan']['pairs']} "
                        f"min_cost={res['scan']['min_cost']} actions={res['scan']['actions']} "
                        f"settlements={res['scan']['settlements']}"
                    )
            except Exception as e:
                log(f"ERROR in loop: {e!r}")
                try:
                    atomic_write_json(paths["state"], state)
                except Exception:
                    pass
            elapsed_ms = (time.time() - t0) * 1000.0
            sleep_s = max(0.0, (cycle_ms - elapsed_ms) / 1000.0)
            while sleep_s > 0 and not stop["flag"]:
                time.sleep(min(0.25, sleep_s))
                sleep_s -= 0.25
    finally:
        try:
            atomic_write_json(paths["state"], state)
        except Exception:
            pass
        client.close()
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
    print("Usage: hip4_basis_paper.py {once|start|status}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
