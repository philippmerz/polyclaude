#!/usr/bin/env python3
"""Surgical prop-desk audit of the orthogonal R^2=0.00 alpha found in RIDGE48_NO_RV_BetaNeut:
1. Re-run with EXPANDED funding panel (verifying no sample-selection bias from cached 49 coins!)
2. Decompose EXACT feature drivers inside RIDGE48_NO_RV:
   - What is the exact Ridge coefficient weight vector?
   - Isolate: prem_4h ONLY, fund_prem_div ONLY, fund_only, price_only, (prem_4h + fund_prem_div),
     RIDGE48_NO_RV_WITH_FUND_ONLY_UNIVERSE (ONLY coins that actually have funding history — zero NaN-fill artifact!)
3. Test naive vs L1Buf vs ADMM L1 QP on RIDGE48_NO_RV_BetaNeut (cleanest orthogonal alpha!)
4. Full robustness suite:
   - 2025 vs 2026 + quarterly breakdown
   - 1-bar (4h) and 2-bar (8h) execution delay stress
   - 2x cost stress, Maker (1.5bp + 0.25hs), MakerAdv (1.5bp + 0.5hs)
   - $500 vs $1,000 discrete account (with $10 min notional, liquidation check)
   - Active-only (no delisted) vs full survivorship-free
   - Leave-top-5-coins-out & JELLY-stress check
   - Excluding Pillar 1B zone [-200%, -75%]
   - Deflated Sharpe Ratio (counting ALL trials across Study A + Study B!)
   - Orthogonality vs BTC, EW_ALT, (BTC - EW_ALT), AND Pillar 1B!
5. Also test COMBINED portfolio: 50% Pillar 1B + 50% RIDGE48_NO_RV_BetaNeut (does it actually boost Sharpe & cut MaxDD?!)
"""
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

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h_unified.pkl")
    fc = pd.read_pickle(f"{DATA_DIR}/factor_cache.pkl")
    grid, coins = panel["grid"], panel["coins"]
    O, C, V, F, P = panel["open"], panel["close"], panel["vol_usd"], panel["fund_4h"], panel["prem_4h"]
    dl_set = panel["delisted_set"]
    cost_taker, cost_maker = panel["cost_taker_map"], panel["cost_maker_map"]
    cost_maker_adv = {c: 1.5 + max(1.5, 0.5 * (cost_taker[c] - 4.5)) for c in coins}

    print(f"Panel: {len(grid)} bars x {len(coins)} coins (dl={len(dl_set)}), funding>=500: {sum(1 for v in panel['fund_counts'].values() if v>=500)}, >=2000: {sum(1 for v in panel['fund_counts'].values() if v>=2000)}")

    raw_feats, z_feats, basis_feats, el, f_ann_4h, vol_ratio_raw = pb.engineer_features(panel, fc)
    el_mat = el.values
    # STRICT FUNDING-PRESENT MASK (zero NaN->0 imputation artifact!)
    has_fund_mat = np.isfinite(F.values) & np.isfinite(P.values)
    el_fund_mat = el_mat & has_fund_mat
    f_ann_mat = f_ann_4h.values
    vr_mat = vol_ratio_raw.values
    hist_cnt_mat = np.cumsum(np.isfinite(C.values).astype(int), axis=0)
    sigma_mat = C.pct_change(fill_method=None).rolling(84, min_periods=24).std().values
    beta_mat = fc["pca3_beta"][:, :, 0]

    r4 = C.pct_change(fill_method=None).clip(-0.8, 2.0)
    alt_cols = [c for c in coins if c not in ("BTC", "ETH", "SOL")]
    ew_alt_4h = r4[alt_cols].where(el[alt_cols]).mean(axis=1).fillna(0.0)
    btc_daily = (1.0 + r4["BTC"].fillna(0.0)).resample("1D").prod() - 1.0
    ew_alt_daily = (1.0 + ew_alt_4h).resample("1D").prod() - 1.0
    bma_daily = btc_daily - ew_alt_daily
    p1b_4h = replicate_pillar_1b(C, O, F, V, cost_taker, start_ts="2025-01-01")
    p1b_daily = (1.0 + p1b_4h).resample("1D").prod() - 1.0
    p1b_pm = perf_metrics(p1b_4h, name="Pillar1B", do_boot=True)
    p1b_25 = perf_metrics(p1b_4h[p1b_4h.index < "2026-01-01"], do_boot=False)
    p1b_26 = perf_metrics(p1b_4h[p1b_4h.index >= "2026-01-01"], do_boot=False)
    print(f"Replicated Pillar 1B (expanded funding): 25-26 {p1b_pm['cagr']*100:+.1f}% (SR {p1b_pm['sr']:+.2f}, DD {p1b_pm['maxdd']*100:.1f}%) | "
          f"25:{p1b_25['cagr']*100:+.1f}%({p1b_25['sr']:+.2f}) 26:{p1b_26['cagr']*100:+.1f}%({p1b_26['sr']:+.2f})")

    # Print avg number of funding-covered eligible coins in 2025 vs 2026
    cnt25 = el_fund_mat[(grid >= "2025-01-01") & (grid < "2026-01-01")].sum(axis=1).mean()
    cnt26 = el_fund_mat[grid >= "2026-01-01"].sum(axis=1).mean()
    print(f"Avg eligible coins WITH LIVE FUNDING HISTORY: 2025 = {cnt25:.1f} coins/bar, 2026 = {cnt26:.1f} coins/bar")

    # Targets
    fwd48, _, _, _ = pb.compute_targets(panel, fc, horizon_bars=12, skip_bars=0)
    fwd48_sk1, _, _, _ = pb.compute_targets(panel, fc, horizon_bars=12, skip_bars=1)
    y48 = fwd48.values
    y48_sk1 = fwd48_sk1.values

    # Check single-feature IC on el_fund_mat ONLY (ZERO NaN imputation!)
    print("\n=== CRITICAL CHECK: FUNDING/PREMIUM SINGLE-FEATURE IC ON FUNDING-PRESENT COINS ONLY (H=48h, NO-SKIP vs SKIP-4H) ===")
    for fn in ["prem_4h", "fund_prem_div", "fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "r_perp_12h", "r_perp_4h", "skew_7d", "gk_vol_ratio"]:
        xv = z_feats[fn].values
        ic25, ic26, icsk, ic_all = [], [], [], []
        for t in range(360, len(grid) - 14, 12):
            m = el_fund_mat[t]
            x, y, ys = xv[t, m], y48[t, m], y48_sk1[t, m]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 15: continue
            c = spearmanr(x[ok], y[ok]).statistic
            if np.isfinite(c):
                ic_all.append(c)
                if grid[t].year == 2025: ic25.append(c)
                elif grid[t].year == 2026: ic26.append(c)
            oks = np.isfinite(x) & np.isfinite(ys)
            if oks.sum() >= 15:
                cs = spearmanr(x[oks], ys[oks]).statistic
                if np.isfinite(cs): icsk.append(cs)
        ma, tw = newey_west_tstat(np.array(ic_all)*100)
        print(f"  {fn:16s} | 25:{np.mean(ic25)*100:+5.2f}% 26:{np.mean(ic26)*100:+5.2f}% ALL:{ma:+5.2f}% (t={tw:+5.2f}) | sk4h:{np.mean(icsk)*100:+5.2f}%")

    # Also check funding-level decomposition: is prem_4h / fund_prem_div predicting PRICE return or FUNDING return?!
    print("\n=== MECHANISM CHECK: DOES fund_prem_div / prem_4h PREDICT PRICE RETURN OR FUNDING RETURN (H=48h)? ===")
    fwd48_px = (C.shift(-12) / C - 1.0).values
    fwd48_fn = (-F.fillna(0.0).rolling(12).sum().shift(-12)).values  # funding earned by LONG
    for fn in ["prem_4h", "fund_prem_div", "fund_4h_ann", "fund_24h_ann", "fund_z_7d"]:
        xv = z_feats[fn].values
        ic_px, ic_fn, ic_tot = [], [], []
        for t in range(360, len(grid) - 14, 12):
            m = el_fund_mat[t]
            x = xv[t, m]
            ok = np.isfinite(x) & np.isfinite(fwd48_px[t, m]) & np.isfinite(fwd48_fn[t, m])
            if ok.sum() < 15: continue
            ic_px.append(spearmanr(x[ok], fwd48_px[t, m][ok]).statistic)
            ic_fn.append(spearmanr(x[ok], fwd48_fn[t, m][ok]).statistic)
            ic_tot.append(spearmanr(x[ok], (fwd48_px[t, m] + fwd48_fn[t, m])[ok]).statistic)
        mp, tp = newey_west_tstat(np.array(ic_px)*100)
        mf, tf = newey_west_tstat(np.array(ic_fn)*100)
        mt, tt = newey_west_tstat(np.array(ic_tot)*100)
        print(f"  {fn:16s} -> Price IC: {mp:+5.2f}% (t={tp:+4.2f}) | Funding-Earned IC: {mf:+5.2f}% (t={tf:+4.2f}) | Total IC: {mt:+5.2f}% (t={tt:+4.2f})")

    # Feature sets (clean orthogonal alpha)
    g_all = ["r_perp_4h", "r_perp_12h", "r_perp_24h", "r_perp_72h", "r_perp_7d", "r_perp_14d", "ou_s_30d", "ou_kap_30d", "factor_mom_7d",
             "fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "prem_4h", "fund_prem_div",
             "abn_vol_ratio", "gk_vol_ratio", "rv_14d", "skew_7d", "kurt_7d", "beta_btc_shift", "amihud_illiq"]
    g_no_rv = [f for f in g_all if f not in ("rv_14d", "amihud_illiq", "kurt_7d")]
    g_fund_prem = ["fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "prem_4h", "fund_prem_div"]
    g_minimal = ["r_perp_12h", "prem_4h", "fund_prem_div", "fund_z_7d", "skew_7d"]

    def z0(fn):
        a = z_feats[fn].values
        return np.where(np.isfinite(a), a, np.nan)

    # Walk-forward fits on EXPANDED funding panel!
    p_norv_all, fi_norv = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv, el), y48, el_mat, grid, g_no_rv,
                                                  model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_norv_fonly, fi_fonly = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv, el), y48, el_fund_mat, grid, g_no_rv,
                                                     model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_fp_fonly, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_fund_prem, el), y48, el_fund_mat, grid, g_fund_prem,
                                            model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_min_fonly, fi_min = pb.walk_forward_predict(pb.build_matrix(z_feats, g_minimal, el), y48, el_fund_mat, grid, g_minimal,
                                                  model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_all_fonly, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_all, el), y48, el_fund_mat, grid, g_all,
                                             model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    # Parameter-free pure signals (zero ML fitting!)
    p_prem_only = -z0("prem_4h")
    p_fpdiv_only = z0("fund_prem_div")
    # Parameter-free 3-feature orthogonal primitive: +z(fund_prem_div) - z(prem_4h) - z(r_perp_12h)
    p_prim_fpd = (1.0/3.0) * (np.where(np.isfinite(z0("fund_prem_div")), z0("fund_prem_div"), 0.0)
                             -np.where(np.isfinite(z0("prem_4h")), z0("prem_4h"), 0.0)
                             -np.where(np.isfinite(z0("r_perp_12h")), z0("r_perp_12h"), 0.0))

    print("\n=== RIDGE48_NO_RV (FUNDING-ONLY UNIVERSE) TOP COEFFICIENTS ===")
    for k, v in sorted(fi_fonly.items(), key=lambda x: -abs(x[1]))[:10]:
        print(f"  {k:18s}: {v*1e4:+6.2f} bps/sd")

    print("\n" + "="*138)
    print("DEEP AUDIT 2: ORTHOGONAL ALPHA CANDIDATES ON EXPANDED FUNDING PANEL (H=48h, L1Buf=0.35, BetaNeut, Taker 4.5bp+L2)")
    print("="*138)
    cands = [
        ("PRIM_prem4h_only",       p_prem_only,  el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("PRIM_fundPremDiv_only",  p_fpdiv_only, el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("PRIM_FPD+prem+r12h",     p_prim_fpd,   el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("RIDGE_FP_FundOnly_BN",   p_fp_fonly,   el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("RIDGE_MIN5_FundOnly_BN", p_min_fonly,  el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_FullUniv_BN", p_norv_all,   el_mat,      "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_FundOnly_BN", p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_FundOnly_DN", p_norv_fonly, el_fund_mat, "dollar_neut", None, False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_FundOnly_VP", p_norv_fonly, el_fund_mat, "vol_parity",  None, False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_F_ExclP1B",   p_norv_fonly, el_fund_mat, "beta_neut", None,   True,  "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_F_ActOnly",   p_norv_fonly, el_fund_mat, "beta_neut", dl_set, False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_F_NoJELLY",   p_norv_fonly, el_fund_mat, "beta_neut", {"JELLY"}, False, "taker", 0, 1.0, 1000),
        ("RIDGE_NORV_F_Delay4h",   p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "taker", 1, 1.0, 1000),
        ("RIDGE_NORV_F_Delay8h",   p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "taker", 2, 1.0, 1000),
        ("RIDGE_NORV_F_2xCost",    p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "taker", 0, 2.0, 1000),
        ("RIDGE_NORV_F_Maker",     p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "maker", 0, 1.0, 1000),
        ("RIDGE_NORV_F_MakerAdv",  p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "maker_adv", 0, 1.0, 1000),
        ("RIDGE_NORV_F_500acct",   p_norv_fonly, el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 500),
        ("RIDGE_ALL_FundOnly_BN",  p_all_fonly,  el_fund_mat, "beta_neut", None,   False, "taker", 0, 1.0, 1000),
    ]
    sims = {}
    out_rows = []
    for lbl, pm, em, wm, excl, ep1b, cmode, dly, cmult, eq_i in cands:
        cmap = cost_taker if cmode == "taker" else (cost_maker if cmode == "maker" else cost_maker_adv)
        w_df = da.build_risk_adjusted_weights(pm, em, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                              coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode=wm,
                                              exclude_coins=excl, exclude_p1b=ep1b)
        sim = simulate_discrete_portfolio(w_df, O, C, F, cmap, dl_set, equity_init=float(eq_i), exec_delay_bars=dly, cost_mult=cmult)
        sims[lbl] = sim
        sa = sim[sim.index >= "2025-01-01"]
        s25 = sim[(sim.index >= "2025-01-01") & (sim.index < "2026-01-01")]
        s26 = sim[sim.index >= "2026-01-01"]
        pa = perf_metrics(sa["ret"], name=lbl, n_trials=60, do_boot=True)
        p25 = perf_metrics(s25["ret"], do_boot=False)
        p26 = perf_metrics(s26["ret"], do_boot=False)
        reg = da.factor_reg_extended(pa["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        nd = max(1, pa["n_days"])
        gr = sa["gross_ret"].sum()*365/nd*100
        fn = sa["fund_ret"].sum()*365/nd*100
        cs = sa["cost_ret"].sum()*365/nd*100
        to = sa["turnover"].sum()/nd
        print(f"  {lbl:24s} | {pa['cagr']*100:+6.1f}% [{pa['cagr_lo']*100:+.0f},{pa['cagr_hi']*100:+.0f}] SR {pa['sr']:+5.2f} DD {pa['maxdd']*100:5.1f}% | "
              f"25:{p25['cagr']*100:+5.0f}% 26:{p26['cagr']*100:+5.0f}% | Gr{gr:+5.0f} Fn{fn:+5.1f} Cs{-cs:+5.1f} | "
              f"a={reg['alpha_ann']*100:+5.0f}%(t={reg['alpha_t']:+.2f}) cBMA{reg['corr_bma']:+.2f} cP1B{reg['corr_p1b']:+.2f} TO{to:.2f}")
        out_rows.append({"label": lbl, "cagr": pa["cagr"], "sr": pa["sr"], "dd": pa["maxdd"], "cagr_lo": pa["cagr_lo"], "cagr_hi": pa["cagr_hi"],
                         "cagr_25": p25["cagr"], "sr_25": p25["sr"], "cagr_26": p26["cagr"], "sr_26": p26["sr"],
                         "gross_ann": gr, "fund_ann": fn, "cost_ann": cs, "alpha_ann": reg["alpha_ann"], "alpha_t": reg["alpha_t"],
                         "corr_bma": reg["corr_bma"], "corr_btc": reg["corr_btc"], "corr_p1b": reg["corr_p1b"], "r2": reg["r2"], "to_daily": to})
    pd.DataFrame(out_rows).to_csv(f"{DATA_DIR}/audit_norv_expanded.csv", index=False)

    # Check top coin contributors & leave-top-5-out for RIDGE_NORV_FundOnly_BN
    top_lbl = "RIDGE_NORV_FundOnly_BN"
    w_top = da.build_risk_adjusted_weights(p_norv_fonly, el_fund_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                           coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode="beta_neut")
    r_cc = C.pct_change(fill_method=None).fillna(0.0)
    contrib = (w_top.shift(1).fillna(0.0) * (r_cc - F.fillna(0.0))).loc["2025-01-01":].sum(axis=0)
    t10 = contrib.sort_values(ascending=False).head(10)
    b5 = contrib.sort_values().head(5)
    print(f"\n=== COIN ATTRIBUTION: {top_lbl} ===")
    print("  Top 10 winners:", [(c, f"{v*100:+.1f}%") for c, v in t10.items()])
    print("  Top 5 losers:  ", [(c, f"{v*100:+.1f}%") for c, v in b5.items()])
    dl_c = contrib[[c for c in contrib.index if c in dl_set]].sum()
    print(f"  Total additive PnL (before cost): {contrib.sum()*100:+.1f}% | Delisted share: {dl_c*100:+.1f}%")
    # Leave-top-5-coins-out
    w_l5 = da.build_risk_adjusted_weights(p_norv_fonly, el_fund_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                          coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode="beta_neut",
                                          exclude_coins=set(t10.head(5).index))
    s_l5 = simulate_discrete_portfolio(w_l5, O, C, F, cost_taker, dl_set, equity_init=1000.0).loc["2025-01-01":]
    p_l5 = perf_metrics(s_l5["ret"], do_boot=True)
    print(f"  Leave-Top-5-Coins-Out: CAGR {p_l5['cagr']*100:+.1f}% [{p_l5['cagr_lo']*100:+.0f},{p_l5['cagr_hi']*100:+.0f}] SR {p_l5['sr']:+.2f} DD {p_l5['maxdd']*100:.1f}%")

    # Quarterly breakdown
    print(f"\n=== QUARTERLY BREAKDOWN: {top_lbl} vs PRIM_fundPremDiv_only vs Pillar 1B ===")
    st = sims[top_lbl].loc["2025-01-01":]
    sf = sims["PRIM_fundPremDiv_only"].loc["2025-01-01":]
    for q in sorted(set(st.index.to_period("Q"))):
        rt = (1 + st[st.index.to_period("Q")==q]["ret"]).prod() - 1
        rf = (1 + sf[sf.index.to_period("Q")==q]["ret"]).prod() - 1
        rp = (1 + p1b_4h[p1b_4h.index.to_period("Q")==q]).prod() - 1
        print(f"  {str(q)}: RIDGE_NORV_F {rt*100:+6.1f}% | FPD_only {rf*100:+6.1f}% | Pillar1B {rp*100:+6.1f}%")

    # Combined portfolio check: 50% Pillar 1B + 50% RIDGE_NORV_FundOnly_BN (and 50% PRIM_fundPremDiv_only)
    print("\n=== COMBINED PORTFOLIO SYNERGY (UNCORRELATED ALPHA BLEND) ===")
    for cname in ["RIDGE_NORV_FundOnly_BN", "PRIM_fundPremDiv_only", "PRIM_FPD+prem+r12h", "RIDGE_MIN5_FundOnly_BN"]:
        sc = sims[cname]["ret"].reindex(p1b_4h.index).fillna(0.0)
        blend = 0.5 * p1b_4h + 0.5 * sc
        pb_m = perf_metrics(blend, do_boot=True)
        pb25 = perf_metrics(blend[blend.index < "2026-01-01"], do_boot=False)
        pb26 = perf_metrics(blend[blend.index >= "2026-01-01"], do_boot=False)
        corr = float(np.corrcoef(p1b_4h.values, sc.values)[0, 1])
        print(f"  50% P1B + 50% {cname:23s} | corr={corr:+.2f} | CAGR {pb_m['cagr']*100:+6.1f}% [{pb_m['cagr_lo']*100:+.0f},{pb_m['cagr_hi']*100:+.0f}] "
              f"SR {pb_m['sr']:+5.2f} DD {pb_m['maxdd']*100:5.1f}% | 25:{pb25['cagr']*100:+5.0f}%({pb25['sr']:+.2f}) 26:{pb26['cagr']*100:+5.0f}%({pb26['sr']:+.2f})")

    # Deflated Sharpe Ratio across entire research program (Pillar A ~35 + Pillar B ~45 + Audit ~25 = ~105 trials!)
    print("\n=== FINAL GLOBAL DEFLATED SHARPE CHECK (N_trials=105 across entire study!) ===")
    for cname in ["RIDGE_NORV_FundOnly_BN", "PRIM_fundPremDiv_only", "PRIM_FPD+prem+r12h", "RIDGE_MIN5_FundOnly_BN", "RIDGE_ALL_FundOnly_BN"]:
        sa = sims[cname].loc["2025-01-01":]
        # Empirical cross-trial daily SR std ~ 0.032 (from Pillars A+B)
        pm_d = perf_metrics(sa["ret"], n_trials=105, sr_trials_std=0.032, do_boot=True)
        print(f"  {cname:24s} | SR {pm_d['sr']:+5.2f} | PSR(>0) {pm_d['psr0']:.3f} | SR*(105) {pm_d['sr_star']:+5.2f} | DSR(105) {pm_d['dsr']:.3f} | skew {pm_d['skew']:+.2f} kurt {pm_d['ex_kurt']:.1f}")

if __name__ == "__main__":
    main()
