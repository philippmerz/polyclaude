#!/usr/bin/env python3
"""
07_h2_breadth_cascade_test.py
Tests the synchronized cross-sectional breadth liquidation-cascade hypothesis:
  When >= K% of the active HL alt-perp universe simultaneously prints z_ret < -Z (with vol > 2.0x)
  in the SAME 4h bar, buy an equal-weighted basket of the crashed liquid/all alts hedged 1:1 with Short BTC,
  hold 8h/12h/24h (or 1h panel equivalent).
Prints EVERY SINGLE event in IS (2024-25) and OOS (2026) — zero hiding of losing events!
"""
import numpy as np
import pandas as pd

OLD_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
NEW_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"

meta = pd.read_csv(f"{OLD_D}/universe_meta.csv").set_index("coin")
spreads = pd.read_csv(f"{OLD_D}/l2_spreads.csv").set_index("coin")
c4h = pd.read_pickle(f"{OLD_D}/candles_4h.pkl")
f1h_old = pd.read_pickle(f"{OLD_D}/funding_1h.pkl")
f1h_new = pd.read_pickle(f"{NEW_D}/hl_funding_1h.pkl")
f1h_all = dict(f1h_old); f1h_all.update(f1h_new)

TAKER_BPS = 4.5
BAR_MS = 14400_000
SPLIT_MS = int(pd.Timestamp("2026-01-01", tz="UTC").timestamp() * 1000)

def get_hs(coin):
    if coin in spreads.index and pd.notna(spreads.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (spreads.loc[coin, "buy50_slip_bps"] + spreads.loc[coin, "sell50_slip_bps"]))
    return 6.0

def get_tier(coin):
    if coin not in meta.index: return "other"
    if bool(meta.loc[coin, "is_delisted"]): return "delisted"
    v = float(meta.loc[coin, "day_ntl_vlm"]) if pd.notna(meta.loc[coin, "day_ntl_vlm"]) else 0.0
    if v >= 1e7: return ">$10M"
    if v >= 1e6: return "$1M-$10M"
    if v >= 1e5: return "$100k-$1M"
    return "<$100k"

def block_bootstrap_ci(series, block_len=2, n_boot=2000, seed=42):
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 5: return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block_len))
    means = np.empty(n_boot)
    for i in range(n_boot):
        starts = rng.integers(0, max(1, n - block_len + 1), size=nb)
        idx = np.concatenate([np.arange(s, min(s + block_len, n)) for s in starts])[:n]
        means[i] = arr[idx].mean()
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))

btc = c4h["BTC"][["t", "o", "h", "l", "c"]].sort_values("t").reset_index(drop=True)
btc["btc_ret"] = btc["c"].pct_change()
btc["btc_z"] = btc["btc_ret"] / btc["btc_ret"].rolling(60, min_periods=20).std().shift(1).replace(0, np.nan)
btc_ref = btc[["t", "o", "c", "btc_ret", "btc_z"]].rename(columns={"o": "btc_o", "c": "btc_c"})

rows = []
for coin, df in c4h.items():
    if coin == "BTC" or len(df) < 100: continue
    m = df[["t", "o", "h", "l", "c", "v"]].sort_values("t").merge(btc_ref, on="t", how="inner")
    if len(m) < 100: continue
    m["ret"] = m["c"] / m["o"] - 1.0
    m["ret_cc"] = m["c"].pct_change()
    m["sigma"] = m["ret_cc"].rolling(60, min_periods=20).std().shift(1)
    m["vol_med"] = m["v"].rolling(60, min_periods=20).median().shift(1)
    m["z_ret"] = m["ret"] / m["sigma"].replace(0, np.nan)
    m["vol_ratio"] = m["v"] / m["vol_med"].replace(0, np.nan)

    if coin in f1h_all and len(f1h_all[coin]) > 50:
        fdf = f1h_all[coin][["time", "fundingRate"]].copy()
        fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
        fmap = fdf.groupby("hr")["fundingRate"].last()
        hrs = (m["t"] // 3600_000) * 3600_000
        m["bar_fr_bps"] = hrs.map(fmap).fillna(0.0) * 4.0 * 1e4
    else:
        m["bar_fr_bps"] = 0.0

    next_ok = (m["t"].shift(-1) - m["t"]) == BAR_MS
    for h in [2, 3, 6]:
        ok_h = ((m["t"].shift(-h) - m["t"]) == h * BAR_MS) & next_ok
        m[f"r_alt_{h}"] = np.where(ok_h, ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_{h}"] = np.where(ok_h, ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4, np.nan)
        ok_d = ((m["t"].shift(-(h+1)) - m["t"]) == (h+1) * BAR_MS) & ((m["t"].shift(-2) - m["t"]) == 2 * BAR_MS)
        m[f"r_alt_d_{h}"] = np.where(ok_d, ((m["c"].shift(-(h+1)) / m["o"].shift(-2)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_d_{h}"] = np.where(ok_d, ((m["btc_c"].shift(-(h+1)) / m["btc_o"].shift(-2)) - 1.0) * 1e4, np.nan)
        m[f"fund_{h}"] = np.where(ok_h, sum(m["bar_fr_bps"].shift(-k).fillna(0.0) for k in range(1, h+1)), np.nan)

    m["coin"] = coin
    m["hs"] = get_hs(coin)
    m["tier"] = get_tier(coin)
    rows.append(m)

p4 = pd.concat(rows, ignore_index=True)
p4["dt"] = pd.to_datetime(p4["t"], unit="ms", utc=True)
p4["is_oos"] = p4["t"] >= SPLIT_MS

# Count active coins per 4h timestamp (strictly causal!)
n_active = p4.groupby("t")["coin"].nunique().rename("n_active")
p4 = p4.merge(n_active, on="t")

print("=== SYNCHRONIZED CROSS-SECTIONAL BREADTH CASCADE GRID (4h panel, BTC-hedged) ===")
print(f"{'Rule':34s} {'H':>3s} | {'IS_Ev':>5s} {'IS_Mean':>8s} {'IS_WR':>6s} | {'OOS_Ev':>6s} {'OOS_Mean':>8s} {'OOS_Med':>8s} {'OOS_WR':>6s} {'OOS_95%CI':>18s} {'OOS_Min':>8s}")

for z_thr in [-3.0, -3.5, -4.0]:
    for br_pct in [0.10, 0.15, 0.25]:
        for h in [2, 6]:
            crashed = p4[(p4["z_ret"] < z_thr) & (p4["vol_ratio"] > 2.0)].dropna(subset=[f"r_alt_{h}", f"r_btc_{h}"]).copy()
            # Aggregate per 4h bar
            crashed["net_h"] = (crashed[f"r_alt_{h}"] - crashed[f"r_btc_{h}"]) - crashed[f"fund_{h}"] - (2*(TAKER_BPS + crashed["hs"]) + 2*(TAKER_BPS + 0.15))
            crashed["net_u"] = crashed[f"r_alt_{h}"] - crashed[f"fund_{h}"] - 2*(TAKER_BPS + crashed["hs"])
            bar = crashed.groupby("t").agg(
                dt=("dt","first"), is_oos=("is_oos","first"),
                n_crash=("coin","size"), n_act=("n_active","first"),
                net_h=("net_h","mean"), net_u=("net_u","mean"),
                btc_z=("btc_z","first"),
                # Also top-5 most liquid crashed coins (practical $1k basket!)
                net_liq=("net_h", lambda s: s.loc[crashed.loc[s.index, "hs"].nsmallest(5).index].mean()),
            ).reset_index().sort_values("t")
            bar["breadth"] = bar["n_crash"] / bar["n_act"]
            ev = bar[bar["breadth"] >= br_pct].copy()
            # Non-overlapping calendar events (gap >= h * BAR_MS)
            keep, last_ts = [], -1
            for idx, r in ev.iterrows():
                if last_ts < 0 or r["t"] - last_ts >= h * BAR_MS:
                    keep.append(idx); last_ts = r["t"]
            ev = ev.loc[keep]
            si, so = ev[~ev["is_oos"]], ev[ev["is_oos"]]
            if len(so) < 4: continue
            ci = block_bootstrap_ci(so["net_h"].to_numpy(), block_len=2)
            lbl = f"z<{z_thr:.1f} & breadth>={int(br_pct*100):2d}% (All EW)"
            print(f"{lbl:34s} {h*4:2d}h | {len(si):5d} {si['net_h'].mean():+8.1f} {(si['net_h']>0).mean()*100:5.1f}% | {len(so):6d} {so['net_h'].mean():+8.1f} {so['net_h'].median():+8.1f} {(so['net_h']>0).mean()*100:5.1f}% [{ci[0]:+7.1f},{ci[1]:+7.1f}] {so['net_h'].min():+8.1f}")

# Print EVERY SINGLE EVENT for the cleanest rule: z < -3.5 & breadth >= 15%, hold 24h (h=6)
print("\n=== FULL EVENT LOG: z < -3.5 & breadth >= 15% of active universe (vol > 2x, 24h hold, BTC-hedged) ===")
crashed = p4[(p4["z_ret"] < -3.5) & (p4["vol_ratio"] > 2.0)].dropna(subset=["r_alt_6", "r_btc_6"]).copy()
crashed["net_h"] = (crashed["r_alt_6"] - crashed["r_btc_6"]) - crashed["fund_6"] - (2*(TAKER_BPS + crashed["hs"]) + 2*(TAKER_BPS + 0.15))
crashed["net_h_2x"] = (crashed["r_alt_6"] - crashed["r_btc_6"]) - crashed["fund_6"] - 2*(2*(TAKER_BPS + crashed["hs"]) + 2*(TAKER_BPS + 0.15))
crashed["net_d"] = (crashed["r_alt_d_6"] - crashed["r_btc_d_6"]) - crashed["fund_6"] - (2*(TAKER_BPS + crashed["hs"]) + 2*(TAKER_BPS + 0.15))

bar = crashed.groupby("t").agg(
    dt=("dt","first"), is_oos=("is_oos","first"),
    n_crash=("coin","size"), n_act=("n_active","first"),
    net_h=("net_h","mean"), net_h_2x=("net_h_2x","mean"), net_d=("net_d","mean"),
    btc_z=("btc_z","first"),
    net_top5_liq=("net_h", lambda s: s.loc[crashed.loc[s.index, "hs"].nsmallest(5).index].mean()),
    net_top5_z=("net_h", lambda s: s.loc[crashed.loc[s.index, "z_ret"].nsmallest(5).index].mean()),
).reset_index().sort_values("t")
bar["breadth"] = bar["n_crash"] / bar["n_act"]
ev = bar[bar["breadth"] >= 0.15].copy()
keep, last_ts = [], -1
for idx, r in ev.iterrows():
    if last_ts < 0 or r["t"] - last_ts >= 6 * BAR_MS:
        keep.append(idx); last_ts = r["t"]
ev = ev.loc[keep].reset_index(drop=True)

for _, r in ev.iterrows():
    sp = "OOS" if r["is_oos"] else "IS "
    print(f"  [{sp}] {r['dt'].strftime('%Y-%m-%d %H:%M')} | {int(r['n_crash']):3d}/{int(r['n_act']):3d} ({r['breadth']*100:4.1f}%) btc_z={r['btc_z']:+5.2f} | EW={r['net_h']:+7.1f} | Top5Liq={r['net_top5_liq']:+7.1f} | Top5Z={r['net_top5_z']:+7.1f} | 4hDelay={r['net_d']:+7.1f}")

for sp_lbl, sub in [("IS (2024-25)", ev[~ev["is_oos"]]), ("OOS (2026)", ev[ev["is_oos"]]), ("COMBINED", ev)]:
    ci_ew = block_bootstrap_ci(sub["net_h"].to_numpy(), block_len=2)
    ci_liq = block_bootstrap_ci(sub["net_top5_liq"].to_numpy(), block_len=2)
    print(f"\n  SUMMARY {sp_lbl:12s} (N={len(sub)} events):")
    print(f"    All-Crashed EW   : mean={sub['net_h'].mean():+6.1f} bps, med={sub['net_h'].median():+6.1f}, WR={(sub['net_h']>0).mean()*100:5.1f}%, 95%CI=[{ci_ew[0]:+6.1f}, {ci_ew[1]:+6.1f}]")
    print(f"    Top-5 Liquid     : mean={sub['net_top5_liq'].mean():+6.1f} bps, med={sub['net_top5_liq'].median():+6.1f}, WR={(sub['net_top5_liq']>0).mean()*100:5.1f}%, 95%CI=[{ci_liq[0]:+6.1f}, {ci_liq[1]:+6.1f}]")
    print(f"    Top-5 Most-Z     : mean={sub['net_top5_z'].mean():+6.1f} bps, med={sub['net_top5_z'].median():+6.1f}, WR={(sub['net_top5_z']>0).mean()*100:5.1f}%")
    print(f"    2x Cost Stress   : mean={sub['net_h_2x'].mean():+6.1f} bps | 4h-Delay Stress: mean={sub['net_d'].mean():+6.1f} bps")
