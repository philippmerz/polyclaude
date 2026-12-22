#!/usr/bin/env python3
"""
05_h4_creative_micro.py
Hypothesis 4 (Creative Quant Microstructure Angles):
  4A: CEX-to-HL Lead-Lag at 5m (17d) & 15m (52d)
  4B: Perp-vs-Spot Basis Momentum & Basis-minus-Funding Divergence (1h 208d)
  4C: Venue-Originating Flow Imbalance (HL/Binance relative volume ratio on shocks, 1h 208d)
  4D: HL Hourly Premium (impact price vs oracle) Divergence from Trailing Funding (4h 2.3yr, 51 coins incl. 14 delisted)
"""
import numpy as np
import pandas as pd

OLD_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"

uni = pd.read_csv(f"{D}/universe.csv").set_index("coin")
spreads = pd.read_csv(f"{OLD_D}/l2_spreads.csv").set_index("coin")
hl5  = pd.read_pickle(f"{D}/hl_5m.pkl")
bp5  = pd.read_pickle(f"{D}/bn_perp_5m.pkl")
hl15 = pd.read_pickle(f"{D}/hl_15m.pkl")
bp15 = pd.read_pickle(f"{D}/bn_perp_15m.pkl")
hl1h = pd.read_pickle(f"{D}/hl_1h.pkl")
bp1h = pd.read_pickle(f"{D}/bn_perp_1h.pkl")
bs1h = pd.read_pickle(f"{D}/bn_spot_1h.pkl")
f1h  = pd.read_pickle(f"{D}/hl_funding_1h.pkl")

TAKER_BPS = 4.5
MAKER_BPS = 1.5

def get_hs(coin):
    if coin in spreads.index and pd.notna(spreads.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (spreads.loc[coin, "buy50_slip_bps"] + spreads.loc[coin, "sell50_slip_bps"]))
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
# 4A: CEX-to-HL Lead-Lag at 5m (17d) & 15m (52d)
# ==============================================================================
print("=== H4A: CEX-to-HL Lead-Lag (Binance Perp leads HL Perp at 5m & 15m) ===")
for iv_lbl, hl_d, bn_d, bar_ms, split_str in [
    ("5m (17d)",  hl5,  bp5,  300_000, "2026-12-13 12:00"),
    ("15m (52d)", hl15, bp15, 900_000, "2026-11-26"),
]:
    split_ms = int(pd.Timestamp(split_str, tz="UTC").timestamp() * 1000)
    rows = []
    for c in sorted(set(hl_d.keys()) & set(bn_d.keys())):
        if c == "BTC": continue
        m = hl_d[c][["t","o","c"]].merge(bn_d[c][["t","o","c"]], on="t", suffixes=("_hl","_bn")).sort_values("t")
        if len(m) < 200 or abs((m["c_hl"]/m["c_bn"]).median() - 1.0) > 0.05: continue
        m["r_hl"] = ((m["c_hl"] / m["o_hl"]) - 1.0) * 1e4
        m["r_bn"] = ((m["c_bn"] / m["o_bn"]) - 1.0) * 1e4
        m["lag_gap"] = m["r_bn"] - m["r_hl"]  # positive => BN jumped ahead of HL
        ok = (m["t"].shift(-1) - m["t"]) == bar_ms
        # Causal entry at t+1 OPEN, exit at t+1 CLOSE (1 bar catch-up)
        m["fwd_hl_o"] = np.where(ok, ((m["c_hl"].shift(-1) / m["o_hl"].shift(-1)) - 1.0) * 1e4, np.nan)
        # Also naive t CLOSE -> t+1 CLOSE to quantify sub-second latency decay
        m["fwd_hl_c"] = np.where(ok, ((m["c_hl"].shift(-1) / m["c_hl"]) - 1.0) * 1e4, np.nan)
        m["coin"] = c; m["hs"] = get_hs(c); m["is_oos"] = m["t"] >= split_ms
        rows.append(m)
    df = pd.concat(rows, ignore_index=True).dropna(subset=["fwd_hl_o"])
    print(f"\n  {iv_lbl} ({df['coin'].nunique()} coins, {len(df):,} bars):")
    for thr in [15, 25, 40]:
        sub = df[df["lag_gap"].abs() >= thr].copy()
        d = np.sign(sub["lag_gap"])
        sub["gr_o"] = d * sub["fwd_hl_o"]
        sub["gr_c"] = d * sub["fwd_hl_c"]
        sub["net_t"] = sub["gr_o"] - 2.0 * (TAKER_BPS + sub["hs"])
        sub["net_m"] = sub["gr_o"] - 2.0 * MAKER_BPS
        si, so = sub[~sub["is_oos"]], sub[sub["is_oos"]]
        ci = block_bootstrap_ci(so.sort_values("t")["net_t"].to_numpy(), block_len=5)
        print(f"    |gap|>={thr:2d}bps | IS N={len(si):4d} naiveC={si['gr_c'].mean():+5.1f} causalO={si['gr_o'].mean():+5.1f} netT={si['net_t'].mean():+6.1f} | OOS N={len(so):4d} naiveC={so['gr_c'].mean():+5.1f} causalO={so['gr_o'].mean():+5.1f} netT={so['net_t'].mean():+6.1f} [{ci[0]:+6.1f},{ci[1]:+6.1f}] mkr={so['net_m'].mean():+5.1f}")

# ==============================================================================
# 4B: Perp-vs-Spot Basis Momentum (FOLLOWING the sign we noticed in H1C!)
#     & Venue-Originating Flow Imbalance (4C) on 1h Panel (208d)
# ==============================================================================
print("\n=== H4B & H4C: Perp-vs-Spot Basis Momentum & Venue-Originating Flow Imbalance (1h 208d) ===")
SPLIT_1H = int(pd.Timestamp("2026-09-15", tz="UTC").timestamp() * 1000)
btc1h = hl1h["BTC"][["t","o","c"]].rename(columns={"o":"btc_o","c":"btc_c"})

rows_1h = []
for c in sorted(set(hl1h.keys()) & set(bs1h.keys()) & set(bp1h.keys())):
    if c == "BTC": continue
    m = hl1h[c][["t","o","c","v"]].merge(
        bs1h[c][["t","c"]].rename(columns={"c":"c_spot"}), on="t"
    ).merge(
        bp1h[c][["t","q_vlm"]].rename(columns={"q_vlm":"bn_usd_vlm"}), on="t"
    ).merge(btc1h, on="t").sort_values("t").reset_index(drop=True)
    if len(m) < 500 or abs((m["c"]/m["c_spot"]).median() - 1.0) > 0.05: continue
    m["ps_basis"] = ((m["c"] / m["c_spot"]) - 1.0) * 1e4  # HL perp vs Binance Spot basis (bps)
    m["ps_dm"] = m["ps_basis"] - m["ps_basis"].rolling(72, min_periods=24).median()
    m["ret_1h"] = ((m["c"] / m["o"]) - 1.0) * 1e4
    m["ret_4h"] = ((m["c"] / m["c"].shift(4)) - 1.0) * 1e4
    m["hl_usd_vlm"] = m["v"] * m["c"]
    m["hl_share"] = m["hl_usd_vlm"] / (m["hl_usd_vlm"] + m["bn_usd_vlm"] + 1.0)
    m["hl_share_z"] = (m["hl_share"] - m["hl_share"].rolling(72, min_periods=24).mean().shift(1)) / m["hl_share"].rolling(72, min_periods=24).std().shift(1).replace(0, np.nan)
    # Funding
    if c in f1h and len(f1h[c]) > 50:
        fdf = f1h[c][["time","fundingRate","premium"]].copy()
        fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
        fmap = fdf.groupby("hr")[["fundingRate","premium"]].last()
        hrs = (m["t"] // 3600_000) * 3600_000
        m["fr"] = hrs.map(fmap["fundingRate"]).fillna(0.0)
        m["prem_bps"] = hrs.map(fmap["premium"]) * 1e4
    else:
        m["fr"] = 0.0; m["prem_bps"] = np.nan
    m["fr_bps_8h_eq"] = m["fr"] * 8 * 1e4
    m["basis_minus_fr"] = m["ps_basis"] - m["fr_bps_8h_eq"]

    next_ok = (m["t"].shift(-1) - m["t"]) == 3600_000
    for h in [4, 12, 24]:
        ok = ((m["t"].shift(-h) - m["t"]) == h * 3600_000) & next_ok
        m[f"r_alt_{h}"] = np.where(ok, ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_{h}"] = np.where(ok, ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"fund_{h}"] = np.where(ok, sum(m["fr"].shift(-k).fillna(0.0) for k in range(1, h+1)) * 1e4, np.nan)
    m["coin"] = c; m["hs"] = get_hs(c); m["is_oos"] = m["t"] >= SPLIT_1H
    rows_1h.append(m)

p1 = pd.concat(rows_1h, ignore_index=True)
print(f"1h Spot+Volume aligned panel: {len(p1):,} rows, {p1['coin'].nunique()} coins")

def eval_1h(name, mask, direction_arr, h, hedged=True):
    sub = p1[mask].copy()
    sub["dir"] = direction_arr[mask] if isinstance(direction_arr, np.ndarray) else direction_arr
    sub = sub.dropna(subset=[f"r_alt_{h}", f"r_btc_{h}"]).sort_values(["coin", "t"])
    keep, last_t = [], {}
    for idx, row in sub[["coin", "t"]].iterrows():
        c, ts = row["coin"], row["t"]
        if c not in last_t or ts - last_t[c] >= h * 3600_000:
            keep.append(idx); last_t[c] = ts
    sub = sub.loc[keep].copy()
    d = sub["dir"].to_numpy()
    gross = d * (sub[f"r_alt_{h}"].to_numpy() - (sub[f"r_btc_{h}"].to_numpy() if hedged else 0.0))
    fund = -d * sub[f"fund_{h}"].to_numpy()
    cost = 2.0 * (TAKER_BPS + sub["hs"].to_numpy()) + (2.0 * (TAKER_BPS + 0.15) if hedged else 0.0)
    sub["gross"] = gross; sub["fund"] = fund; sub["net_t"] = gross + fund - cost
    si, so = sub[~sub["is_oos"]].sort_values("t"), sub[sub["is_oos"]].sort_values("t")
    if len(so) < 15: return
    ci = block_bootstrap_ci(so["net_t"].to_numpy(), block_len=5)
    print(f"  {name:40s} h={h:2d} | IS N={len(si):4d} gr={si['gross'].mean():+6.1f} fn={si['fund'].mean():+5.1f} net={si['net_t'].mean():+6.1f} | OOS N={len(so):4d} gr={so['gross'].mean():+6.1f} fn={so['fund'].mean():+5.1f} net={so['net_t'].mean():+6.1f} [{ci[0]:+6.1f},{ci[1]:+6.1f}]")

# 4B: Perp-vs-Spot Basis Momentum (follow perp-spot basis instead of fading!)
for thr in [40, 60, 100]:
    eval_1h(f"Follow Perp-Spot basis |dm|>={thr} (btc)", p1["ps_dm"].abs() >= thr, np.sign(p1["ps_dm"].to_numpy()), 4, True)
    eval_1h(f"Follow Perp-Spot basis |dm|>={thr} (btc)", p1["ps_dm"].abs() >= thr, np.sign(p1["ps_dm"].to_numpy()), 12, True)
# Split Long (perp > spot) vs Short (perp < spot)
eval_1h("Short Perp-Spot discount dm<=-50 (btc)", p1["ps_dm"] <= -50, -1.0, 12, True)
eval_1h("Long  Perp-Spot premium  dm>=+50 (btc)", p1["ps_dm"] >= 50, +1.0, 12, True)
eval_1h("Short Perp-Spot discount raw<=-50 (btc)", p1["ps_basis"] <= -50, -1.0, 12, True)
eval_1h("Long  Perp-Spot premium  raw>=+50 (btc)", p1["ps_basis"] >= 50, +1.0, 12, True)

# 4C: Venue-Originating Flow Imbalance (HL retail surge vs Binance-led surge)
eval_1h("HL-led pump fade (ret4h>5% & hl_z>2)", (p1["ret_4h"] > 500) & (p1["hl_share_z"] > 2.0), -1.0, 12, True)
eval_1h("BN-led pump fade (ret4h>5% & hl_z<-1)", (p1["ret_4h"] > 500) & (p1["hl_share_z"] < -1.0), -1.0, 12, True)
eval_1h("HL-led dump buy  (ret4h<-5% & hl_z>2)", (p1["ret_4h"] < -500) & (p1["hl_share_z"] > 2.0), +1.0, 12, True)
eval_1h("BN-led dump buy  (ret4h<-5% & hl_z<-1)", (p1["ret_4h"] < -500) & (p1["hl_share_z"] < -1.0), +1.0, 12, True)

# 4D: Basis-minus-Funding Divergence (instantaneous basis flips before funding catches up)
eval_1h("Basis-FR div <-40bps -> Short (btc)", p1["basis_minus_fr"] < -40, -1.0, 12, True)
eval_1h("Basis-FR div >+40bps -> Long  (btc)", p1["basis_minus_fr"] > 40, +1.0, 12, True)
