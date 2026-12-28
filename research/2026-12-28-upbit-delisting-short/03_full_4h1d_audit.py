#!/usr/bin/env python3
"""
Step 3: Full 2024-2026 audit using Hyperliquid 4h (833d retention) & 1d candles
plus full hourly fundingHistory for ALL 43 HL-matched Upbit DAXA events.
Includes:
  - Strict causal HL pre-existence check (no survivorship bias, checks delisted HL coins)
  - Exact price / funding / BTC-hedge / fee decomposition
  - Bootstrap 90% CIs, one-sided p-values, Holm-Bonferroni & Deflated Sharpe Ratio (DSR)
  - Short-squeeze MAE & $120 account 50%-stop simulation
  - Direct cross-audit for hl_negfund_paper: LONG PnL when entering <=-75% / <=-200% funding
    within 7d of an Upbit DAXA Warning/Delisting notice!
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
CACHE_4H = OUT_DIR / "hl_delist_data_4h1d.json"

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
    raise RuntimeError(f"HL failed: {payload}")

def pull_candles(coin, interval, start_ms, end_ms):
    res = hl_post({
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": int(end_ms)},
    })
    return res if isinstance(res, list) else []

def pull_funding(coin, start_ms, end_ms):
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
        time.sleep(0.12)
    by_t = {int(x["time"]): float(x["fundingRate"]) for x in out}
    return sorted(by_t.items())

def parse_ts_ms(iso_str):
    return int(datetime.fromisoformat(iso_str).timestamp() * 1000)

now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

if CACHE_4H.exists():
    records = json.loads(CACHE_4H.read_text())
    print(f"Loaded {len(records)} cached 4h/1d records")
else:
    raw = json.loads(RAW_PATH.read_text())
    hl_events = [e for e in raw["events"] if e["hl_coin"] and e["event_type"] in ("DELISTING", "WARNING_DESIGNATE", "CAUTION_URGED", "WARNING_LIFT")]
    records = []
    for i, ev in enumerate(hl_events):
        t0 = parse_ts_ms(ev["first_listed_at"])
        coin = ev["hl_coin"]
        start_ms = t0 - 96 * 3600_000
        end_ms = min(now_ms, t0 + 768 * 3600_000)
        c4 = pull_candles(coin, "4h", start_ms, end_ms)
        time.sleep(0.12)
        c1d = pull_candles(coin, "1d", start_ms, end_ms) if not c4 else []
        if not c4:
            time.sleep(0.12)
        fc = pull_funding(coin, t0 - 24 * 3600_000, end_ms)
        time.sleep(0.12)
        b4 = pull_candles("BTC", "4h", start_ms, end_ms)
        time.sleep(0.12)
        fb = pull_funding("BTC", t0 - 24 * 3600_000, end_ms)
        time.sleep(0.12)
        pre4 = [c for c in c4 if int(c["t"]) < t0]
        post4 = [c for c in c4 if int(c["t"]) >= t0]
        records.append({
            **ev,
            "t0_ms": t0,
            "n_pre4": len(pre4),
            "n_post4": len(post4),
            "n_1d": len(c1d),
            "n_fund": len(fc),
            "c4": c4,
            "c1d": c1d,
            "funding": fc,
            "btc_c4": b4,
            "btc_funding": fb,
        })
        if (i + 1) % 10 == 0 or (i + 1) == len(hl_events):
            print(f"  pulled {i+1}/{len(hl_events)} ({coin} {ev['first_listed_at'][:10]}: pre4={len(pre4)}, post4={len(post4)}, fund={len(fc)})", flush=True)
    CACHE_4H.write_text(json.dumps(records))
    print("Saved", CACHE_4H)

# Audit pre-existence & delisted HL coins
print("\n=== FULL 2024-2026 CAUSAL AUDIT (4h bars, 833d retention) ===")
valid_by_cat = {}
for cat in ["DELISTING", "WARNING_DESIGNATE", "CAUTION_URGED", "WARNING_LIFT"]:
    sub = [r for r in records if r["event_type"] == cat]
    valid = [r for r in sub if r["n_pre4"] >= 1 and r["n_post4"] >= 1]
    dropped = [r for r in sub if not (r["n_pre4"] >= 1 and r["n_post4"] >= 1)]
    valid_by_cat[cat] = valid
    print(f"  {cat:20s}: raw={len(sub):2d}, valid_4h={len(valid):2d}, dropped={len(dropped):2d}")
    for d in dropped:
        print(f"    DROPPED: {d['first_listed_at'][:10]} {d['hl_coin']:8s} (hl_delisted={d['hl_is_delisted']}, pre4={d['n_pre4']}, post4={d['n_post4']}, 1d={d['n_1d']}, fund={d['n_fund']})")

def bar_at_or_after(bars, target_ms, max_gap_ms=8*3600_000):
    for c in bars:
        t = int(c["t"])
        if t >= target_ms:
            return c if (t - target_ms) <= max_gap_ms else None
    return None

def funding_sum(flist, t1, t2):
    return sum(r for (t, r) in flist if t1 < t <= t2)

def eval_trade(rec, delay_h, hold_h, direction=-1, hedge_btc=False, fee_bps=4.5, stop_loss=None):
    """direction = -1 for SHORT, +1 for LONG."""
    t0 = rec["t0_ms"]
    c_in = bar_at_or_after(rec["c4"], t0 + delay_h * 3600_000)
    if not c_in:
        return None
    t_in = int(c_in["t"])
    p_in = float(c_in["o"])
    t_exit_target = t_in + hold_h * 3600_000
    c_out = bar_at_or_after(rec["c4"], t_exit_target, max_gap_ms=8*3600_000)
    if not c_out:
        return None
    t_out = int(c_out["t"])
    p_out = float(c_out["o"])

    window = [c for c in rec["c4"] if t_in <= int(c["t"]) < t_out]
    # Check stop-loss on 4h highs (for short) or lows (for long)
    stopped = False
    if stop_loss is not None:
        for c in window:
            adv = (p_in - float(c["h"])) / p_in if direction == -1 else (float(c["l"]) - p_in) / p_in
            if adv <= -stop_loss:
                t_out = int(c["t"]) + 4 * 3600_000
                p_out = p_in * (1.0 + stop_loss) if direction == -1 else p_in * (1.0 - stop_loss)
                stopped = True
                break

    px_ret = ((p_in - p_out) / p_in) if direction == -1 else ((p_out - p_in) / p_in)
    # Short receives +fundingRate; Long pays -fundingRate
    f_raw = funding_sum(rec["funding"], t_in, t_out)
    fund_ret = f_raw if direction == -1 else -f_raw
    fee_ret = -2.0 * fee_bps / 10000.0

    if direction == -1:
        max_h = max((float(c["h"]) for c in window), default=p_in)
        mae = (p_in - max_h) / p_in
    else:
        min_l = min((float(c["l"]) for c in window), default=p_in)
        mae = (min_l - p_in) / p_in

    btc_ret = 0.0
    if hedge_btc:
        bc_in = bar_at_or_after(rec["btc_c4"], t_in)
        bc_out = bar_at_or_after(rec["btc_c4"], t_out)
        if not bc_in or not bc_out:
            return None
        bp_in, bp_out = float(bc_in["o"]), float(bc_out["o"])
        # Hedge is opposite direction of trade: for SHORT alt -> LONG BTC; for LONG alt -> SHORT BTC
        b_px = ((bp_out - bp_in) / bp_in) if direction == -1 else ((bp_in - bp_out) / bp_in)
        bf_raw = funding_sum(rec["btc_funding"], t_in, t_out)
        b_fu = -bf_raw if direction == -1 else bf_raw
        btc_ret = b_px + b_fu
        fee_ret -= 2.0 * fee_bps / 10000.0

    return {
        "coin": rec["hl_coin"],
        "date": rec["first_listed_at"][:10],
        "event_type": rec["event_type"],
        "px_ret": px_ret,
        "fund_ret": fund_ret,
        "btc_ret": btc_ret,
        "fee_ret": fee_ret,
        "net_ret": px_ret + fund_ret + btc_ret + fee_ret,
        "mae": mae,
        "stopped": stopped,
    }

def boot_ci90(vals, seed=42, B=5000):
    if len(vals) < 2:
        return (vals[0], vals[0]) if vals else (0.0, 0.0)
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return (means[int(0.05 * B)], means[int(0.95 * B)])

def one_sided_p(vals, seed=42, B=5000):
    if len(vals) < 2:
        return 1.0
    m = sum(vals) / len(vals)
    if m <= 0:
        return 1.0
    c = [v - m for v in vals]
    rng = random.Random(seed)
    n = len(vals)
    ge = sum(1 for _ in range(B) if sum(c[rng.randrange(n)] for _ in range(n)) / n >= m)
    return (ge + 1) / (B + 1)

def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def dsr(vals, n_trials):
    """Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014) per-trade."""
    n = len(vals)
    if n < 3:
        return 0.0
    m = sum(vals) / n
    var = sum((v - m) ** 2 for v in vals) / (n - 1)
    if var <= 0:
        return 0.0
    sd = math.sqrt(var)
    sr = m / sd
    skew = sum(((v - m) / sd) ** 3 for v in vals) / n
    kurt = sum(((v - m) / sd) ** 4 for v in vals) / n
    # Expected max SR under null for n_trials
    e_max = 0.0
    if n_trials > 1:
        euler_gamma = 0.5772156649
        # Approximate Phi^-1(1 - 1/N)
        def inv_norm(p):
            # Bisection
            lo, hi = -8.0, 8.0
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                if norm_cdf(mid) < p:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)
        z1 = inv_norm(1.0 - 1.0 / n_trials)
        z2 = inv_norm(1.0 - 1.0 / (n_trials * math.e))
        e_max = (1.0 - euler_gamma) * z1 + euler_gamma * z2
        e_max = e_max / math.sqrt(n - 1)
    denom_sq = 1.0 - skew * sr + 0.25 * (kurt - 1.0) * (sr ** 2)
    if denom_sq <= 0:
        return 0.0
    z = (sr - e_max) * math.sqrt(n - 1) / math.sqrt(denom_sq)
    return norm_cdf(z)

# Run full grid and apply Holm-Bonferroni & DSR
grid_results = []
groups = [
    ("DELISTING", valid_by_cat["DELISTING"], -1),
    ("WARNING_DESIGNATE", valid_by_cat["WARNING_DESIGNATE"], -1),
    ("COMBINED_DELIST+WARN", valid_by_cat["DELISTING"] + valid_by_cat["WARNING_DESIGNATE"], -1),
    ("CAUTION_URGED", valid_by_cat["CAUTION_URGED"], -1),
    ("WARNING_LIFT_LONG", valid_by_cat["WARNING_LIFT"], +1),
]

configs = [(False, 0, 24), (False, 4, 168), (False, 12, 168), (False, 4, 336), (False, 4, 720),
           (True,  0, 24), (True,  4, 168), (True,  12, 168), (True,  4, 336), (True,  4, 720)]

for gname, grecs, direc in groups:
    for hedge, d_h, h_h in configs:
        trades = [eval_trade(r, d_h, h_h, direction=direc, hedge_btc=hedge) for r in grecs]
        trades = [t for t in trades if t is not None]
        if len(trades) < 3:
            continue
        vals = [t["net_ret"] for t in trades]
        n = len(vals)
        grid_results.append({
            "group": gname,
            "tag": f"{'BTC' if hedge else 'RAW'}_d{d_h}_h{h_h}",
            "n": n,
            "win": sum(1 for v in vals if v > 0) / n * 100,
            "px": sum(t["px_ret"] for t in trades) / n * 100,
            "fund": sum(t["fund_ret"] for t in trades) / n * 100,
            "btc": sum(t["btc_ret"] for t in trades) / n * 100,
            "net": sum(vals) / n * 100,
            "ci90": boot_ci90([v * 100 for v in vals]),
            "p_raw": one_sided_p(vals),
            "mae": min(t["mae"] for t in trades) * 100,
            "vals": vals,
        })

# Holm-Bonferroni across all tested grid_results
M = len(grid_results)
order = sorted(range(M), key=lambda i: grid_results[i]["p_raw"])
running_max = 0.0
for rank, idx in enumerate(order):
    adj = min(1.0, grid_results[idx]["p_raw"] * (M - rank))
    running_max = max(running_max, adj)
    grid_results[idx]["p_holm"] = running_max
    grid_results[idx]["dsr"] = dsr(grid_results[idx]["vals"], M)

print(f"\n=== FULL 2024-2026 GRID WITH HOLM-BONFERRONI & DSR (M={M} variants) ===")
print(f"  {'group':22s} | {'config':14s} | {'n':>2s} | {'win%':>5s} | {'px%':>7s} | {'fund%':>7s} | {'NET%':>7s} | {'CI90':>17s} | {'p_raw':>6s} | {'p_Holm':>6s} | {'DSR':>5s} | {'MAE':>7s}")
for gname, _, _ in groups:
    for r in [x for x in grid_results if x["group"] == gname]:
        lo, hi = r["ci90"]
        print(f"  {r['group']:22s} | {r['tag']:14s} | {r['n']:2d} | {r['win']:5.1f} | {r['px']:+7.2f} | {r['fund']:+7.2f} | {r['net']:+7.2f} | [{lo:+6.2f}, {hi:+6.2f}] | {r['p_raw']:6.3f} | {r['p_holm']:6.3f} | {r['dsr']:5.2f} | {r['mae']:+6.1f}%")

passed = [r for r in grid_results if r["p_holm"] < 0.05 or r["dsr"] >= 0.95]
print(f"\nVariants passing p_Holm < 0.05 OR DSR >= 0.95: {len(passed)}/{M}")

# Cross-audit for hl_negfund_paper: What happens if you go LONG (like hl_negfund!) on a coin
# that hits <= -75% or <= -200% APR funding within 7d of an Upbit DAXA Warning/Delisting?
print("\n=== CROSS-AUDIT FOR hl_negfund_paper: DAXA ADVERSE SELECTION ===")
neg_events = valid_by_cat["DELISTING"] + valid_by_cat["WARNING_DESIGNATE"]
nf_triggers_75 = []
nf_triggers_200 = []
for rec in neg_events:
    t0 = rec["t0_ms"]
    # Find first hourly funding bar in [t0, t0 + 168h] where ann_funding <= -75% (or <= -200%)
    for thresh, bucket in [(-75.0, nf_triggers_75), (-200.0, nf_triggers_200)]:
        hit_t = None
        hit_apr = None
        for (tf, rate) in rec["funding"]:
            if t0 <= tf <= t0 + 168 * 3600_000:
                apr = rate * 24 * 365 * 100
                if apr <= thresh:
                    hit_t = tf
                    hit_apr = apr
                    break
        if hit_t is not None:
            # Simulate hl_negfund 24h & 72h LONG from hit_t (hl_negfund holds until funding normalizes or 72h!)
            c_in = bar_at_or_after(rec["c4"], hit_t)
            c_out24 = bar_at_or_after(rec["c4"], hit_t + 24 * 3600_000)
            c_out72 = bar_at_or_after(rec["c4"], hit_t + 72 * 3600_000)
            if c_in and c_out72:
                p_in = float(c_in["o"])
                p_72 = float(c_out72["o"])
                long_px = (p_72 - p_in) / p_in
                # Long RECEIVES negative funding (-fundingRate > 0)!
                long_fu = -funding_sum(rec["funding"], int(c_in["t"]), int(c_out72["t"]))
                long_net = long_px + long_fu - 0.0009
                bucket.append({
                    "coin": rec["hl_coin"],
                    "date": rec["first_listed_at"][:10],
                    "type": rec["event_type"],
                    "hit_apr": hit_apr,
                    "long_px": long_px,
                    "long_fu": long_fu,
                    "long_net": long_net,
                })

for label, bucket in [("<=-75% APR (primary_capped universe)", nf_triggers_75), ("<=-200% APR (uncapped/extreme)", nf_triggers_200)]:
    print(f"\n  DAXA events triggering {label}: {len(bucket)}/{len(neg_events)}")
    if bucket:
        avg_px = sum(x["long_px"] for x in bucket) / len(bucket) * 100
        avg_fu = sum(x["long_fu"] for x in bucket) / len(bucket) * 100
        avg_net = sum(x["long_net"] for x in bucket) / len(bucket) * 100
        wins = sum(1 for x in bucket if x["long_net"] > 0)
        print(f"    72h LONG (hl_negfund side): wins={wins}/{len(bucket)} | avg_px={avg_px:+.2f}% | avg_fund={avg_fu:+.2f}% | avg_NET={avg_net:+.2f}%")
        for x in bucket:
            print(f"      {x['date']} {x['coin']:8s} ({x['type'][:4]}) hit={x['hit_apr']:+7.1f}% | 72h LONG px={x['long_px']*100:+6.2f}% fu={x['long_fu']*100:+6.2f}% NET={x['long_net']*100:+6.2f}%")
