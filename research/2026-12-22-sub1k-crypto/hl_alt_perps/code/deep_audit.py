#!/usr/bin/env python3
"""Deep institutional audit for Hyperliquid alt-perp mechanics:
- Full IS (2025) vs OOS (2026) evaluation of all 3 pillars + toxic-flow short test
- Alt-index & BTC-hedged alpha decomposition (separating funding alpha from secular alt bleed)
- Block-bootstrap 95% CIs (block=18 bars = 3 days, 2000 resamples)
- Fee/spread sensitivity (Taker, Blended, Maker, 2x-Spread Stress)
- Survivorship-bias audit (Full 51-coin incl. 14 delisted vs Active-only)
- Sub-period / regime breakdown (H1/H2 2025, H1/H2 2026, BTC up/down months)
- Concentration audit (drop top 3 trades / top 2 coins) & liquidation/margin audit for <$1k."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, trade_bootstrap_ci, BARS_PER_YEAR
from study1_extreme_funding import run_event_strategy
from study2_xsec_funding import run_xsec_strategy

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def eval_alt_benchmark(panel, t_a, t_b, mask_coins):
    """Equal-weight altcoin index return & funding (for comparing short-only strategies against secular alt bleed)."""
    close = panel["close"]
    fund = panel["fund_4h"]
    ret = np.full_like(close, np.nan)
    ret[1:] = close[1:] / close[:-1] - 1.0
    sub_r = ret[t_a:t_b, mask_coins]
    sub_f = fund[t_a:t_b, mask_coins]
    ew_r = np.nanmean(sub_r, axis=1)
    ew_f = np.nanmean(sub_f, axis=1)
    ew_r = np.where(np.isfinite(ew_r), ew_r, 0.0)
    ew_f = np.where(np.isfinite(ew_f), ew_f, 0.0)
    m_long = perf_metrics(ew_r - ew_f)
    m_short = perf_metrics(-ew_r + ew_f)
    return m_long, m_short, ew_r

def audit_candidate(name, panel, sig, side, hb, ex, hdg, mask_full, mask_active, idx_2025, idx_2026, grid):
    nT = len(grid)
    print(f"\n{'='*88}")
    print(f"DEEP AUDIT: {name}")
    print(f"{'='*88}")

    # 1. Full vs Active-only (Survivorship bias check) + Fee sensitivity
    for label, fee, sm, msk in [
        ("Taker (4.5bp + 1x L2 spr) [FULL]", 4.5, 1.0, mask_full),
        ("Taker (4.5bp + 1x L2 spr) [ACTIVE-ONLY]", 4.5, 1.0, mask_active),
        ("Blended (3.0bp + 0.5x spr) [FULL]", 3.0, 0.5, mask_full),
        ("Maker (1.5bp + 0x spr) [FULL]", 1.5, 0.0, mask_full),
        ("Stress (4.5bp + 2x spr) [FULL]", 4.5, 2.0, mask_full),
    ]:
        m_is, r_is, t_is = run_event_strategy(panel, sig, side, hb, exit_cond=ex, fee_bps_side=fee, spread_mult=sm,
                                              btc_hedge=hdg, mask_coins=msk, t_start_idx=idx_2025, t_end_idx=idx_2026)
        m_oos, r_oos, t_oos = run_event_strategy(panel, sig, side, hb, exit_cond=ex, fee_bps_side=fee, spread_mult=sm,
                                                 btc_hedge=hdg, mask_coins=msk, t_start_idx=idx_2026, t_end_idx=nT)
        ci_is = block_bootstrap_ci(r_is)
        ci_oos = block_bootstrap_ci(r_oos)
        print(f"  {label:42s} | IS:  CAGR={m_is['cagr']*100:+6.1f}% [{ci_is['cagr_ci'][0]*100:+6.1f}%,{ci_is['cagr_ci'][1]*100:+6.1f}%] SR={m_is['sharpe']:+5.2f} N={m_is['n_trades']:4d}")
        print(f"  {'':42s} | OOS: CAGR={m_oos['cagr']*100:+6.1f}% [{ci_oos['cagr_ci'][0]*100:+6.1f}%,{ci_oos['cagr_ci'][1]*100:+6.1f}%] SR={m_oos['sharpe']:+5.2f} DD={m_oos['max_dd']*100:+5.1f}% N={m_oos['n_trades']:4d} (Px={m_oos['price_ann']*100:+.1f}% Fn={m_oos['fund_ann']*100:+.1f}% Cs={m_oos['cost_ann']*100:+.1f}%)")

    # 2. Sub-period breakdown & concentration check on primary Taker [FULL]
    m_all, r_all, t_all = run_event_strategy(panel, sig, side, hb, exit_cond=ex, fee_bps_side=4.5, spread_mult=1.0,
                                             btc_hedge=hdg, mask_coins=mask_full, t_start_idx=idx_2025, t_end_idx=nT)
    sub_grid = grid[idx_2025:nT]
    print("  Sub-periods (Taker FULL):")
    for lbl, d0, d1 in [("2025 H1", "2025-01-01", "2025-07-01"),
                        ("2025 H2", "2025-07-01", "2026-01-01"),
                        ("2026 H1", "2026-01-01", "2026-07-01"),
                        ("2026 H2", "2026-07-01", "2027-01-01")]:
        sel = (sub_grid >= pd.Timestamp(d0, tz="UTC")) & (sub_grid < pd.Timestamp(d1, tz="UTC"))
        ms = perf_metrics(r_all[sel])
        print(f"    {lbl}: CAGR={ms['cagr']*100:+6.1f}%, SR={ms['sharpe']:+5.2f}, MaxDD={ms['max_dd']*100:+5.1f}%")

    if len(t_all) > 10:
        t_sorted = t_all.sort_values("net_ret", ascending=False)
        mean_all = t_all["net_ret"].mean() * 10000
        mean_ex3 = t_sorted.iloc[3:]["net_ret"].mean() * 10000
        top2_coins = t_all.groupby("coin")["net_ret"].sum().sort_values(ascending=False).head(2).index.tolist()
        mean_ex2c = t_all[~t_all["coin"].isin(top2_coins)]["net_ret"].mean() * 10000
        ci_tr, p_tr = trade_bootstrap_ci(t_all["net_ret"].values)
        del_tr = t_all[t_all["is_delisted"]]
        print(f"  Trade audit (N={len(t_all)}, WR={t_all['net_ret'].gt(0).mean()*100:.1f}%): mean={mean_all:+.1f}bp [{ci_tr[0]*10000:+.1f}, {ci_tr[1]*10000:+.1f}] (p>0={p_tr:.3f}) | ex-top3={mean_ex3:+.1f}bp | ex-top2coins({top2_coins})={mean_ex2c:+.1f}bp")
        print(f"  Delisted trades: N={len(del_tr)}, mean={del_tr['net_ret'].mean()*10000 if len(del_tr) else 0:+.1f}bp | Max 4h adverse bar: {t_all['max_adv_bar'].max()*100:.1f}% (p99={t_all['max_adv_bar'].quantile(0.99)*100:.1f}%)")

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h.pkl")
    grid = panel["grid"]
    cinfo = panel["coin_info"]
    fund = panel["fund_4h"]
    prem = panel["prem_4h"]
    nT, nC = fund.shape

    idx_2025 = int(np.searchsorted(grid, pd.Timestamp("2025-01-01 00:00:00", tz="UTC")))
    idx_2026 = int(np.searchsorted(grid, pd.Timestamp("2026-01-01 00:00:00", tz="UTC")))
    mask_full = (~cinfo["is_major"]).values
    mask_active = (~cinfo["is_major"] & ~cinfo["is_delisted"]).values

    # Benchmarks: BTC, Equal-Weight Long Alts, Equal-Weight Short Alts
    btc_j = panel["coins"].index("BTC")
    btc_c = panel["close"][:, btc_j]
    btc_r = np.zeros(nT); btc_r[1:] = btc_c[1:]/btc_c[:-1] - 1.0
    print("=== BENCHMARKS (2025 IS vs 2026 OOS) ===")
    for lbl, a, b in [("IS (2025)", idx_2025, idx_2026), ("OOS (2026)", idx_2026, nT)]:
        mb = perf_metrics(btc_r[a:b])
        ml, ms, _ = eval_alt_benchmark(panel, a, b, mask_full)
        print(f"  {lbl:10s} | BTC: CAGR={mb['cagr']*100:+6.1f}% SR={mb['sharpe']:+5.2f} | EW-Long-Alts: CAGR={ml['cagr']*100:+6.1f}% SR={ml['sharpe']:+5.2f} | EW-Short-Alts: CAGR={ms['cagr']*100:+6.1f}% SR={ms['sharpe']:+5.2f}")

    ann_f4h = fund * BARS_PER_YEAR

    # Audit key Strategy 1 candidates + Toxic-Flow Short (shorting extreme negative funding!)
    cands = [
        ("Short_f4h>=100%_H24h (Unhedged)", np.isfinite(ann_f4h) & (ann_f4h >= 1.00), np.full((nT,nC), -1, dtype=np.int8), 6, None, False),
        ("Short_f4h>=100%_H24h (BTC-Hedged)", np.isfinite(ann_f4h) & (ann_f4h >= 1.00), np.full((nT,nC), -1, dtype=np.int8), 6, None, True),
        ("Short_f4h>=200%_H24h (BTC-Hedged)", np.isfinite(ann_f4h) & (ann_f4h >= 2.00), np.full((nT,nC), -1, dtype=np.int8), 6, None, True),
        ("Long_f4h<=-100%_H24h (Contrarian)", np.isfinite(ann_f4h) & (ann_f4h <= -1.00), np.full((nT,nC), +1, dtype=np.int8), 6, None, False),
        ("Short_f4h<=-100%_H24h (Toxic-Flow Short, Unhedged)", np.isfinite(ann_f4h) & (ann_f4h <= -1.00), np.full((nT,nC), -1, dtype=np.int8), 6, None, False),
        ("Short_f4h<=-100%_H24h (Toxic-Flow Short, BTC-Hedged)", np.isfinite(ann_f4h) & (ann_f4h <= -1.00), np.full((nT,nC), -1, dtype=np.int8), 6, None, True),
    ]
    for name, sig, side, hb, ex, hdg in cands:
        audit_candidate(name, panel, sig, side, hb, ex, hdg, mask_full, mask_active, idx_2025, idx_2026, grid)

    # Audit top Study 2 XSEC Carry & Momentum configs with bootstrap CIs & fee sensitivity
    print(f"\n{'='*88}")
    print("DEEP AUDIT: STUDY 2 CROSS-SECTIONAL CARRY vs MOMENTUM (K=5, Buf=10, Gross=1.0x)")
    print(f"{'='*88}")
    f_df = pd.DataFrame(fund)
    sigs = {
        "f24h": f_df.rolling(6, min_periods=4).mean().values,
        "f72h": f_df.rolling(18, min_periods=10).mean().values,
        "f7d":  f_df.rolling(42, min_periods=20).mean().values,
    }
    for sname, smat in sigs.items():
        for d, dl in [(-1, "Carry"), (+1, "Mom")]:
            for reb in [6, 18, 42]:
                m_is, r_is, _ = run_xsec_strategy(panel, smat, k_leg=5, buffer_k=10, rebal_every=reb, direction=d,
                                                  fee_bps_side=4.5, spread_mult=1.0, mask_coins=mask_full, t_start_idx=idx_2025, t_end_idx=idx_2026)
                m_oos, r_oos, _ = run_xsec_strategy(panel, smat, k_leg=5, buffer_k=10, rebal_every=reb, direction=d,
                                                    fee_bps_side=4.5, spread_mult=1.0, mask_coins=mask_full, t_start_idx=idx_2026, t_end_idx=nT)
                m_oos_mk, r_oos_mk, _ = run_xsec_strategy(panel, smat, k_leg=5, buffer_k=10, rebal_every=reb, direction=d,
                                                          fee_bps_side=1.5, spread_mult=0.0, mask_coins=mask_full, t_start_idx=idx_2026, t_end_idx=nT)
                ci_oos = block_bootstrap_ci(r_oos)
                print(f"  {dl+'_'+sname+'_R'+str(reb*4)+'h':20s} | IS: {m_is['cagr']*100:+6.1f}% SR={m_is['sharpe']:+5.2f} | OOS(Tkr): {m_oos['cagr']*100:+6.1f}% [{ci_oos['cagr_ci'][0]*100:+6.1f}%,{ci_oos['cagr_ci'][1]*100:+6.1f}%] SR={m_oos['sharpe']:+5.2f} (Px={m_oos['price_ann']*100:+5.1f}% Fn={m_oos['fund_ann']*100:+5.1f}% Cs={m_oos['cost_ann']*100:+5.1f}%) | OOS(Mkr): {m_oos_mk['cagr']*100:+6.1f}% SR={m_oos_mk['sharpe']:+5.2f}")

if __name__ == "__main__":
    main()
