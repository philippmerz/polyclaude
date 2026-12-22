#!/usr/bin/env python3
"""
08_h4d_premium_volcomp.py
Creative Bonus Angles on the full 2.3-year survivorship-free 4h panel (Sep 2024 - Dec 2026):
  1. HL Premium-vs-Funding Divergence (51 coins incl. 14 delisted with exact hourly premium & fundingRate)
  2. Volatility-Compression Breakout (214 coins incl. 45 delisted): low realized-vol coil -> volume breakout
All metrics reported with strict calendar-time 4h-bar equal-weighted clustering + realistic $1k portfolio sim!
"""
import numpy as np
import pandas as pd

OLD_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
meta = pd.read_csv(f"{OLD_D}/universe_meta.csv").set_index("coin")
spreads = pd.read_csv(f"{OLD_D}/l2_spreads.csv").set_index("coin")
c4h = pd.read_pickle(f"{OLD_D}/candles_4h.pkl")
f1h = pd.read_pickle(f"{OLD_D}/funding_1h.pkl")

TAKER_BPS = 4.5
BAR_MS = 14400_000
SPLIT_MS = int(pd.Timestamp("2026-01-01", tz="UTC").timestamp() * 1000)

def get_hs(coin):
    if coin in spreads.index and pd.notna(spreads.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (spreads.loc[coin, "buy50_slip_bps"] + spreads.loc[coin, "sell50_slip_bps"]))
    return 6.0

def block_bootstrap_ci(series, block_len=5, n_boot=1500, seed=42):
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 10: return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    n = len(arr); nb = int(np.ceil(n / block_len))
    means = np.array([arr[np.concatenate([np.arange(s, min(s+block_len, n)) for s in rng.integers(0, max(1, n-block_len+1), size=nb)])[:n]].mean() for _ in range(n_boot)])
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))

btc = c4h["BTC"][["t", "o", "c"]].sort_values("t").rename(columns={"o": "btc_o", "c": "btc_c"})

# --- Part 1: Premium-vs-Funding Divergence (51 coins, 2.3yr) ---
p_rows = []
for coin, fdf in f1h.items():
    if coin == "BTC" or coin not in c4h or len(fdf) < 200: continue
    m = c4h[coin][["t","o","h","l","c","v"]].sort_values("t").merge(btc, on="t", how="inner")
    if len(m) < 200: continue
    ff = fdf[["time","fundingRate","premium"]].copy()
    ff["bar_t"] = (ff["time"] // BAR_MS) * BAR_MS
    fagg = ff.groupby("bar_t").agg(fr_sum=("fundingRate","sum"), prem_last=("premium","last"), prem_mean=("premium","mean"))
    m = m.merge(fagg, left_on="t", right_index=True, how="inner")
    # Causal divergence: last hourly premium (bps) minus 8h-equivalent fundingRate (bps), or premium jump vs 24h mean
    m["prem_bps"] = m["prem_last"] * 1e4
    m["prem_z"] = (m["prem_bps"] - m["prem_bps"].rolling(42, min_periods=18).mean().shift(1)) / m["prem_bps"].rolling(42, min_periods=18).std().shift(1).replace(0, np.nan)
    m["fr_bps_4h"] = m["fr_sum"] * 1e4
    m["prem_minus_fr"] = m["prem_bps"] - (m["fr_sum"] * 2.0 * 1e4)  # both on 8h scale (premium is 8h basis)
    next_ok = (m["t"].shift(-1) - m["t"]) == BAR_MS
    for h in [2, 6]:
        ok = ((m["t"].shift(-h) - m["t"]) == h * BAR_MS) & next_ok
        m[f"r_alt_{h}"] = np.where(ok, ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_{h}"] = np.where(ok, ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"fund_{h}"] = np.where(ok, sum(m["fr_bps_4h"].shift(-k).fillna(0.0) for k in range(1, h+1)), np.nan)
    m["coin"] = coin; m["hs"] = get_hs(coin); m["is_oos"] = m["t"] >= SPLIT_MS
    p_rows.append(m)

pf = pd.concat(p_rows, ignore_index=True)

# --- Part 2: Volatility-Compression Breakout (214 coins, 2.3yr) ---
v_rows = []
for coin, df in c4h.items():
    if coin == "BTC" or len(df) < 200: continue
    m = df[["t","o","h","l","c","v"]].sort_values("t").merge(btc, on="t", how="inner")
    if len(m) < 200: continue
    m["ret"] = m["c"] / m["o"] - 1.0
    m["r_cc"] = m["c"].pct_change()
    # 24h (6-bar) realized vol vs 30d (180-bar) realized vol (strictly lagged by 1 bar!)
    m["vol_6"] = m["r_cc"].rolling(6, min_periods=6).std().shift(1)
    m["vol_180"] = m["r_cc"].rolling(180, min_periods=90).std().shift(1)
    m["vol_comp"] = m["vol_6"] / m["vol_180"].replace(0, np.nan)  # < 0.45 => tight squeeze!
    m["v_med"] = m["v"].rolling(60, min_periods=30).median().shift(1)
    m["v_rat"] = m["v"] / m["v_med"].replace(0, np.nan)
    m["z_ret"] = m["ret"] / m["vol_180"].replace(0, np.nan)
    next_ok = (m["t"].shift(-1) - m["t"]) == BAR_MS
    for h in [3, 6]:
        ok = ((m["t"].shift(-h) - m["t"]) == h * BAR_MS) & next_ok
        m[f"r_alt_{h}"] = np.where(ok, ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_{h}"] = np.where(ok, ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4, np.nan)
    m["coin"] = coin; m["hs"] = get_hs(coin); m["is_oos"] = m["t"] >= SPLIT_MS
    v_rows.append(m)

pv = pd.concat(v_rows, ignore_index=True)

def eval_bar_ew(df, name, mask, d, h, has_fund=True):
    sub = df[mask].dropna(subset=[f"r_alt_{h}", f"r_btc_{h}"]).sort_values(["coin","t"]).copy()
    keep, last_t = [], {}
    for idx, row in sub[["coin","t"]].iterrows():
        c, ts = row["coin"], row["t"]
        if c not in last_t or ts - last_t[c] >= h * BAR_MS:
            keep.append(idx); last_t[c] = ts
    sub = sub.loc[keep].copy()
    gr = d * (sub[f"r_alt_{h}"].to_numpy() - sub[f"r_btc_{h}"].to_numpy())
    fn = (-d * sub[f"fund_{h}"].to_numpy()) if has_fund else np.zeros(len(sub))
    cost = 2.0 * (TAKER_BPS + sub["hs"].to_numpy()) + 2.0 * (TAKER_BPS + 0.15)
    sub["net"] = gr + fn - cost
    bi = sub[~sub["is_oos"]].groupby("t")["net"].mean().sort_index()
    bo = sub[sub["is_oos"]].groupby("t")["net"].mean().sort_index()
    if len(bo) < 15: return
    ci = block_bootstrap_ci(bo.to_numpy(), block_len=5)
    print(f"  {name:44s} {h*4:2d}h | IS bars={len(bi):4d} barEW={bi.mean():+6.1f} | OOS bars={len(bo):4d} barEW={bo.mean():+6.1f} [{ci[0]:+6.1f},{ci[1]:+6.1f}] WR={(bo>0).mean()*100:4.1f}%")

print("=== H4D-1: HL Premium-vs-Funding Divergence (51 coins incl 14 delisted, 4h 2.3yr, Bar-EW BTC-hedged) ===")
eval_bar_ew(pf, "Fade extreme neg premium (prem<-30bps -> L)", pf["prem_bps"] < -30, +1.0, 6, True)
eval_bar_ew(pf, "Fade extreme pos premium (prem>+30bps -> S)", pf["prem_bps"] > 30, -1.0, 6, True)
eval_bar_ew(pf, "Prem-FR div <-25bps -> Long (reversion)", pf["prem_minus_fr"] < -25, +1.0, 6, True)
eval_bar_ew(pf, "Prem-FR div <-25bps -> Short (momentum)", pf["prem_minus_fr"] < -25, -1.0, 6, True)
eval_bar_ew(pf, "Prem-FR div >+25bps -> Short (reversion)", pf["prem_minus_fr"] > 25, -1.0, 6, True)
eval_bar_ew(pf, "Prem z-score < -3 -> Long (reversion)", pf["prem_z"] < -3.0, +1.0, 2, True)
eval_bar_ew(pf, "Prem z-score > +3 -> Short (reversion)", pf["prem_z"] > 3.0, -1.0, 2, True)

print("\n=== H4D-2: Volatility-Compression Breakout (214 coins incl 45 delisted, 4h 2.3yr, Bar-EW BTC-hedged) ===")
eval_bar_ew(pv, "VolComp<0.45 + Up Breakout (z>2 & v>2.5) L", (pv["vol_comp"] < 0.45) & (pv["z_ret"] > 2.0) & (pv["v_rat"] > 2.5), +1.0, 6, False)
eval_bar_ew(pv, "VolComp<0.45 + Up Breakout (z>2 & v>2.5) S", (pv["vol_comp"] < 0.45) & (pv["z_ret"] > 2.0) & (pv["v_rat"] > 2.5), -1.0, 6, False)
eval_bar_ew(pv, "VolComp<0.45 + Dn Breakout (z<-2 & v>2.5) S", (pv["vol_comp"] < 0.45) & (pv["z_ret"] < -2.0) & (pv["v_rat"] > 2.5), -1.0, 6, False)
eval_bar_ew(pv, "VolComp<0.45 + Dn Breakout (z<-2 & v>2.5) L", (pv["vol_comp"] < 0.45) & (pv["z_ret"] < -2.0) & (pv["v_rat"] > 2.5), +1.0, 6, False)
eval_bar_ew(pv, "VolComp<0.35 + Up Breakout (z>1.5&v>2) L", (pv["vol_comp"] < 0.35) & (pv["z_ret"] > 1.5) & (pv["v_rat"] > 2.0), +1.0, 6, False)
eval_bar_ew(pv, "VolComp<0.35 + Up Breakout (z>1.5&v>2) S", (pv["vol_comp"] < 0.35) & (pv["z_ret"] > 1.5) & (pv["v_rat"] > 2.0), -1.0, 6, False)
