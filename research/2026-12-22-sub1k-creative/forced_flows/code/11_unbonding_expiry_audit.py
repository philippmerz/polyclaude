#!/usr/bin/env python3
"""Mechanism 1 — Stage 3: Cooldown-Expiry Unbonding Self-Audit (Lag Profile, Placebo, Unlock-Overlap, Calendar-Time $1k Simulation)."""
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
TU = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data"

hl_p = pd.read_pickle(f"{OUT}/unbond_hl_panel.pkl")
df_eth = pd.read_csv(f"{OUT}/eth_unbonding_daily.csv").sort_values("date").reset_index(drop=True)
l2_df = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data/l2_spreads.csv")
spread_map = dict(zip(l2_df["coin"].astype(str).str.upper(), l2_df["spread_bps"].astype(float)))
btc_spread = spread_map.get("BTC", 0.5)
btc_df = hl_p[hl_p["coin"] == "BTC"].set_index("date")
coin_dfs = {c: g.set_index("date") for c, g in hl_p.groupby("coin") if c != "BTC"}

def eval_short_trades(coin, signal_dates, lag_days, hold_days, cost_mult=1.0, non_overlap=True):
    cdf = coin_dfs[coin]
    dates_idx = cdf.index.tolist()
    date_pos = {d: i for i, d in enumerate(dates_idx)}
    sp = spread_map.get(coin, 4.0)
    cost = cost_mult * (18.0 + sp + btc_spread) / 10000.0
    trades, last_xp = [], -1
    for d in sorted(set(signal_dates)):
        if d not in date_pos: continue
        ep = date_pos[d] + lag_days
        xp = ep + hold_days
        if xp >= len(dates_idx): continue
        if non_overlap and ep < last_xp: continue
        ed, xd = dates_idx[ep], dates_idx[xp]
        if ed not in btc_df.index or xd not in btc_df.index: continue
        tok_s = (cdf.loc[ed, "close"] - cdf.loc[xd, "close"]) / cdf.loc[ed, "close"]
        btc_l = (btc_df.loc[xd, "close"] - btc_df.loc[ed, "close"]) / btc_df.loc[ed, "close"]
        hd = dates_idx[ep+1 : xp+1]
        tf = float(cdf.loc[hd, "day_fund"].sum())
        bf = float(-btc_df.loc[btc_df.index.intersection(hd), "day_fund"].sum())
        net = tok_s + btc_l + tf + bf - cost
        last_xp = xp
        trades.append({"coin": coin, "sig_date": d, "entry_date": ed, "exit_date": xd, "ym": ed[:7], "year": int(ed[:4]), "gross": tok_s+btc_l, "fund": tf+bf, "cost": cost, "net": net})
    return pd.DataFrame(trades)

def boot_ci(vals, clusters, n_boot=4000, seed=42):
    vals = np.asarray(vals, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    if len(vals) < 4 or len(uniq) < 3:
        return float(np.mean(vals)) if len(vals) else np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    by_cl = [vals[clusters == u] for u in uniq]
    means = np.array([np.concatenate([by_cl[i] for i in rng.integers(0, len(by_cl), len(by_cl))]).mean() for _ in range(n_boot)])
    return float(vals.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

e = df_eth.copy()
e["sena_3d_jump"] = (e["sena_queued"] - e["sena_queued"].shift(3)) / e["sena_staked"].shift(3)
e["eigen_3d_drop"] = -(e["eigen_staked"] - e["eigen_staked"].shift(3)) / e["eigen_staked"].shift(3)
e["aave_7d_drop"] = -(e["stkaave_supply"] - e["stkaave_supply"].shift(7)) / e["stkaave_supply"].shift(7)

t1 = eval_short_trades("ENA", e.loc[e["sena_3d_jump"] >= 0.02, "date"], 5, 4)
t2 = eval_short_trades("EIGEN", e.loc[e["eigen_3d_drop"] >= 0.01, "date"], 5, 5)
t3 = eval_short_trades("AAVE", e.loc[e["aave_7d_drop"] >= 0.01, "date"], 0, 7)
tp3 = pd.concat([t1, t2, t3], ignore_index=True).sort_values("entry_date")

# Check unlock overlap across all 3 coins (AAVE has no DefiLlama cliff unlocks)
cliffs = pd.read_csv(f"{TU}/cliff_net_decomposed.csv")
cl_map = {c: set(pd.to_datetime(cliffs.loc[cliffs["hl_coin"] == c, "event_date"])) for c in ["ENA", "EIGEN", "AAVE"]}
tp3["near_unlock"] = [any(abs((pd.Timestamp(r["entry_date"]) - u).days) <= 7 for u in cl_map[r["coin"]]) for _, r in tp3.iterrows()]

print("=== 3-COIN COOLDOWN-EXPIRY SPLIT BY UNLOCK OVERLAP ===")
for k, g in tp3.groupby("near_unlock"):
    m, lo, hi = boot_ci(g["net"], g["ym"])
    gis = g[g["year"] <= 2025]; goos = g[g["year"] == 2026]
    moos, loo, hio = boot_ci(goos["net"], goos["ym"])
    print(f"  near_unlock={str(k):5s} | ALL N={len(g):2d} NET={m*100:+6.2f}% [{lo*100:+6.2f},{hi*100:+6.2f}] (g={g['gross'].mean()*100:+5.2f}, f={g['fund'].mean()*100:+5.2f}, WR={(g['net']>0).mean()*100:4.1f}%) | IS(N={len(gis):2d})={gis['net'].mean()*100:+6.2f}% | OOS26(N={len(goos):2d})={moos*100:+6.2f}% [{loo*100:+6.2f},{hio*100:+6.2f}]")

# Also check threshold sensitivity for ENA+EIGEN
print("\n=== THRESHOLD SENSITIVITY (ENA+EIGEN, lag=+5d) ===")
for th_e, th_i in [(0.015, 0.0075), (0.02, 0.01), (0.025, 0.015), (0.03, 0.02)]:
    a = eval_short_trades("ENA", e.loc[e["sena_3d_jump"] >= th_e, "date"], 5, 4)
    b = eval_short_trades("EIGEN", e.loc[e["eigen_3d_drop"] >= th_i, "date"], 5, 5)
    p = pd.concat([a, b], ignore_index=True)
    m, lo, hi = boot_ci(p["net"], p["ym"])
    po = p[p["year"] == 2026]
    print(f"  ENA>={th_e*100:.1f}%, EIGEN>={th_i*100:.2f}% | ALL N={len(p):2d} NET={m*100:+6.2f}% [{lo*100:+6.2f},{hi*100:+6.2f}] | OOS26(N={len(po):2d})={po['net'].mean()*100:+6.2f}%")
