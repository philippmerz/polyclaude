#!/usr/bin/env python3
"""Study 3: Delta-Neutral Alt-Perp Funding Carry on Hyperliquid Spot + Perp.
Evaluates all 19 HL Spot-Perp overlap pairs using exact Tier 0 fees (Spot 7/4 bp, Perp 4.5/1.5 bp),
live Spot + Perp L2 spreads, capital efficiency (1.0 Spot + 0.33-0.50 Perp margin = 1.33-1.50x capital),
and historical hourly funding cashflows."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, BARS_PER_YEAR

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h.pkl")
    spot_l2 = pd.read_csv(f"{DATA_DIR}/spot_l2_spreads.csv")
    perp_l2 = pd.read_csv(f"{DATA_DIR}/l2_spreads.csv").set_index("coin")
    grid = panel["grid"]
    coins = panel["coins"]
    fund = panel["fund_4h"]
    close = panel["close"]

    idx_2025 = int(np.searchsorted(grid, pd.Timestamp("2025-01-01 00:00:00", tz="UTC")))
    idx_2026 = int(np.searchsorted(grid, pd.Timestamp("2026-01-01 00:00:00", tz="UTC")))

    # Per-pair summary
    rows = []
    for _, r in spot_l2.iterrows():
        pc = r["perp_coin"]
        if pc not in coins:
            continue
        j = coins.index(pc)
        f_is = fund[idx_2025:idx_2026, j]
        f_oos = fund[idx_2026:, j]
        f_is = f_is[np.isfinite(f_is)]
        f_oos = f_oos[np.isfinite(f_oos)]
        # Max single-day rally (liquidation risk on short perp leg!)
        c_all = close[idx_2025:, j]
        c_ser = pd.Series(c_all).dropna()
        max_1d_up = float((c_ser / c_ser.shift(6) - 1.0).max()) if len(c_ser) > 6 else np.nan
        max_7d_up = float((c_ser / c_ser.shift(42) - 1.0).max()) if len(c_ser) > 42 else np.nan

        p_spr = float(perp_l2.loc[pc, "spread_bps"]) if pc in perp_l2.index else np.nan
        s_spr = float(r["spot_spread_bps"]) if pd.notna(r["spot_spread_bps"]) else np.nan
        # Round-trip taker cost = 2*(7.0 + 4.5) + (spot_spr + perp_spr)
        rt_taker_bps = 23.0 + (s_spr if np.isfinite(s_spr) else 20.0) + (p_spr if np.isfinite(p_spr) else 5.0)
        rt_maker_bps = 11.0  # 2*(4.0 + 1.5)

        rows.append({
            "spot_tok": r["spot_token"],
            "perp": pc,
            "spot_vol_k": r["spot_day_vlm"] / 1000.0,
            "spot_spr_bp": s_spr,
            "perp_spr_bp": p_spr,
            "rt_taker_bp": rt_taker_bps,
            "is_days": len(f_is) / 6.0,
            "is_apr": float(np.mean(f_is) * BARS_PER_YEAR) if len(f_is) > 30 else np.nan,
            "oos_days": len(f_oos) / 6.0,
            "oos_apr": float(np.mean(f_oos) * BARS_PER_YEAR) if len(f_oos) > 30 else np.nan,
            "pct_pos_oos": float(np.mean(f_oos > 0)) if len(f_oos) > 30 else np.nan,
            "max_1d_up": max_1d_up,
            "max_7d_up": max_7d_up,
        })

    df = pd.DataFrame(rows).sort_values("spot_vol_k", ascending=False)
    df.to_csv(f"{DATA_DIR}/study3_spot_perp_pairs.csv", index=False)
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 180)
    print("\n=== STUDY 3: HL SPOT + PERP OVERLAP PAIRS (Raw Funding APR vs Costs & Squeeze Risk) ===")
    print(df.to_string(index=False, float_format=lambda x: f"{x:.3f}" if abs(x) < 10 else f"{x:.1f}"))

    # Simulate dynamic delta-neutral rotation across liquid Spot-Perp overlap pairs (spot_vol >= $10k/d)
    # Capital efficiency: $1 spot + $0.50 perp margin (2x perp leverage to survive +40% spike) = $1.50 capital per $1 notional -> ROE = (1/1.50) * raw_funding
    cap_mult = 1.50  # 2x perp margin safety buffer
    liq_pairs = df[df["spot_vol_k"] >= 10.0]["perp"].tolist()
    print(f"\nLiquid Spot-Perp pairs (spot vol >= $10k/d): {len(liq_pairs)} -> {liq_pairs}")
    if len(liq_pairs) >= 2:
        j_list = [coins.index(c) for c in liq_pairs]
        rt_map = {coins.index(r["perp"]): r["rt_taker_bp"]/10000.0 for _, r in df.iterrows() if r["perp"] in liq_pairs}
        # Test: enter when trailing 7d funding APR > entry_thr, exit when < exit_thr, equal weight across up to K=3 pairs
        f_df = pd.DataFrame(fund)
        ann_7d = (f_df.rolling(42, min_periods=18).mean().values) * BARS_PER_YEAR
        for label, sl_a, sl_b in [("IS (2025)", idx_2025, idx_2026), ("OOS (2026)", idx_2026, len(grid))]:
            for entry_thr, exit_thr, cost_mode in [(0.10, 0.00, "taker"), (0.15, 0.03, "taker"), (0.15, 0.03, "maker")]:
                held = set()
                bar_fn = np.zeros(sl_b - sl_a)
                bar_cs = np.zeros(sl_b - sl_a)
                n_entries = 0
                for idx_i, t in enumerate(range(sl_a, sl_b)):
                    # Realize funding on held (on $1 notional -> / cap_mult on equity)
                    if held:
                        wt = 1.0 / max(len(held), 3) / cap_mult  # max 3 slots -> each slot uses 1/3 of equity
                        for j in held:
                            fj = fund[t, j] if np.isfinite(fund[t, j]) else 0.0
                            bar_fn[idx_i] += wt * fj
                    # Rebalance daily (every 6 bars)
                    if idx_i % 6 == 0:
                        # Exit if trailing 7d APR < exit_thr
                        to_rm = [j for j in held if not np.isfinite(ann_7d[t, j]) or ann_7d[t, j] < exit_thr]
                        for j in to_rm:
                            held.remove(j)
                            c_1w = (rt_map[j]/2.0) if cost_mode == "taker" else (11.0/20000.0)
                            bar_cs[idx_i] -= (1.0 / 3.0 / cap_mult) * c_1w
                        # Enter if < 3 held and trailing 7d APR > entry_thr
                        cands = [(ann_7d[t, j], j) for j in j_list if j not in held and np.isfinite(ann_7d[t, j]) and ann_7d[t, j] >= entry_thr]
                        cands.sort(reverse=True)
                        for _, j in cands[:(3 - len(held))]:
                            held.add(j)
                            n_entries += 1
                            c_1w = (rt_map[j]/2.0) if cost_mode == "taker" else (11.0/20000.0)
                            bar_cs[idx_i] -= (1.0 / 3.0 / cap_mult) * c_1w
                net = bar_fn + bar_cs
                m = perf_metrics(net)
                ci = block_bootstrap_ci(net)
                print(f"{label:10s} | ent>{entry_thr*100:2.0f}% ex<{exit_thr*100:2.0f}% ({cost_mode:5s}) | CAGR={m['cagr']*100:+5.2f}% [{ci['cagr_ci'][0]*100:+.2f}%, {ci['cagr_ci'][1]*100:+.2f}%] | SR={m['sharpe']:+.2f} | Fund={np.mean(bar_fn)*BARS_PER_YEAR*100:+.2f}% Cost={np.mean(bar_cs)*BARS_PER_YEAR*100:+.2f}% | entries={n_entries}")

if __name__ == "__main__":
    main()
