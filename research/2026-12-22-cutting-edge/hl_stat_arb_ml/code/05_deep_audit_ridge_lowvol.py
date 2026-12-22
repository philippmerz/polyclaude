#!/usr/bin/env python3
"""Deep prop-desk audit of Pillar B's apparent winners (RIDGE_H48h, L1QP, rv_14d):
1. Is LONG LOW-VOL / SHORT HIGH-VOL actually just disguised SHORT-ALT-BETA / SHORT-MEME-VOL?
   -> Test: (a) dollar-neutral vs VOL-PARITY (w/sigma) vs BETA-NEUTRAL (sum w*beta_BTC=0)
   -> Test: (b) regressed against BTC, EW_ALT, AND (BTC - EW_ALT) dominance factor!
   -> Test: (c) excluding BTC/ETH/SOL/BNB/TRX (alts-only)
   -> Test: (d) excluding delisted coins (active-only survivorship check!) — did delisted shitcoins bleeding to 0 inflate short-vol?!
   -> Test: (e) leave-top-5-coins-out!
2. Separate the signal into:
   - Pure -rv_14d (low-vol / BAB-like anomaly)
   - RIDGE_ALL_NO_RV (all features EXCEPT rv_14d and amihud_illiq)
   - RIDGE_H48h full (dollar-neutral vs vol-parity vs beta-neutral)
   - RIDGE_H48h + L1Buf vs Naive vs ADMM L1 QP (fixing concentration cap!)
3. Full stress suite on the TRUE surviving candidate(s): 2025 vs 2026, Maker vs MakerAdv vs Taker,
   1-bar delay (4h), 2x cost, $500 vs $1,000, quarterly breakdown, DSR, block bootstrap CI,
   orthogonality vs Pillar 1B & BTC & (BTC - EW_ALT)!
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quant_utils import (
    BARS_PER_YEAR_4H, perf_metrics, simulate_discrete_portfolio,
    replicate_pillar_1b, orthogonality_regression, newey_west_tstat
)
# Import feature & WF helpers from 04_pillar_b_ml_gp
import importlib.util
spec = importlib.util.spec_from_file_location("pb", os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_pillar_b_ml_gp.py"))
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"

def build_risk_adjusted_weights(pred_mat, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                coins, grid, top_k=6, keep_frac=0.35, reb_every=12, gross_cap=1.0, max_w=0.15,
                                weight_mode="dollar_neut", exclude_coins=None, exclude_p1b=False,
                                start_ts="2025-01-01"):
    """Compare dollar-neutral vs vol-parity (1/sigma) vs exact beta-neutral (sum w*beta_BTC = 0)."""
    T, N = pred_mat.shape
    W = np.zeros((T, N), dtype=np.float64)
    start_bar = int(np.searchsorted(grid, pd.Timestamp(start_ts, tz="UTC")))
    excl = np.zeros(N, dtype=bool)
    if exclude_coins:
        for i, c in enumerate(coins):
            if c in exclude_coins: excl[i] = True
    w_prev = np.zeros(N, dtype=np.float64)

    for t in range(start_bar, T):
        if (t - start_bar) % reb_every != 0:
            W[t] = w_prev
            continue
        p = pred_mat[t]
        ok = el_mat[t] & (~excl) & np.isfinite(p) & (hist_cnt_mat[t] >= 180)
        ok &= np.isfinite(sigma_mat[t]) & (sigma_mat[t] > 1e-4)
        vr = vr_mat[t]
        ok &= np.isfinite(vr) & (vr <= 5.0)
        fa = f_ann_mat[t]
        ok &= ~(np.isfinite(fa) & ((fa < -2.50) | (fa > 2.50)))
        if exclude_p1b:
            ok &= ~(np.isfinite(fa) & (fa >= -2.00) & (fa <= -0.75))

        idx_ok = np.where(ok)[0]
        if len(idx_ok) < 2 * top_k:
            W[t] = w_prev
            continue

        po = p[idx_ok]
        ord_i = np.argsort(po)
        ranks = np.empty(len(idx_ok))
        ranks[ord_i] = np.linspace(0.0, 1.0, len(idx_ok))
        rank_map = {int(idx_ok[i]): float(ranks[i]) for i in range(len(idx_ok))}

        keep_L, keep_S = [], []
        for j in np.where(w_prev > 1e-5)[0]:
            if j in rank_map and rank_map[j] >= (1.0 - keep_frac): keep_L.append(int(j))
        for j in np.where(w_prev < -1e-5)[0]:
            if j in rank_map and rank_map[j] <= keep_frac: keep_S.append(int(j))
        keep_L = sorted(keep_L, key=lambda j: -p[j])[:top_k]
        keep_S = sorted(keep_S, key=lambda j: p[j])[:top_k]
        for j in idx_ok[ord_i[::-1]]:
            if len(keep_L) >= top_k: break
            if int(j) not in keep_L and int(j) not in keep_S: keep_L.append(int(j))
        for j in idx_ok[ord_i]:
            if len(keep_S) >= top_k: break
            if int(j) not in keep_S and int(j) not in keep_L: keep_S.append(int(j))

        w_new = np.zeros(N, dtype=np.float64)
        if not (keep_L and keep_S):
            w_prev = w_new; W[t] = w_prev; continue

        if weight_mode == "dollar_neut":
            w_new[keep_L] = +min(max_w, (gross_cap / 2.0) / len(keep_L))
            w_new[keep_S] = -min(max_w, (gross_cap / 2.0) / len(keep_S))
        elif weight_mode == "vol_parity":
            # Inverse volatility weighting within EACH side, AND balance total VOL across long vs short side!
            inv_L = 1.0 / np.maximum(sigma_mat[t, keep_L], 1e-3)
            inv_S = 1.0 / np.maximum(sigma_mat[t, keep_S], 1e-3)
            wL = inv_L / inv_L.sum()
            wS = inv_S / inv_S.sum()
            # Balance side dollar risk: sum(wL * sigL) == sum(wS * sigS)
            # With sum(wL)=1 -> risk_L = 1 / mean_h(sigL) = len(L) / inv_L.sum()
            vol_L = float(np.sum(wL * sigma_mat[t, keep_L]))
            vol_S = float(np.sum(wS * sigma_mat[t, keep_S]))
            scale_L = 1.0 / max(vol_L, 1e-4)
            scale_S = 1.0 / max(vol_S, 1e-4)
            tot_scale = scale_L + scale_S
            w_new[keep_L] = +(scale_L / tot_scale) * gross_cap * wL
            w_new[keep_S] = -(scale_S / tot_scale) * gross_cap * wS
            # Enforce max_w & gross_cap
            w_new = np.clip(w_new, -max_w, max_w)
            gs = np.abs(w_new).sum()
            if gs > gross_cap: w_new *= gross_cap / gs
        elif weight_mode == "beta_neut":
            # Start with vol-parity, then scale short side so sum(w * beta_BTC) = 0 (keep positive net? No, exact 0 beta!)
            inv_L = 1.0 / np.maximum(sigma_mat[t, keep_L], 1e-3)
            inv_S = 1.0 / np.maximum(sigma_mat[t, keep_S], 1e-3)
            wL = inv_L / inv_L.sum()
            wS = inv_S / inv_S.sum()
            bL = max(0.15, float(np.sum(wL * np.maximum(beta_mat[t, keep_L], 0.1))))
            bS = max(0.15, float(np.sum(wS * np.maximum(beta_mat[t, keep_S], 0.1))))
            # dollar_L * bL = dollar_S * bS and dollar_L + dollar_S = gross_cap
            dL = gross_cap * (bS / (bL + bS))
            dS = gross_cap * (bL / (bL + bS))
            w_new[keep_L] = +dL * wL
            w_new[keep_S] = -dS * wS
            w_new = np.clip(w_new, -max_w, max_w)
            gs = np.abs(w_new).sum()
            if gs > gross_cap: w_new *= gross_cap / gs
        elif weight_mode == "dollar_plus_btc_beta":
            # Classic Betting-Against-Beta (BAB): leverage-match low-beta longs vs high-beta shorts, gross <= 1.0!
            # Use equal-weight within sides, scale sides to zero beta_BTC!
            bL = max(0.15, float(np.mean(np.maximum(beta_mat[t, keep_L], 0.1))))
            bS = max(0.15, float(np.mean(np.maximum(beta_mat[t, keep_S], 0.1))))
            dL = gross_cap * (bS / (bL + bS))
            dS = gross_cap * (bL / (bL + bS))
            w_new[keep_L] = +dL / len(keep_L)
            w_new[keep_S] = -dS / len(keep_S)
            w_new = np.clip(w_new, -max_w, max_w)
        else:
            raise ValueError(weight_mode)
        w_prev = w_new
        W[t] = w_prev
    return pd.DataFrame(W, index=grid, columns=coins)

def factor_reg_extended(strat_daily, btc_daily, ew_alt_daily, p1b_daily):
    df = pd.concat([
        strat_daily.rename("strat"),
        btc_daily.rename("btc"),
        (btc_daily - ew_alt_daily).rename("btc_minus_alt"),
        p1b_daily.rename("p1b")
    ], axis=1).dropna()
    y = df["strat"].values
    X = np.column_stack([np.ones(len(df)), df["btc"].values, df["btc_minus_alt"].values, df["p1b"].values])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    lags = int(np.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    XtX_inv = np.linalg.inv(X.T @ X)
    sc = X * resid[:, None]
    S = sc.T @ sc
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1.0)
        G = sc[lag:].T @ sc[:-lag]
        S += w * (G + G.T)
    se = np.sqrt(np.maximum(np.diag(XtX_inv @ S @ XtX_inv), 1e-18))
    t = beta / se
    r2 = 1.0 - np.var(resid) / max(np.var(y), 1e-18)
    return {
        "alpha_ann": beta[0]*365, "alpha_t": t[0],
        "b_btc": beta[1], "b_bma": beta[2], "t_bma": t[2], "b_p1b": beta[3],
        "r2": r2, "corr_bma": float(np.corrcoef(df["strat"], df["btc_minus_alt"])[0,1]),
        "corr_btc": float(np.corrcoef(df["strat"], df["btc"])[0,1]),
        "corr_p1b": float(np.corrcoef(df["strat"], df["p1b"])[0,1]),
    }

def main():
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h_unified.pkl")
    fc = pd.read_pickle(f"{DATA_DIR}/factor_cache.pkl")
    grid, coins = panel["grid"], panel["coins"]
    O, C, V, F = panel["open"], panel["close"], panel["vol_usd"], panel["fund_4h"]
    dl_set = panel["delisted_set"]
    cost_taker, cost_maker = panel["cost_taker_map"], panel["cost_maker_map"]
    cost_maker_adv = {c: 1.5 + max(1.5, 0.5 * (cost_taker[c] - 4.5)) for c in coins}

    raw_feats, z_feats, _, el, f_ann_4h, vol_ratio_raw = pb.engineer_features(panel, fc)
    el_mat = el.values
    f_ann_mat = f_ann_4h.values
    vr_mat = vol_ratio_raw.values
    hist_cnt_mat = np.cumsum(np.isfinite(C.values).astype(int), axis=0)
    sigma_mat = C.pct_change(fill_method=None).rolling(84, min_periods=24).std().values
    beta_mat = fc["pca3_beta"][:, :, 0]  # PC1 market beta (BTC-like)

    # Benchmarks: BTC, EW_ALT (strictly eligible coins!), BTC-EW_ALT (BTC dominance / anti-alt-beta!), Pillar 1B
    r4 = C.pct_change(fill_method=None).clip(-0.8, 2.0)
    alt_cols = [c for c in coins if c not in ("BTC", "ETH", "SOL")]
    ew_alt_4h = r4[alt_cols].where(el[alt_cols]).mean(axis=1).fillna(0.0)
    btc_daily = (1.0 + r4["BTC"].fillna(0.0)).resample("1D").prod() - 1.0
    ew_alt_daily = (1.0 + ew_alt_4h).resample("1D").prod() - 1.0
    bma_daily = btc_daily - ew_alt_daily
    p1b_4h = replicate_pillar_1b(C, O, F, V, cost_taker, start_ts="2025-01-01")
    p1b_daily = (1.0 + p1b_4h).resample("1D").prod() - 1.0

    # Benchmark: Long BTC / Short EW-Alt (50/50)
    bma_pm_25 = perf_metrics((bma_daily * 0.5).loc["2025-01-01":"2025-12-31"], name="BTC-ALT_25", do_boot=False)
    bma_pm_26 = perf_metrics((bma_daily * 0.5).loc["2026-01-01":], name="BTC-ALT_26", do_boot=False)
    bma_pm_all = perf_metrics((bma_daily * 0.5).loc["2025-01-01":], name="BTC-ALT_ALL", do_boot=False)
    print(f"BENCHMARK 50/50 Long BTC / Short EW-Alt: 25={bma_pm_25['cagr']*100:+.1f}% (SR {bma_pm_25['sr']:+.2f}) | "
          f"26={bma_pm_26['cagr']*100:+.1f}% (SR {bma_pm_26['sr']:+.2f}) | ALL={bma_pm_all['cagr']*100:+.1f}% (SR {bma_pm_all['sr']:+.2f})")

    # Feature sets
    g_all = ["r_perp_4h", "r_perp_12h", "r_perp_24h", "r_perp_72h", "r_perp_7d", "r_perp_14d", "ou_s_30d", "ou_kap_30d", "factor_mom_7d",
             "fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "prem_4h", "fund_prem_div",
             "abn_vol_ratio", "gk_vol_ratio", "rv_14d", "skew_7d", "kurt_7d", "beta_btc_shift", "amihud_illiq"]
    g_no_rv = [f for f in g_all if f not in ("rv_14d", "amihud_illiq", "kurt_7d")]
    g_no_rv_fund = [f for f in g_no_rv if "fund" not in f and "prem" not in f]

    # Walk-forward H=48h (12 bars) predictions
    fwd48, _, _, _ = pb.compute_targets(panel, fc, horizon_bars=12, skip_bars=0)
    y48 = fwd48.values
    p_ridge_48, fi_48 = pb.walk_forward_predict(pb.build_matrix(z_feats, g_all, el), y48, el_mat, grid, g_all,
                                                model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_norv_48, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv, el), y48, el_mat, grid, g_no_rv,
                                           model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_norvf_48, _ = pb.walk_forward_predict(pb.build_matrix(z_feats, g_no_rv_fund, el), y48, el_mat, grid, g_no_rv_fund,
                                            model_kind="ridge", horizon_bars=12, embargo_bars=12, pred_stride=12)
    p_lowvol = -np.where(np.isfinite(z_feats["rv_14d"].values), z_feats["rv_14d"].values, np.nan)
    p_lowvol_skew = 0.5 * (-np.where(np.isfinite(z_feats["rv_14d"].values), z_feats["rv_14d"].values, 0.0)
                           -np.where(np.isfinite(z_feats["skew_7d"].values), z_feats["skew_7d"].values, 0.0))
    # Also exact H=48h simple primitive without low-vol: -r_perp_12h - skew_7d - fund_24h
    def z0(fn):
        a = z_feats[fn].values
        return np.where(np.isfinite(a), a, 0.0)
    p_no_lv_prim = (1.0/3.0) * (-z0("r_perp_12h") - z0("skew_7d") - z0("fund_24h_ann"))

    # Compute coin contribution diagnostics too
    print("\n" + "="*135)
    print("DEEP AUDIT 1: DISENTANGLING LOW-VOL / SHORT-ALT-BETA vs TRUE BETA-NEUTRAL ALPHA (H=48h, L1Buf=0.35, Taker 4.5bp+L2)")
    print("="*135)
    majors_excl = {"BTC", "ETH", "SOL", "BNB", "TRX", "BCH", "LTC", "XMR"}
    tests = [
        ("LOWVOL_only_DN",         p_lowvol,      "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("LOWVOL_only_VolParity",  p_lowvol,      "vol_parity",           None,        False, 12, "taker", 0, 1.0),
        ("LOWVOL_only_BetaNeut",   p_lowvol,      "beta_neut",            None,        False, 12, "taker", 0, 1.0),
        ("LOWVOL_only_BAB_EW",     p_lowvol,      "dollar_plus_btc_beta", None,        False, 12, "taker", 0, 1.0),
        ("LOWVOL_ActiveOnly_DN",   p_lowvol,      "dollar_neut",          dl_set,      False, 12, "taker", 0, 1.0),
        ("LOWVOL_AltsOnly_DN",     p_lowvol,      "dollar_neut",          majors_excl, False, 12, "taker", 0, 1.0),
        ("LOWVOL_AltsOnly_BetaN",  p_lowvol,      "beta_neut",            majors_excl, False, 12, "taker", 0, 1.0),
        ("LOWVOL_SKEW_DN",         p_lowvol_skew, "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("LOWVOL_SKEW_BetaNeut",   p_lowvol_skew, "beta_neut",            None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_DN",         p_ridge_48,    "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_VolParity",  p_ridge_48,    "vol_parity",           None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_BetaNeut",   p_ridge_48,    "beta_neut",            None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_BAB_EW",     p_ridge_48,    "dollar_plus_btc_beta", None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_ActiveOnly", p_ridge_48,    "dollar_neut",          dl_set,      False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_AltsOnly",   p_ridge_48,    "dollar_neut",          majors_excl, False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_Alts_BetaN", p_ridge_48,    "beta_neut",            majors_excl, False, 12, "taker", 0, 1.0),
        ("RIDGE48_ALL_ExclP1B",    p_ridge_48,    "dollar_neut",          None,        True,  12, "taker", 0, 1.0),
        ("RIDGE48_ALL_Maker",      p_ridge_48,    "dollar_neut",          None,        False, 12, "maker", 0, 1.0),
        ("RIDGE48_ALL_MakerAdv",   p_ridge_48,    "dollar_neut",          None,        False, 12, "maker_adv", 0, 1.0),
        ("RIDGE48_ALL_Delay1_4h",  p_ridge_48,    "dollar_neut",          None,        False, 12, "taker", 1, 1.0),
        ("RIDGE48_ALL_2xCost",     p_ridge_48,    "dollar_neut",          None,        False, 12, "taker", 0, 2.0),
        ("RIDGE48_ALL_500acct",    p_ridge_48,    "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_NO_RV_DN",       p_norv_48,     "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_NO_RV_BetaNeut", p_norv_48,     "beta_neut",            None,        False, 12, "taker", 0, 1.0),
        ("RIDGE48_NORV_NOFND_DN",  p_norvf_48,    "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
        ("PRIM_NOLV_DN",           p_no_lv_prim,  "dollar_neut",          None,        False, 12, "taker", 0, 1.0),
    ]
    rows = []
    for lbl, pmat, wmode, excl, ep1b, reb, cmode, dly, cmult in tests:
        cmap = cost_taker if cmode == "taker" else (cost_maker if cmode == "maker" else cost_maker_adv)
        eq_i = 500.0 if "500acct" in lbl else 1000.0
        w_df = build_risk_adjusted_weights(pmat, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                           coins, grid, top_k=6, keep_frac=0.35, reb_every=reb, weight_mode=wmode,
                                           exclude_coins=excl, exclude_p1b=ep1b)
        sim = simulate_discrete_portfolio(w_df, O, C, F, cmap, dl_set, equity_init=eq_i, exec_delay_bars=dly, cost_mult=cmult)
        s_all = sim[sim.index >= "2025-01-01"]
        s_25 = sim[(sim.index >= "2025-01-01") & (sim.index < "2026-01-01")]
        s_26 = sim[sim.index >= "2026-01-01"]
        pa = perf_metrics(s_all["ret"], name=lbl, do_boot=True)
        p25 = perf_metrics(s_25["ret"], do_boot=False)
        p26 = perf_metrics(s_26["ret"], do_boot=False)
        reg = factor_reg_extended(pa["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        nd = max(1, pa["n_days"])
        to = s_all["turnover"].sum()/nd
        print(f"  {lbl:24s} | {pa['cagr']*100:+6.1f}% [{pa['cagr_lo']*100:+.0f},{pa['cagr_hi']*100:+.0f}] SR {pa['sr']:+5.2f} DD {pa['maxdd']*100:5.1f}% | "
              f"25:{p25['cagr']*100:+5.0f}% 26:{p26['cagr']*100:+5.0f}% | "
              f"alpha {reg['alpha_ann']*100:+5.1f}%(t={reg['alpha_t']:+.2f}) cBMA {reg['corr_bma']:+.2f} cBTC {reg['corr_btc']:+.2f} cP1B {reg['corr_p1b']:+.2f} R2={reg['r2']:.2f}")
        rows.append({"label": lbl, "cagr": pa["cagr"], "sr": pa["sr"], "dd": pa["maxdd"],
                     "cagr_lo": pa["cagr_lo"], "cagr_hi": pa["cagr_hi"],
                     "cagr_25": p25["cagr"], "sr_25": p25["sr"], "cagr_26": p26["cagr"], "sr_26": p26["sr"],
                     "alpha_ann": reg["alpha_ann"], "alpha_t": reg["alpha_t"],
                     "corr_bma": reg["corr_bma"], "corr_btc": reg["corr_btc"], "corr_p1b": reg["corr_p1b"], "r2": reg["r2"],
                     "to_daily": to})
    pd.DataFrame(rows).to_csv(f"{DATA_DIR}/deep_audit_lowvol_ridge.csv", index=False)

    # Check exact coin-level PnL attribution of RIDGE48_ALL_DN and LOWVOL_only_BetaNeut!
    print("\n=== COIN-LEVEL ATTRIBUTION (RIDGE48_ALL_DN, 2025-2026) — CHECK CONCENTRATION / DELISTED BIAS ===")
    w_r = build_risk_adjusted_weights(p_ridge_48, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                      coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode="dollar_neut")
    r_cc = C.pct_change(fill_method=None).fillna(0.0)
    contrib = (w_r.shift(1).fillna(0.0) * (r_cc - F.fillna(0.0))).loc["2025-01-01":].sum(axis=0)
    top10 = contrib.sort_values(ascending=False).head(10)
    bot5 = contrib.sort_values().head(5)
    dl_contrib = contrib[[c for c in contrib.index if c in dl_set]].sum()
    print(f"  Total additive PnL (before cost): {contrib.sum()*100:+.1f}% | Delisted coins share: {dl_contrib*100:+.1f}% ({len([c for c in dl_set if abs(contrib.get(c,0))>1e-4])} traded)")
    print("  Top 10 winners:", [(c, f"{v*100:+.1f}%") for c, v in top10.items()])
    print("  Top 5 losers:  ", [(c, f"{v*100:+.1f}%") for c, v in bot5.items()])
    # Average short-side coins held most often vs long-side coins held most often!
    w_avg = w_r.loc["2025-01-01":].mean(axis=0)
    print("  Most-frequently LONG coins: ", [(c, f"{v*100:+.2f}%") for c, v in w_avg.sort_values(ascending=False).head(8).items()])
    print("  Most-frequently SHORT coins:", [(c, f"{v*100:+.2f}%") for c, v in w_avg.sort_values().head(8).items()])

    # Also check leave-top-5-winners-out on RIDGE48_ALL_DN
    top5_coins = set(top10.head(5).index)
    w_l5 = build_risk_adjusted_weights(p_ridge_48, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                       coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode="dollar_neut", exclude_coins=top5_coins)
    s_l5 = simulate_discrete_portfolio(w_l5, O, C, F, cost_taker, dl_set, equity_init=1000.0)
    p_l5 = perf_metrics(s_l5[s_l5.index >= "2025-01-01"]["ret"], do_boot=True)
    print(f"  Leave-Top-5-Coins-Out ({sorted(top5_coins)}): CAGR {p_l5['cagr']*100:+.1f}% [{p_l5['cagr_lo']*100:+.0f},{p_l5['cagr_hi']*100:+.0f}], SR {p_l5['sr']:+.2f}, DD {p_l5['maxdd']*100:.1f}%")

    # Quarterly breakdown of RIDGE48_ALL_DN vs RIDGE48_ALL_BetaNeut vs LOWVOL_only_BetaNeut!
    print("\n=== QUARTERLY CHECK: RIDGE48_ALL_DN vs RIDGE48_ALL_BetaNeut vs BTC-ALT ===")
    w_bn = build_risk_adjusted_weights(p_ridge_48, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                       coins, grid, top_k=6, keep_frac=0.35, reb_every=12, weight_mode="beta_neut")
    s_dn = simulate_discrete_portfolio(w_r, O, C, F, cost_taker, dl_set, equity_init=1000.0).loc["2025-01-01":]
    s_bn = simulate_discrete_portfolio(w_bn, O, C, F, cost_taker, dl_set, equity_init=1000.0).loc["2025-01-01":]
    for q in sorted(set(s_dn.index.to_period("Q"))):
        r_dn = (1 + s_dn[s_dn.index.to_period("Q")==q]["ret"]).prod() - 1
        r_bn = (1 + s_bn[s_bn.index.to_period("Q")==q]["ret"]).prod() - 1
        r_bm = (1 + bma_daily[bma_daily.index.to_period("Q")==q]*0.5).prod() - 1
        print(f"  {str(q)}: RIDGE48_DN {r_dn*100:+6.1f}% | RIDGE48_BetaNeut {r_bn*100:+6.1f}% | 50/50 BTC-ALT {r_bm*100:+6.1f}%")

    # Quick check: what about BAB / LOWVOL_only in 2025-2026 AFTER funding and beta-adjustment?
    print("\n=== TEST CLASSIC BETA-ADJUSTED LOW-VOL (1/sigma, beta-neut) AT SLOW REBALANCE (7d, 14d) ===")
    for reb_d in (2, 4, 7, 14):
        w_lv = build_risk_adjusted_weights(p_lowvol, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                           coins, grid, top_k=6, keep_frac=0.35, reb_every=reb_d*6, weight_mode="beta_neut")
        s_lv = simulate_discrete_portfolio(w_lv, O, C, F, cost_taker, dl_set, equity_init=1000.0).loc["2025-01-01":]
        plv = perf_metrics(s_lv["ret"], do_boot=True)
        plv26 = perf_metrics(s_lv[s_lv.index >= "2026-01-01"]["ret"], do_boot=False)
        reg = factor_reg_extended(plv["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        print(f"  LOWVOL_BetaN {reb_d:2d}d reb | CAGR {plv['cagr']*100:+6.1f}% [{plv['cagr_lo']*100:+.0f},{plv['cagr_hi']*100:+.0f}] SR {plv['sr']:+5.2f} DD {plv['maxdd']*100:5.1f}% | "
              f"26:{plv26['cagr']*100:+5.0f}% | alpha {reg['alpha_ann']*100:+5.1f}%(t={reg['alpha_t']:+.2f}) cBMA {reg['corr_bma']:+.2f}")
    for reb_d in (2, 4, 7, 14):
        w_lv = build_risk_adjusted_weights(p_ridge_48, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, sigma_mat, beta_mat,
                                           coins, grid, top_k=6, keep_frac=0.35, reb_every=reb_d*6, weight_mode="beta_neut")
        s_lv = simulate_discrete_portfolio(w_lv, O, C, F, cost_taker, dl_set, equity_init=1000.0).loc["2025-01-01":]
        plv = perf_metrics(s_lv["ret"], do_boot=True)
        plv26 = perf_metrics(s_lv[s_lv.index >= "2026-01-01"]["ret"], do_boot=False)
        reg = factor_reg_extended(plv["daily_rets"], btc_daily, ew_alt_daily, p1b_daily)
        print(f"  RIDGE48_BetaN {reb_d:2d}d reb | CAGR {plv['cagr']*100:+6.1f}% [{plv['cagr_lo']*100:+.0f},{plv['cagr_hi']*100:+.0f}] SR {plv['sr']:+5.2f} DD {plv['maxdd']*100:5.1f}% | "
              f"26:{plv26['cagr']*100:+5.0f}% | alpha {reg['alpha_ann']*100:+5.1f}%(t={reg['alpha_t']:+.2f}) cBMA {reg['corr_bma']:+.2f}")

if __name__ == "__main__":
    main()
