#!/usr/bin/env python3
"""Ruthless torture-test of the two Study 1 IS+OOS survivors."""
import os, sys, json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, trade_bootstrap_ci, BARS_PER_YEAR
from study1_extreme_funding import run_event_strategy
from verify_90coin_150d import build_90coin_panel

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def check_spot_volumes():
    raw = json.load(open(f"{DATA_DIR}/spot_meta_raw.json"))
    tokens = {t["index"]: t["name"] for t in raw[0]["tokens"]}
    rows = []
    for u, c in zip(raw[0]["universe"], raw[1]):
        b = tokens.get(u["tokens"][0], "?")
        q = tokens.get(u["tokens"][1], "?")
        v = float(c.get("dayNtlVlm") or 0)
        if b in ("HYPE", "UBTC", "UETH", "USOL", "PURR", "PUMP", "UPUMP", "UZEC", "TRUMP", "BERA", "MON", "UENA"):
            rows.append((b, q, u["name"], v/1e6))
    rows.sort(key=lambda x: x[3], reverse=True)
    print("=== SPOT PAIRS CHECK (ALL QUOTES) ===")
    for r in rows[:20]:
        if r[3] > 0.001:
            print(f"  {r[0]:6s}/{r[1]:6s} ({r[2]:8s}): USD {r[3]:8.3f}M/day")

def main():
    check_spot_volumes()
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h.pkl")
    grid = panel["grid"]
    cinfo = panel["coin_info"]
    fund = panel["fund_4h"]
    nT, nC = fund.shape

    idx_2025 = int(np.searchsorted(grid, pd.Timestamp("2025-01-01 00:00:00", tz="UTC")))
    idx_2026 = int(np.searchsorted(grid, pd.Timestamp("2026-01-01 00:00:00", tz="UTC")))
    mask_full = (~cinfo["is_major"]).values

    f_df = pd.DataFrame(fund)
    f_mu = f_df.rolling(180, min_periods=42).mean().values
    f_sd = f_df.rolling(180, min_periods=42).std().values
    f_z = np.where(f_sd > 1e-8, (fund - f_mu) / f_sd, np.nan)
    ann_f4h = fund * BARS_PER_YEAR

    print("\n=== NEIGHBORHOOD 1: Long_z <= -Z (51-coin 2yr FULL, Taker 4.5bp + L2 spr) ===")
    print(f"{'Config':28s} {'IS_N':>5} {'IS_CAGR':>8} {'IS_SR':>6} | {'OOS_N':>5} {'OOS_CAGR':>8} {'OOS_SR':>6} {'OOS_DD':>7} {'95% CI (OOS CAGR)':>20} {'Px':>7} {'Fn':>7} {'Cs':>7}")
    for zt in [2.0, 2.5, 3.0, 3.5, 4.0]:
        for hb in [3, 6, 12, 18]:
            for hdg in [False, True]:
                sig = np.isfinite(f_z) & (f_z <= -zt)
                side = np.full((nT, nC), +1, dtype=np.int8)
                m_is, _, _ = run_event_strategy(panel, sig, side, hb, fee_bps_side=4.5, spread_mult=1.0,
                                                btc_hedge=hdg, mask_coins=mask_full, t_start_idx=idx_2025, t_end_idx=idx_2026)
                m_oos, r_oos, _ = run_event_strategy(panel, sig, side, hb, fee_bps_side=4.5, spread_mult=1.0,
                                                     btc_hedge=hdg, mask_coins=mask_full, t_start_idx=idx_2026, t_end_idx=nT)
                ci = block_bootstrap_ci(r_oos)
                lbl = f"Long_z<=-{zt}_H{hb*4}h{'_BTC' if hdg else ''}"
                print(f"{lbl:28s} {m_is['n_trades']:5d} {m_is['cagr']*100:+7.1f}% {m_is['sharpe']:+6.2f} | {m_oos['n_trades']:5d} {m_oos['cagr']*100:+7.1f}% {m_oos['sharpe']:+6.2f} {m_oos['max_dd']*100:+6.1f}% [{ci['cagr_ci'][0]*100:+6.1f}%, {ci['cagr_ci'][1]*100:+6.1f}%] {m_oos['price_ann']*100:+6.1f}% {m_oos['fund_ann']*100:+6.1f}% {m_oos['cost_ann']*100:+6.1f}%")

    print("\n=== NEIGHBORHOOD 2: DynLong_f4h <= -THR_ex-EX (51-coin 2yr FULL, Taker 4.5bp + L2 spr) ===")
    print(f"{'Config':32s} {'IS_N':>5} {'IS_CAGR':>8} {'IS_SR':>6} | {'OOS_N':>5} {'OOS_CAGR':>8} {'OOS_SR':>6} {'OOS_DD':>7} {'95% CI (OOS CAGR)':>20} {'Px':>7} {'Fn':>7} {'Cs':>7}")
    for thr in [0.50, 0.75, 1.00, 1.50, 2.00]:
        for ex_thr in [0.00, -0.20]:
            for hdg in [False, True]:
                sig = np.isfinite(ann_f4h) & (ann_f4h <= -thr)
                ex = np.isfinite(ann_f4h) & (ann_f4h > ex_thr)
                side = np.full((nT, nC), +1, dtype=np.int8)
                m_is, _, _ = run_event_strategy(panel, sig, side, 42, exit_cond=ex, fee_bps_side=4.5, spread_mult=1.0,
                                                btc_hedge=hdg, mask_coins=mask_full, t_start_idx=idx_2025, t_end_idx=idx_2026)
                m_oos, r_oos, _ = run_event_strategy(panel, sig, side, 42, exit_cond=ex, fee_bps_side=4.5, spread_mult=1.0,
                                                     btc_hedge=hdg, mask_coins=mask_full, t_start_idx=idx_2026, t_end_idx=nT)
                ci = block_bootstrap_ci(r_oos)
                lbl = f"DynLong<=-{int(thr*100)}%_ex{int(ex_thr*100)}%{'_BTC' if hdg else ''}"
                print(f"{lbl:32s} {m_is['n_trades']:5d} {m_is['cagr']*100:+7.1f}% {m_is['sharpe']:+6.2f} | {m_oos['n_trades']:5d} {m_oos['cagr']*100:+7.1f}% {m_oos['sharpe']:+6.2f} {m_oos['max_dd']*100:+6.1f}% [{ci['cagr_ci'][0]*100:+6.1f}%, {ci['cagr_ci'][1]*100:+6.1f}%] {m_oos['price_ann']*100:+6.1f}% {m_oos['fund_ann']*100:+6.1f}% {m_oos['cost_ann']*100:+6.1f}%")

    print("\n=== BROAD 86-COIN (Jul-Dec 2026) CROSS-CHECK OF SURVIVORS ===")
    p90 = build_90coin_panel()
    f90 = p90["fund_4h"]
    f90_df = pd.DataFrame(f90)
    mu90 = f90_df.rolling(180, min_periods=42).mean().values
    sd90 = f90_df.rolling(180, min_periods=42).std().values
    z90 = np.where(sd90 > 1e-8, (f90 - mu90) / sd90, np.nan)
    af90 = f90 * BARS_PER_YEAR
    m90_alt = (~p90["coin_info"]["is_major"]).values
    nT90, nC90 = f90.shape

    for lbl, sig90, ex90, hb, hdg in [
        ("Long_z<=-2.5_H24h", np.isfinite(z90) & (z90 <= -2.5), None, 6, False),
        ("Long_z<=-3.0_H24h", np.isfinite(z90) & (z90 <= -3.0), None, 6, False),
        ("Long_z<=-3.5_H24h", np.isfinite(z90) & (z90 <= -3.5), None, 6, False),
        ("Long_z<=-3.5_H24h_BTC", np.isfinite(z90) & (z90 <= -3.5), None, 6, True),
        ("Long_z<=-3.5_H48h_BTC", np.isfinite(z90) & (z90 <= -3.5), None, 12, True),
        ("DynLong<=-75%_ex-20%_BTC", np.isfinite(af90) & (af90 <= -0.75), np.isfinite(af90) & (af90 > -0.20), 42, True),
        ("DynLong<=-100%_ex-20%_BTC", np.isfinite(af90) & (af90 <= -1.00), np.isfinite(af90) & (af90 > -0.20), 42, True),
        ("DynLong<=-150%_ex-20%_BTC", np.isfinite(af90) & (af90 <= -1.50), np.isfinite(af90) & (af90 > -0.20), 42, True),
    ]:
        m, r, tdf = run_event_strategy(p90, sig90, np.full((nT90, nC90), +1, dtype=np.int8), hb, exit_cond=ex90,
                                       fee_bps_side=4.5, spread_mult=1.0, btc_hedge=hdg, mask_coins=m90_alt, t_start_idx=60)
        ci = block_bootstrap_ci(r)
        print(f"  86-coin {lbl:28s} | N={m['n_trades']:4d} | CAGR={m['cagr']*100:+6.1f}% [{ci['cagr_ci'][0]*100:+6.1f}%, {ci['cagr_ci'][1]*100:+6.1f}%] | SR={m['sharpe']:+5.2f} | DD={m['max_dd']*100:+5.1f}% | Px={m['price_ann']*100:+5.1f}% Fn={m['fund_ann']*100:+5.1f}% Cs={m['cost_ann']*100:+5.1f}%")

if __name__ == "__main__":
    main()
