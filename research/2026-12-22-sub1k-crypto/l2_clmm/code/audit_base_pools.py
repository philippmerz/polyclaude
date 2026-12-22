import os, sys, json
import numpy as np
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from backtest_clmm import load_all_data, simulate_clmm, block_bootstrap_ci

meta, dfs, ref_prices, hl_12h = load_all_data()
base_pids = sorted([pid for pid in dfs if meta[pid]["chain"] == "base"])
print(f"Auditing {len(base_pids)} Base pools (721 x 12h snapshots, IS=0..360, OOS=360..720)\n")

# 1. Check Slipstream unstakedFee & rewardGrowthGlobalX128 activity
print("=== SLIPSTREAM FEE & EMISSION AUDIT (IS vs OOS) ===")
for pid in base_pids:
    m = meta[pid]
    if m["dex"] != "slipstream": continue
    df = dfs[pid]
    w = 0.002 if m["regime"] == "correlated" else 0.10
    r_un_is  = simulate_clmm(pid, df, m, ref_prices, hl_12h, 0, 360, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=False)
    r_un_oos = simulate_clmm(pid, df, m, ref_prices, hl_12h, 360, 720, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=False)
    r_st_is  = simulate_clmm(pid, df, m, ref_prices, hl_12h, 0, 360, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=True)
    r_st_oos = simulate_clmm(pid, df, m, ref_prices, hl_12h, 360, 720, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=True)
    print(f"  {pid:25s} ufee={m['unstakedFee']:6d} | UNSTAKED IS={r_un_is['excess_vs_hodl_apr']:+6.1f}% (fee {r_un_is['fee_apr']:+5.1f}%) OOS={r_un_oos['excess_vs_hodl_apr']:+6.1f}% (fee {r_un_oos['fee_apr']:+5.1f}%) | STAKED IS={r_st_is['excess_vs_hodl_apr']:+6.1f}% (rew {r_st_is['fee_apr']:+5.1f}%) OOS={r_st_oos['excess_vs_hodl_apr']:+6.1f}% (rew {r_st_oos['fee_apr']:+5.1f}%)")

# 2. Check ALL Base pools: IS vs OOS excess vs HODL (with 95% bootstrap CI on OOS)
print("\n=== ALL BASE POOLS: FIXED RANGE (IS vs OOS) ===")
for pid in base_pids:
    m = meta[pid]
    df = dfs[pid]
    w = 0.002 if m["regime"] == "correlated" else 0.10
    r_is  = simulate_clmm(pid, df, m, ref_prices, hl_12h, 0, 360, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=False)
    r_oos = simulate_clmm(pid, df, m, ref_prices, hl_12h, 360, 720, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=False)
    lo, hi = block_bootstrap_ci(r_oos["step_excess"], block_len=28, n_boot=1000)
    print(f"  {pid:25s} [{m['regime']:10s}] w={w*100:4.1f}% | IS={r_is['excess_vs_hodl_apr']:+6.1f}% (F={r_is['fee_apr']:+5.1f}, IL={r_is['il_apr']:+5.1f}) | OOS={r_oos['excess_vs_hodl_apr']:+6.1f}% [{lo:+6.1f},{hi:+6.1f}] (F={r_oos['fee_apr']:+5.1f}, IL={r_oos['il_apr']:+5.1f}, reb={r_oos['n_rebal']:3d})")

# 3. Check Delta-Hedged LP on Base Volatile & Midcap pools (OOS)
print("\n=== BASE VOLATILE & MIDCAP: DELTA-HEDGED ON HYPERLIQUID (IS vs OOS) ===")
for pid in base_pids:
    m = meta[pid]
    if m["regime"] == "correlated": continue
    df = dfs[pid]
    for staked in ([False, True] if m["dex"] == "slipstream" else [False]):
        tag = "STAKED" if staked else "FEES  "
        r_is  = simulate_clmm(pid, df, m, ref_prices, hl_12h, 0, 360, policy="fixed", half_width=0.10, rebalance=True, V0=500.0, staked_slipstream=staked, delta_hedge=True)
        r_oos = simulate_clmm(pid, df, m, ref_prices, hl_12h, 360, 720, policy="fixed", half_width=0.10, rebalance=True, V0=500.0, staked_slipstream=staked, delta_hedge=True)
        lo, hi = block_bootstrap_ci(r_oos["step_hedged_ret"], block_len=28, n_boot=1000)
        print(f"  {pid:25s} {tag} | IS_H={r_is['hedged_net_apr']:+6.1f}% | OOS_H={r_oos['hedged_net_apr']:+6.1f}% [{lo:+6.1f},{hi:+6.1f}] (Fee={r_oos['fee_apr']:+5.1f} LVR={r_oos['lvr_drag_apr']:+6.1f} Fund={r_oos['hl_funding_apr']:+5.1f} HFee={r_oos['hl_fee_apr']:+4.1f})")
