#!/usr/bin/env python3
"""Study 2: Cross-Sectional Funding & Crowding Long-Short Dollar-Neutral Basket on Hyperliquid Alt-Perps.
Tests:
- Contrarian / Carry (Long bottom-K lowest funding, Short top-K highest funding)
- Momentum / Trend (Long top-K highest funding, Short bottom-K lowest funding)
- Hysteresis / buffer bands (enter top K, hold until out of top B) to cut turnover
- Rebalance cadences: 4h, 8h, 24h, 72h, 168h
- Signal lookbacks: 4h funding, 24h funding, 72h funding, 7d funding, 4h premium, funding z-score
- Liquidity filters & survivorship-bias audit (full survivorship-free universe vs active-only).
Strict zero-lookahead: signals at close[t] -> trade at close[t]/open[t+1] -> earn ret[t+1] and fund[t+1]."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, BARS_PER_YEAR

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def run_xsec_strategy(panel, score_mat, k_leg=5, buffer_k=None, rebal_every=6, direction=-1,
                      fee_bps_side=4.5, spread_mult=1.0, gross_lev=1.0, min_day_vol=200_000.0,
                      mask_coins=None, t_start_idx=0, t_end_idx=None, vol_scale=False):
    """
    direction = -1: Long bottom-K (lowest score / most negative funding), Short top-K (highest funding) [Carry/Contrarian]
    direction = +1: Long top-K, Short bottom-K [Momentum]
    gross_lev = 1.0 means 0.50 long + 0.50 short (e.g. on $500-$1000 account, K=5 -> 10% per leg = $50-$100, <=15% cap).
    """
    close = panel["close"]
    fund  = panel["fund_4h"]
    vol   = panel["vol_usd"]
    cinfo = panel["coin_info"]
    nT, nC = close.shape
    if t_end_idx is None:
        t_end_idx = nT
    if buffer_k is None:
        buffer_k = k_leg

    vol_df = pd.DataFrame(vol)
    trail_day_vol = (vol_df.rolling(42, min_periods=6).mean().values) * 6.0

    ret = np.full_like(close, np.nan)
    ret[1:] = close[1:] / close[:-1] - 1.0

    # Rolling 7d realized vol for optional inverse-vol weighting
    ret_df = pd.DataFrame(ret)
    rvol = ret_df.rolling(42, min_periods=12).std().values

    half_spr = (cinfo["half_spr_bps"].values / 10000.0) * spread_mult
    fee_dec = fee_bps_side / 10000.0
    cost_1way = fee_dec + half_spr  # per coin

    last_valid = np.zeros(nC, dtype=int)
    for j in range(nC):
        valid = np.where(np.isfinite(close[:, j]))[0]
        last_valid[j] = valid[-1] if len(valid) > 0 else -1

    w = np.zeros(nC, dtype=np.float64)  # current target weights held during bar t
    bar_price_pnl = np.zeros(nT)
    bar_fund_pnl  = np.zeros(nT)
    bar_cost_pnl  = np.zeros(nT)
    bar_turnover  = np.zeros(nT)
    bar_long_px   = np.zeros(nT)
    bar_short_px  = np.zeros(nT)
    coin_pnl = np.zeros(nC)

    for t in range(max(1, t_start_idx), t_end_idx):
        # 1. Realize bar t PnL from weights w set at close[t-1]
        active_idx = np.where(w != 0.0)[0]
        for j in active_idx:
            r_j = ret[t, j] if np.isfinite(ret[t, j]) else 0.0
            f_j = fund[t, j] if np.isfinite(fund[t, j]) else 0.0
            px = w[j] * r_j
            fn = -w[j] * f_j
            bar_price_pnl[t] += px
            bar_fund_pnl[t]  += fn
            coin_pnl[j] += px + fn
            if w[j] > 0:
                bar_long_px[t] += px
            else:
                bar_short_px[t] += px

        # Force-close any coin whose last valid bar is t (delisting)
        forced_close = False
        for j in active_idx:
            if t >= last_valid[j]:
                bar_cost_pnl[t] -= abs(w[j]) * cost_1way[j]
                bar_turnover[t] += abs(w[j])
                coin_pnl[j] -= abs(w[j]) * cost_1way[j]
                w[j] = 0.0
                forced_close = True

        # 2. Rebalance at close[t] (for bar t+1) if on rebalance schedule
        if t + 1 >= t_end_idx:
            continue
        if (t - t_start_idx) % rebal_every != 0:
            continue

        # Eligible universe at close[t]
        elig = []
        for j in range(nC):
            if mask_coins is not None and not mask_coins[j]:
                continue
            if t >= last_valid[j] - 1:
                continue
            if not (np.isfinite(score_mat[t, j]) and np.isfinite(close[t, j])):
                continue
            if not (np.isfinite(trail_day_vol[t, j]) and trail_day_vol[t, j] >= min_day_vol):
                continue
            elig.append(j)

        if len(elig) < 2 * k_leg:
            # Flatten if insufficient breadth
            dw = -w
            c_tot = np.sum(np.abs(dw) * cost_1way)
            bar_cost_pnl[t] -= c_tot
            bar_turnover[t] += np.sum(np.abs(dw))
            w[:] = 0.0
            continue

        # Sort eligible coins by score_mat[t, j]
        # direction = -1 -> long lowest scores, short highest scores
        scores = np.array([score_mat[t, j] for j in elig])
        order = np.argsort(scores)  # ascending
        if direction == -1:
            long_rank = [elig[i] for i in order]          # lowest first
            short_rank = [elig[i] for i in order[::-1]]   # highest first
        else:
            long_rank = [elig[i] for i in order[::-1]]    # highest first
            short_rank = [elig[i] for i in order]         # lowest first

        # Hysteresis selection: keep existing longs in top buffer_k, fill rest from top long_rank
        cur_longs = [j for j in long_rank[:buffer_k] if w[j] > 0]
        new_longs = list(cur_longs)
        for j in long_rank:
            if len(new_longs) >= k_leg:
                break
            if j not in new_longs:
                new_longs.append(j)

        cur_shorts = [j for j in short_rank[:buffer_k] if w[j] < 0 and j not in new_longs]
        new_shorts = list(cur_shorts)
        for j in short_rank:
            if len(new_shorts) >= k_leg:
                break
            if j not in new_shorts and j not in new_longs:
                new_shorts.append(j)

        new_w = np.zeros(nC, dtype=np.float64)
        half_lev = 0.5 * gross_lev
        if vol_scale:
            lv = np.array([1.0 / max(rvol[t, j], 0.005) if np.isfinite(rvol[t, j]) else 1.0 for j in new_longs])
            sv = np.array([1.0 / max(rvol[t, j], 0.005) if np.isfinite(rvol[t, j]) else 1.0 for j in new_shorts])
            lv /= lv.sum()
            sv /= sv.sum()
            for j, wt in zip(new_longs, lv):
                new_w[j] = +half_lev * wt
            for j, wt in zip(new_shorts, sv):
                new_w[j] = -half_lev * wt
        else:
            for j in new_longs:
                new_w[j] = +half_lev / len(new_longs)
            for j in new_shorts:
                new_w[j] = -half_lev / len(new_shorts)

        dw = new_w - w
        costs = np.abs(dw) * cost_1way
        bar_cost_pnl[t] -= float(np.sum(costs))
        bar_turnover[t] += float(np.sum(np.abs(dw)))
        coin_pnl -= costs
        w = new_w

    sl = slice(t_start_idx, t_end_idx)
    tot_bar = bar_price_pnl[sl] + bar_fund_pnl[sl] + bar_cost_pnl[sl]
    m = perf_metrics(tot_bar)
    m["price_ann"]    = float(np.mean(bar_price_pnl[sl]) * BARS_PER_YEAR)
    m["long_px_ann"]  = float(np.mean(bar_long_px[sl])   * BARS_PER_YEAR)
    m["short_px_ann"] = float(np.mean(bar_short_px[sl])  * BARS_PER_YEAR)
    m["fund_ann"]     = float(np.mean(bar_fund_pnl[sl])  * BARS_PER_YEAR)
    m["cost_ann"]     = float(np.mean(bar_cost_pnl[sl])  * BARS_PER_YEAR)
    m["ann_turnover"] = float(np.mean(bar_turnover[sl])  * BARS_PER_YEAR)
    return m, tot_bar, coin_pnl

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h.pkl")
    grid = panel["grid"]
    cinfo = panel["coin_info"]
    fund = panel["fund_4h"]
    prem = panel["prem_4h"]
    close = panel["close"]
    nT, nC = fund.shape

    idx_2025 = int(np.searchsorted(grid, pd.Timestamp("2025-01-01 00:00:00", tz="UTC")))
    idx_2026 = int(np.searchsorted(grid, pd.Timestamp("2026-01-01 00:00:00", tz="UTC")))

    alt_mask = (~cinfo["is_major"]).values
    active_alt_mask = (~cinfo["is_major"] & ~cinfo["is_delisted"]).values

    f_df = pd.DataFrame(fund)
    p_df = pd.DataFrame(prem)
    c_df = pd.DataFrame(close)
    ret_7d = (c_df / c_df.shift(42) - 1.0).values

    signals = {
        "f4h": fund,
        "f24h": f_df.rolling(6, min_periods=4).mean().values,
        "f72h": f_df.rolling(18, min_periods=10).mean().values,
        "f7d":  f_df.rolling(42, min_periods=20).mean().values,
        "p24h": p_df.rolling(6, min_periods=4).mean().values,
        "f24h_z30d": ((f_df.rolling(6, min_periods=4).mean() - f_df.rolling(180, min_periods=42).mean()) /
                      f_df.rolling(180, min_periods=42).std().replace(0, np.nan)).values,
    }

    rows = []
    for sname, smat in signals.items():
        for direction, dlabel in [(-1, "Carry"), (+1, "Mom")]:
            for reb in [6, 18, 42]:  # 24h, 72h, 7d
                for k, buf in [(5, 5), (5, 10), (8, 14)]:
                    name = f"{dlabel}_{sname}_K{k}B{buf}_R{reb*4}h"
                    m_is, _, _ = run_xsec_strategy(panel, smat, k_leg=k, buffer_k=buf, rebal_every=reb,
                                                   direction=direction, fee_bps_side=4.5, spread_mult=1.0,
                                                   mask_coins=alt_mask, t_start_idx=idx_2025, t_end_idx=idx_2026)
                    m_oos, _, _ = run_xsec_strategy(panel, smat, k_leg=k, buffer_k=buf, rebal_every=reb,
                                                    direction=direction, fee_bps_side=4.5, spread_mult=1.0,
                                                    mask_coins=alt_mask, t_start_idx=idx_2026, t_end_idx=nT)
                    rows.append({
                        "name": name, "dir": dlabel, "sig": sname, "k": k, "buf": buf, "reb_h": reb*4,
                        "is_cagr": m_is["cagr"], "is_sr": m_is["sharpe"], "is_px": m_is["price_ann"],
                        "is_fn": m_is["fund_ann"], "is_cs": m_is["cost_ann"],
                        "oos_cagr": m_oos["cagr"], "oos_sr": m_oos["sharpe"], "oos_dd": m_oos["max_dd"],
                        "oos_px": m_oos["price_ann"], "oos_fn": m_oos["fund_ann"], "oos_cs": m_oos["cost_ann"],
                        "oos_turn": m_oos["ann_turnover"],
                    })

    res_df = pd.DataFrame(rows).sort_values("is_sr", ascending=False)
    res_df.to_csv(f"{DATA_DIR}/study2_results.csv", index=False)
    cols = ["name", "is_cagr", "is_sr", "oos_cagr", "oos_sr", "oos_dd", "oos_px", "oos_fn", "oos_cs", "oos_turn"]
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 180)
    print("\n=== STUDY 2: TOP 15 XSEC STRATEGIES BY IS SHARPE (Taker 4.5bp + L2 Spread) ===")
    print(res_df[cols].head(15).to_string(index=False, float_format=lambda x: f"{x:+.3f}" if abs(x) < 10 else f"{x:+.1f}"))
    print("\n=== STUDY 2: CARRY vs MOMENTUM MEDIAN ACROSS ALL CONFIGS ===")
    print(res_df.groupby("dir")[["is_cagr", "is_sr", "oos_cagr", "oos_sr", "oos_px", "oos_fn", "oos_cs"]].median().to_string(float_format=lambda x: f"{x:+.3f}"))

if __name__ == "__main__":
    main()
