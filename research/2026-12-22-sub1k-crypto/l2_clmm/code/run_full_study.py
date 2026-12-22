import os, sys, json, math
from datetime import datetime, timezone
import numpy as np
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from backtest_clmm import load_all_data, simulate_clmm, block_bootstrap_ci, STABLES

def to_daily_series(step_arr, step_ts):
    # Aggregate 12h or 24h step returns onto UTC calendar dates for cross-chain portfolio alignment
    dates = [datetime.fromtimestamp(int(t), tz=timezone.utc).strftime("%Y-%m-%d") for t in step_ts]
    return pd.Series(step_arr, index=dates).groupby(level=0).sum()

def portfolio_stats(daily_series_list, n_boot=2000, seed=42):
    df = pd.concat(daily_series_list, axis=1).fillna(0.0)
    port = df.mean(axis=1).values
    n = len(port)
    ann = 365.0 / n
    cum_apr = float(port.sum() * ann * 100.0)
    lo, hi = block_bootstrap_ci(port, dt_days=1.0, block_days=14.0, n_boot=n_boot, seed=seed)
    eq = 1.0 + np.cumsum(port)
    peak = np.maximum.accumulate(eq)
    max_dd = float(np.min((eq - peak) / np.maximum(peak, 1e-9)) * 100.0)
    std = float(np.std(port, ddof=1))
    sharpe = float((np.mean(port) / std) * math.sqrt(365.0)) if std > 1e-12 else 0.0
    return {"apr": cum_apr, "ci_lo": lo, "ci_hi": hi, "sharpe": sharpe, "max_dd": max_dd, "n_days": n}

def has_full_hl_hedge(m, hl_arrays):
    for sym in (m["sym0"], m["sym1"]):
        if sym in STABLES:
            continue
        if sym == "WETH" and "ETH" in hl_arrays:
            continue
        if sym in ("WBTC", "cbBTC") and "BTC" in hl_arrays:
            continue
        if sym in hl_arrays:
            continue
        return False
    return True

def main():
    meta, dfs, ref_prices, hl_arrays = load_all_data()
    pids = sorted(dfs.keys())
    print(f"Loaded {len(pids)} pools ({sum(1 for p in pids if meta[p]['chain']=='base')} Base, {sum(1 for p in pids if meta[p]['chain']=='arbitrum')} Arbitrum)")
    for reg in ["correlated", "major", "midcap"]:
        rp = [p for p in pids if meta[p]["regime"] == reg]
        print(f"  {reg:10s}: {len(rp)} pools")

    # 1. PHANTOM-FEE ARTIFACT AUDIT (ALL CORRELATED POOLS, FULL YEAR)
    print("\n=== 1. EMPTY-TICK PHANTOM-FEE AUDIT (CORRELATED POOLS, w=0.2%, FULL 360d) ===")
    phantom_rows = []
    for pid in pids:
        m = meta[pid]
        if m["regime"] != "correlated":
            continue
        df = dfs[pid]
        r_raw = simulate_clmm(pid, df, m, ref_prices, hl_arrays, 0, len(df)-1, policy="fixed", half_width=0.002, rebalance=True, V0=500.0, phantom_filter=False)
        r_flt = simulate_clmm(pid, df, m, ref_prices, hl_arrays, 0, len(df)-1, policy="fixed", half_width=0.002, rebalance=True, V0=500.0, phantom_filter=True)
        print(f"  {pid:26s} | RAW fee={r_raw['fee_apr']:6.1f}% ex={r_raw['excess_vs_hodl_apr']:+6.1f}% | CLEAN fee={r_flt['fee_apr']:5.1f}% (removed={r_flt['phantom_apr']:5.1f}%) ex={r_flt['excess_vs_hodl_apr']:+6.1f}%")
        phantom_rows.append({
            "pid": pid, "chain": m["chain"], "dex": m["dex"], "name": m["name"],
            "raw_fee_apr": r_raw["fee_apr"], "raw_excess_apr": r_raw["excess_vs_hodl_apr"],
            "clean_fee_apr": r_flt["fee_apr"], "phantom_removed_apr": r_flt["phantom_apr"],
            "clean_excess_apr": r_flt["excess_vs_hodl_apr"],
        })

    # 2. FULL PER-POOL IS vs OOS DECOMPOSITION (DEFAULT BASELINE: w=0.2% corr, w=10% major/midcap, V0=$500)
    print("\n=== 2. FULL PER-POOL IS (180d) vs OOS (180d) — vs HODL (V0=$500) ===")
    pool_results = {}
    for pid in pids:
        m = meta[pid]
        df = dfs[pid]
        mid = len(df) // 2
        w = 0.002 if m["regime"] == "correlated" else 0.10
        r_is  = simulate_clmm(pid, df, m, ref_prices, hl_arrays, 0, mid, policy="fixed", half_width=w, rebalance=True, V0=500.0)
        r_oos = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy="fixed", half_width=w, rebalance=True, V0=500.0)
        lo_is, hi_is = block_bootstrap_ci(r_is["step_excess"], dt_days=r_is["dt_days"], block_days=14.0, n_boot=2000)
        lo_oo, hi_oo = block_bootstrap_ci(r_oos["step_excess"], dt_days=r_oos["dt_days"], block_days=14.0, n_boot=2000)
        # Also check exact 50/50 HODL difference
        diff_5050 = r_oos["hodl_apr"] - r_oos["hodl_5050_apr"]
        print(f"  {pid:26s} [{m['regime']:10s}] | IS={r_is['excess_vs_hodl_apr']:+6.1f}% | OOS={r_oos['excess_vs_hodl_apr']:+6.1f}% [{lo_oo:+6.1f},{hi_oo:+6.1f}] | Fee={r_oos['fee_apr']:5.1f} IL={r_oos['il_apr']:+6.1f} Sw={r_oos['swap_apr']:+5.1f} Gas={r_oos['gas_apr']:+4.1f} Reb={r_oos['n_rebal']:3d}")
        pool_results[pid] = {
            "meta": m, "w": w,
            "is_hodl": {k: v for k, v in r_is.items() if k not in ("step_excess", "step_ts")},
            "oos_hodl": {k: v for k, v in r_oos.items() if k not in ("step_excess", "step_ts")},
            "is_hodl_ci": [lo_is, hi_is], "oos_hodl_ci": [lo_oo, hi_oo],
            "is_daily_hodl": to_daily_series(r_is["step_excess"], r_is["step_ts"]),
            "oos_daily_hodl": to_daily_series(r_oos["step_excess"], r_oos["step_ts"]),
            "diff_5050_oos": diff_5050,
        }

    # 3. DELTA-HEDGED LP ON HYPERLIQUID (ALL VOLATILE & MIDCAP POOLS WITH FULL HL COVERAGE)
    print("\n=== 3. DELTA-HEDGED LP ON HYPERLIQUID (w=10% & w=25%, V0=$500, 2x HL leverage) ===")
    dh_pids = [p for p in pids if meta[p]["regime"] != "correlated" and has_full_hl_hedge(meta[p], hl_arrays)]
    dh_results = {0.10: {}, 0.25: {}}
    for w in [0.10, 0.25]:
        print(f"  --- Half-width w = +/-{int(w*100)}% ---")
        for pid in dh_pids:
            m = meta[pid]
            df = dfs[pid]
            mid = len(df) // 2
            r_is  = simulate_clmm(pid, df, m, ref_prices, hl_arrays, 0, mid, policy="fixed", half_width=w, rebalance=True, V0=500.0, delta_hedge=True)
            r_oos = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy="fixed", half_width=w, rebalance=True, V0=500.0, delta_hedge=True)
            lo_is, hi_is = block_bootstrap_ci(r_is["step_hedged_ret"], dt_days=r_is["dt_days"], block_days=14.0, n_boot=2000)
            lo_oo, hi_oo = block_bootstrap_ci(r_oos["step_hedged_ret"], dt_days=r_oos["dt_days"], block_days=14.0, n_boot=2000)
            print(f"  {pid:26s} [{m['regime']:6s}] | DH_IS={r_is['hedged_net_apr']:+6.1f}% | DH_OOS={r_oos['hedged_net_apr']:+6.1f}% [{lo_oo:+6.1f},{hi_oo:+6.1f}] | Fee={r_oos['hedged_fee_apr']:5.1f} LVR={r_oos['lvr_drag_apr']:+6.1f} Fnd={r_oos['hl_funding_apr']:+5.1f} HFee={r_oos['hl_fee_apr']:+5.1f} SwG={r_oos['swap_apr']+r_oos['gas_apr']:+5.1f}")
            dh_results[w][pid] = {
                "is": {k: v for k, v in r_is.items() if k not in ("step_excess", "step_hedged_ret", "step_ts")},
                "oos": {k: v for k, v in r_oos.items() if k not in ("step_excess", "step_hedged_ret", "step_ts")},
                "is_ci": [lo_is, hi_is], "oos_ci": [lo_oo, hi_oo],
                "is_daily": to_daily_series(r_is["step_hedged_ret"], r_is["step_ts"]),
                "oos_daily": to_daily_series(r_oos["step_hedged_ret"], r_oos["step_ts"]),
            }

    # 4. RANGE WIDTH & REBALANCE POLICY COMPARISON (EQUAL-WEIGHT BY REGIME, OOS)
    print("\n=== 4. RANGE WIDTH & REBALANCE POLICY COMPARISON (EQUAL-WEIGHT REGIME PORTFOLIOS, OOS) ===")
    policy_specs = {
        "correlated": [
            ("Passive wide +/-1.0%",   "passive",    0.010, 1.5, False),
            ("Tight fixed +/-0.2%",    "fixed",      0.002, 1.5, True),
            ("Ultra-tight +/-0.05%",   "fixed",      0.0005, 1.5, True),
            ("Vol-scaled 1.5x s14d",   "vol_scaled", 0.002, 1.5, True),
        ],
        "major": [
            ("Passive wide +/-50%",    "passive",    0.50, 1.5, False),
            ("Medium fixed +/-25%",    "fixed",      0.25, 1.5, True),
            ("Tight fixed +/-10%",     "fixed",      0.10, 1.5, True),
            ("Vol-scaled 1.5x s14d",   "vol_scaled", 0.10, 1.5, True),
        ],
        "midcap": [
            ("Passive wide +/-50%",    "passive",    0.50, 1.5, False),
            ("Medium fixed +/-25%",    "fixed",      0.25, 1.5, True),
            ("Tight fixed +/-10%",     "fixed",      0.10, 1.5, True),
            ("Vol-scaled 1.5x s14d",   "vol_scaled", 0.10, 1.5, True),
        ],
    }
    policy_summary = {}
    for reg, specs in policy_specs.items():
        rp = [p for p in pids if meta[p]["regime"] == reg]
        policy_summary[reg] = []
        print(f"  --- Regime: {reg.upper()} ({len(rp)} pools) ---")
        for label, pol, w, vk, reb in specs:
            is_h, oo_h, oo_dh = [], [], []
            fees, ils, sws, gss, rebs, inrs = [], [], [], [], [], []
            dh_fees, dh_lvrs, dh_fnds, dh_hfees = [], [], [], []
            for pid in rp:
                df, m = dfs[pid], meta[pid]
                mid = len(df) // 2
                ri = simulate_clmm(pid, df, m, ref_prices, hl_arrays, 0, mid, policy=pol, half_width=w, vol_k=vk, rebalance=reb, V0=500.0)
                ro = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy=pol, half_width=w, vol_k=vk, rebalance=reb, V0=500.0)
                is_h.append(to_daily_series(ri["step_excess"], ri["step_ts"]))
                oo_h.append(to_daily_series(ro["step_excess"], ro["step_ts"]))
                fees.append(ro["fee_apr"]); ils.append(ro["il_apr"]); sws.append(ro["swap_apr"]); gss.append(ro["gas_apr"]); rebs.append(ro["n_rebal"]); inrs.append(ro["in_range_pct"])
                if reg != "correlated" and has_full_hl_hedge(m, hl_arrays):
                    rod = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy=pol, half_width=w, vol_k=vk, rebalance=reb, V0=500.0, delta_hedge=True)
                    oo_dh.append(to_daily_series(rod["step_hedged_ret"], rod["step_ts"]))
                    dh_fees.append(rod["hedged_fee_apr"]); dh_lvrs.append(rod["lvr_drag_apr"]); dh_fnds.append(rod["hl_funding_apr"]); dh_hfees.append(rod["hl_fee_apr"])
            st_is = portfolio_stats(is_h)
            st_oo = portfolio_stats(oo_h)
            st_dh = portfolio_stats(oo_dh) if oo_dh else None
            dh_str = f" | DH_OOS={st_dh['apr']:+5.1f}% [{st_dh['ci_lo']:+5.1f},{st_dh['ci_hi']:+5.1f}] SR={st_dh['sharpe']:+4.2f}" if st_dh else ""
            print(f"    {label:24s} | IS={st_is['apr']:+6.1f}% | OOS={st_oo['apr']:+6.1f}% [{st_oo['ci_lo']:+6.1f},{st_oo['ci_hi']:+6.1f}] (F={np.mean(fees):5.1f} IL={np.mean(ils):+6.1f} Sw={np.mean(sws):+5.1f} Gas={np.mean(gss):+4.1f} Reb={np.mean(rebs):4.1f}){dh_str}")
            policy_summary[reg].append({
                "label": label, "is_hodl": st_is, "oos_hodl": st_oo, "oos_dh": st_dh,
                "mean_fee": float(np.mean(fees)), "mean_il": float(np.mean(ils)),
                "mean_swap": float(np.mean(sws)), "mean_gas": float(np.mean(gss)),
                "mean_rebal": float(np.mean(rebs)), "mean_in_range": float(np.mean(inrs)),
                "dh_mean_fee": float(np.mean(dh_fees)) if dh_fees else None,
                "dh_mean_lvr": float(np.mean(dh_lvrs)) if dh_lvrs else None,
                "dh_mean_fund": float(np.mean(dh_fnds)) if dh_fnds else None,
                "dh_mean_hfee": float(np.mean(dh_hfees)) if dh_hfees else None,
            })

    # 5. AERODROME SLIPSTREAM: STAKED (AERO EMISSIONS) vs UNSTAKED (SWAP FEES)
    print("\n=== 5. AERODROME SLIPSTREAM: STAKED (AERO) vs UNSTAKED (FEES), OOS ===")
    slip_summary = []
    for pid in pids:
        m = meta[pid]
        if m["dex"] != "slipstream": continue
        df = dfs[pid]
        mid = len(df) // 2
        w = 0.002 if m["regime"] == "correlated" else 0.10
        ru = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=False)
        rs = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy="fixed", half_width=w, rebalance=True, V0=500.0, staked_slipstream=True)
        print(f"  {pid:26s} | UNSTAKED fee={ru['fee_apr']:5.1f}% ex={ru['excess_vs_hodl_apr']:+6.1f}% | STAKED rew={rs['fee_apr']:5.1f}% ex={rs['excess_vs_hodl_apr']:+6.1f}% | diff(S-U)={rs['excess_vs_hodl_apr']-ru['excess_vs_hodl_apr']:+6.1f}%")
        slip_summary.append({
            "pid": pid, "regime": m["regime"],
            "unstaked_fee": ru["fee_apr"], "unstaked_ex": ru["excess_vs_hodl_apr"],
            "staked_rew": rs["fee_apr"], "staked_ex": rs["excess_vs_hodl_apr"],
        })

    # 6. EX-ANTE POOL SELECTION (STRICT ZERO-HINDSIGHT OOS)
    print("\n=== 6. EX-ANTE POOL SELECTION (RANKED ON IS, EVALUATED STRICTLY ON OOS) ===")
    exante = {}
    # 6A: Top-3 across ALL pools by IS excess vs HODL
    ranked_all_hodl = sorted(pids, key=lambda p: pool_results[p]["is_hodl"]["excess_vs_hodl_apr"], reverse=True)
    top3_all_hodl = ranked_all_hodl[:3]
    st_top3_all = portfolio_stats([pool_results[p]["oos_daily_hodl"] for p in top3_all_hodl])
    print(f"  Ex-Ante Top-3 ALL (vs HODL)   IS-picked={top3_all_hodl} -> OOS={st_top3_all['apr']:+6.1f}% [{st_top3_all['ci_lo']:+6.1f},{st_top3_all['ci_hi']:+6.1f}] SR={st_top3_all['sharpe']:+4.2f} MaxDD={st_top3_all['max_dd']:+5.1f}%")
    exante["top3_all_hodl"] = {"picks": top3_all_hodl, "oos": st_top3_all}

    # 6B: Top-3 CORRELATED pools by IS excess vs HODL
    corr_pids = [p for p in pids if meta[p]["regime"] == "correlated"]
    top3_corr = sorted(corr_pids, key=lambda p: pool_results[p]["is_hodl"]["excess_vs_hodl_apr"], reverse=True)[:3]
    st_top3_corr = portfolio_stats([pool_results[p]["oos_daily_hodl"] for p in top3_corr])
    print(f"  Ex-Ante Top-3 CORR (vs HODL)  IS-picked={top3_corr} -> OOS={st_top3_corr['apr']:+6.1f}% [{st_top3_corr['ci_lo']:+6.1f},{st_top3_corr['ci_hi']:+6.1f}] SR={st_top3_corr['sharpe']:+4.2f} MaxDD={st_top3_corr['max_dd']:+5.1f}%")
    exante["top3_corr_hodl"] = {"picks": top3_corr, "oos": st_top3_corr}

    # 6C: Top-3 DELTA-HEDGED (w=10% and w=25%) ranked on IS DH net APR -> OOS
    for w in [0.10, 0.25]:
        top3_dh = sorted(dh_pids, key=lambda p: dh_results[w][p]["is"]["hedged_net_apr"], reverse=True)[:3]
        st_top3_dh = portfolio_stats([dh_results[w][p]["oos_daily"] for p in top3_dh])
        st_all_dh  = portfolio_stats([dh_results[w][p]["oos_daily"] for p in dh_pids])
        print(f"  Ex-Ante Top-3 DH (w={int(w*100):2d}%)      IS-picked={top3_dh} -> OOS={st_top3_dh['apr']:+6.1f}% [{st_top3_dh['ci_lo']:+6.1f},{st_top3_dh['ci_hi']:+6.1f}] SR={st_top3_dh['sharpe']:+4.2f} MaxDD={st_top3_dh['max_dd']:+5.1f}%")
        print(f"  Equal-Weight ALL DH (w={int(w*100):2d}%)   ({len(dh_pids)} pools) -> OOS={st_all_dh['apr']:+6.1f}% [{st_all_dh['ci_lo']:+6.1f},{st_all_dh['ci_hi']:+6.1f}] SR={st_all_dh['sharpe']:+4.2f} MaxDD={st_all_dh['max_dd']:+5.1f}%")
        exante[f"top3_dh_{int(w*100)}"] = {"picks": top3_dh, "oos": st_top3_dh}
        exante[f"ew_dh_{int(w*100)}"] = {"n_pools": len(dh_pids), "oos": st_all_dh}

    # 7. SUB-$1K BANKROLL & GAS SENSITIVITY ($500 vs $1000, gas $0.02 vs $0.10)
    print("\n=== 7. SUB-$1K BANKROLL & GAS SENSITIVITY (OOS MEAN GAS DRAG & NET EXCESS) ===")
    sens_rows = []
    for reg in ["correlated", "major", "midcap"]:
        rp = [p for p in pids if meta[p]["regime"] == reg]
        w = 0.002 if reg == "correlated" else 0.10
        for V0, gmult, glabel in [(500.0, 1.0, "$500 / $0.02 gas"), (500.0, 5.0, "$500 / $0.10 gas"), (1000.0, 1.0, "$1k / $0.02 gas"), (1000.0, 5.0, "$1k / $0.10 gas")]:
            exs, gss = [], []
            for pid in rp:
                df, m = dfs[pid], meta[pid]
                mid = len(df) // 2
                ro = simulate_clmm(pid, df, m, ref_prices, hl_arrays, mid, len(df)-1, policy="fixed", half_width=w, rebalance=True, V0=V0, gas_mult=gmult)
                exs.append(ro["excess_vs_hodl_apr"]); gss.append(ro["gas_apr"])
            print(f"  {reg:10s} {glabel:18s} | mean_gas_drag={np.mean(gss):+6.2f}% | mean_excess={np.mean(exs):+6.2f}%")
            sens_rows.append({"regime": reg, "label": glabel, "mean_gas_drag": float(np.mean(gss)), "mean_excess": float(np.mean(exs))})

    # Save structured JSON summary (in code/ or data/ — put in data/study_summary.json so .gitignore keeps data/ untracked)
    out = {
        "n_pools": len(pids),
        "n_base": sum(1 for p in pids if meta[p]["chain"] == "base"),
        "n_arb": sum(1 for p in pids if meta[p]["chain"] == "arbitrum"),
        "phantom_audit": phantom_rows,
        "policy_summary": policy_summary,
        "slipstream_staked_vs_unstaked": slip_summary,
        "exante": exante,
        "sensitivity": sens_rows,
    }
    with open(f"{BASE_DIR}/data/study_summary.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved {BASE_DIR}/data/study_summary.json")

if __name__ == "__main__":
    main()
