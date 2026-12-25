#!/usr/bin/env python3
"""Part A.1 (PnL table), A.3 (negfund delay decay), A.4 (unlock delay decay)."""
from __future__ import annotations
import json, pickle, time, urllib.request, urllib.error, math
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

REPO = Path("/workspace/polyclaude-live")
PLOG = REPO / "research/2026-12-22-sub1k-crypto/paper_logs"
ALT_DATA = REPO / "research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
UNL_DATA = REPO / "research/2026-12-22-sub1k-crypto/token_unlocks/data"

HL_URL = "https://api.hyperliquid.xyz/info"

def hl_post(payload, retries=3):
    data = json.dumps(payload).encode()
    for i in range(retries):
        req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(1.5 * (i + 1))
                continue
            return []
        except Exception:
            time.sleep(0.5 * (i + 1))
    return []

def fetch_candles(coin, interval, start_ms, end_ms):
    res = hl_post({
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": int(end_ms)}
    })
    if not isinstance(res, list) or not res:
        return {}
    # map candle open timestamp ms -> (open, close, high, low)
    return {int(c["t"]): (float(c["o"]), float(c["c"])) for c in res}

# ==============================================================================
# 1. Exact negfund_trades.jsonl closed-trade PnL by entry->exit mode
# ==============================================================================
print("=== 1. NEGFUND CLOSED TRADES EXACT PnL (primary_capped_filtered) ===")
trades = [json.loads(l) for l in (PLOG / "negfund_trades.jsonl").read_text().splitlines() if l.strip()]
pcf = [t for t in trades if t.get("variant") == "primary_capped_filtered"]
open_map = {}
closed = []
for t in pcf:
    c = t["coin"]
    m = t.get("bar_mode") or "legacy_untagged"
    if t["action"] == "entry":
        open_map[c] = {**t, "_mode": m}
    elif t["action"] == "exit":
        en = open_map.pop(c, None)
        closed.append((en, {**t, "_mode": m}))

by_pm = {}
for en, ex in closed:
    pm = f"{en['_mode'] if en else '?'}->{ex['_mode']}"
    pnl = float(ex.get("pnl_usd", 0.0))
    bps = float(ex.get("net_taker_bps", 0.0))
    gmid = float(ex.get("gross_mid_ret", 0.0)) * 1e4
    fund = float(ex.get("net_fund_rate", 0.0)) * 1e4
    by_pm.setdefault(pm, []).append((pnl, bps, gmid, fund))
    print(f"  {ex['coin']:7s} | {pm:28s} | bars={ex.get('bars_held'):2d} | pnl={pnl:+.4f} ({bps:+7.1f} bps) | mid={gmid:+7.1f} fund={fund:+6.1f} | {ex.get('reason')}")
print("Summary by mode pair:")
tot_pnl = 0.0
for pm, rows in by_pm.items():
    s = sum(r[0] for r in rows)
    tot_pnl += s
    mbps = np.mean([r[1] for r in rows])
    print(f"  {pm:28s}: n={len(rows)}, sum_pnl={s:+.4f} USD, mean_net_bps={mbps:+.1f}")
print(f"Total closed PnL: {tot_pnl:+.4f} USD across {len(closed)} trades (wins={sum(1 for _,ex in closed if ex.get('pnl_usd',0)>0)})")

# ==============================================================================
# 2. Negfund Pillar 1B delay decay on cached panel_4h.pkl (0h, +4h, +8h, +12h)
# ==============================================================================
print("\n=== 2. PILLAR 1B DELAY DECAY — FULL CACHED 4H PANEL ===")
panel = pickle.load(open(ALT_DATA / "panel_4h.pkl", "rb"))
grid = panel["grid"]
all_coins = list(panel["coins"])
c2i = {c: idx for idx, c in enumerate(all_coins)}
coins = [c for c in all_coins if c not in ("BTC", "ETH", "SOL")]
close_df = pd.DataFrame(panel["close"], index=grid, columns=all_coins)
vol_df = pd.DataFrame(panel["vol_usd"], index=grid, columns=all_coins)
fund_df = pd.DataFrame(panel["fund_4h"], index=grid, columns=all_coins)
btc_close = close_df["BTC"]
btc_fund = fund_df["BTC"]

# Compute trailing 7d avg daily vol (42 x 4h bars * 6 = daily avg USD)
vol7d_daily = vol_df.rolling(42, min_periods=21).mean() * 6.0
# Annualized 4h funding
ann_f4h = fund_df * 6.0 * 365.0

# Extract Pillar 1B signals (-200% <= ann_f4h <= -75%), no overlap per coin, exit first bar > 0% or 42 bars
signals = []
n_grid = len(grid)
for c in coins:
    if c not in close_df.columns or c not in fund_df.columns:
        continue
    af = ann_f4h[c].values
    cl = close_df[c].values
    v7 = vol7d_daily[c].values
    ff = fund_df[c].values
    bc = btc_close.values
    bf = btc_fund.values
    i = 42
    while i < n_grid - 6:
        a = af[i]
        v = v7[i]
        if np.isfinite(a) and np.isfinite(v) and v >= 200_000.0 and (-2.00 <= a <= -0.75) and np.isfinite(cl[i]) and np.isfinite(bc[i]):
            # find exit bar j > i where af[j] > 0 or j == i + 42
            j = i + 1
            while j < n_grid and j < i + 42:
                if np.isfinite(af[j]) and af[j] > 0.0:
                    break
                j += 1
            if j < n_grid and np.isfinite(cl[j]) and np.isfinite(bc[j]) and (j - i) >= 1:
                signals.append((c, i, j, float(a)))
                i = j + 1
                continue
        i += 1

print(f"Total Pillar 1B signals on 4h panel: {len(signals)} ({grid[0].strftime('%Y-%m-%d')} -> {grid[-1].strftime('%Y-%m-%d')})")

# Compare gross BTC-hedged return + net funding when entering at bar i+d vs exiting at j
# Also check entering at i+d and exiting at j+d (shifted execution!)
taker_rt_bps = 18.0 + 10.0  # approx 4*4.5=18bps fees + ~10bps spread drag (exact live check compares differences!)
for label, mode in [("Delayed ENTRY only (exit on time at j)", "entry_only"), ("Delayed BOTH entry (i+d) & exit (j+d)", "both")]:
    print(f"\n  [{label}]")
    for d in [0, 1, 2, 3]:  # bars of 4h
        rets_price, rets_fund, rets_tot = [], [], []
        for c, i, j, _ in signals:
            ei = i + d
            xj = j + (d if mode == "both" else 0)
            if ei >= xj or xj >= n_grid:
                continue
            p_in, p_out = close_df[c].iat[ei], close_df[c].iat[xj]
            b_in, b_out = btc_close.iat[ei], btc_close.iat[xj]
            if not (np.isfinite(p_in) and np.isfinite(p_out) and np.isfinite(b_in) and np.isfinite(b_out) and p_in > 0 and b_in > 0):
                continue
            price_ret = (p_out / p_in - 1.0) - (b_out / b_in - 1.0)
            # funding received by long alt + short btc over (ei, xj]
            alt_f = np.nansum(fund_df[c].iloc[ei+1:xj+1].values)
            btc_f = np.nansum(btc_fund.iloc[ei+1:xj+1].values)
            fund_ret = -alt_f + btc_f  # long pays positive funding, receives negative
            rets_price.append(price_ret * 1e4)
            rets_fund.append(fund_ret * 1e4)
            rets_tot.append((price_ret + fund_ret) * 1e4 - taker_rt_bps)
        n_s = len(rets_tot)
        print(f"    +{d*4:2d}h ({d} bars): n={n_s:4d} | price={np.mean(rets_price):+6.1f} bps | fund={np.mean(rets_fund):+6.1f} bps | gross={np.mean(rets_price)+np.mean(rets_fund):+6.1f} bps | est_net={np.mean(rets_tot):+6.1f} bps | win={(np.mean(np.array(rets_tot)>0)*100):.1f}%")

# ==============================================================================
# 3. Exact INTRADAY negfund decay (0m, +15m, +1h, +2h, +4h) via HL candleSnapshot
# ==============================================================================
print("\n=== 3. EXACT INTRADAY NEGFUND DECAY (LIVE HL 1H & 15M CANDLES) ===")
now_ms = int(time.time() * 1000)
# 1h candles cover ~205 days (~5000h)
cutoff_1h = pd.Timestamp(now_ms - 195 * 86400 * 1000, unit="ms", tz="UTC")
cutoff_15m = pd.Timestamp(now_ms - 50 * 86400 * 1000, unit="ms", tz="UTC")

sigs_1h = [(c, grid[i], grid[j], a) for c, i, j, a in signals if grid[i] >= cutoff_1h]
sigs_15m = [(c, grid[i], grid[j], a) for c, i, j, a in signals if grid[i] >= cutoff_15m]
print(f"Signals in HL 1h retention (~195d): {len(sigs_1h)} | in HL 15m retention (~50d): {len(sigs_15m)}")

# Sample up to 120 most recent signals for 1h (all if <=120) and ALL for 15m
# Note: in panel_4h, bar timestamp grid[i] is bar open or bar close? Check study1 / bar spacing!
# Let's check exact diff: grid[i] + 4h if open, or grid[i] if close. We can measure both offsets around grid[i]!
# Check funding alignment from panel_4h
sig_coins_1h = sorted({c for c, _, _, _ in sigs_1h})
min_t_1h = int(min(t for _, t, _, _ in sigs_1h).timestamp() * 1000) - 3600*1000 if sigs_1h else 0
max_t_1h = int(max(t for _, _, t, _ in sigs_1h).timestamp() * 1000) + 8*3600*1000 if sigs_1h else 0

print(f"Fetching HL 1h candles for {len(sig_coins_1h)+1} coins...")
candles_1h = {"BTC": fetch_candles("BTC", "1h", min_t_1h, max_t_1h)}
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(fetch_candles, c, "1h", min_t_1h, max_t_1h): c for c in sig_coins_1h}
    for f in as_completed(futs):
        candles_1h[futs[f]] = f.result()

# Determine whether grid[i] is bar_open or bar_close by comparing close_df to HL 1h candle close at grid[i] vs grid[i]+3h
match_open, match_close = 0, 0
for c, t_in, _, _ in sigs_1h[:25]:
    tms = int(t_in.timestamp() * 1000)
    cc = candles_1h.get(c, {})
    p_panel = close_df[c].loc[t_in]
    # if grid[i] is bar_open: bar covers [t, t+4h), close is at candle t+3h close (or candle t+4h open)
    # if grid[i] is bar_close: bar covers [t-4h, t), close is at candle t-1h close (or candle t open)
    if (tms + 3*3600*1000) in cc and abs(cc[tms + 3*3600*1000][1] - p_panel) / p_panel < 0.005:
        match_open += 1
    if (tms - 3600*1000) in cc and abs(cc[tms - 3600*1000][1] - p_panel) / p_panel < 0.005:
        match_close += 1
print(f"Panel timestamp alignment check (n=25): match_bar_OPEN={match_open}, match_bar_CLOSE={match_close}")
# bar_end_ms = t_in + 4h if bar_open else t_in
is_bar_open = match_open >= match_close
shift_to_end_ms = 4 * 3600 * 1000 if is_bar_open else 0

print("\n  [HL 1H exact intraday entry-delay curve (0h, +1h, +2h, +4h after 4h close; fixed exit at j)]")
# Note: open of candle at bar_end_ms = price at +0h; open of bar_end_ms+1h = +1h; open of bar_end_ms+2h = +2h; open of bar_end_ms+4h = +4h
# Exit at open of bar_end_exit_ms (same as close of prior bar)
btc_1h = candles_1h["BTC"]
for off_h in [0, 1, 2, 4]:
    price_rets, fund_rets = [], []
    for c, t_in, t_out, _ in sigs_1h:
        cc = candles_1h.get(c, {})
        en_ms = int(t_in.timestamp() * 1000) + shift_to_end_ms + off_h * 3600 * 1000
        ex_ms = int(t_out.timestamp() * 1000) + shift_to_end_ms
        if en_ms >= ex_ms:
            continue
        if en_ms not in cc or ex_ms not in cc or en_ms not in btc_1h or ex_ms not in btc_1h:
            continue
        p0, p1 = cc[en_ms][0], cc[ex_ms][0]
        b0, b1 = btc_1h[en_ms][0], btc_1h[ex_ms][0]
        if p0 <= 0 or b0 <= 0:
            continue
        pret = ((p1 / p0 - 1.0) - (b1 / b0 - 1.0)) * 1e4
        # Approximate funding loss in first off_h hours linearly from entry bar (exact hourly check for 15m below)
        price_rets.append(pret)
    if price_rets:
        print(f"    +{off_h}h: n={len(price_rets):3d} | mean_price_ret={np.mean(price_rets):+6.1f} bps | med={np.median(price_rets):+6.1f} bps")

# Delta vs 0h on identical matched subset (exact paired difference — removes sample composition noise!)
print("  [PAIRED delta vs +0h on IDENTICAL events (1h candles, fixed exit)]")
paired = {1: [], 2: [], 4: []}
for c, t_in, t_out, _ in sigs_1h:
    cc = candles_1h.get(c, {})
    base_ms = int(t_in.timestamp() * 1000) + shift_to_end_ms
    ex_ms = int(t_out.timestamp() * 1000) + shift_to_end_ms
    if base_ms not in cc or base_ms not in btc_1h or ex_ms not in cc or ex_ms not in btc_1h:
        continue
    p_base, b_base = cc[base_ms][0], btc_1h[base_ms][0]
    for off_h in [1, 2, 4]:
        en_ms = base_ms + off_h * 3600 * 1000
        if en_ms >= ex_ms or en_ms not in cc or en_ms not in btc_1h:
            continue
        # Missed first off_h move = (p_en/p_base - 1) - (b_en/b_base - 1)
        missed = ((cc[en_ms][0] / p_base - 1.0) - (btc_1h[en_ms][0] / b_base - 1.0)) * 1e4
        paired[off_h].append(missed)
for off_h in [1, 2, 4]:
    arr = np.array(paired[off_h])
    if len(arr):
        se = arr.std(ddof=1) / math.sqrt(len(arr))
        print(f"    0h -> +{off_h}h price move (missed if delayed): n={len(arr):3d} | mean={arr.mean():+6.1f} bps (±{se:.1f} SE) | med={np.median(arr):+6.1f} bps")

# Now HL 15m candles (last ~50d) for 0m -> +15m, +30m, +1h, +2h, +4h!
if sigs_15m:
    sig_coins_15m = sorted({c for c, _, _, _ in sigs_15m})
    min_t_15m = int(min(t for _, t, _, _ in sigs_15m).timestamp() * 1000) - 3600*1000
    max_t_15m = int(max(t for _, t, _, _ in sigs_15m).timestamp() * 1000) + 6*3600*1000
    print(f"\n  Fetching HL 15m candles for {len(sig_coins_15m)+1} coins ({len(sigs_15m)} signals in last 50d)...")
    candles_15m = {"BTC": fetch_candles("BTC", "15m", min_t_15m, max_t_15m)}
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(fetch_candles, c, "15m", min_t_15m, max_t_15m): c for c in sig_coins_15m}
        for f in as_completed(futs):
            candles_15m[futs[f]] = f.result()
    btc_15m = candles_15m["BTC"]
    print("  [PAIRED 0m -> +Xm BTC-hedged price move (positive = short-covering bounce MISSED by waiting!)]")
    for mins in [15, 30, 60, 120, 240]:
        vals = []
        for c, t_in, _, _ in sigs_15m:
            cc = candles_15m.get(c, {})
            b_ms = int(t_in.timestamp() * 1000) + shift_to_end_ms
            e_ms = b_ms + mins * 60 * 1000
            if b_ms in cc and e_ms in cc and b_ms in btc_15m and e_ms in btc_15m:
                p0, p1 = cc[b_ms][0], cc[e_ms][0]
                bt0, bt1 = btc_15m[b_ms][0], btc_15m[e_ms][0]
                if p0 > 0 and bt0 > 0:
                    vals.append(((p1 / p0 - 1.0) - (bt1 / bt0 - 1.0)) * 1e4)
        if vals:
            arr = np.array(vals)
            se = arr.std(ddof=1) / math.sqrt(len(arr)) if len(arr) > 1 else 0.0
            print(f"    0m -> +{mins:3d}m: n={len(arr):3d} | mean={arr.mean():+6.1f} bps (±{se:.1f} SE) | med={np.median(arr):+6.1f} bps")

# ==============================================================================
# 4. hl_unlock_paper delay sensitivity (0h, +2h, +4h, +8h, +12h, +24h)
# ==============================================================================
print("\n=== 4. UNLOCK CLIFF-SHORT DELAY SENSITIVITY ([-7d, 0d], 1:1 BTC hedged) ===")
df_u = pd.read_csv(UNL_DATA / "cliff_net_decomposed.csv")
for tier in [3.0, 5.0]:
    sub = df_u[df_u["pct_unlocked"] >= tier].dropna(subset=["pre_7_0_net_taker", "pre_7_p1_net_taker", "pre_7_m1_net_taker"])
    print(f"  Full sample >={tier:.0f}% (n={len(sub)}): T-7d..T0={sub['pre_7_0_net_taker'].mean()*100:+.2f}% | T-6d..T+1d={sub['pre_7_p1_net_taker'].mean()*100:+.2f}% | T-8d..T-1d={sub['pre_7_m1_net_taker'].mean()*100:+.2f}%")

# Exact hourly delay test on recent >=3% events within HL 1h candle window (~Jun 15 - Dec 15, 2026)
df_rec = df_u[(df_u["pct_unlocked"] >= 3.0) & (df_u["event_date"] >= "2026-06-20")].copy()
print(f"  Recent >=3% events (event_date >= 2026-06-20): {len(df_rec)} ({sum(df_rec['pct_unlocked']>=5)} >=5%)")
if len(df_rec):
    rec_coins = sorted(set(df_rec["hl_coin"].tolist()))
    min_u = int((pd.to_datetime(df_rec["event_date"]).min() - pd.Timedelta(days=8)).timestamp() * 1000)
    max_u = int((pd.to_datetime(df_rec["event_date"]).max() + pd.Timedelta(days=2)).timestamp() * 1000)
    ucand = {"BTC": fetch_candles("BTC", "1h", min_u, max_u)}
    missing_c = [c for c in rec_coins if c not in candles_1h]
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(fetch_candles, c, "1h", min_u, max_u): c for c in rec_coins}
        for f in as_completed(futs):
            ucand[futs[f]] = f.result()
    ubtc = ucand["BTC"]
    for tier in [3.0, 5.0]:
        sub_r = df_rec[df_rec["pct_unlocked"] >= tier]
        print(f"  [Recent HL 1h exact delay curve, >={tier:.0f}% (Jun–Dec 2026, max n={len(sub_r)}) — gross BTC-hedged SHORT alt + LONG BTC]")
        base_rets = {}
        for off_h in [0, 2, 4, 8, 12, 24]:
            vals, diffs = [], []
            for _, row in sub_r.iterrows():
                c = row["hl_coin"]
                cc = ucand.get(c, {})
                ev_dt = pd.Timestamp(row["event_date"], tz="UTC")
                t_in_0 = int((ev_dt - pd.Timedelta(days=7)).timestamp() * 1000)
                t_in = t_in_0 + off_h * 3600 * 1000
                t_out = int(ev_dt.timestamp() * 1000)
                if t_in not in cc or t_out not in cc or t_in not in ubtc or t_out not in ubtc:
                    continue
                alt_ret = cc[t_out][0] / cc[t_in][0] - 1.0
                btc_ret = ubtc[t_out][0] / ubtc[t_in][0] - 1.0
                short_hedged = (-alt_ret + btc_ret) * 100.0  # pct
                vals.append(short_hedged)
                key = (c, row["event_date"])
                if off_h == 0:
                    base_rets[key] = short_hedged
                elif key in base_rets:
                    diffs.append(short_hedged - base_rets[key])
            if vals:
                d_str = f"delta_vs_0h={np.mean(diffs):+.2f}% (med {np.median(diffs):+.2f}%)" if diffs else "baseline"
                print(f"    +{off_h:2d}h entry delay: n={len(vals):2d} | mean={np.mean(vals):+.2f}% | med={np.median(vals):+.2f}% | win={(np.mean(np.array(vals)>0)*100):.1f}% | {d_str}")
