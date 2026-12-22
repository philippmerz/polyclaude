#!/usr/bin/env python3
"""
04_h3_funding_session_micro.py
Hypothesis 3: Hourly Funding-Settlement Microstructure (15m) & CEX 00/08/16 UTC / Session Boundaries (15m & 1h).
Strict zero lookahead, empirical L2 spreads, exact HL Tier 0 costs, chronological IS/OOS splits.
"""
import numpy as np
import pandas as pd

D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"
uni = pd.read_csv(f"{D}/universe.csv").set_index("coin")
hl15 = pd.read_pickle(f"{D}/hl_15m.pkl")
bp15 = pd.read_pickle(f"{D}/bn_perp_15m.pkl")
hl1h = pd.read_pickle(f"{D}/hl_1h.pkl")
f1h  = pd.read_pickle(f"{D}/hl_funding_1h.pkl")

TAKER_BPS = 4.5
MAKER_BPS = 1.5

def get_hs(coin):
    if coin in uni.index and pd.notna(uni.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (uni.loc[coin, "buy50_slip_bps"] + uni.loc[coin, "sell50_slip_bps"]))
    return 6.0

def block_bootstrap_ci(series, block_len=5, n_boot=1000, seed=42):
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 10: return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    n = len(arr); nb = int(np.ceil(n / block_len))
    means = np.array([arr[np.concatenate([np.arange(s, min(s+block_len, n)) for s in rng.integers(0, max(1, n-block_len+1), size=nb)])[:n]].mean() for _ in range(n_boot)])
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))

# ==============================================================================
# PART 3A: Hourly Funding Settlement Microstructure on 15m bars (:00, :15, :30, :45)
# ==============================================================================
print("=== H3A: 15m Hourly Funding-Settlement Microstructure (IS < Nov 26, OOS >= Nov 26) ===")
btc15 = hl15["BTC"][["t", "o", "c"]].copy()
btc15["btc_ret_bps"] = ((btc15["c"] / btc15["o"]) - 1.0) * 1e4
btc15_map = btc15.set_index("t")["btc_ret_bps"]

SPLIT_15 = int(pd.Timestamp("2026-11-26", tz="UTC").timestamp() * 1000)
rows = []
for coin in sorted(set(hl15.keys()) & set(f1h.keys())):
    if coin == "BTC": continue
    df = hl15[coin][["t", "o", "c"]].sort_values("t").copy()
    df["ret_bps"] = ((df["c"] / df["o"]) - 1.0) * 1e4
    df["btc_ret"] = df["t"].map(btc15_map)
    df["rel_bps"] = df["ret_bps"] - df["btc_ret"]
    df["min"] = ((df["t"] // 60_000) % 60).astype(int)
    df["hr_utc"] = ((df["t"] // 3600_000) % 24).astype(int)
    # Causal funding: use the PREVIOUS hour's settled fundingRate (known strictly before current hour!)
    fdf = f1h[coin][["time", "fundingRate"]].copy()
    fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
    fmap = fdf.groupby("hr")["fundingRate"].last()
    cur_hr = (df["t"] // 3600_000) * 3600_000
    df["prev_fr_ann"] = (cur_hr - 3600_000).map(fmap) * 8760 * 100.0
    df["cur_fr_bps"] = cur_hr.map(fmap) * 1e4
    df["coin"] = coin
    df["hs"] = get_hs(coin)
    df["is_oos"] = df["t"] >= SPLIT_15
    rows.append(df)

p15 = pd.concat(rows, ignore_index=True).dropna(subset=["prev_fr_ann", "rel_bps"])
print(f"15m funding-aligned panel: {len(p15):,} rows, {p15['coin'].nunique()} coins")

for lbl, cond in [
    ("High Pos Funding (prev > +50%/yr)", p15["prev_fr_ann"] > 50),
    ("Extr Pos Funding (prev > +100%/yr)", p15["prev_fr_ann"] > 100),
    ("High Neg Funding (prev < -50%/yr)", p15["prev_fr_ann"] < -50),
    ("Extr Neg Funding (prev < -100%/yr)", p15["prev_fr_ann"] < -100),
]:
    sub = p15[cond]
    print(f"\n  {lbl} (Total bars={len(sub)}, coins={sub['coin'].nunique()}):")
    print(f"  {'Minute':>6s} | {'IS_N':>5s} {'IS_Raw':>7s} {'IS_Rel':>7s} | {'OOS_N':>5s} {'OOS_Raw':>7s} {'OOS_Rel':>7s} {'OOS_Rel_95%CI':>18s} {'AvgFrBps':>8s}")
    for m in [45, 0, 15, 30]:
        sm = sub[sub["min"] == m]
        si, so = sm[~sm["is_oos"]], sm[sm["is_oos"]]
        ci = block_bootstrap_ci(so.sort_values("t")["rel_bps"].to_numpy(), block_len=5)
        print(f"  :{m:02d}    | {len(si):5d} {si['ret_bps'].mean():+7.2f} {si['rel_bps'].mean():+7.2f} | {len(so):5d} {so['ret_bps'].mean():+7.2f} {so['rel_bps'].mean():+7.2f} [{ci[0]:+7.2f},{ci[1]:+7.2f}] {so['cur_fr_bps'].mean():+8.2f}")

# ==============================================================================
# PART 3B: CEX 8h Funding Timestamps (00:00, 08:00, 16:00 UTC) Basis & Return Check
# ==============================================================================
print("\n=== H3B: CEX 8h Funding Timestamps (00/08/16 UTC) HL-BN Basis Sawtooth & Return Check (15m) ===")
b_rows = []
for coin in sorted(set(hl15.keys()) & set(bp15.keys())):
    if coin == "BTC": continue
    m = hl15[coin][["t", "o", "c"]].merge(bp15[coin][["t", "o", "c"]], on="t", suffixes=("_hl", "_bn"))
    if len(m) < 500 or abs((m["c_hl"]/m["c_bn"]).median() - 1.0) > 0.05: continue
    m["basis_bps"] = ((m["c_hl"] / m["c_bn"]) - 1.0) * 1e4
    m["dbasis"] = m["basis_bps"].diff()
    m["ret_hl"] = ((m["c_hl"] / m["o_hl"]) - 1.0) * 1e4
    m["hr"] = ((m["t"] // 3600_000) % 24).astype(int)
    m["min"] = ((m["t"] // 60_000) % 60).astype(int)
    m["is_cex_ts"] = m["hr"].isin([0, 8, 16]) & (m["min"] == 0)
    m["is_pre_cex"] = m["hr"].isin([23, 7, 15]) & (m["min"] == 45)
    m["is_oos"] = m["t"] >= SPLIT_15
    m["coin"] = coin
    b_rows.append(m)
pb = pd.concat(b_rows, ignore_index=True)
for lbl, col in [("Pre-CEX (:45 before 00/08/16)", "is_pre_cex"), ("At-CEX (:00 at 00/08/16)", "is_cex_ts")]:
    s = pb[pb[col]]
    si, so = s[~s["is_oos"]], s[s["is_oos"]]
    print(f"  {lbl:30s} | IS: ret={si['ret_hl'].mean():+6.2f} dbasis={si['dbasis'].mean():+5.2f} (N={len(si)}) | OOS: ret={so['ret_hl'].mean():+6.2f} dbasis={so['dbasis'].mean():+5.2f} (N={len(so)})")

# ==============================================================================
# PART 3C: Hour-of-Day & Session-Boundary Seasonality on 1h Panel (208d, 82 coins)
# ==============================================================================
print("\n=== H3C: Hour-of-Day & Session Seasonality (1h panel, 82 coins; IS < Sep 15, OOS >= Sep 15) ===")
SPLIT_1H = int(pd.Timestamp("2026-09-15", tz="UTC").timestamp() * 1000)
btc1h = hl1h["BTC"][["t", "o", "c"]].copy()
btc1h["btc_ret"] = ((btc1h["c"] / btc1h["o"]) - 1.0) * 1e4
btc1h_map = btc1h.set_index("t")["btc_ret"]

h_rows = []
for coin, df in hl1h.items():
    if coin == "BTC" or len(df) < 500: continue
    m = df[["t", "o", "c"]].sort_values("t").copy()
    m["ret_bps"] = ((m["c"] / m["o"]) - 1.0) * 1e4
    m["rel_bps"] = m["ret_bps"] - m["t"].map(btc1h_map)
    m["hr"] = ((m["t"] // 3600_000) % 24).astype(int)
    m["is_oos"] = m["t"] >= SPLIT_1H
    m["coin"] = coin
    h_rows.append(m)
ph = pd.concat(h_rows, ignore_index=True).dropna(subset=["rel_bps"])

# Collapse to calendar-hour equal-weighted cross-sectional mean first (proper date-clustered stats!)
cal_hr = ph.groupby(["t", "hr", "is_oos"]).agg(ew_raw=("ret_bps", "mean"), ew_rel=("rel_bps", "mean")).reset_index()

print("  UTC Session Summary (calendar-time EW across 81 alts, bps per hour):")
cal_hr["sess"] = np.where(cal_hr["hr"] < 8, "Asia (00-08)", np.where(cal_hr["hr"] < 16, "EU (08-16)", "US (16-24)"))
for sess in ["Asia (00-08)", "EU (08-16)", "US (16-24)"]:
    si = cal_hr[(cal_hr["sess"] == sess) & (~cal_hr["is_oos"])]
    so = cal_hr[(cal_hr["sess"] == sess) & (cal_hr["is_oos"])]
    ci_raw = block_bootstrap_ci(so["ew_raw"].to_numpy(), block_len=8)
    ci_rel = block_bootstrap_ci(so["ew_rel"].to_numpy(), block_len=8)
    print(f"  {sess:14s} | IS raw={si['ew_raw'].mean():+5.2f} rel={si['ew_rel'].mean():+5.2f} | OOS raw={so['ew_raw'].mean():+5.2f} [{ci_raw[0]:+5.2f},{ci_raw[1]:+5.2f}] | OOS rel={so['ew_rel'].mean():+5.2f} [{ci_rel[0]:+5.2f},{ci_rel[1]:+5.2f}]")

print("\n  Top/Bottom UTC Hours (consistency check IS vs OOS on EW rel_bps):")
hr_agg = cal_hr.groupby(["hr", "is_oos"])["ew_rel"].mean().unstack()
hr_agg.columns = ["IS_rel", "OOS_rel"]
hr_agg["same_sign"] = (hr_agg["IS_rel"] * hr_agg["OOS_rel"]) > 0
corr_hr = hr_agg["IS_rel"].corr(hr_agg["OOS_rel"])
print(f"  IS-vs-OOS correlation across 24 UTC hours: r = {corr_hr:+.3f}, same_sign = {hr_agg['same_sign'].sum()}/24")
print(hr_agg.sort_values("IS_rel", ascending=False).head(5).round(2).to_string())
print(hr_agg.sort_values("IS_rel", ascending=True).head(5).round(2).to_string())
