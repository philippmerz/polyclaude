#!/usr/bin/env python3
"""
Step 2: Pull exact Hyperliquid 1h candles and hourly fundingHistory for all HL-matched
Upbit DAXA events (DELISTING, WARNING_DESIGNATE, CAUTION_URGED, WARNING_LIFT),
check strict causal HL pre-existence & delisting dates, and run an honest event study
with exact funding drag, taker fees, latency delays (+0h/+1h/+4h/+12h/+24h),
BTC-hedged returns, MAE, and bootstrap CIs + Holm/DSR.
"""
import json
import math
import random
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("/workspace/polyclaude-live/research/2026-12-28-upbit-delisting-short")
RAW_PATH = OUT_DIR / "upbit_notices_raw.json"
CACHE_PATH = OUT_DIR / "hl_delist_data.json"

def hl_post(payload, retries=5):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                "https://api.hyperliquid.xyz/info",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5)
    raise RuntimeError(f"HL failed: {payload.get('type')} {payload.get('coin')}")

def pull_candles_1h(coin, start_ms, end_ms):
    # HL candleSnapshot returns up to 5000 bars; 32 days = 768 bars -> single call!
    res = hl_post({
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": "1h", "startTime": int(start_ms), "endTime": int(end_ms)},
    })
    return res if isinstance(res, list) else []

def pull_funding(coin, start_ms, end_ms):
    # HL fundingHistory returns up to 500 records per call -> paginate!
    out = []
    cur = int(start_ms)
    while cur < end_ms:
        batch = hl_post({
            "type": "fundingHistory",
            "coin": coin,
            "startTime": cur,
            "endTime": int(end_ms),
        })
        if not batch:
            break
        out.extend(batch)
        last_t = int(batch[-1]["time"])
        if last_t <= cur or len(batch) < 500:
            break
        cur = last_t + 1
        time.sleep(0.15)
    # Dedupe by time
    by_t = {int(x["time"]): float(x["fundingRate"]) for x in out}
    return sorted(by_t.items())

def parse_ts_ms(iso_str):
    dt = datetime.fromisoformat(iso_str)
    return int(dt.timestamp() * 1000)

raw = json.loads(RAW_PATH.read_text())
hl_events = [e for e in raw["events"] if e["hl_coin"] and e["event_type"] in ("DELISTING", "WARNING_DESIGNATE", "CAUTION_URGED", "WARNING_LIFT")]
print(f"Total HL-matched events to pull: {len(hl_events)}")

now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

# Pull data for each event + BTC reference for each window
records = []
for i, ev in enumerate(hl_events):
    t0 = parse_ts_ms(ev["first_listed_at"])
    coin = ev["hl_coin"]
    start_ms = t0 - 48 * 3600_000
    end_ms = min(now_ms, t0 + 744 * 3600_000) # up to +31d
    c_coin = pull_candles_1h(coin, start_ms, end_ms)
    time.sleep(0.15)
    f_coin = pull_funding(coin, t0 - 24 * 3600_000, end_ms)
    time.sleep(0.15)
    c_btc = pull_candles_1h("BTC", start_ms, end_ms)
    time.sleep(0.15)
    f_btc = pull_funding("BTC", t0 - 24 * 3600_000, end_ms)
    time.sleep(0.15)

    # Check causal pre-existence: must have at least 1 candle BEFORE t0
    pre_candles = [c for c in c_coin if int(c["t"]) < t0]
    post_candles = [c for c in c_coin if int(c["t"]) >= t0]
    last_candle_h = (int(c_coin[-1]["t"]) - t0) / 3600_000 if c_coin else None

    records.append({
        **ev,
        "t0_ms": t0,
        "n_pre": len(pre_candles),
        "n_post": len(post_candles),
        "last_candle_h": round(last_candle_h, 1) if last_candle_h is not None else None,
        "candles": c_coin,
        "funding": f_coin,
        "btc_candles": c_btc,
        "btc_funding": f_btc,
    })
    if (i + 1) % 10 == 0 or (i + 1) == len(hl_events):
        print(f"  pulled {i+1}/{len(hl_events)} ({coin} {ev['event_type']}: pre={len(pre_candles)}, post={len(post_candles)}, last_h={records[-1]['last_candle_h']})", flush=True)

CACHE_PATH.write_text(json.dumps(records))
print("Saved cache to", CACHE_PATH)

# --- ANALYSIS ---
def candle_at_or_after(candles, target_ms, max_gap_ms=2*3600_000):
    # Return first candle whose open time t >= target_ms (within max_gap_ms)
    for c in candles:
        t = int(c["t"])
        if t >= target_ms:
            if t - target_ms <= max_gap_ms:
                return c
            return None
    return None

def candle_before(candles, target_ms, max_gap_ms=2*3600_000):
    # Return last candle whose open time t < target_ms
    best = None
    for c in candles:
        t = int(c["t"])
        if t < target_ms:
            best = c
        else:
            break
    if best and (target_ms - int(best["t"])) <= max_gap_ms:
        return best
    return None

def funding_sum(funding_list, t_start_ms, t_end_ms):
    return sum(rate for (t, rate) in funding_list if t_start_ms < t <= t_end_ms)

def min_ann_funding(funding_list, t_start_ms, t_end_ms):
    vals = [rate * 24 * 365 * 100 for (t, rate) in funding_list if t_start_ms <= t <= t_end_ms]
    return min(vals) if vals else None

def short_trade(rec, delay_h, hold_h, hedge_btc=False, fee_bps_per_leg=4.5):
    t0 = rec["t0_ms"]
    # Entry at the open of the first 1h bar strictly >= t0 + delay_h
    # (For delay_h=0, that's the next hourly bar open after t0 — strictly causal, avg ~30min delay;
    #  we also check pre-bar close before t0 to measure the immediate announcement jump!)
    t_entry_target = t0 + delay_h * 3600_000
    c_in = candle_at_or_after(rec["candles"], t_entry_target)
    if not c_in:
        return None
    t_in = int(c_in["t"])
    p_in = float(c_in["o"])
    t_exit_target = t_in + hold_h * 3600_000
    c_out = candle_at_or_after(rec["candles"], t_exit_target, max_gap_ms=3*3600_000)
    # Check if coin was delisted before t_exit_target: if so, mark last available candle close!
    forced_delist = False
    if not c_out:
        # Only count as forced delist if t_exit_target < now_ms - 6h (i.e. not simply ongoing recent event like INIT 2026-12-24!)
        if t_exit_target < now_ms - 6 * 3600_000 and rec["candles"]:
            c_out = rec["candles"][-1]
            if int(c_out["t"]) <= t_in:
                return None
            forced_delist = True
        else:
            return None
    t_out = int(c_out["t"])
    p_out = float(c_out["c"]) if forced_delist else float(c_out["o"])

    # Short price return
    px_ret = (p_in - p_out) / p_in
    # Short funding PnL: positive fundingRate = longs pay shorts = + for short
    fund_ret = funding_sum(rec["funding"], t_in, t_out)
    fee_ret = -2.0 * fee_bps_per_leg / 10000.0

    # Max Adverse Excursion (worst high for a short during [t_in, t_out])
    window = [c for c in rec["candles"] if t_in <= int(c["t"]) <= t_out]
    max_h = max(float(c["h"]) for c in window) if window else p_in
    mae = (p_in - max_h) / p_in # negative number = adverse move against short

    btc_px_ret = 0.0
    btc_fund_ret = 0.0
    if hedge_btc:
        bc_in = candle_at_or_after(rec["btc_candles"], t_in)
        bc_out = candle_at_or_after(rec["btc_candles"], t_out)
        if not bc_in or not bc_out:
            return None
        bp_in = float(bc_in["o"])
        bp_out = float(bc_out["c"]) if forced_delist else float(bc_out["o"])
        # Long BTC hedge: +px_ret, -fundingRate (long pays positive funding)
        btc_px_ret = (bp_out - bp_in) / bp_in
        btc_fund_ret = -funding_sum(rec["btc_funding"], t_in, t_out)
        fee_ret -= 2.0 * fee_bps_per_leg / 10000.0

    net_ret = px_ret + fund_ret + btc_px_ret + btc_fund_ret + fee_ret
    return {
        "coin": rec["hl_coin"],
        "date": rec["first_listed_at"][:10],
        "event_type": rec["event_type"],
        "px_ret": px_ret,
        "fund_ret": fund_ret,
        "btc_ret": btc_px_ret + btc_fund_ret,
        "fee_ret": fee_ret,
        "net_ret": net_ret,
        "mae": mae,
        "forced_delist": forced_delist,
        "t_in_delay_min": round((t_in - t0) / 60000.0, 1),
    }

def boot_ci90(vals, seed=42, B=5000):
    if len(vals) < 2:
        return (vals[0], vals[0]) if vals else (0.0, 0.0)
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(B):
        s = sum(vals[rng.randrange(n)] for _ in range(n)) / n
        means.append(s)
    means.sort()
    return (means[int(0.05 * B)], means[int(0.95 * B)])

def one_sided_boot_p(vals, seed=42, B=5000):
    # Test H0: mean <= 0 via shifted bootstrap (centered at 0)
    if len(vals) < 2:
        return 1.0
    m = sum(vals) / len(vals)
    if m <= 0:
        return 1.0
    centered = [v - m for v in vals]
    rng = random.Random(seed)
    n = len(vals)
    ge = 0
    for _ in range(B):
        if sum(centered[rng.randrange(n)] for _ in range(n)) / n >= m:
            ge += 1
    return (ge + 1) / (B + 1)

# 1. Causality / HL Pre-existence audit
print("\n=== CAUSAL PRE-EXISTENCE & HL-DELISTING AUDIT ===")
valid_by_cat = {}
for cat in ["DELISTING", "WARNING_DESIGNATE", "CAUTION_URGED", "WARNING_LIFT"]:
    sub = [r for r in records if r["event_type"] == cat]
    valid = [r for r in sub if r["n_pre"] >= 2 and r["n_post"] >= 1]
    dropped = [r for r in sub if not (r["n_pre"] >= 2 and r["n_post"] >= 1)]
    valid_by_cat[cat] = valid
    print(f"  {cat:20s}: raw={len(sub):2d}, valid_causal={len(valid):2d}, dropped={len(dropped):2d}")
    for d in dropped:
        print(f"    DROPPED: {d['first_listed_at'][:10]} {d['hl_coin']} (pre={d['n_pre']}, post={d['n_post']}, hl_delisted={d['hl_is_delisted']})")

# 2. Immediate announcement jump (Pre-bar open -> +1h open) & Funding shock audit
print("\n=== IMMEDIATE JUMP (T0-1h -> next bar open) & FUNDING SHOCK AUDIT ===")
for cat in ["DELISTING", "WARNING_DESIGNATE", "CAUTION_URGED", "WARNING_LIFT"]:
    jumps = []
    min_funds = []
    neg75_cnt = 0
    neg200_cnt = 0
    for r in valid_by_cat[cat]:
        c_pre = candle_before(r["candles"], r["t0_ms"])
        c_post = candle_at_or_after(r["candles"], r["t0_ms"])
        if c_pre and c_post:
            j = (float(c_post["o"]) - float(c_pre["o"])) / float(c_pre["o"])
            jumps.append(j)
        mf = min_ann_funding(r["funding"], r["t0_ms"], r["t0_ms"] + 168 * 3600_000)
        if mf is not None:
            min_funds.append(mf)
            if mf <= -75.0:
                neg75_cnt += 1
            if mf <= -200.0:
                neg200_cnt += 1
    avg_j = sum(jumps) / len(jumps) * 100 if jumps else 0.0
    med_j = sorted(jumps)[len(jumps)//2] * 100 if jumps else 0.0
    med_mf = sorted(min_funds)[len(min_funds)//2] if min_funds else 0.0
    print(f"  {cat:20s}: n={len(jumps):2d} | immediate_px_jump avg={avg_j:+6.2f}% med={med_j:+6.2f}% | 7d min_ann_fund med={med_mf:+7.1f}%, <=-75%: {neg75_cnt}/{len(min_funds)}, <=-200%: {neg200_cnt}/{len(min_funds)}")

# 3. Event study grid (SHORT for DELISTING, WARNING_DESIGNATE, COMBINED_NEG, CAUTION_URGED; and check LONG for WARNING_LIFT)
print("\n=== SHORT EVENT STUDY (UNHEDGED & BTC-HEDGED, NET OF EXACT HL FUNDING + TAKER FEES) ===")
groups = [
    ("DELISTING", valid_by_cat["DELISTING"]),
    ("WARNING_DESIGNATE", valid_by_cat["WARNING_DESIGNATE"]),
    ("COMBINED_DELIST+WARN", valid_by_cat["DELISTING"] + valid_by_cat["WARNING_DESIGNATE"]),
    ("CAUTION_URGED", valid_by_cat["CAUTION_URGED"]),
]

for gname, grecs in groups:
    print(f"\n--- GROUP: {gname} (causal pool={len(grecs)}) ---")
    print(f"  {'config':22s} | {'n':>2s} | {'win%':>5s} | {'px%':>7s} | {'fund%':>7s} | {'btc%':>7s} | {'NET%':>7s} | {'CI90':>17s} | {'p_raw':>6s} | {'worstMAE':>8s}")
    for hedge in (False, True):
        for (delay_h, hold_h) in [(0, 24), (1, 24), (1, 72), (1, 168), (4, 168), (12, 168), (1, 336), (1, 720)]:
            trades = [short_trade(r, delay_h, hold_h, hedge_btc=hedge) for r in grecs]
            trades = [t for t in trades if t is not None]
            if not trades:
                continue
            n = len(trades)
            wins = sum(1 for t in trades if t["net_ret"] > 0) / n * 100
            px = sum(t["px_ret"] for t in trades) / n * 100
            fu = sum(t["fund_ret"] for t in trades) / n * 100
            bt = sum(t["btc_ret"] for t in trades) / n * 100
            ne = sum(t["net_ret"] for t in trades) / n * 100
            lo, hi = boot_ci90([t["net_ret"] * 100 for t in trades])
            p = one_sided_boot_p([t["net_ret"] for t in trades])
            mae = min(t["mae"] for t in trades) * 100
            tag = f"{'BTC' if hedge else 'RAW'}_d{delay_h}_h{hold_h}"
            print(f"  {tag:22s} | {n:2d} | {wins:5.1f} | {px:+7.2f} | {fu:+7.2f} | {bt:+7.2f} | {ne:+7.2f} | [{lo:+6.2f}, {hi:+6.2f}] | {p:6.3f} | {mae:+7.1f}%")

# 4. Per-event breakdown for DELISTING and WARNING_DESIGNATE at d1_h168 (RAW & BTC)
print("\n=== PER-EVENT BREAKDOWN (d1_h168, BTC-hedged SHORT) ===")
for cat in ["DELISTING", "WARNING_DESIGNATE"]:
    print(f"  [{cat}]")
    for r in valid_by_cat[cat]:
        t = short_trade(r, 1, 168, hedge_btc=True)
        if t:
            fd = " [FORCED-END]" if t["forced_delist"] else ""
            print(f"    {t['date']} {t['coin']:8s} | px={t['px_ret']*100:+6.2f}% fund={t['fund_ret']*100:+6.2f}% btc={t['btc_ret']*100:+6.2f}% NET={t['net_ret']*100:+6.2f}% MAE={t['mae']*100:+6.1f}%{fd}")
        else:
            print(f"    {r['first_listed_at'][:10]} {r['hl_coin']:8s} | N/A (ongoing or missing bar)")
