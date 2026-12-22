#!/usr/bin/env python3
"""Study 1: Extreme Funding-Rate Mean-Reversion / Contrarian Crowding on Hyperliquid Alt-Perps.
Strict zero-lookahead: signal at close[t] -> enter at close[t]/open[t+1], earn ret[t+1..t+H] and fund[t+1..t+H]."""
import os, sys, json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, trade_bootstrap_ci, BARS_PER_YEAR

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def run_event_strategy(panel, signal_mat, side_mat, hold_bars, exit_cond=None,
                       fee_bps_side=4.5, spread_mult=1.0, max_slots=10, leg_weight=0.10,
                       btc_hedge=False, min_day_vol=200_000.0, mask_coins=None,
                       t_start_idx=0, t_end_idx=None):
    """
    Portfolio-level event simulator on 4h panel:
    - At end of bar t, signal_mat[t, j] == True triggers entry for bar t+1 in direction side_mat[t, j] (+1 long, -1 short).
    - Holds for hold_bars (or until exit_cond[k, j] is True if dynamic exit), or forced exit on delisting (last valid bar).
    - Each active trade gets weight = leg_weight of account (e.g. 0.10 = $50 on $500 or $100 on $1000, strictly <=15%).
    - Max concurrent slots = max_slots (caps gross leverage at max_slots * leg_weight, e.g. 1.0x).
    - Exact bar-by-bar PnL attribution: price_pnl, fund_pnl, cost_pnl, plus per-trade log and max adverse intrabar excursion.
    """
    close = panel["close"]
    open_ = panel["open"]
    high  = panel["high"]
    low   = panel["low"]
    fund  = panel["fund_4h"]
    vol   = panel["vol_usd"]
    cinfo = panel["coin_info"]
    coins = panel["coins"]
    nT, nC = close.shape
    if t_end_idx is None:
        t_end_idx = nT

    # Precompute trailing 7d daily volume (42 4h bars)
    vol_df = pd.DataFrame(vol)
    trail_day_vol = (vol_df.rolling(42, min_periods=6).mean().values) * 6.0

    # Precompute 1-bar simple returns: ret[t, j] = close[t, j]/close[t-1, j] - 1
    ret = np.full_like(close, np.nan)
    ret[1:] = close[1:] / close[:-1] - 1.0

    # BTC index for optional beta hedge
    btc_idx = coins.index("BTC") if "BTC" in coins else None
    btc_ret = ret[:, btc_idx] if btc_idx is not None else np.zeros(nT)
    btc_fund = fund[:, btc_idx] if btc_idx is not None else np.zeros(nT)

    # Half-spread in decimal
    half_spr = (cinfo["half_spr_bps"].values / 10000.0) * spread_mult
    fee_dec = fee_bps_side / 10000.0
    btc_cost_1way = (4.5 / 10000.0 if fee_bps_side >= 4.0 else fee_dec) + (0.5 / 10000.0) * spread_mult

    # Last valid bar per coin (for delisting detection)
    last_valid = np.zeros(nC, dtype=int)
    for j in range(nC):
        valid = np.where(np.isfinite(close[:, j]))[0]
        last_valid[j] = valid[-1] if len(valid) > 0 else -1

    # Active positions: dict coin_j -> {side, entry_t, bars_held, price_pnl, fund_pnl, cost_pnl, max_adv, entry_px}
    active = {}
    bar_price_pnl = np.zeros(nT)
    bar_fund_pnl  = np.zeros(nT)
    bar_cost_pnl  = np.zeros(nT)
    bar_gross_exp = np.zeros(nT)
    trades = []

    for t in range(max(1, t_start_idx), t_end_idx):
        # 1. Realize bar t PnL on active positions (entered at end of t-1 or earlier)
        to_close = []
        for j, pos in active.items():
            r_j = ret[t, j]
            f_j = fund[t, j] if np.isfinite(fund[t, j]) else 0.0
            if not np.isfinite(r_j):
                to_close.append((j, "missing"))
                continue
            side = pos["side"]
            # Check intrabar adverse excursion relative to bar open
            o_j = open_[t, j] if np.isfinite(open_[t, j]) and open_[t, j] > 0 else close[t-1, j]
            if side == -1 and np.isfinite(high[t, j]) and o_j > 0:
                adv = high[t, j] / o_j - 1.0  # positive = bad for short
                pos["max_adv"] = max(pos["max_adv"], adv)
            elif side == 1 and np.isfinite(low[t, j]) and o_j > 0:
                adv = 1.0 - low[t, j] / o_j   # positive = bad for long
                pos["max_adv"] = max(pos["max_adv"], adv)

            p_pnl = side * r_j
            f_pnl = -side * f_j  # long pays positive funding, short receives positive funding
            if btc_hedge and np.isfinite(btc_ret[t]):
                p_pnl -= side * btc_ret[t]
                f_pnl -= (-side * (btc_fund[t] if np.isfinite(btc_fund[t]) else 0.0))

            bar_price_pnl[t] += leg_weight * p_pnl
            bar_fund_pnl[t]  += leg_weight * f_pnl
            bar_gross_exp[t] += leg_weight * (2.0 if btc_hedge else 1.0)

            pos["price_pnl"] += p_pnl
            pos["fund_pnl"]  += f_pnl
            pos["bars_held"] += 1

            # Check exit conditions at close of bar t
            if t >= last_valid[j]:
                to_close.append((j, "delist"))
            elif exit_cond is not None and exit_cond[t, j] and pos["bars_held"] >= 1:
                to_close.append((j, "signal_exit"))
            elif pos["bars_held"] >= hold_bars:
                to_close.append((j, "horizon"))

        for j, reason in to_close:
            pos = active.pop(j)
            exit_c = fee_dec + half_spr[j] + (btc_cost_1way if btc_hedge else 0.0)
            bar_cost_pnl[t] -= leg_weight * exit_c
            pos["cost_pnl"] -= exit_c
            trades.append({
                "coin": coins[j],
                "is_delisted": bool(cinfo.iloc[j]["is_delisted"]),
                "side": pos["side"],
                "entry_t": pos["entry_t"],
                "exit_t": t,
                "bars_held": pos["bars_held"],
                "reason": reason,
                "price_ret": pos["price_pnl"],
                "fund_ret": pos["fund_pnl"],
                "cost_ret": pos["cost_pnl"],
                "net_ret": pos["price_pnl"] + pos["fund_pnl"] + pos["cost_pnl"],
                "max_adv_bar": pos["max_adv"],
            })

        # 2. Evaluate new signals at close of bar t (for entry into bar t+1)
        if t + 1 >= t_end_idx:
            continue
        free_slots = max_slots - len(active)
        if free_slots <= 0:
            continue

        # Gather candidates
        cands = []
        for j in range(nC):
            if j in active:
                continue
            if mask_coins is not None and not mask_coins[j]:
                continue
            if not signal_mat[t, j]:
                continue
            if t >= last_valid[j] - 1:  # don't enter on final bar
                continue
            if not np.isfinite(close[t, j]) or not np.isfinite(trail_day_vol[t, j]) or trail_day_vol[t, j] < min_day_vol:
                continue
            # Rank candidates by magnitude of funding rate at t
            score = abs(fund[t, j]) if np.isfinite(fund[t, j]) else 0.0
            cands.append((score, j, int(side_mat[t, j])))

        if cands:
            cands.sort(reverse=True)
            for _, j, side in cands[:free_slots]:
                entry_c = fee_dec + half_spr[j] + (btc_cost_1way if btc_hedge else 0.0)
                bar_cost_pnl[t] -= leg_weight * entry_c
                active[j] = {
                    "side": side,
                    "entry_t": t,
                    "bars_held": 0,
                    "price_pnl": 0.0,
                    "fund_pnl": 0.0,
                    "cost_pnl": -entry_c,
                    "max_adv": 0.0,
                }

    sl = slice(t_start_idx, t_end_idx)
    tot_bar = bar_price_pnl[sl] + bar_fund_pnl[sl] + bar_cost_pnl[sl]
    m = perf_metrics(tot_bar)
    m["price_ann"] = float(np.mean(bar_price_pnl[sl]) * BARS_PER_YEAR)
    m["fund_ann"]  = float(np.mean(bar_fund_pnl[sl])  * BARS_PER_YEAR)
    m["cost_ann"]  = float(np.mean(bar_cost_pnl[sl])  * BARS_PER_YEAR)
    m["avg_gross"] = float(np.mean(bar_gross_exp[sl]))
    m["n_trades"]  = len(trades)
    tdf = pd.DataFrame(trades)
    if len(tdf) > 0:
        m["win_rate"] = float((tdf["net_ret"] > 0).mean())
        m["mean_trade_bps"] = float(tdf["net_ret"].mean() * 10000)
        m["med_trade_bps"]  = float(tdf["net_ret"].median() * 10000)
        m["max_adv_bar"]    = float(tdf["max_adv_bar"].max())
        m["p99_adv_bar"]    = float(tdf["max_adv_bar"].quantile(0.99))
    else:
        m["win_rate"] = m["mean_trade_bps"] = m["med_trade_bps"] = m["max_adv_bar"] = m["p99_adv_bar"] = np.nan
    return m, tot_bar, tdf

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h.pkl")
    grid = panel["grid"]
    cinfo = panel["coin_info"]
    fund = panel["fund_4h"]
    prem = panel["prem_4h"]
    nT, nC = fund.shape

    # Strict 2-year window: 2025-01-01 to 2026-12-22
    # IS = 2025-01-01 .. 2025-12-31; OOS = 2026-01-01 .. 2026-12-22
    idx_2025 = int(np.searchsorted(grid, pd.Timestamp("2025-01-01 00:00:00", tz="UTC")))
    idx_2026 = int(np.searchsorted(grid, pd.Timestamp("2026-01-01 00:00:00", tz="UTC")))
    print(f"Panel: {nT} bars, {nC} coins | IS: {grid[idx_2025].date()}..{grid[idx_2026-1].date()} ({idx_2026-idx_2025} bars) | OOS: {grid[idx_2026].date()}..{grid[-1].date()} ({nT-idx_2026} bars)")

    # Exclude BTC/ETH/SOL for pure alt-perp universe
    alt_mask = (~cinfo["is_major"]).values

    # Annualized funding rate (4h sum * 6 * 365)
    ann_f4h = fund * BARS_PER_YEAR
    # Trailing 24h annualized funding rate
    f_df = pd.DataFrame(fund)
    ann_f24h = (f_df.rolling(6, min_periods=4).mean().values) * BARS_PER_YEAR
    # Rolling 30d z-score of 4h funding (180 bars)
    f_mu = f_df.rolling(180, min_periods=42).mean().values
    f_sd = f_df.rolling(180, min_periods=42).std().values
    f_z = np.where(f_sd > 1e-8, (fund - f_mu) / f_sd, np.nan)

    configs = []
    # 1. Short extreme positive 4h funding
    for thr in [0.50, 1.00, 2.00, 4.00]:
        for hb in [3, 6, 18, 42]:
            sig = np.isfinite(ann_f4h) & (ann_f4h >= thr)
            side = np.full((nT, nC), -1, dtype=np.int8)
            configs.append((f"Short_f4h>={int(thr*100)}%_H{hb*4}h", sig, side, hb, None, False))

    # 2. Long extreme negative 4h funding
    for thr in [-0.50, -1.00, -2.00, -4.00]:
        for hb in [3, 6, 18, 42]:
            sig = np.isfinite(ann_f4h) & (ann_f4h <= thr)
            side = np.full((nT, nC), +1, dtype=np.int8)
            configs.append((f"Long_f4h<={int(thr*100)}%_H{hb*4}h", sig, side, hb, None, False))

    # 3. Dynamic exit: Short extreme positive funding until ann_f4h < 20%/yr (max hold 72h / 168h)
    for thr in [0.75, 1.50, 3.00]:
        sig = np.isfinite(ann_f4h) & (ann_f4h >= thr)
        side = np.full((nT, nC), -1, dtype=np.int8)
        ex = np.isfinite(ann_f4h) & (ann_f4h < 0.20)
        configs.append((f"DynShort_f4h>={int(thr*100)}%_ex20%", sig, side, 42, ex, False))
        configs.append((f"DynShort_f4h>={int(thr*100)}%_ex20%_BTChdg", sig, side, 42, ex, True))

    # 4. Dynamic exit: Long extreme negative funding until ann_f4h > -20%/yr
    for thr in [-0.75, -1.50, -3.00]:
        sig = np.isfinite(ann_f4h) & (ann_f4h <= thr)
        side = np.full((nT, nC), +1, dtype=np.int8)
        ex = np.isfinite(ann_f4h) & (ann_f4h > -0.20)
        configs.append((f"DynLong_f4h<={int(thr*100)}%_ex-20%", sig, side, 42, ex, False))
        configs.append((f"DynLong_f4h<={int(thr*100)}%_ex-20%_BTChdg", sig, side, 42, ex, True))

    # 5. Trailing 24h funding & Z-score & Premium extremes
    for thr in [0.50, 1.00, 2.00]:
        sig = np.isfinite(ann_f24h) & (ann_f24h >= thr)
        configs.append((f"Short_f24h>={int(thr*100)}%_H24h", sig, np.full((nT, nC), -1, dtype=np.int8), 6, None, False))
        sig_n = np.isfinite(ann_f24h) & (ann_f24h <= -thr)
        configs.append((f"Long_f24h<=-{int(thr*100)}%_H24h", sig_n, np.full((nT, nC), +1, dtype=np.int8), 6, None, False))

    for zt in [2.5, 3.5]:
        sig_p = np.isfinite(f_z) & (f_z >= zt)
        configs.append((f"Short_z>={zt}_H24h", sig_p, np.full((nT, nC), -1, dtype=np.int8), 6, None, False))
        sig_n = np.isfinite(f_z) & (f_z <= -zt)
        configs.append((f"Long_z<=-{zt}_H24h", sig_n, np.full((nT, nC), +1, dtype=np.int8), 6, None, False))

    for pb in [0.0020, 0.0040]:  # 20 bps, 40 bps premium
        sig_p = np.isfinite(prem) & (prem >= pb)
        configs.append((f"Short_prem>={int(pb*10000)}bp_H24h", sig_p, np.full((nT, nC), -1, dtype=np.int8), 6, None, False))
        sig_n = np.isfinite(prem) & (prem <= -pb)
        configs.append((f"Long_prem<=-{int(pb*10000)}bp_H24h", sig_n, np.full((nT, nC), +1, dtype=np.int8), 6, None, False))

    rows = []
    for name, sig, side, hb, ex, hdg in configs:
        m_is, _, _ = run_event_strategy(panel, sig, side, hb, exit_cond=ex, fee_bps_side=4.5, spread_mult=1.0,
                                        btc_hedge=hdg, mask_coins=alt_mask, t_start_idx=idx_2025, t_end_idx=idx_2026)
        m_oos, r_oos, t_oos = run_event_strategy(panel, sig, side, hb, exit_cond=ex, fee_bps_side=4.5, spread_mult=1.0,
                                                 btc_hedge=hdg, mask_coins=alt_mask, t_start_idx=idx_2026, t_end_idx=nT)
        rows.append({
            "name": name,
            "is_n": m_is["n_trades"], "is_cagr": m_is["cagr"], "is_sr": m_is["sharpe"],
            "is_px": m_is["price_ann"], "is_fn": m_is["fund_ann"], "is_cs": m_is["cost_ann"],
            "oos_n": m_oos["n_trades"], "oos_cagr": m_oos["cagr"], "oos_sr": m_oos["sharpe"],
            "oos_dd": m_oos["max_dd"],
            "oos_px": m_oos["price_ann"], "oos_fn": m_oos["fund_ann"], "oos_cs": m_oos["cost_ann"],
            "oos_tr_bps": m_oos["mean_trade_bps"], "oos_max_adv": m_oos["max_adv_bar"],
        })

    res_df = pd.DataFrame(rows).sort_values("is_sr", ascending=False)
    res_df.to_csv(f"{DATA_DIR}/study1_results.csv", index=False)
    print("\n=== STUDY 1: TOP 15 BY IS SHARPE (Taker 4.5bp + Empirical L2 Spread) ===")
    cols = ["name", "is_n", "is_cagr", "is_sr", "oos_n", "oos_cagr", "oos_sr", "oos_dd", "oos_px", "oos_fn", "oos_cs", "oos_tr_bps"]
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 180)
    print(res_df[cols].head(15).to_string(index=False, float_format=lambda x: f"{x:+.3f}" if abs(x) < 10 else f"{x:+.1f}"))
    print("\n=== STUDY 1: BOTTOM 10 BY IS SHARPE ===")
    print(res_df[cols].tail(10).to_string(index=False, float_format=lambda x: f"{x:+.3f}" if abs(x) < 10 else f"{x:+.1f}"))

if __name__ == "__main__":
    main()
