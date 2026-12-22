#!/usr/bin/env python3
"""Pillar B: Purged Walk-Forward Multi-Factor ML with True L1 No-Trade Deadzone Optimization.
Follows all prop-desk audit standards & Philipp's 4 reality-check refinements:
1. Simple parameter-free primitive rank-average baseline FIRST, then Ridge/Huber/ElasticNet, then shallow LightGBM + Ensemble.
2. True L1 no-trade deadzone (band buffer + exact ADMM L1 turnover penalty) vs smooth exponential/quadratic partial trading.
3. Both 4.5 bps Tier 0 taker (+ empirical $50 L2 half-spread) AND 1.5 bps post-only maker (+ adverse selection haircut).
4. Native HL crypto perps only (zero HIP-3); strict catalyst blowup filtering & winsorization inside train only.
5. Strict chronological purged+embargoed walk-forward across ALL 24 months of 2025-2026 (plus 2026-only OOS slice).
6. Orthogonality check vs replicated Pillar 1B & BTC, feature-group ablations (incl. ALL_NO_FUND), DSR, block-bootstrap CIs,
   1-bar delay stress, 2x cost stress, discrete $500 / $1,000 portfolio sims, and May-Dec 2026 Binance basis ablation.
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge, HuberRegressor, ElasticNet
import lightgbm as lgb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quant_utils import (
    BARS_PER_YEAR_4H, perf_metrics, simulate_discrete_portfolio,
    replicate_pillar_1b, orthogonality_regression, solve_gp_l1_qp, newey_west_tstat
)

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"

def cs_zscore(df, mask_df, clip=3.0):
    x = df.where(mask_df)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=1).replace(0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0).clip(-clip, clip)

def engineer_features(panel, fc):
    grid, coins = panel["grid"], panel["coins"]
    O, H, L, C = panel["open"], panel["high"], panel["low"], panel["close"]
    V = panel["vol_usd"]
    F = panel["fund_4h"]
    P = panel["prem_4h"]
    el = pd.DataFrame(fc["pca3_elig"], index=grid, columns=coins)
    res3 = pd.DataFrame(fc["pca3_resid"], index=grid, columns=coins)
    ou_s = pd.DataFrame(fc["pca3_s"], index=grid, columns=coins).clip(-4.0, 4.0)
    ou_k = pd.DataFrame(fc["pca3_kap"], index=grid, columns=coins)

    r_raw = C.pct_change(fill_method=None)
    r_log = np.log((C / C.shift(1)).replace(0, np.nan))
    r_raw_clean = r_raw.where(r_raw.abs() < 2.0)

    hl_log = np.log((H / L.replace(0, np.nan)).replace(0, np.nan)).clip(-1, 1)
    co_log = np.log((C / O.replace(0, np.nan)).replace(0, np.nan)).clip(-1, 1)
    gk_var = (0.5 * hl_log**2 - (2.0 * np.log(2.0) - 1.0) * co_log**2).clip(lower=0.0)
    gk_24h = np.sqrt(gk_var.rolling(6, min_periods=3).mean())
    gk_14d = np.sqrt(gk_var.rolling(84, min_periods=24).mean()).replace(0, np.nan)

    btc_r = r_raw_clean["BTC"]
    b7 = r_raw_clean.rolling(42, min_periods=20).cov(btc_r).div(btc_r.rolling(42, min_periods=20).var().replace(0, np.nan), axis=0)
    b30 = r_raw_clean.rolling(180, min_periods=60).cov(btc_r).div(btc_r.rolling(180, min_periods=60).var().replace(0, np.nan), axis=0)

    f_ann_4h = F * BARS_PER_YEAR_4H
    f_ann_24h = F.rolling(6, min_periods=3).mean() * BARS_PER_YEAR_4H
    f_z7 = ((F - F.rolling(42, min_periods=12).mean()) / F.rolling(42, min_periods=12).std().replace(0, np.nan)).clip(-4, 4)

    raw_feats = {
        "r_perp_4h":      res3,
        "r_perp_12h":     res3.rolling(3, min_periods=2).sum(),
        "r_perp_24h":     res3.rolling(6, min_periods=4).sum(),
        "r_perp_72h":     res3.rolling(18, min_periods=10).sum(),
        "r_perp_7d":      res3.rolling(42, min_periods=24).sum(),
        "r_perp_14d":     res3.rolling(84, min_periods=42).sum(),
        "ou_s_30d":       ou_s,
        "ou_kap_30d":     ou_k.clip(0, 5.0),
        "factor_mom_7d":  (C / C.shift(42) - 1.0) - res3.rolling(42, min_periods=24).sum(),
        "fund_4h_ann":    f_ann_4h.clip(-5.0, 5.0),
        "fund_24h_ann":   f_ann_24h.clip(-5.0, 5.0),
        "fund_z_7d":      f_z7,
        "fund_accel":     (f_ann_4h - f_ann_24h).clip(-5.0, 5.0),
        "prem_4h":        P.clip(-0.02, 0.02),
        "abn_vol_ratio":  np.log((V.rolling(6, min_periods=3).mean() / V.rolling(84, min_periods=24).mean().replace(0, np.nan)).replace(0, np.nan)).clip(-3, 3),
        "gk_vol_ratio":   np.log((gk_24h / gk_14d).replace(0, np.nan)).clip(-3, 3),
        "rv_14d":         np.log(r_log.rolling(84, min_periods=24).std().replace(0, np.nan)),
        "skew_7d":        r_raw_clean.rolling(42, min_periods=20).skew().clip(-4, 4),
        "kurt_7d":        r_raw_clean.rolling(42, min_periods=20).kurt().clip(-2, 15),
        "beta_btc_shift": (b7 - b30).clip(-3, 3),
        "amihud_illiq":   np.log((r_raw_clean.abs() / V.replace(0, np.nan)).rolling(42, min_periods=18).mean().replace(0, np.nan)),
    }
    z_f = cs_zscore(raw_feats["fund_4h_ann"], el)
    z_p = cs_zscore(raw_feats["prem_4h"], el)
    raw_feats["fund_prem_div"] = (z_f - z_p).clip(-4, 4)

    z_feats = {k: cs_zscore(v, el, clip=3.0) for k, v in raw_feats.items()}

    bs = panel["basis_spot_4h"]
    bp = panel["basis_perp_4h"]
    basis_feats = {
        "bn_spot_basis_24h":   cs_zscore(bs.rolling(6, min_periods=2).mean(), el),
        "bn_spot_basis_slope": cs_zscore(bs - bs.rolling(6, min_periods=2).mean(), el),
        "bn_perp_basis_24h":   cs_zscore(bp.rolling(6, min_periods=2).mean(), el),
    }

    vol_ratio_raw = V.rolling(6, min_periods=3).mean() / V.rolling(84, min_periods=24).mean().replace(0, np.nan)
    return raw_feats, z_feats, basis_feats, el, f_ann_4h, vol_ratio_raw

def compute_targets(panel, fc, horizon_bars=6, skip_bars=0):
    grid, coins = panel["grid"], panel["coins"]
    C = panel["close"]
    F = panel["fund_4h"].fillna(0.0)
    el = pd.DataFrame(fc["pca3_elig"], index=grid, columns=coins)
    res3 = pd.DataFrame(fc["pca3_resid"], index=grid, columns=coins)

    c_start = C.shift(-skip_bars)
    c_end = C.shift(-(skip_bars + horizon_bars))
    fwd_px = (c_end / c_start - 1.0)
    fwd_f = F.rolling(horizon_bars).sum().shift(-(skip_bars + horizon_bars))
    fwd_tot = fwd_px - fwd_f
    fwd_tot_dm = fwd_tot.sub(fwd_tot.where(el).mean(axis=1), axis=0)
    fwd_res = res3.rolling(horizon_bars).sum().shift(-(skip_bars + horizon_bars))
    fwd_res_dm = fwd_res.sub(fwd_res.where(el).mean(axis=1), axis=0)
    return fwd_tot_dm, fwd_res_dm, fwd_px, fwd_f

def single_feature_diagnostics(z_feats, fwd_tot, fwd_skip1, el, grid):
    print("\n" + "="*125)
    print("SECTION 1: SINGLE-FEATURE SPEARMAN RANK IC (Fwd 24h TotNetFund, no-skip vs skip-4h) & Q1-Q10 MONOTONICITY")
    print("="*125)
    print(f"{'Feature':18s} | {'IC_25':>7s} | {'IC_26':>7s} | {'IC_all':>7s} | {'NW_t':>6s} | {'IC_sk4h':>7s} | {'Q1(bps)':>8s} | {'Q5(bps)':>8s} | {'Q10(bps)':>8s} | {'Q10-Q1':>8s}")
    print("-"*125)
    rows = []
    ts_idx = [t for t in range(360, len(grid) - 10, 6)]
    el_v = el.values
    y_v = fwd_tot.values
    ys_v = fwd_skip1.values
    for fn, df in z_feats.items():
        xv = df.values
        ic25, ic26, ic_all, ic_sk = [], [], [], []
        q_buckets = [[] for _ in range(10)]
        for t in ts_idx:
            m = el_v[t]
            x = xv[t, m]
            y = y_v[t, m]
            ys = ys_v[t, m]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 20:
                continue
            c = spearmanr(x[ok], y[ok]).statistic
            if np.isfinite(c):
                ic_all.append(c)
                if grid[t].year == 2025: ic25.append(c)
                elif grid[t].year == 2026: ic26.append(c)
            oks = np.isfinite(x) & np.isfinite(ys)
            if oks.sum() >= 20:
                cs = spearmanr(x[oks], ys[oks]).statistic
                if np.isfinite(cs): ic_sk.append(cs)
            xo, yo = x[ok], y[ok] * 1e4
            edges = np.argsort(np.argsort(xo)) / len(xo)
            b = np.minimum(9, (edges * 10).astype(int))
            for k in range(10):
                mk = (b == k)
                if mk.any(): q_buckets[k].append(float(np.mean(yo[mk])))
        m25 = np.mean(ic25)*100 if ic25 else np.nan
        m26 = np.mean(ic26)*100 if ic26 else np.nan
        mall, t_nw = newey_west_tstat(np.array(ic_all)*100)
        msk = np.mean(ic_sk)*100 if ic_sk else np.nan
        q1 = np.mean(q_buckets[0]) if q_buckets[0] else np.nan
        q5 = np.mean(q_buckets[4]) if q_buckets[4] else np.nan
        q10 = np.mean(q_buckets[9]) if q_buckets[9] else np.nan
        print(f"{fn:18s} | {m25:+6.2f}% | {m26:+6.2f}% | {mall:+6.2f}% | {t_nw:+6.2f} | {msk:+6.2f}% | {q1:+8.1f} | {q5:+8.1f} | {q10:+8.1f} | {q10-q1:+8.1f}")
        rows.append({"feature": fn, "ic_2025": m25, "ic_2026": m26, "ic_all": mall, "nw_t": t_nw, "ic_skip4h": msk,
                     "q1_bps": q1, "q5_bps": q5, "q10_bps": q10, "q10_minus_q1": q10 - q1})
    return pd.DataFrame(rows)

def build_matrix(feat_dict, feat_names, mask_df):
    T, N = mask_df.shape
    P = len(feat_names)
    X = np.empty((T, N, P), dtype=np.float32)
    for k, fn in enumerate(feat_names):
        arr = feat_dict[fn].values.astype(np.float32)
        X[:, :, k] = np.where(np.isfinite(arr), arr, 0.0)
    return X

def walk_forward_predict(X_all, y_mat, el_mat, grid, feat_names, model_kind="ridge",
                         horizon_bars=6, embargo_bars=6, train_stride=6, pred_stride=6,
                         start_oos="2025-01-01", seed=42):
    T, N, P = X_all.shape
    pred_mat = np.full((T, N), np.nan, dtype=np.float64)
    oos_months = sorted(set(grid[grid >= start_oos].to_period("M")))
    fi_list = []

    for mo in oos_months:
        test_pos = np.where(grid.to_period("M") == mo)[0]
        if len(test_pos) == 0:
            continue
        t_test_start = int(test_pos[0])
        t_test_end = int(test_pos[-1]) + 1
        t_train_end = t_test_start - horizon_bars - embargo_bars
        if t_train_end < 420:
            continue
        tr_bars = np.arange(240, t_train_end, train_stride)
        val_cut = tr_bars[int(len(tr_bars) * 0.80)]
        tr_inner = tr_bars[tr_bars < (val_cut - horizon_bars - embargo_bars)]
        va_inner = tr_bars[tr_bars >= val_cut]

        def stack_xy(bars):
            xs, ys = [], []
            for t in bars:
                m = el_mat[t] & np.isfinite(y_mat[t])
                if m.sum() < 15:
                    continue
                xs.append(X_all[t, m, :])
                ys.append(y_mat[t, m])
            if not xs:
                return np.empty((0, P)), np.empty(0)
            return np.vstack(xs), np.concatenate(ys)

        X_tr, y_tr = stack_xy(tr_bars)
        if len(y_tr) < 500:
            continue
        y_cap = max(0.05, min(0.25, float(np.percentile(np.abs(y_tr), 99.0))))
        y_tr_w = np.clip(y_tr, -y_cap, y_cap)

        X_te_list, te_coords = [], []
        for t in range(t_test_start, t_test_end, pred_stride):
            m = el_mat[t]
            if m.sum() < 10:
                continue
            X_te_list.append(X_all[t, m, :])
            te_coords.append((t, np.where(m)[0]))
        if not X_te_list:
            continue
        X_te_flat = np.vstack(X_te_list)

        if model_kind == "ridge":
            X_in, y_in = stack_xy(tr_inner)
            X_va, y_va = stack_xy(va_inner)
            y_in_w = np.clip(y_in, -y_cap, y_cap)
            best_a, best_ic = 1000.0, -9.0
            for a in (100.0, 500.0, 2000.0, 10000.0, 50000.0):
                mdl = Ridge(alpha=a)
                mdl.fit(X_in, y_in_w)
                pv = mdl.predict(X_va)
                if np.std(pv) > 1e-12:
                    ic = np.corrcoef(pv, y_va)[0, 1]
                    if np.isfinite(ic) and ic > best_ic:
                        best_ic, best_a = ic, a
            mdl = Ridge(alpha=best_a)
            mdl.fit(X_tr, y_tr_w)
            preds_flat = mdl.predict(X_te_flat)
            fi_list.append(mdl.coef_.copy())
        elif model_kind == "huber":
            mdl = HuberRegressor(alpha=500.0, epsilon=1.35, max_iter=200)
            mdl.fit(X_tr, y_tr_w)
            preds_flat = mdl.predict(X_te_flat)
            fi_list.append(mdl.coef_.copy())
        elif model_kind == "elasticnet":
            mdl = ElasticNet(alpha=0.0005, l1_ratio=0.3, max_iter=500, random_state=seed)
            mdl.fit(X_tr, y_tr_w)
            preds_flat = mdl.predict(X_te_flat)
            fi_list.append(mdl.coef_.copy())
        elif model_kind == "lgbm":
            X_in, y_in = stack_xy(tr_inner)
            X_va, y_va = stack_xy(va_inner)
            y_in_w = np.clip(y_in, -y_cap, y_cap)
            y_va_w = np.clip(y_va, -y_cap, y_cap)
            dtr = lgb.Dataset(X_in, label=y_in_w, feature_name=feat_names)
            dva = lgb.Dataset(X_va, label=y_va_w, reference=dtr, feature_name=feat_names)
            params = {
                "objective": "huber", "metric": "rmse", "max_depth": 3, "num_leaves": 7,
                "min_child_samples": 400, "learning_rate": 0.03, "feature_fraction": 0.65,
                "bagging_fraction": 0.70, "bagging_freq": 1, "lambda_l1": 5.0, "lambda_l2": 50.0,
                "verbose": -1, "n_jobs": 4, "seed": seed,
            }
            bst = lgb.train(params, dtr, num_boost_round=300, valid_sets=[dva],
                            callbacks=[lgb.early_stopping(30, verbose=False)])
            best_iter = max(20, int(bst.best_iteration or 40))
            d_full = lgb.Dataset(X_tr, label=y_tr_w, feature_name=feat_names)
            bst_full = lgb.train(params, d_full, num_boost_round=best_iter)
            preds_flat = bst_full.predict(X_te_flat)
            fi_list.append(bst_full.feature_importance(importance_type="gain"))
        else:
            raise ValueError(model_kind)

        pos = 0
        for t, idxs in te_coords:
            k = len(idxs)
            seg = preds_flat[pos:pos + k]
            pos += k
            t_end_seg = min(t_test_end, t + pred_stride)
            pred_mat[t:t_end_seg, idxs] = seg[None, :]

    fi_mean = np.mean(fi_list, axis=0) if fi_list else np.zeros(P)
    return pred_mat, dict(zip(feat_names, fi_mean))

def eval_pred_ic(pred_mat, y_mat, grid, label, stride=6):
    ic25, ic26, ic_all = [], [], []
    ls_bps_25, ls_bps_26, ls_bps_all = [], [], []
    for t in range(0, len(grid), stride):
        p, y = pred_mat[t], y_mat[t]
        ok = np.isfinite(p) & np.isfinite(y)
        if ok.sum() < 20:
            continue
        po, yo = p[ok], y[ok]
        c = spearmanr(po, yo).statistic
        if not np.isfinite(c):
            continue
        ord_i = np.argsort(po)
        k = max(3, len(ord_i) // 10)
        spread = 0.5 * (np.mean(yo[ord_i[-k:]]) - np.mean(yo[ord_i[:k]])) * 1e4
        ic_all.append(c); ls_bps_all.append(spread)
        if grid[t].year == 2025: ic25.append(c); ls_bps_25.append(spread)
        elif grid[t].year == 2026: ic26.append(c); ls_bps_26.append(spread)
    m_all, t_ic = newey_west_tstat(np.array(ic_all) * 100)
    mb, tb = newey_west_tstat(np.array(ls_bps_all))
    return {
        "label": label, "ic_25": np.mean(ic25)*100 if ic25 else np.nan, "ic_26": np.mean(ic26)*100 if ic26 else np.nan,
        "ic_all": m_all, "ic_t": t_ic,
        "ls_bps_25": np.mean(ls_bps_25) if ls_bps_25 else np.nan,
        "ls_bps_26": np.mean(ls_bps_26) if ls_bps_26 else np.nan,
        "ls_bps_all": mb, "ls_t": tb, "n_obs": len(ic_all),
    }

def build_portfolio_weights(pred_mat, el_mat, f_ann_mat, vol_ratio_mat, hist_cnt_mat, coins,
                            cov_rets_mat, cost_bps_map, grid,
                            mode="l1_band", param=0.30, top_k=6, gross_cap=1.0, max_w=0.15,
                            reb_every=6, fund_filter=True, exclude_p1b_zone=False, start_ts="2025-01-01"):
    T, N = pred_mat.shape
    W = np.zeros((T, N), dtype=np.float64)
    tc_vec = np.array([cost_bps_map.get(c, 12.0) * 1e-4 for c in coins], dtype=float)
    start_bar = int(np.searchsorted(grid, pd.Timestamp(start_ts, tz="UTC")))
    w_prev = np.zeros(N, dtype=np.float64)

    for t in range(start_bar, T):
        if (t - start_bar) % reb_every != 0:
            W[t] = w_prev
            continue
        p = pred_mat[t]
        ok = el_mat[t] & np.isfinite(p) & (hist_cnt_mat[t] >= 180)
        vr = vol_ratio_mat[t]
        ok &= np.isfinite(vr) & (vr <= 5.0)
        if fund_filter:
            fa = f_ann_mat[t]
            ok &= ~(np.isfinite(fa) & ((fa < -2.50) | (fa > 2.50)))
        if exclude_p1b_zone:
            fa = f_ann_mat[t]
            ok &= ~(np.isfinite(fa) & (fa >= -2.00) & (fa <= -0.75))

        idx_ok = np.where(ok)[0]
        if len(idx_ok) < 2 * top_k:
            W[t] = w_prev
            continue

        po = p[idx_ok]
        ord_i = np.argsort(po)
        w_tgt = np.zeros(N, dtype=np.float64)
        leg_w = min(max_w, (gross_cap / 2.0) / top_k)
        w_tgt[idx_ok[ord_i[-top_k:]]] = +leg_w
        w_tgt[idx_ok[ord_i[:top_k]]] = -leg_w

        if mode == "naive":
            w_new = w_tgt
        elif mode == "ema":
            rho = float(param)
            w_new = np.clip((1.0 - rho) * w_prev + rho * w_tgt, -max_w, max_w)
            w_new[w_new > 0] *= min(1.0, (gross_cap / 2.0) / max(w_new[w_new > 0].sum(), 1e-9))
            w_new[w_new < 0] *= min(1.0, (gross_cap / 2.0) / max(-w_new[w_new < 0].sum(), 1e-9))
        elif mode == "l1_band":
            # TRUE L1 NO-TRADE DEADZONE (score-rank hysteresis buffer):
            # Retain existing long if still in top keep_frac of cross-section; exit only if rank falls outside buffer!
            keep_frac = min(0.48, max(0.10, float(param)))
            ranks = np.empty(len(idx_ok))
            ranks[ord_i] = np.linspace(0.0, 1.0, len(idx_ok))
            rank_map = {int(idx_ok[i]): float(ranks[i]) for i in range(len(idx_ok))}
            keep_L, keep_S = [], []
            for j in np.where(w_prev > 1e-5)[0]:
                if j in rank_map and rank_map[j] >= (1.0 - keep_frac):
                    keep_L.append(int(j))
            for j in np.where(w_prev < -1e-5)[0]:
                if j in rank_map and rank_map[j] <= keep_frac:
                    keep_S.append(int(j))
            keep_L = sorted(keep_L, key=lambda j: -p[j])[:top_k]
            keep_S = sorted(keep_S, key=lambda j: p[j])[:top_k]
            for j in idx_ok[ord_i[::-1]]:
                if len(keep_L) >= top_k: break
                if int(j) not in keep_L and int(j) not in keep_S:
                    keep_L.append(int(j))
            for j in idx_ok[ord_i]:
                if len(keep_S) >= top_k: break
                if int(j) not in keep_S and int(j) not in keep_L:
                    keep_S.append(int(j))
            w_new = np.zeros(N, dtype=np.float64)
            if keep_L and keep_S:
                w_new[keep_L] = +min(max_w, (gross_cap / 2.0) / len(keep_L))
                w_new[keep_S] = -min(max_w, (gross_cap / 2.0) / len(keep_S))
        elif mode == "gp_l1_qp":
            lam = float(param)
            cand = set(np.where(np.abs(w_prev) > 1e-5)[0].tolist())
            cand.update(idx_ok[ord_i[-12:]].tolist())
            cand.update(idx_ok[ord_i[:12]].tolist())
            cand_arr = np.array(sorted([j for j in cand if np.isfinite(p[j])]), dtype=int)
            if len(cand_arr) < 8:
                W[t] = w_prev
                continue
            R_w = cov_rets_mat[max(0, t - 180):t, :][:, cand_arr]
            R_w = np.where(np.isfinite(R_w), R_w, 0.0)
            cov_s = np.cov(R_w, rowvar=False)
            if cov_s.ndim == 0:
                cov_s = np.array([[float(cov_s)]])
            cov_sh = 0.65 * cov_s + 0.35 * np.diag(np.diag(cov_s)) + np.eye(len(cand_arr)) * 1e-6
            alpha_c = p[cand_arr] - np.mean(p[cand_arr])
            w_opt_c = solve_gp_l1_qp(alpha_c, cov_sh, w_prev[cand_arr], tc_vec[cand_arr],
                                     gamma=2.0, lam=lam, gross_limit=gross_cap, w_max=max_w,
                                     dollar_neutral=True, max_iter=150)
            w_new = np.zeros(N, dtype=np.float64)
            w_new[cand_arr] = w_opt_c
        else:
            raise ValueError(mode)

        w_prev = w_new
        W[t] = w_prev

    return pd.DataFrame(W, index=grid, columns=coins)

def summarize_sim(sim, name, start_ts="2025-01-01", end_ts=None, n_trials=1, sr_trials_std=None, do_boot=True):
    s = sim[sim.index >= start_ts]
    if end_ts is not None:
        s = s[s.index <= end_ts]
    pm = perf_metrics(s["ret"], name=name, n_trials=n_trials, sr_trials_std=sr_trials_std, do_boot=do_boot)
    nd = max(1, pm["n_days"])
    pm["gross_ann"] = float(s["gross_ret"].sum() * 365.0 / nd)
    pm["fund_ann"] = float(s["fund_ret"].sum() * 365.0 / nd)
    pm["cost_ann"] = float(s["cost_ret"].sum() * 365.0 / nd)
    pm["to_daily"] = float(s["turnover"].sum() / nd)
    pm["avg_legs"] = float(s["n_legs"].mean())
    pm["liq"] = bool(sim.attrs.get("liquidated", False))
    return pm

def fmt(pm):
    ci = f"[{pm.get('cagr_lo', np.nan)*100:+.0f},{pm.get('cagr_hi', np.nan)*100:+.0f}]" if np.isfinite(pm.get("cagr_lo", np.nan)) else "n/a"
    return (f"{pm['name']:24s} | CAGR {pm['cagr']*100:+6.1f}% {ci:10s} | SR {pm['sr']:+5.2f} | DD {pm['maxdd']*100:5.1f}% | "
            f"Gr {pm['gross_ann']*100:+5.1f} Fn {pm['fund_ann']*100:+5.1f} Cs {-pm['cost_ann']*100:+5.1f} | "
            f"TO {pm['to_daily']:.2f}x/d | Lg {pm['avg_legs']:4.1f}")

def main():
    t0 = time.time()
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h_unified.pkl")
    fc = pd.read_pickle(f"{DATA_DIR}/factor_cache.pkl")
    grid, coins = panel["grid"], panel["coins"]
    O, C, V, F = panel["open"], panel["close"], panel["vol_usd"], panel["fund_4h"]
    dl_set = panel["delisted_set"]
    cost_taker, cost_maker = panel["cost_taker_map"], panel["cost_maker_map"]
    cost_maker_adv = {c: 1.5 + max(1.5, 0.5 * (cost_taker[c] - 4.5)) for c in coins}

    print(f"Loaded panel: {len(grid)} bars x {len(coins)} native HL crypto perps (delisted={len(dl_set)}), "
          f"funding>=2000 bars: {sum(1 for v in panel['fund_counts'].values() if v>=2000)} coins")

    raw_feats, z_feats, basis_feats, el, f_ann_4h, vol_ratio_raw = engineer_features(panel, fc)
    el_mat = el.values
    f_ann_mat = f_ann_4h.values
    vr_mat = vol_ratio_raw.values
    hist_cnt_mat = np.cumsum(np.isfinite(C.values).astype(int), axis=0)
    rets_mat = C.pct_change(fill_method=None).clip(-0.8, 2.0).values

    btc_daily = (1.0 + C["BTC"].pct_change(fill_method=None).fillna(0.0)).resample("1D").prod() - 1.0
    p1b_4h = replicate_pillar_1b(C, O, F, V, cost_taker, start_ts="2025-01-01")
    p1b_daily = (1.0 + p1b_4h).resample("1D").prod() - 1.0
    p1b_all = perf_metrics(p1b_4h, name="Pillar1B", do_boot=False)
    print(f"Pillar 1B benchmark (2025-2026): CAGR {p1b_all['cagr']*100:+.1f}% (SR {p1b_all['sr']:+.2f})")

    fwd24_tot, fwd24_res, _, _ = compute_targets(panel, fc, horizon_bars=6, skip_bars=0)
    fwd24_sk1, _, _, _ = compute_targets(panel, fc, horizon_bars=6, skip_bars=1)
    sf_df = single_feature_diagnostics(z_feats, fwd24_tot, fwd24_sk1, el, grid)
    sf_df.to_csv(f"{DATA_DIR}/pillar_b_feature_ic.csv", index=False)

    g_price = ["r_perp_4h", "r_perp_12h", "r_perp_24h", "r_perp_72h", "r_perp_7d", "r_perp_14d", "ou_s_30d", "ou_kap_30d", "factor_mom_7d"]
    g_fund  = ["fund_4h_ann", "fund_24h_ann", "fund_z_7d", "fund_accel", "prem_4h", "fund_prem_div"]
    g_vol   = ["abn_vol_ratio", "gk_vol_ratio", "rv_14d", "skew_7d", "kurt_7d", "beta_btc_shift", "amihud_illiq"]
    g_all   = g_price + g_fund + g_vol
    g_nofnd = g_price + g_vol

    print("\n" + "="*125)
    print("SECTION 2: PURGED WALK-FORWARD OOS RANK IC & TOP-BOT DECILE SPREAD (2025-2026, H=24h TotNetFund, EMBARGO=24h)")
    print("="*125)
    y24 = fwd24_tot.values
    y24_sk = fwd24_sk1.values

    def z0(fn):
        a = z_feats[fn].values
        return np.where(np.isfinite(a), a, 0.0)
    preds = {
        "SIMPLE_PRIM_4F":    0.25 * (-z0("r_perp_12h") - z0("fund_4h_ann") - z0("rv_14d") - z0("skew_7d")),
        "SIMPLE_NO_FUND_3F": (1.0/3.0) * (-z0("r_perp_12h") - z0("rv_14d") - z0("skew_7d")),
        "SIMPLE_FUND_VOL_3F":(1.0/3.0) * (-z0("fund_24h_ann") - z0("rv_14d") - z0("skew_7d")),
        "SIMPLE_MICRO_4F":   0.25 * (-z0("rv_14d") - z0("skew_7d") - z0("kurt_7d") - z0("abn_vol_ratio")),
    }
    fis = {}
    for label, fnames, mkind in [
        ("RIDGE_ALL",      g_all,   "ridge"),
        ("HUBER_ALL",      g_all,   "huber"),
        ("ELASTIC_ALL",    g_all,   "elasticnet"),
        ("LGBM_ALL",       g_all,   "lgbm"),
        ("RIDGE_PRICE",    g_price, "ridge"),
        ("RIDGE_FUND",     g_fund,  "ridge"),
        ("RIDGE_VOL",      g_vol,   "ridge"),
        ("RIDGE_NO_FUND",  g_nofnd, "ridge"),
        ("LGBM_NO_FUND",   g_nofnd, "lgbm"),
    ]:
        X_m = build_matrix(z_feats, fnames, el)
        pm, fi = walk_forward_predict(X_m, y24, el_mat, grid, fnames, model_kind=mkind,
                                      horizon_bars=6, embargo_bars=6, train_stride=6, pred_stride=6, start_oos="2025-01-01")
        preds[label] = pm
        fis[label] = fi

    def cs_z_arr(a):
        mu = np.nanmean(a, axis=1, keepdims=True)
        sd = np.nanstd(a, axis=1, ddof=1, keepdims=True)
        return (a - mu) / np.maximum(sd, 1e-12)
    preds["ENS_RIDGE_LGBM"] = 0.5 * cs_z_arr(preds["RIDGE_ALL"]) + 0.5 * cs_z_arr(preds["LGBM_ALL"])
    preds["ENS_NOFUND"] = 0.5 * cs_z_arr(preds["RIDGE_NO_FUND"]) + 0.5 * cs_z_arr(preds["LGBM_NO_FUND"])

    ic_rows = []
    for lbl, pm in preds.items():
        r0 = eval_pred_ic(pm, y24, grid, lbl, stride=6)
        rs = eval_pred_ic(pm, y24_sk, grid, lbl + "_sk", stride=6)
        ic_rows.append({**r0, "ic_skip4h": rs["ic_all"], "ls_skip4h": rs["ls_bps_all"]})
        print(f"  {lbl:20s} | IC 25:{r0['ic_25']:+5.2f}% 26:{r0['ic_26']:+5.2f}% ALL:{r0['ic_all']:+5.2f}% (t={r0['ic_t']:+5.2f}) | "
              f"sk4h:{rs['ic_all']:+5.2f}% | D10-D1:{r0['ls_bps_all']:+5.1f}bps (t={r0['ls_t']:+4.2f}, sk4h:{rs['ls_bps_all']:+5.1f})")
    pd.DataFrame(ic_rows).to_csv(f"{DATA_DIR}/pillar_b_model_ic.csv", index=False)

    print("\n  Top-10 RIDGE_ALL mean coefficients:")
    for k, v in sorted(fis["RIDGE_ALL"].items(), key=lambda x: -abs(x[1]))[:10]:
        print(f"    {k:18s}: {v*1e4:+6.2f} bps/sd")
    print("  Top-10 LGBM_ALL mean gain importance:")
    tot_g = sum(fis["LGBM_ALL"].values()) + 1e-12
    for k, v in sorted(fis["LGBM_ALL"].items(), key=lambda x: -x[1])[:10]:
        print(f"    {k:18s}: {v/tot_g*100:5.1f}%")

    print("\n" + "="*125)
    print("SECTION 3: PORTFOLIO BACKTEST ($1000 DISCRETE, H=24h, L1 NO-TRADE BUFFER=30% RANK, TAKER 4.5bp+L2)")
    print("="*125)
    bt_rows = []
    all_trials = []
    for lbl in ["SIMPLE_PRIM_4F", "SIMPLE_NO_FUND_3F", "SIMPLE_FUND_VOL_3F", "SIMPLE_MICRO_4F",
                "RIDGE_ALL", "HUBER_ALL", "ELASTIC_ALL", "LGBM_ALL", "ENS_RIDGE_LGBM",
                "RIDGE_PRICE", "RIDGE_FUND", "RIDGE_VOL", "RIDGE_NO_FUND", "LGBM_NO_FUND", "ENS_NOFUND"]:
        w_df = build_portfolio_weights(preds[lbl], el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                       cost_taker, grid, mode="l1_band", param=0.30, top_k=6, reb_every=6, start_ts="2025-01-01")
        sim = simulate_discrete_portfolio(w_df, O, C, F, cost_taker, dl_set, equity_init=1000.0)
        pm_all = summarize_sim(sim, lbl, start_ts="2025-01-01", do_boot=True)
        pm_25 = summarize_sim(sim, lbl, start_ts="2025-01-01", end_ts="2025-12-31 23:59", do_boot=False)
        pm_26 = summarize_sim(sim, lbl, start_ts="2026-01-01", do_boot=False)
        all_trials.append(pm_all)
        print(f"  {fmt(pm_all)} | 25:{pm_25['cagr']*100:+5.0f}%({pm_25['sr']:+.2f}) 26:{pm_26['cagr']*100:+5.0f}%({pm_26['sr']:+.2f})")
        bt_rows.append({"label": lbl, "cagr_all": pm_all["cagr"], "sr_all": pm_all["sr"], "dd_all": pm_all["maxdd"],
                        "cagr_25": pm_25["cagr"], "sr_25": pm_25["sr"], "cagr_26": pm_26["cagr"], "sr_26": pm_26["sr"],
                        "gross_ann": pm_all["gross_ann"], "fund_ann": pm_all["fund_ann"], "cost_ann": pm_all["cost_ann"],
                        "to_daily": pm_all["to_daily"], "avg_legs": pm_all["avg_legs"]})

    best_model = max(bt_rows, key=lambda r: r["sr_all"])["label"]
    print(f"\n" + "="*125)
    print(f"SECTION 4: EXECUTION PARETO FRONTIER (NAIVE vs EMA vs L1 NO-TRADE BUFFER vs ADMM L1 QP) ON {best_model}")
    print("="*125)
    pareto_rows = []
    pm_use = preds[best_model]
    exec_grid = [
        ("Naive_12h_taker",     "naive",    0.0,  3,  "taker"),
        ("Naive_24h_taker",     "naive",    0.0,  6,  "taker"),
        ("Naive_48h_taker",     "naive",    0.0, 12,  "taker"),
        ("Naive_72h_taker",     "naive",    0.0, 18,  "taker"),
        ("EMA_rho0.5_24h",      "ema",      0.50, 6,  "taker"),
        ("EMA_rho0.25_24h",     "ema",      0.25, 6,  "taker"),
        ("EMA_rho0.10_24h",     "ema",      0.10, 6,  "taker"),
        ("L1Buf_0.15_24h",      "l1_band",  0.15, 6,  "taker"),
        ("L1Buf_0.25_24h",      "l1_band",  0.25, 6,  "taker"),
        ("L1Buf_0.35_24h",      "l1_band",  0.35, 6,  "taker"),
        ("L1Buf_0.45_24h",      "l1_band",  0.45, 6,  "taker"),
        ("L1Buf_0.35_48h",      "l1_band",  0.35, 12, "taker"),
        ("L1Buf_0.35_72h",      "l1_band",  0.35, 18, "taker"),
        ("L1QP_lam0.5_24h",     "gp_l1_qp", 0.5,  6,  "taker"),
        ("L1QP_lam1.5_24h",     "gp_l1_qp", 1.5,  6,  "taker"),
        ("L1QP_lam3.0_24h",     "gp_l1_qp", 3.0,  6,  "taker"),
        ("L1QP_lam6.0_24h",     "gp_l1_qp", 6.0,  6,  "taker"),
        ("L1Buf_0.35_24h_mkr",  "l1_band",  0.35, 6,  "maker"),
        ("L1Buf_0.35_24h_mkrA", "l1_band",  0.35, 6,  "maker_adv"),
        ("L1QP_lam3.0_24h_mkr", "gp_l1_qp", 3.0,  6,  "maker"),
        ("Naive_24h_maker",     "naive",    0.0,  6,  "maker"),
    ]
    for elbl, emode, epar, ereb, ecost in exec_grid:
        cmap = cost_taker if ecost == "taker" else (cost_maker if ecost == "maker" else cost_maker_adv)
        w_df = build_portfolio_weights(pm_use, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                       cmap, grid, mode=emode, param=epar, top_k=6, reb_every=ereb, start_ts="2025-01-01")
        sim = simulate_discrete_portfolio(w_df, O, C, F, cmap, dl_set, equity_init=1000.0)
        pm_all = summarize_sim(sim, elbl, start_ts="2025-01-01", do_boot=True)
        pm_25 = summarize_sim(sim, elbl, start_ts="2025-01-01", end_ts="2025-12-31 23:59", do_boot=False)
        pm_26 = summarize_sim(sim, elbl, start_ts="2026-01-01", do_boot=False)
        all_trials.append(pm_all)
        print(f"  {fmt(pm_all)} | 25:{pm_25['cagr']*100:+5.0f}%({pm_25['sr']:+.2f}) 26:{pm_26['cagr']*100:+5.0f}%({pm_26['sr']:+.2f})")
        pareto_rows.append({"exec": elbl, "mode": emode, "param": epar, "reb_h": ereb*4, "cost": ecost,
                            "cagr_all": pm_all["cagr"], "sr_all": pm_all["sr"], "dd_all": pm_all["maxdd"],
                            "cagr_25": pm_25["cagr"], "sr_25": pm_25["sr"], "cagr_26": pm_26["cagr"], "sr_26": pm_26["sr"],
                            "gross_ann": pm_all["gross_ann"], "fund_ann": pm_all["fund_ann"], "cost_ann": pm_all["cost_ann"],
                            "to_daily": pm_all["to_daily"]})
    pd.DataFrame(bt_rows).to_csv(f"{DATA_DIR}/pillar_b_models_bt.csv", index=False)
    pd.DataFrame(pareto_rows).to_csv(f"{DATA_DIR}/pillar_b_pareto.csv", index=False)

    print("\n" + "="*125)
    print("SECTION 5: HORIZON SWEEP (H = 12h, 24h, 48h target, L1 buffer=0.35, taker)")
    print("="*125)
    X_all = build_matrix(z_feats, g_all, el)
    for H, reb in [(3, 3), (6, 6), (12, 12)]:
        fwdH, _, _, _ = compute_targets(panel, fc, horizon_bars=H, skip_bars=0)
        for mk in ("ridge", "lgbm"):
            pmH, _ = walk_forward_predict(X_all, fwdH.values, el_mat, grid, g_all, model_kind=mk,
                                          horizon_bars=H, embargo_bars=max(6, H), train_stride=6, pred_stride=reb)
            wH = build_portfolio_weights(pmH, el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                         cost_taker, grid, mode="l1_band", param=0.35, top_k=6, reb_every=reb)
            sH = simulate_discrete_portfolio(wH, O, C, F, cost_taker, dl_set, equity_init=1000.0)
            p_all = summarize_sim(sH, f"{mk}_H{H*4}h", start_ts="2025-01-01", do_boot=True)
            p_26 = summarize_sim(sH, f"{mk}_H{H*4}h_26", start_ts="2026-01-01", do_boot=False)
            ic_r = eval_pred_ic(pmH, fwdH.values, grid, f"{mk}_H{H*4}h", stride=reb)
            print(f"  {fmt(p_all)} | IC {ic_r['ic_all']:+5.2f}% | 26:{p_26['cagr']*100:+5.0f}%({p_26['sr']:+.2f})")

    n_trials = len(all_trials)
    sr_daily_list = [p["sr"] / np.sqrt(365.0) for p in all_trials if np.isfinite(p.get("sr", np.nan))]
    sr_trials_std = float(np.std(sr_daily_list, ddof=1)) if len(sr_daily_list) > 2 else None
    print(f"\n" + "="*125)
    print(f"SECTION 6: STRESS TESTS, DEFLATED SHARPE (N_trials={n_trials}, cross-trial SR std={sr_trials_std:.4f}) & ORTHOGONALITY vs PILLAR 1B")
    print("="*125)
    check_list = list(dict.fromkeys([best_model, "RIDGE_ALL", "LGBM_ALL", "ENS_RIDGE_LGBM", "RIDGE_NO_FUND", "ENS_NOFUND", "SIMPLE_PRIM_4F", "SIMPLE_FUND_VOL_3F"]))
    for lbl in check_list:
        w_df = build_portfolio_weights(preds[lbl], el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                       cost_taker, grid, mode="l1_band", param=0.35, top_k=6, reb_every=6, start_ts="2025-01-01")
        sim = simulate_discrete_portfolio(w_df, O, C, F, cost_taker, dl_set, equity_init=1000.0)
        pm_d = summarize_sim(sim, lbl, start_ts="2025-01-01", n_trials=n_trials, sr_trials_std=sr_trials_std, do_boot=True)
        ortho = orthogonality_regression(pm_d["daily_rets"], p1b_daily, btc_daily)
        print(f"  {lbl:20s} | CAGR {pm_d['cagr']*100:+6.1f}% [{pm_d['cagr_lo']*100:+.0f},{pm_d['cagr_hi']*100:+.0f}] | "
              f"SR {pm_d['sr']:+5.2f} (SR* {pm_d['sr_star']:+.2f}, DSR {pm_d['dsr']:.3f}) | "
              f"alpha {ortho['alpha_ann']*100:+5.1f}% (t={ortho['alpha_t']:+.2f}) | cBTC {ortho['corr_btc']:+.2f} | cP1B {ortho['corr_p1b']:+.2f}")

    print(f"\n--- Deep Robustness Suite on {best_model} (L1Buf=0.35, 24h) ---")
    w_best = build_portfolio_weights(preds[best_model], el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                     cost_taker, grid, mode="l1_band", param=0.35, top_k=6, reb_every=6, start_ts="2025-01-01")
    w_no_p1b = build_portfolio_weights(preds[best_model], el_mat, f_ann_mat, vr_mat, hist_cnt_mat, coins, rets_mat,
                                       cost_taker, grid, mode="l1_band", param=0.35, top_k=6, reb_every=6,
                                       exclude_p1b_zone=True, start_ts="2025-01-01")
    for rlbl, w_u, cmap, eq_i, dly, cm in [
        ("Base_$1000_taker",     w_best,   cost_taker,     1000, 0, 1.0),
        ("Maker_1.5bp+0.25hs",   w_best,   cost_maker,     1000, 0, 1.0),
        ("MakerAdv_1.5bp+0.5hs", w_best,   cost_maker_adv, 1000, 0, 1.0),
        ("Delay_1bar_4h",        w_best,   cost_taker,     1000, 1, 1.0),
        ("Cost_2x_stress",       w_best,   cost_taker,     1000, 0, 2.0),
        ("Account_$500",         w_best,   cost_taker,      500, 0, 1.0),
        ("Excl_P1B_zone",        w_no_p1b, cost_taker,     1000, 0, 1.0),
    ]:
        s_r = simulate_discrete_portfolio(w_u, O, C, F, cmap, dl_set, equity_init=float(eq_i), exec_delay_bars=dly, cost_mult=cm)
        p_r = summarize_sim(s_r, rlbl, start_ts="2025-01-01", do_boot=True)
        p_26 = summarize_sim(s_r, rlbl, start_ts="2026-01-01", do_boot=False)
        print(f"  {fmt(p_r)} | 26:{p_26['cagr']*100:+5.0f}%({p_26['sr']:+.2f}) | Liq={p_r['liq']}")

    sim_best = simulate_discrete_portfolio(w_best, O, C, F, cost_taker, dl_set, equity_init=1000.0)
    print(f"\n--- Quarterly Breakdown: {best_model} (L1Buf=0.35, 24h, taker) ---")
    s_b = sim_best[sim_best.index >= "2025-01-01"]
    for q, g in s_b.groupby(s_b.index.to_period("Q")):
        pmq = perf_metrics(g["ret"], name=str(q), do_boot=False)
        print(f"  {str(q)}: ret {pmq['tot_ret']*100:+6.2f}% | SR {pmq['sr']:+5.2f} | DD {pmq['maxdd']*100:5.1f}% | "
              f"Gr {g['gross_ret'].sum()*100:+5.2f}% Fn {g['fund_ret'].sum()*100:+5.2f}% Cs {-g['cost_ret'].sum()*100:+5.2f}%")

    print("\n" + "="*125)
    print("SECTION 7: CROSS-VENUE HL-BINANCE BASIS FEATURE ABLATION (Jun - Dec 2026 ONLY, 7m window)")
    print("="*125)
    for fn, bdf in basis_feats.items():
        xv = bdf.values
        ics = []
        for t in range(int(np.searchsorted(grid, pd.Timestamp("2026-06-01", tz="UTC"))), len(grid) - 10, 6):
            m = el_mat[t]
            x, y = xv[t, m], y24[t, m]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() >= 15:
                c = spearmanr(x[ok], y[ok]).statistic
                if np.isfinite(c): ics.append(c)
        mu, tw = newey_west_tstat(np.array(ics) * 100)
        print(f"  {fn:22s}: IC = {mu:+5.2f}% (NW t = {tw:+.2f}, N={len(ics)} days)")

    pd.to_pickle({"preds": preds, "fis": fis, "best_model": best_model, "ic_rows": ic_rows, "bt_rows": bt_rows, "pareto_rows": pareto_rows},
                 f"{DATA_DIR}/pillar_b_results.pkl")
    print(f"\nDONE Pillar B in {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
