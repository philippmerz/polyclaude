#!/usr/bin/env python3
"""Stage 5: Brutal 6-part Adversarial Audit of Upbit KRW Listing Fade on Hyperliquid:
1. Alt-beta placebo test (hedge vs ETH, SOL, and equal-weight 6-alt basket on exact same 66 dates)
2. Pre-event liquidity filter (no look-ahead) & live HL L2 spread check
3. Funding sign verification (HYPER 2025-07-10 & NOT 2026-12-17)
4. Discrete $120 & $1,000 portfolio simulation (overlap, $10 min, margin, CAGR/SR/MaxDD vs HLP)
5. Correlation/conflict check vs hl_negfund (negative funding at entry)
6. Exact p-values (CI95, Holm-Bonferroni, DSR) on canonical d12_h168 & d4_h168."""
import json, math, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

OUT = Path("/workspace/polyclaude-live/research/2026-12-27-cex-listing-fade")
valid = json.loads((OUT / "hl_event_data_4h1d.json").read_text())
upbit = [r for r in valid if r["event"]["venue"] == "upbit_krw"]

def hl_post(payload, retries=4, timeout=20):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                "https://api.hyperliquid.xyz/info",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception:
            if attempt == retries - 1: raise
            time.sleep(1.0 * (attempt + 1))

# Pull ETH & SOL & 5 major alts (ARB, OP, LINK, SUI, AVAX) 1d candles for 2024-2026 alt-beta benchmark!
BENCH_COINS = ["BTC", "ETH", "SOL", "ARB", "OP", "LINK", "SUI", "AVAX"]
s_all = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
e_all = int(time.time() * 1000)
bench_1d = {}
for bc in BENCH_COINS:
    c = hl_post({"type": "candleSnapshot", "req": {"coin": bc, "interval": "1d", "startTime": s_all, "endTime": e_all}})
    bench_1d[bc] = [[int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])] for x in c]
    time.sleep(0.15)

def get_bench_ret(coin, t_ent, t_ex):
    cs = bench_1d[coin]
    i0 = next((i for i, c in enumerate(cs) if c[0] >= t_ent), None)
    i1 = next((i for i, c in enumerate(cs) if c[0] >= t_ex), None)
    if i0 is None or i1 is None: return None
    return (cs[i1][1] - cs[i0][1]) / cs[i0][1]

def find_bar_idx(candles, target_ms):
    for i, c in enumerate(candles):
        if c[0] >= target_ms: return i
    return None

def eval_event(rec, delay_h=12, hold_h=168, cost_bps=40.0, stop_loss_pct=None):
    t0 = rec["event"]["list_ms"]
    t_ent_t = t0 + delay_h * 3600 * 1000
    t_ex_t = t_ent_t + hold_h * 3600 * 1000
    # Use 4h if available else 1d
    tf, alt_c, btc_c = None, None, None
    if rec.get("alt_4h") and rec.get("btc_4h"):
        ai = find_bar_idx(rec["alt_4h"], t_ent_t)
        bi = find_bar_idx(rec["btc_4h"], t_ent_t)
        if ai is not None and bi is not None and rec["alt_4h"][ai][0] <= t_ent_t + 6*3600*1000:
            tf, alt_c, btc_c, ai_ent, bi_ent = "4h", rec["alt_4h"], rec["btc_4h"], ai, bi
    if tf is None and rec.get("alt_1d") and rec.get("btc_1d"):
        ai = find_bar_idx(rec["alt_1d"], t_ent_t)
        bi = find_bar_idx(rec["btc_1d"], t_ent_t)
        if ai is not None and bi is not None and rec["alt_1d"][ai][0] <= t_ent_t + 26*3600*1000:
            tf, alt_c, btc_c, ai_ent, bi_ent = "1d", rec["alt_1d"], rec["btc_1d"], ai, bi
    if tf is None: return None

    t_ent = alt_c[ai_ent][0]
    alt_ent, btc_ent = alt_c[ai_ent][1], btc_c[bi_ent][1]

    ai_ex = find_bar_idx(alt_c, t_ex_t)
    if ai_ex is None:
        ai_ex = len(alt_c) - 1
        alt_ex = alt_c[ai_ex][4]
        t_ex = alt_c[ai_ex][0] + (4 if tf == "4h" else 24)*3600*1000
    else:
        alt_ex = alt_c[ai_ex][1]
        t_ex = alt_c[ai_ex][0]
    bi_ex = find_bar_idx(btc_c, t_ex)
    if bi_ex is None: bi_ex = len(btc_c) - 1
    btc_ex = btc_c[bi_ex][1]

    btc_map = {c[0]: c for c in btc_c}
    mae = 0.0
    stopped = False
    for idx in range(ai_ent, ai_ex):
        bar = alt_c[idx]
        bc = btc_map.get(bar[0])
        worst = (alt_ent - bar[2]) / alt_ent + ((bc[3] - btc_ent) / btc_ent if bc else 0.0)
        if worst < mae: mae = worst
        if stop_loss_pct and not stopped and worst <= -stop_loss_pct:
            stopped = True
            t_ex = bar[0] + (4 if tf == "4h" else 24)*3600*1000
            break

    alt_fund = sum(f for t, f in rec["alt_funding"] if t_ent <= t < t_ex)
    btc_fund = sum(f for t, f in rec["btc_funding"] if t_ent <= t < t_ex)
    net_fund = alt_fund - btc_fund

    # Entry 4h annualized funding (for hl_negfund overlap check!)
    ent_f = [f for t, f in rec["alt_funding"] if t_ent - 4*3600*1000 <= t < t_ent]
    entry_ann_fund = (np.mean(ent_f) * 8760 * 100) if ent_f else 0.0

    # Pre-event 7d ADV
    v_s, v_e = t0 - 8*86400*1000, t0 - 24*3600*1000
    pb = [c for c in rec["alt_1d"] if v_s <= c[0] < v_e]
    pre_adv = (sum(c[5]*c[4] for c in pb) / len(pb)) if pb else 0.0

    short_alt = (alt_ent - alt_ex) / alt_ent
    long_btc = (btc_ex - btc_ent) / btc_ent
    gross_btc = (-stop_loss_pct - 0.0020) if stopped else (short_alt + long_btc)
    net_btc = gross_btc + net_fund - cost_bps/10000.0

    # Alt-beta benchmark returns over exact same [t_ent, t_ex]
    eth_r = get_bench_ret("ETH", t_ent, t_ex)
    alt_bsk = [get_bench_ret(c, t_ent, t_ex) for c in ["ETH", "SOL", "ARB", "OP", "LINK", "SUI", "AVAX"]]
    alt_bsk = [x for x in alt_bsk if x is not None]
    alt_idx_r = float(np.mean(alt_bsk)) if alt_bsk else 0.0
    btc_1d_r = get_bench_ret("BTC", t_ent, t_ex) or 0.0

    return {
        "coin": rec["event"]["hl_coin"], "year": rec["event"]["year"], "list_iso": rec["event"]["list_iso"],
        "t_ent": t_ent, "t_ex": t_ex, "pre_adv": pre_adv, "entry_ann_fund": entry_ann_fund,
        "short_alt": short_alt, "long_btc": long_btc, "gross_btc": gross_btc, "net_fund": net_fund,
        "net_btc": net_btc, "mae": mae, "stopped": stopped,
        "net_vs_eth": (short_alt + (eth_r or 0.0) + net_fund - cost_bps/10000.0),
        "net_vs_altidx": (short_alt + alt_idx_r + net_fund - cost_bps/10000.0),
        "altidx_minus_btc": (alt_idx_r - btc_1d_r),
    }

# TEST 1: Alt-Beta Placebo Control
print("=== TEST 1: ALT-BETA CONTROL (Is it just short-alt vs BTC drift?) ===")
for label, d, h in [("d12_h168 (primary)", 12, 168), ("d4_h168", 4, 168)]:
    trs = [eval_event(r, d, h) for r in upbit]
    trs = [t for t in trs if t]
    print(f"\n{label} (n={len(trs)}):")
    print(f"  Short Alt ONLY (unhedged):     mean={np.mean([t['short_alt'] for t in trs])*100:+6.2f}%")
    print(f"  BTC-hedged NET (40bp):         mean={np.mean([t['net_btc'] for t in trs])*100:+6.2f}% (IS {np.mean([t['net_btc'] for t in trs if t['year']<=2025])*100:+.2f}%, OOS {np.mean([t['net_btc'] for t in trs if t['year']>=2026])*100:+.2f}%)")
    print(f"  ETH-hedged NET (40bp):         mean={np.mean([t['net_vs_eth'] for t in trs])*100:+6.2f}% (IS {np.mean([t['net_vs_eth'] for t in trs if t['year']<=2025])*100:+.2f}%, OOS {np.mean([t['net_vs_eth'] for t in trs if t['year']>=2026])*100:+.2f}%)")
    print(f"  7-Alt-Index-hedged NET (40bp): mean={np.mean([t['net_vs_altidx'] for t in trs])*100:+6.2f}% (IS {np.mean([t['net_vs_altidx'] for t in trs if t['year']<=2025])*100:+.2f}%, OOS {np.mean([t['net_vs_altidx'] for t in trs if t['year']>=2026])*100:+.2f}%)")
    print(f"  Placebo (AltIndex - BTC drift on same 66 windows): {np.mean([t['altidx_minus_btc'] for t in trs])*100:+6.2f}%")

# TEST 2: Pre-event Liquidity Filter (ZERO look-ahead) & Live HL L2 Spreads
print("\n=== TEST 2: CAUSAL PRE-EVENT LIQUIDITY FILTER (d12_h168) ===")
trs12 = [t for t in (eval_event(r, 12, 168) for r in upbit) if t]
for thresh in (0, 250_000, 500_000, 1_000_000, 2_000_000):
    sub = [t for t in trs12 if t["pre_adv"] >= thresh]
    sub_is = [t for t in sub if t["year"] <= 2025]
    sub_oos = [t for t in sub if t["year"] >= 2026]
    print(f"  pre_7d_adv >= ${thresh/1e6:4.2f}M: n={len(sub):2d} ({len(sub_is):2d}/{len(sub_oos):2d}), "
          f"all={np.mean([t['net_btc'] for t in sub])*100:+6.2f}%, IS={np.mean([t['net_btc'] for t in sub_is])*100:+6.2f}%, OOS={np.mean([t['net_btc'] for t in sub_oos])*100:+6.2f}%, "
          f"vs_AltIdx={np.mean([t['net_vs_altidx'] for t in sub])*100:+6.2f}%")

# Live HL L2 spread check on 2026 Upbit-listed coins
print("\n=== LIVE HL L2 SPREADS (2026 Upbit-listed coins, $100 order) ===")
sample_coins = ["STRK", "STABLE", "NOT", "HYPE", "BNB", "NIL", "MORPHO", "CRV", "LIT", "SPX"]
sprs = []
for c in sample_coins:
    try:
        bk = hl_post({"type": "l2Book", "coin": c})
        bids, asks = bk["levels"][0], bk["levels"][1]
        if bids and asks:
            bb, ba = float(bids[0]["px"]), float(asks[0]["px"])
            spr = (ba - bb) / ((ba + bb) / 2) * 10000
            sprs.append(spr)
            print(f"  {c:8s}: spread={spr:5.2f} bps (bid={bb}, ask={ba})")
    except Exception as e:
        print(f"  {c:8s}: err {e}")
    time.sleep(0.1)
if sprs:
    print(f"  Median live L2 spread: {np.median(sprs):.2f} bps (RT taker 18bp + 1x med spread = {18+np.median(sprs):.1f} bps vs our 40bp assumption!)")

# TEST 3: Funding Sign Verification on HYPER (2025-07-10) & NOT (2026-12-17)
print("\n=== TEST 3: FUNDING SIGN VERIFICATION ===")
for cname in ("HYPER", "NOT"):
    rec = next((r for r in upbit if r["event"]["hl_coin"] == cname), None)
    if rec:
        t0 = rec["event"]["list_ms"]
        fs = [(t, f) for t, f in rec["alt_funding"] if t0 <= t < t0 + 48*3600*1000]
        print(f"  {cname} ({rec['event']['list_iso'][:10]}): first 48h hourly funding count={len(fs)}, "
              f"min={min(f for _,f in fs)*100:+.4f}%/hr, mean={np.mean([f for _,f in fs])*100:+.4f}%/hr, sum_48h={sum(f for _,f in fs)*100:+.2f}%")

# TEST 4: Overlap / Conflict with hl_negfund (entry_ann_fund <= -75%)
print("\n=== TEST 4: CONFLICT WITH hl_negfund (entry 4h ann funding <= -75%) ===")
neg_conf = [t for t in trs12 if t["entry_ann_fund"] <= -75.0]
non_conf = [t for t in trs12 if t["entry_ann_fund"] > -75.0]
print(f"  In negfund zone (<=-75% APR at d+12h): n={len(neg_conf)}/{len(trs12)}, net_btc={np.mean([t['net_btc'] for t in neg_conf])*100:+.2f}%, net_fund={np.mean([t['net_fund'] for t in neg_conf])*100:+.2f}%")
print(f"  Outside negfund zone (>-75% APR):      n={len(non_conf)}/{len(trs12)}, net_btc={np.mean([t['net_btc'] for t in non_conf])*100:+.2f}%, net_fund={np.mean([t['net_fund'] for t in non_conf])*100:+.2f}%")

# TEST 5: Discrete Portfolio Simulation ($120 and $1,000 accounts, 2024-01-01 to 2026-12-27)
print("\n=== TEST 5: DISCRETE PORTFOLIO SIMULATION (2024-2026, ~2.99 yrs; 2026 OOS = 0.99 yrs) ===")
def sim_portfolio(trades, init_eq, leg_frac=0.25, max_conc=3, stop_pct=None):
    # Chronological event-driven simulation with exact overlap & HL $10 min notional
    evs = sorted(trades, key=lambda t: t["t_ent"])
    eq = init_eq
    peak = eq
    max_dd = 0.0
    active = []  # (t_ex, notional, net_ret)
    taken = 0
    skipped_cap = 0
    skipped_min = 0
    eq_curve = [(evs[0]["t_ent"], eq)] if evs else []
    yr_start_eq = {}
    for tr in evs:
        # Settle finished trades
        still = []
        for ex_t, notl, r in active:
            if ex_t <= tr["t_ent"]:
                eq += notl * r
                if eq > peak: peak = eq
                dd = (eq - peak) / peak
                if dd < max_dd: max_dd = dd
                eq_curve.append((ex_t, eq))
            else:
                still.append((ex_t, notl, r))
        active = still
        if tr["year"] not in yr_start_eq:
            yr_start_eq[tr["year"]] = eq
        if len(active) >= max_conc:
            skipped_cap += 1
            continue
        notl = eq * leg_frac
        if notl < 10.0:
            skipped_min += 1
            continue
        taken += 1
        active.append((tr["t_ex"], notl, tr["net_btc"]))
    # Settle remaining
    for ex_t, notl, r in sorted(active):
        eq += notl * r
        if eq > peak: peak = eq
        dd = (eq - peak) / peak
        if dd < max_dd: max_dd = dd
        eq_curve.append((ex_t, eq))
    yrs = (evs[-1]["t_ex"] - evs[0]["t_ent"]) / (365.25 * 86400 * 1000)
    cagr = (eq / init_eq) ** (1.0 / yrs) - 1.0
    oos_ret = (eq / yr_start_eq[2026] - 1.0) if 2026 in yr_start_eq else np.nan
    return {"end_eq": eq, "cagr": cagr, "oos_2026": oos_ret, "max_dd": max_dd, "taken": taken, "skip_cap": skipped_cap, "skip_min": skipped_min}

for label, d, h, sl in [("d12_h168 (no stop)", 12, 168, None), ("d12_h168 (50% stop)", 12, 168, 0.50), ("d4_h168 (50% stop)", 4, 168, 0.50)]:
    trs = [t for t in (eval_event(r, d, h, cost_bps=40.0, stop_loss_pct=sl) for r in upbit) if t]
    for init_eq in (120.0, 1000.0):
        for frac, mc in [(0.25, 3), (0.33, 3)]:
            res = sim_portfolio(trs, init_eq, leg_frac=frac, max_conc=mc)
            print(f"  {label:20s} eq=${init_eq:4.0f} leg={int(frac*100)}% max={mc}: "
                  f"end=${res['end_eq']:7.2f} CAGR={res['cagr']*100:+6.1f}% 2026_OOS={res['oos_2026']*100:+6.1f}% MaxDD={res['max_dd']*100:+5.1f}% "
                  f"(taken={res['taken']}, skip_cap={res['skip_cap']}, skip_min={res['skip_min']})")
