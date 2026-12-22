#!/usr/bin/env python3
"""Final prop-desk verification on expanded survivorship-free HL panel."""
import os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import importlib.util

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quant_utils import (
    BARS_PER_YEAR_4H, perf_metrics, simulate_discrete_portfolio,
    replicate_pillar_1b, newey_west_tstat
)
spec_pb = importlib.util.spec_from_file_location("pb", os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_pillar_b_ml_gp.py"))
pb = importlib.util.module_from_spec(spec_pb); spec_pb.loader.exec_module(pb)
spec_da = importlib.util.spec_from_file_location("da", os.path.join(os.path.dirname(os.path.abspath(__file__)), "05_deep_audit_ridge_lowvol.py"))
da = importlib.util.module_from_spec(spec_da); spec_da.loader.exec_module(da)

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"

def build_broad_or_trimmed_weights(pred_mat, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, beta_mat,
                                   coins, grid, k_side=12, trim_outer=0, reb_every=12,
                                   gross_cap=1.0, beta_neut=True, start_ts="2025-01-01"):
    """If trim_outer > 0: skip extreme outer trim_outer coins on each side (catalyst/squeeze tail avoidance)."""
    T, N = pred_mat.shape
    W = np.zeros((T, N), dtype=np.float64)
    start_bar = int(np.searchsorted(grid, pd.Timestamp(start_ts, tz="UTC")))
    w_prev = np.zeros(N, dtype=np.float64)
    for t in range(start_bar, T):
        if (t - start_bar) % reb_every != 0:
            W[t] = w_prev; continue
        p = pred_mat[t]
        ok = el_mat[t] & np.isfinite(p) & (hist_cnt_mat[t] >= 180)
        vr = vr_mat[t]
        ok &= np.isfinite(vr) & (vr <= 5.0)
        fa = f_ann_mat[t]
        ok &= ~(np.isfinite(fa) & ((fa < -2.50) | (fa > 2.50)))
        idx_ok = np.where(ok)[0]
        if len(idx_ok) < 2 * (k_side + trim_outer) + 4:
            W[t] = w_prev; continue
        ord_i = np.argsort(p[idx_ok])
        if trim_outer > 0:
            longs = idx_ok[ord_i[-(k_side + trim_outer):-trim_outer]]
            shorts = idx_ok[ord_i[trim_outer:trim_outer + k_side]]
        else:
            longs = idx_ok[ord_i[-k_side:]]
            shorts = idx_ok[ord_i[:k_side]]
        w_new = np.zeros(N, dtype=np.float64)
        if beta_neut:
            bL = max(0.15, float(np.mean(np.maximum(beta_mat[t, longs], 0.1))))
            bS = max(0.15, float(np.mean(np.maximum(beta_mat[t, shorts], 0.1))))
            dL = gross_cap * (bS / (bL + bS))
            dS = gross_cap * (bL / (bL + bS))
        else:
            dL = dS = gross_cap / 2.0
        w_new[longs] = +min(0.15, dL / len(longs))
        w_new[shorts] = -min(0.15, dS / len(shorts))
        w_prev = w_new
        W[t] = w_prev
    return pd.DataFrame(W, index=grid, columns=coins)

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h_unified.pkl")
    fc = pd.read_pickle(f"{DATA_DIR}/factor_cache.pkl")
    grid, coins = panel["grid"], panel["coins"]
    O, C, V, F, P = panel["open"], panel["close"], panel["vol_usd"], panel["fund_4h"], panel["prem_4h"]
    dl_set = panel["delisted_set"]
    cost_taker, cost_maker = panel["cost_taker_map"], panel["cost_maker_map"]
    raw_feats, z_feats, _, el, f_ann_4h, vol_ratio_raw = pb.engineer_features(panel, fc)
    el_mat = el.values
    el_fund_mat = el_mat & np.isfinite(F.values) & np.isfinite(P.values)
    f_ann_mat = f_ann_4h.values
    vr_mat = vol_ratio_raw.values
    hist_cnt_mat = np.cumsum(np.isfinite(C.values).astype(int), axis=0)
    beta_mat = fc["pca3_beta"][:, :, 0]

    r4 = C.pct_change(fill_method=None).clip(-0.8, 2.0)
    alt_cols = [c for c in coins if c not in ("BTC", "ETH", "SOL")]
    ew_alt_4h = r4[alt_cols].where(el[alt_cols]).mean(axis=1).fillna(0.0)
    btc_daily = (1.0 + r4["BTC"].fillna(0.0)).resample("1D").prod() - 1.0
    ew_alt_daily = (1.0 + ew_alt_4h).resample("1D").prod() - 1.0
    p1b_4h = replicate_pillar_1b(C, O, F, V, cost_taker, start_ts="2025-01-01")
    p1b_daily = (1.0 + p1b_4h).resample("1D").prod() - 1.0

    fwd48, _, _, _ = pb.compute_targets(panel, fc, horizon_bars=12, skip_bars=0)
    y48 = fwd48.values

    print("="*120)
    print("1. FULL DECILE Q1..Q10 CURVES (48h Forward TotNetFund bps, cs-demeaned, FUNDING-PRESENT ONLY)")
    print("   " + " | ".join([f"Q{k+1:2d}  " for k in range(10)]))
    print("="*120)
    for fn in ["prem_4h", "fund_prem_div", "r_perp_12h", "r_perp_4h", "rv_14d", "skew_7d", "fund_4h_ann"]:
        xv = z_feats[fn].values
        qs = [[] for _ in range(10)]
        for t in range(360, len(grid) - 14, 12):
            m = el_fund_mat[t]
            x, y = xv[t, m], y48[t, m]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 25: continue
            xo, yo = x[ok], y[ok] * 1e4
            ranks = np.argsort(np.argsort(xo)) / len(xo)
            b = np.minimum(9, (ranks * 10).astype(int))
            for k in range(10):
                if (b == k).any(): qs[k].append(float(np.mean(yo[b == k])))
        vals = [f"{np.mean(q):+5.1f}" for q in qs]
        print(f"  {fn:15s}: " + " | ".join(vals))

    print("\n" + "="*120)
    print("2. BROAD (K=15, $33/leg) & TRIMMED-TAIL (SKIP OUTER 3 SQUEEZE TAILS) TESTS ON EXPANDED FUNDING PANEL")
    print("="*120)
    g_all = ["r_perp_4h", "r_perp_12h", "r_perp_24h", "r_perp_72h", "r_perp_7d", "r_perp_14d", "ou_s_30d", "ou_kap_30d", "factor_mom_7d",
             "fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "prem_4h", "fund_prem_div",
             "abn_vol_ratio", "gk_vol_ratio", "rv_14d", "skew_7d", "kurt_7d", "beta_btc_shift", "amihud_illiq"]
    g_no_rv = [f for f in g_all if f not in ("rv_14d", "amihud_illiq", "kurt_7d")]

    p_ridge_all, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_all, el), y48, el_fund_mat, grid, g_all,
                                             model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_lgbm_all, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_all, el), y48, el_fund_mat, grid, g_all,
                                            model_kind="lgbm", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_ridge_norv, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv, el), y48, el_fund_mat, grid, g_no_rv,
                                              model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_fpd = z_feats["fund_prem_div"].values
    p_prem = -z_feats["prem_4h"].values
    p_lv = -z_feats["rv_14d"].values
    def z0(fn):
        a = z_feats[fn].values
        return np.where(np.isfinite(a), a, 0.0)
    p_simp = 0.25 * (-z0("r_perp_12h") - z0("fund_4h_ann") - z0("rv_14d") - z0("skew_7d"))

    cfgs = [
        ("RIDGE_ALL_K6",         p_ridge_all,  6,  0, True,  "taker"),
        ("RIDGE_ALL_K15",        p_ridge_all,  15, 0, True,  "taker"),
        ("RIDGE_ALL_K12_trim3",  p_ridge_all,  12, 3, True,  "taker"),
        ("RIDGE_ALL_K15_maker",  p_ridge_all,  15, 0, True,  "maker"),
        ("RIDGE_ALL_K15_DN",     p_ridge_all,  15, 0, False, "taker"),
        ("LGBM_ALL_K15",         p_lgbm_all,   15, 0, True,  "taker"),
        ("RIDGE_NORV_K6",        p_ridge_norv, 6,  0, True,  "taker"),
        ("RIDGE_NORV_K15",       p_ridge_norv, 15, 0, True,  "taker"),
        ("RIDGE_NORV_K12_trim3", p_ridge_norv, 12, 3, True,  "taker"),
        ("RIDGE_NORV_K15_maker", p_ridge_norv, 15, 0, True,  "maker"),
        ("FPD_K15_DN",           p_fpd,        15, 0, False, "taker"),
        ("FPD_K12_trim3_DN",     p_fpd,        12, 3, False, "taker"),
        ("FPD_K15_maker",        p_fpd,        15, 0, False, "maker"),
        ("PREM_K15_DN",          p_prem,       15, 0, False, "taker"),
        ("PREM_K12_trim3_DN",    p_prem,       12, 3, False, "taker"),
        ("SIMPLE4F_K15_BN",      p_simp,       15, 0, True,  "taker"),
        ("SIMPLE4F_K15_DN",      p_simp,       15, 0, False, "taker"),
        ("SIMPLE4F_K15_maker",   p_simp,       15, 0, True,  "maker"),
        ("LOWVOL_K15_BN",        p_lv,         15, 0, True,  "taker"),
    ]
    rows = []
    for lbl, pm, ks, tr, bn, cmode in cfgs:
        cmap = cost_taker if cmode == "taker" else cost_maker
        w_df = build_broad_or_trimmed_weights(pm, el_fund_mat, f_ann_mat, vr_mat, hist_cnt_mat, beta_mat,
                                              coins, grid, k_side=ks, trim_outer=tr, reb_every=12, beta_neut=bn)
        sim = simulate_discrete_portfolio(w_df, O, C, F, cmap, dl_set, equity_init=1000.0, max_legs=32)
        sa = sim[sim.index >= "2025-01-01"]
        s25 = sim[(sim.index >= "2025-01-01") & (sim.index < "2026-01-01")]
        s26 = sim[sim.index >= "2026-01-01"]
        pa = perf_metrics(sa["ret"], name=lbl, n_trials=130, sr_trials_std=0.032, do_boot=True)
        p25 = perf_metrics(s25["ret"], do_boot=False)
        p26 = perf_metrics(s26["ret"], do_boot=False)
        reg = da.factor_reg_extended(pa["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        nd = max(1, pa["n_days"])
        gr = sa["gross_ret"].sum()*365/nd*100
        fn = sa["fund_ret"].sum()*365/nd*100
        cs = sa["cost_ret"].sum()*365/nd*100
        to = sa["turnover"].sum()/nd
        print(f"  {lbl:22s} | {pa['cagr']*100:+6.1f}% [{pa['cagr_lo']*100:+.0f},{pa['cagr_hi']*100:+.0f}] SR {pa['sr']:+5.2f} DSR {pa['dsr']:.2f} DD {pa['maxdd']*100:5.1f}% | "
              f"25:{p25['cagr']*100:+5.0f}% 26:{p26['cagr']*100:+5.0f}% | Gr{gr:+5.0f} Fn{fn:+5.1f} Cs{-cs:+5.1f} | "
              f"a={reg['alpha_ann']*100:+5.0f}%(t={reg['alpha_t']:+.2f}) cBMA{reg['corr_bma']:+.2f} cP1B{reg['corr_p1b']:+.2f} TO{to:.2f}")
        rows.append({"label": lbl, "cagr": pa["cagr"], "sr": pa["sr"], "dsr": pa["dsr"], "dd": pa["maxdd"], "cagr_25": p25["cagr"], "cagr_26": p26["cagr"], "alpha_ann": reg["alpha_ann"], "alpha_t": reg["alpha_t"], "corr_bma": reg["corr_bma"], "corr_p1b": reg["corr_p1b"]})
    pd.DataFrame(rows).to_csv(f"{DATA_DIR}/final_verification.csv", index=False)

    print("\n" + "="*120)
    print("3. FULL 214-COIN UNIVERSE CHECK (EXPANDED FUNDING) — K=6 vs K=15, DOLLAR-NEUT vs BETA-NEUT")
    print("="*120)
    p_ra_full, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_all, el), y48, el_mat, grid, g_all,
                                           model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_rn_full, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv, el), y48, el_mat, grid, g_no_rv,
                                           model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    for lbl, pm, ks, tr, bn in [
        ("FULL_RIDGE_ALL_K6_DN",   p_ra_full, 6,  0, False),
        ("FULL_RIDGE_ALL_K6_BN",   p_ra_full, 6,  0, True),
        ("FULL_RIDGE_ALL_K15_DN",  p_ra_full, 15, 0, False),
        ("FULL_RIDGE_ALL_K15_BN",  p_ra_full, 15, 0, True),
        ("FULL_RIDGE_ALL_K12_t3",  p_ra_full, 12, 3, True),
        ("FULL_RIDGE_NORV_K6_BN",  p_rn_full, 6,  0, True),
        ("FULL_RIDGE_NORV_K15_BN", p_rn_full, 15, 0, True),
        ("FULL_LOWVOL_K15_BN",     p_lv,      15, 0, True),
    ]:
        w_df = build_broad_or_trimmed_weights(pm, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, beta_mat,
                                              coins, grid, k_side=ks, trim_outer=tr, reb_every=12, beta_neut=bn)
        sim = simulate_discrete_portfolio(w_df, O, C, F, cost_taker, dl_set, equity_init=1000.0, max_legs=32)
        sa = sim[sim.index >= "2025-01-01"]
        s25 = sim[(sim.index >= "2025-01-01") & (sim.index < "2026-01-01")]
        s26 = sim[sim.index >= "2026-01-01"]
        pa = perf_metrics(sa["ret"], name=lbl, n_trials=130, sr_trials_std=0.032, do_boot=True)
        p25 = perf_metrics(s25["ret"], do_boot=False)
        p26 = perf_metrics(s26["ret"], do_boot=False)
        reg = da.factor_reg_extended(pa["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        print(f"  {lbl:24s} | {pa['cagr']*100:+6.1f}% [{pa['cagr_lo']*100:+.0f},{pa['cagr_hi']*100:+.0f}] SR {pa['sr']:+5.2f} DSR {pa['dsr']:.2f} DD {pa['maxdd']*100:5.1f}% | "
              f"25:{p25['cagr']*100:+5.0f}% 26:{p26['cagr']*100:+5.0f}% | "
              f"a={reg['alpha_ann']*100:+5.0f}%(t={reg['alpha_t']:+.2f}) cBMA{reg['corr_bma']:+.2f} cP1B{reg['corr_p1b']:+.2f} R2={reg['r2']:.2f}")

    print("\nFINAL COVERAGE SUMMARY:")
    print(f"  Grid: {grid[0].strftime('%Y-%m-%d')} -> {grid[-1].strftime('%Y-%m-%d')} ({len(grid)} 4h bars)")
    print(f"  Total native HL crypto perps: {len(coins)} (active={len(coins)-len(dl_set)}, delisted={len(dl_set)})")
    print(f"  Funding >=500 4h bars: {sum(1 for v in panel['fund_counts'].values() if v>=500)}")
    print(f"  Funding >=2000 4h bars: {sum(1 for v in panel['fund_counts'].values() if v>=2000)}")
    print(f"  Funding >=3500 4h bars: {sum(1 for v in panel['fund_counts'].values() if v>=3500)}")

if __name__ == "__main__":
    main()
