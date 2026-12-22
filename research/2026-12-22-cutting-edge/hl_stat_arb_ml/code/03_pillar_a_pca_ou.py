#!/usr/bin/env python3
"""Pillar A: Avellaneda-Lee Rolling PCA Residual Stat-Arb vs Explicit Factor Neutralization (BTC+ETH+SOL+ALT).
Strictly causal, survivorship-free (native HL crypto perps only, HIP-3 excluded).
Tests:
- K=0 (raw), BTC_1F, EXPLICIT_4F (BTC+ETH+SOL+EW_ALT, shrunk betas), PCA_1F, PCA_3F, PCA_5F, PCA_3F_SAMPLE
- Rolling Ledoit-Wolf PCA explained variance, PC2-PC5 sector loadings, factor stability vs explicit
- Exact OU AR(1) MLE s-score & half-life
- Catalyst blowup ablation: raw vs |s|<=3.5 cap vs vol-spike/listing-age/funding filters
- L1 no-trade buffer / rebalance cadence (4h, 12h, 24h, 48h, 72h)
- Taker (4.5 bps + L2 half-spr) vs Maker (1.5 bps + adverse selection)
- Discrete $500 / $1,000 sim, PnL decomposition, DSR, block-bootstrap CIs, orthogonality vs Pillar 1B
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quant_utils import (
    BARS_PER_YEAR_4H, ledoit_wolf_corr, fit_ou_ar1_vectorized,
    perf_metrics, simulate_discrete_portfolio, replicate_pillar_1b,
    orthogonality_regression
)

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"

def build_factor_residuals(rets_np, vol_np, coins, mode="PCA_3F", W_fac=180, refresh=6,
                           min_daily_vol=200_000, use_lw=True, ridge_alpha=0.15):
    """Strictly causal rolling factor model & residuals.
    At every refresh step t (every 6 bars = 24h), fit factor loadings using trailing [t-W_fac, t).
    Hold those loadings fixed for the next 'refresh' bars [t, t+refresh) to compute strictly causal
    out-of-sample residuals r_{i,u}^perp (zero lookahead!)."""
    T, N = rets_np.shape
    resid_np = np.full((T, N), np.nan, dtype=np.float64)
    beta_mat = np.zeros((T, N, 4), dtype=np.float64)
    elig_mask = np.zeros((T, N), dtype=bool)
    coin_idx = {c: i for i, c in enumerate(coins)}
    majors = [coin_idx[c] for c in ("BTC", "ETH", "SOL") if c in coin_idx]

    vol_df = pd.DataFrame(vol_np)
    med_dvol = (vol_df.rolling(180, min_periods=60).median() * 6.0).values
    hist_cnt = np.cumsum(np.isfinite(rets_np).astype(np.int32), axis=0)

    evr_list = []
    stab_list = []
    prev_V = None
    last_diag = None

    for t in range(W_fac, T, refresh):
        t_end = min(T, t + refresh)
        win_r = rets_np[t - W_fac:t, :]
        valid_frac = np.isfinite(win_r).mean(axis=0)
        el = (valid_frac >= 0.90) & (med_dvol[t - 1] >= min_daily_vol) & (hist_cnt[t - 1] >= W_fac)
        if el.sum() < 15:
            continue
        el_idx = np.where(el)[0]
        elig_mask[t:t_end, el_idx] = True

        R_sub = np.where(np.isfinite(win_r[:, el_idx]), win_r[:, el_idx], 0.0)
        mu = R_sub.mean(axis=0, keepdims=True)
        sd = R_sub.std(axis=0, ddof=1, keepdims=True)
        sd = np.where(sd < 1e-8, 1.0, sd)
        Z = np.clip((R_sub - mu) / sd, -5.0, 5.0)
        R_win_c = Z * sd

        R_fwd = rets_np[t:t_end, :]
        R_fwd_clean = np.where(np.isfinite(R_fwd), R_fwd, 0.0)

        if mode == "RAW":
            ew_fwd = np.nanmean(R_fwd[:, el_idx], axis=1, keepdims=True)
            resid_np[t:t_end, el_idx] = R_fwd[:, el_idx] - ew_fwd
            beta_mat[t:t_end, el_idx, 0] = 1.0
            continue

        if mode in ("BTC_1F", "EXPLICIT_4F"):
            cols_f_win = []
            cols_f_fwd = []
            if "BTC" in coin_idx:
                bi = coin_idx["BTC"]
                cols_f_win.append(np.where(np.isfinite(win_r[:, bi]), win_r[:, bi], 0.0))
                cols_f_fwd.append(R_fwd_clean[:, bi])
            if mode == "EXPLICIT_4F":
                for mc in ("ETH", "SOL"):
                    if mc in coin_idx:
                        mi = coin_idx[mc]
                        cols_f_win.append(np.where(np.isfinite(win_r[:, mi]), win_r[:, mi], 0.0))
                        cols_f_fwd.append(R_fwd_clean[:, mi])
                alt_cols = [j for j in el_idx if j not in majors]
                if len(alt_cols) >= 5:
                    pos_in_el = [int(np.searchsorted(el_idx, j)) for j in alt_cols]
                    ew_alt_w = np.mean(R_sub[:, pos_in_el], axis=1)
                    ew_alt_f = np.mean(R_fwd_clean[:, alt_cols], axis=1)
                    cols_f_win.append(ew_alt_w)
                    cols_f_fwd.append(ew_alt_f)
            F_win = np.column_stack(cols_f_win)
            F_fwd = np.column_stack(cols_f_fwd)
            K = F_win.shape[1]
            F_c = F_win - F_win.mean(axis=0, keepdims=True)
            Fs = np.maximum(F_c.std(axis=0, ddof=1, keepdims=True), 1e-8)
            F_cw = np.clip(F_c / Fs, -5.0, 5.0) * Fs
            FtF = F_cw.T @ F_cw
            pen = ridge_alpha * np.diag(np.maximum(np.diag(FtF), 1e-10))
            B = np.linalg.solve(FtF + pen, F_cw.T @ R_win_c)
            res_fwd = R_fwd[:, el_idx] - (F_fwd @ B)
            resid_np[t:t_end, el_idx] = res_fwd
            for k in range(min(K, 4)):
                beta_mat[t:t_end, el_idx, k] = B[k, :]
            if prev_V is not None:
                prev_idx_arr, prev_B = prev_V
                com_a = np.intersect1d(prev_idx_arr, el_idx)
                if len(com_a) > 10:
                    p_pos = np.searchsorted(prev_idx_arr, com_a)
                    c_pos = np.searchsorted(el_idx, com_a)
                    corrs = []
                    for k in range(K):
                        a, b = prev_B[k, p_pos], B[k, c_pos]
                        if np.std(a) > 1e-8 and np.std(b) > 1e-8:
                            corrs.append(np.corrcoef(a, b)[0, 1])
                    if corrs:
                        stab_list.append(np.mean(corrs))
            prev_V = (el_idx, B)
            continue

        K = int(mode.split("_")[1][0])
        if use_lw:
            C_mat = ledoit_wolf_corr(Z)
        else:
            C_mat = np.corrcoef(Z, rowvar=False)
            C_mat = np.where(np.isfinite(C_mat), C_mat, 0.0)
            np.fill_diagonal(C_mat, 1.0)
        evals, evecs = np.linalg.eigh(C_mat)
        order = np.argsort(evals)[::-1]
        evals = evals[order]
        evecs = evecs[:, order]
        for k in range(min(K, evecs.shape[1])):
            mx = np.argmax(np.abs(evecs[:, k]))
            if evecs[mx, k] < 0:
                evecs[:, k] *= -1.0

        evr = evals / np.maximum(evals.sum(), 1e-12)
        evr_list.append(evr[:6])

        V_k = evecs[:, :K]
        Q = V_k / sd.T
        q_norms = np.maximum(np.linalg.norm(Q, axis=0, keepdims=True), 1e-12)
        Q_n = Q / q_norms
        F_win = R_win_c @ Q_n
        F_fwd = R_fwd_clean[:, el_idx] @ Q_n

        FtF = F_win.T @ F_win + 1e-10 * np.eye(K)
        B = np.linalg.solve(FtF, F_win.T @ R_win_c)
        res_fwd = R_fwd[:, el_idx] - (F_fwd @ B)
        resid_np[t:t_end, el_idx] = res_fwd
        for k in range(min(K, 4)):
            beta_mat[t:t_end, el_idx, k] = B[k, :]

        if prev_V is not None:
            prev_idx_arr, prev_Vk = prev_V
            com_a = np.intersect1d(prev_idx_arr, el_idx)
            if len(com_a) > 10:
                p_pos = np.searchsorted(prev_idx_arr, com_a)
                c_pos = np.searchsorted(el_idx, com_a)
                P = prev_Vk[p_pos, :]
                P = P / np.maximum(np.linalg.norm(P, axis=0, keepdims=True), 1e-12)
                C_sub = V_k[c_pos, :]
                C_sub = C_sub / np.maximum(np.linalg.norm(C_sub, axis=0, keepdims=True), 1e-12)
                corrs = [abs(np.dot(P[:, k], C_sub[:, k])) for k in range(K)]
                stab_list.append(np.mean(corrs))
        prev_V = (el_idx, V_k)
        last_diag = (el_idx, V_k, evr[:6], t)

    diag = {
        "mode": mode,
        "mean_evr": np.mean(evr_list, axis=0).tolist() if evr_list else [],
        "mean_stab": float(np.mean(stab_list)) if stab_list else np.nan,
        "last_diag": last_diag,
    }
    return resid_np, beta_mat, elig_mask, diag

def compute_ou_panel(resid_np, W_ou=180, step=1):
    """Strictly causal trailing OU AR(1) MLE on cumulative residuals over window W_ou."""
    T, N = resid_np.shape
    s_mat = np.full((T, N), np.nan, dtype=np.float64)
    hl_mat = np.full((T, N), np.nan, dtype=np.float64)
    kap_mat = np.full((T, N), np.nan, dtype=np.float64)
    r2_mat = np.full((T, N), np.nan, dtype=np.float64)
    for t in range(W_ou, T, step):
        win = resid_np[t - W_ou + 1:t + 1, :]
        ok = np.isfinite(win).mean(axis=0) >= 0.85
        if ok.sum() < 5:
            continue
        ok_idx = np.where(ok)[0]
        w_sub = np.where(np.isfinite(win[:, ok_idx]), win[:, ok_idx], 0.0)
        X = np.cumsum(w_sub, axis=0)
        ou = fit_ou_ar1_vectorized(X)
        t_end = min(T, t + step)
        s_mat[t:t_end, ok_idx] = ou["s_score"]
        hl_mat[t:t_end, ok_idx] = ou["half_life"] / 6.0
        kap_mat[t:t_end, ok_idx] = ou["kappa"] * 6.0
        r2_mat[t:t_end, ok_idx] = ou["r2"]
    return s_mat, hl_mat, kap_mat, r2_mat

def build_ou_target_weights(
    s_mat, hl_mat, elig_mask, vol_ratio_np, fund_ann_np, ret7d_np, hist_cnt_np,
    coins, beta_mat=None,
    s_entry=1.25, s_exit=0.25, s_cap=3.5, max_hl_days=10.0, min_hl_days=0.5,
    max_per_side=6, leg_w=0.08, gross_cap=1.0,
    use_s_cap=True, use_catalyst_filter=True, use_fund_filter=True,
    min_age_bars=270, max_vol_ratio=4.0,
    f_lo=-2.00, f_hi=1.50,
    neutralize_factors=False,
    rebalance_every=1,
    l1_band=0.0,
    exclude_coins=None,
    start_bar=360,
):
    T, N = s_mat.shape
    W = np.zeros((T, N), dtype=np.float64)
    state = np.zeros(N, dtype=np.int8)
    excl = np.zeros(N, dtype=bool)
    if exclude_coins:
        for i, c in enumerate(coins):
            if c in exclude_coins:
                excl[i] = True

    w_prev = np.zeros(N, dtype=np.float64)
    for t in range(start_bar, T):
        if (t - start_bar) % rebalance_every != 0:
            W[t] = w_prev
            continue

        s = s_mat[t]
        hl = hl_mat[t]
        el = elig_mask[t] & (~excl) & np.isfinite(s) & np.isfinite(hl)
        el &= (hl >= min_hl_days) & (hl <= max_hl_days)

        s_ok_entry = el.copy()
        if use_s_cap:
            s_ok_entry &= (np.abs(s) <= s_cap)
        if use_catalyst_filter:
            s_ok_entry &= (hist_cnt_np[t] >= min_age_bars)
            vr = vol_ratio_np[t]
            s_ok_entry &= np.isfinite(vr) & (vr <= max_vol_ratio)
            r7 = ret7d_np[t]
            s_ok_entry &= np.isfinite(r7) & (r7 > -0.50) & (r7 < 1.20)
        if use_fund_filter:
            fa = fund_ann_np[t]
            f_bad = np.isfinite(fa) & ((fa < f_lo) | (fa > f_hi))
            s_ok_entry &= (~f_bad)

        for j in range(N):
            if state[j] == 1:
                if (not np.isfinite(s[j])) or (not elig_mask[t, j]) or (s[j] >= -s_exit) or (use_s_cap and s[j] < -5.5):
                    state[j] = 0
            elif state[j] == -1:
                if (not np.isfinite(s[j])) or (not elig_mask[t, j]) or (s[j] <= s_exit) or (use_s_cap and s[j] > 5.5):
                    state[j] = 0

        cur_longs = int((state == 1).sum())
        cur_shorts = int((state == -1).sum())
        if cur_longs < max_per_side:
            cand_l = np.where((state == 0) & s_ok_entry & (s <= -s_entry))[0]
            if len(cand_l) > 0:
                order_l = cand_l[np.argsort(s[cand_l])]
                for j in order_l[:max_per_side - cur_longs]:
                    state[j] = 1
        if cur_shorts < max_per_side:
            cand_s = np.where((state == 0) & s_ok_entry & (s >= s_entry))[0]
            if len(cand_s) > 0:
                order_s = cand_s[np.argsort(-s[cand_s])]
                for j in order_s[:max_per_side - cur_shorts]:
                    state[j] = -1

        w_raw = np.zeros(N, dtype=np.float64)
        l_idx = np.where(state == 1)[0]
        s_idx = np.where(state == -1)[0]
        if len(l_idx) > 0 and len(s_idx) > 0:
            side_budget = min(gross_cap / 2.0, leg_w * max(len(l_idx), len(s_idx)))
            w_raw[l_idx] = +side_budget / len(l_idx)
            w_raw[s_idx] = -side_budget / len(s_idx)
            if neutralize_factors and beta_mat is not None and (len(l_idx) + len(s_idx)) >= 6:
                act = np.concatenate([l_idx, s_idx])
                B_sub = beta_mat[t, act, :2]
                C_eq = np.vstack([np.ones(len(act)), B_sub.T])
                w_a = w_raw[act]
                try:
                    w_p = w_a - C_eq.T @ np.linalg.pinv(C_eq @ C_eq.T + 1e-6 * np.eye(C_eq.shape[0])) @ (C_eq @ w_a)
                    gs = np.abs(w_p).sum()
                    if gs > 1e-6:
                        w_p *= min(gross_cap, np.abs(w_a).sum()) / gs
                    w_raw[act] = w_p
                except Exception:
                    pass

        if l1_band > 0:
            w_tgt = w_prev.copy()
            for j in range(N):
                if w_raw[j] == 0.0:
                    w_tgt[j] = 0.0
                elif w_prev[j] == 0.0:
                    w_tgt[j] = w_raw[j]
                elif abs(w_raw[j] - w_prev[j]) >= l1_band:
                    w_tgt[j] = w_raw[j]
            w_prev = w_tgt
        else:
            w_prev = w_raw
        W[t] = w_prev

    return pd.DataFrame(W, index=None, columns=coins)

def summarize(sim_df, name, start_ts=None, end_ts=None, n_trials=1, do_boot=True):
    s = sim_df.copy()
    if start_ts is not None:
        s = s[s.index >= start_ts]
    if end_ts is not None:
        s = s[s.index <= end_ts]
    pm = perf_metrics(s["ret"], name=name, n_trials=n_trials, do_boot=do_boot)
    n_days = max(1, pm["n_days"])
    pm["gross_ann"] = float(s["gross_ret"].sum() * 365.0 / n_days)
    pm["fund_ann"] = float(s["fund_ret"].sum() * 365.0 / n_days)
    pm["cost_ann"] = float(s["cost_ret"].sum() * 365.0 / n_days)
    pm["to_daily"] = float(s["turnover"].sum() / n_days)
    pm["avg_legs"] = float(s["n_legs"].mean())
    pm["avg_glev"] = float(s["gross_lev"].mean())
    pm["liq"] = bool(sim_df.attrs.get("liquidated", False))
    pm["n_trades"] = int(sim_df.attrs.get("n_trades", 0))
    return pm

def fmt_row(pm):
    ci = f"[{pm.get('cagr_lo', np.nan)*100:+.0f},{pm.get('cagr_hi', np.nan)*100:+.0f}]" if np.isfinite(pm.get("cagr_lo", np.nan)) else "n/a"
    return (f"{pm['name']:30s} | CAGR {pm['cagr']*100:+6.1f}% {ci:11s} | SR {pm['sr']:+5.2f} | "
            f"DD {pm['maxdd']*100:5.1f}% | Gr {pm['gross_ann']*100:+5.1f} Fn {pm['fund_ann']*100:+5.1f} Cs {-pm['cost_ann']*100:+5.1f} | "
            f"TO {pm['to_daily']:.2f}x/d | Lg {pm['avg_legs']:4.1f}")

def main():
    t0 = time.time()
    panel = pd.read_pickle(f"{DATA_DIR}/panel_4h_unified.pkl")
    grid = panel["grid"]
    coins = panel["coins"]
    open_df = panel["open"]
    close_df = panel["close"]
    vol_df = panel["vol_usd"]
    fund_df = panel["fund_4h"]
    dl_set = panel["delisted_set"]
    cost_taker = panel["cost_taker_map"]
    cost_maker = panel["cost_maker_map"]

    print(f"Loaded panel: {len(grid)} bars x {len(coins)} native HL crypto perps (delisted={len(dl_set)}), "
          f"{grid[0].strftime('%Y-%m-%d')} -> {grid[-1].strftime('%Y-%m-%d')}")
    print(f"Funding coverage (>=2000 bars): {sum(1 for v in panel['fund_counts'].values() if v>=2000)} coins")

    rets_df = close_df.pct_change(fill_method=None)
    rets_np = rets_df.values.astype(np.float64)
    rets_est = np.where(np.abs(rets_np) < 3.0, rets_np, np.nan)
    vol_np = vol_df.values.astype(np.float64)
    fund_ann_np = (fund_df.values.astype(np.float64)) * BARS_PER_YEAR_4H
    hist_cnt_np = np.cumsum(np.isfinite(rets_np).astype(np.int32), axis=0)
    vol_24h = vol_df.rolling(6, min_periods=3).mean()
    vol_14d = vol_df.rolling(84, min_periods=24).mean()
    vol_ratio_np = (vol_24h / vol_14d.replace(0, np.nan)).values
    ret7d_np = (close_df / close_df.shift(42) - 1.0).values

    btc_daily = (1.0 + close_df["BTC"].pct_change(fill_method=None).fillna(0.0)).resample("1D").prod() - 1.0
    p1b_4h = replicate_pillar_1b(close_df, open_df, fund_df, vol_df, cost_taker, start_ts="2024-11-01")
    p1b_daily = (1.0 + p1b_4h).resample("1D").prod() - 1.0
    p1b_25 = perf_metrics(p1b_4h[(p1b_4h.index >= "2025-01-01") & (p1b_4h.index < "2026-01-01")], name="Pillar1B_2025", do_boot=False)
    p1b_26 = perf_metrics(p1b_4h[p1b_4h.index >= "2026-01-01"], name="Pillar1B_2026", do_boot=False)
    print(f"Benchmark Pillar 1B replication: 2025 CAGR {p1b_25['cagr']*100:+.1f}% (SR {p1b_25['sr']:+.2f}), "
          f"2026 OOS CAGR {p1b_26['cagr']*100:+.1f}% (SR {p1b_26['sr']:+.2f})")

    print("\n" + "="*120)
    print("SECTION 1: HEAD-TO-HEAD FACTOR MODELS (RAW vs BTC_1F vs EXPLICIT_4F vs PCA_1/3/5 vs PCA_3F_SAMPLE)")
    print("="*120)
    modes = [
        ("RAW", True),
        ("BTC_1F", True),
        ("EXPLICIT_4F", True),
        ("PCA_1F", True),
        ("PCA_3F", True),
        ("PCA_5F", True),
        ("PCA_3F_SAMPLE", False),
    ]
    cache = {}
    all_trials = []
    for mode, use_lw in modes:
        res_np, b_mat, el_mask, diag = build_factor_residuals(
            rets_est, vol_np, coins, mode=mode, W_fac=180, refresh=6, min_daily_vol=200_000, use_lw=use_lw
        )
        s_mat, hl_mat, kap_mat, r2_mat = compute_ou_panel(res_np, W_ou=180, step=1)
        cache[mode] = (res_np, b_mat, el_mask, s_mat, hl_mat, kap_mat, r2_mat, diag)
        evr_str = ", ".join([f"{v*100:.1f}%" for v in diag["mean_evr"][:5]]) if diag["mean_evr"] else "n/a"
        print(f"Factor {mode:14s}: day-to-day stability = {diag['mean_stab']:.4f} | mean EVR[1..5] = [{evr_str}]")
        if mode == "PCA_3F" and diag["last_diag"] is not None:
            el_idx, V_k, evr6, lt = diag["last_diag"]
            print(f"  Latest PCA_3F ({grid[lt].strftime('%Y-%m-%d')}, N={len(el_idx)}, EVR={[round(x*100,1) for x in evr6[:5]]}%):")
            for k in range(3):
                order = np.argsort(V_k[:, k])
                pos = [(coins[el_idx[i]], round(float(V_k[i, k]), 3)) for i in order[-5:][::-1]]
                neg = [(coins[el_idx[i]], round(float(V_k[i, k]), 3)) for i in order[:5]]
                print(f"    PC{k+1} (+): {pos} | (-): {neg}")

    print("\n--- Head-to-Head OU Backtest (Taker 4.5bp+L2, 24h reb, L1 band=2%, |s|<=3.5, catalyst-safe, $1000) ---")
    sec1_rows = []
    for mode, _ in modes:
        res_np, b_mat, el_mask, s_mat, hl_mat, kap_mat, r2_mat, diag = cache[mode]
        w_df = build_ou_target_weights(
            s_mat, hl_mat, el_mask, vol_ratio_np, fund_ann_np, ret7d_np, hist_cnt_np,
            coins, beta_mat=b_mat, s_entry=1.25, s_exit=0.25, s_cap=3.5,
            max_hl_days=10.0, min_hl_days=0.5, max_per_side=6, leg_w=0.08, gross_cap=1.0,
            use_s_cap=True, use_catalyst_filter=True, use_fund_filter=True,
            neutralize_factors=False, rebalance_every=6, l1_band=0.02, start_bar=360
        )
        w_df.index = grid
        sim = simulate_discrete_portfolio(
            w_df, open_df, close_df, fund_df, cost_taker, dl_set,
            equity_init=1000.0, min_leg_usd=10.0, max_legs=14, max_leg_frac=0.15, max_gross=1.0
        )
        pm_full = summarize(sim, mode, start_ts="2024-11-01", do_boot=True)
        pm_25 = summarize(sim, mode, start_ts="2025-01-01", end_ts="2025-12-31 23:59", do_boot=False)
        pm_26 = summarize(sim, mode, start_ts="2026-01-01", do_boot=False)
        all_trials.append(pm_full)
        print(f"  {fmt_row(pm_full)} | 25:{pm_25['cagr']*100:+.0f}%({pm_25['sr']:+.2f}) 26:{pm_26['cagr']*100:+.0f}%({pm_26['sr']:+.2f})")
        sec1_rows.append({
            "mode": mode, "stability": diag["mean_stab"],
            "full_cagr": pm_full["cagr"], "full_sr": pm_full["sr"], "full_dd": pm_full["maxdd"],
            "cagr_2025": pm_25["cagr"], "sr_2025": pm_25["sr"],
            "cagr_2026": pm_26["cagr"], "sr_2026": pm_26["sr"], "dd_2026": pm_26["maxdd"],
            "gross_ann": pm_full["gross_ann"], "fund_ann": pm_full["fund_ann"], "cost_ann": pm_full["cost_ann"],
            "to_daily": pm_full["to_daily"], "avg_legs": pm_full["avg_legs"],
        })

    print("\n" + "="*120)
    print("SECTION 2: CATALYST BLOWUP ABLATION, CADENCE, L1 BAND, FACTOR-NEUT, MAKER VS TAKER, & STRESS TESTS")
    print("="*120)
    ablation_cfgs = [
        ("PCA3_unfilt_4h_taker",       "PCA_3F",      1.25, 0.25, False, False, False, False, 1,  0.00, "taker", 14.0, 1000, 0, 1.0, False),
        ("PCA3_sCap3.5_4h_taker",      "PCA_3F",      1.25, 0.25, True,  False, False, False, 1,  0.00, "taker", 14.0, 1000, 0, 1.0, False),
        ("PCA3_sCap+cat_4h_taker",     "PCA_3F",      1.25, 0.25, True,  True,  False, False, 1,  0.00, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_sCap+cat+fn_4h_taker",  "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 1,  0.00, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_12h_taker",             "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 3,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_24h_taker",             "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_48h_taker",             "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 12, 0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_72h_taker",             "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 18, 0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_24h_maker",             "PCA_3F",      1.25, 0.25, True,  True,  True,  False, 6,  0.02, "maker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_24h_betaNeut_taker",    "PCA_3F",      1.25, 0.25, True,  True,  True,  True,  6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_s1.5_ex0.0_24h_taker",  "PCA_3F",      1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_s1.5_ex0.0_48h_taker",  "PCA_3F",      1.50, 0.00, True,  True,  True,  False, 12, 0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_s1.75_ex0.0_24h_taker", "PCA_3F",      1.75, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA3_s1.5_ex0.0_24h_maker",  "PCA_3F",      1.50, 0.00, True,  True,  True,  False, 6,  0.02, "maker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_unfilt_4h_taker",       "EXPLICIT_4F", 1.25, 0.25, False, False, False, False, 1,  0.00, "taker", 14.0, 1000, 0, 1.0, False),
        ("EXP4_24h_betaNeut_taker",    "EXPLICIT_4F", 1.25, 0.25, True,  True,  True,  True,  6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_s1.5_ex0.0_24h_taker",  "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_s1.5_ex0.0_48h_taker",  "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 12, 0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_s1.5_ex0.0_72h_taker",  "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 18, 0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_s1.5_ex0.0_24h_maker",  "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "maker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_s1.75_ex0.0_24h_taker", "EXPLICIT_4F", 1.75, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("EXP4_24h_delay1_taker",      "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 1, 1.0, False),
        ("EXP4_24h_2xcost",            "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 2.0, False),
        ("EXP4_24h_500acct",           "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 500,  0, 1.0, False),
        ("EXP4_24h_activeOnly",        "EXPLICIT_4F", 1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, True),
        ("BTC1_s1.5_ex0.0_24h_taker",  "BTC_1F",      1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("PCA5_s1.5_ex0.0_24h_taker",  "PCA_5F",      1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
        ("RAW_s1.5_ex0.0_24h_taker",   "RAW",         1.50, 0.00, True,  True,  True,  False, 6,  0.02, "taker", 10.0, 1000, 0, 1.0, False),
    ]

    sec2_rows = []
    sims_dict = {}
    for cfg in ablation_cfgs:
        lbl, mode, s_ent, s_ex, scap, cat_on, fund_on, neut, reb, band, cmode, hl_max, eq_i, delay, cmult, act_only = cfg
        res_np, b_mat, el_mask, s_mat, hl_mat, kap_mat, r2_mat, _ = cache[mode]
        excl = dl_set if act_only else None
        w_df = build_ou_target_weights(
            s_mat, hl_mat, el_mask, vol_ratio_np, fund_ann_np, ret7d_np, hist_cnt_np,
            coins, beta_mat=b_mat, s_entry=s_ent, s_exit=s_ex, s_cap=3.5,
            max_hl_days=hl_max, min_hl_days=0.5, max_per_side=6, leg_w=0.08, gross_cap=1.0,
            use_s_cap=scap, use_catalyst_filter=cat_on, use_fund_filter=fund_on,
            neutralize_factors=neut, rebalance_every=reb, l1_band=band,
            exclude_coins=excl, start_bar=360
        )
        w_df.index = grid
        cmap = cost_taker if cmode == "taker" else cost_maker
        sim = simulate_discrete_portfolio(
            w_df, open_df, close_df, fund_df, cmap, dl_set,
            equity_init=float(eq_i), min_leg_usd=10.0, max_legs=14, max_leg_frac=0.15, max_gross=1.0,
            exec_delay_bars=delay, cost_mult=cmult
        )
        sims_dict[lbl] = sim
        pm_full = summarize(sim, lbl, start_ts="2024-11-01", do_boot=True)
        pm_25 = summarize(sim, lbl, start_ts="2025-01-01", end_ts="2025-12-31 23:59", do_boot=False)
        pm_26 = summarize(sim, lbl, start_ts="2026-01-01", do_boot=False)
        all_trials.append(pm_full)
        print(f"  {fmt_row(pm_full)} | 25:{pm_25['cagr']*100:+.0f}%({pm_25['sr']:+.2f}) 26:{pm_26['cagr']*100:+.0f}%({pm_26['sr']:+.2f})")
        sec2_rows.append({
            "label": lbl, "mode": mode, "cost": cmode, "reb_h": reb*4,
            "full_cagr": pm_full["cagr"], "full_sr": pm_full["sr"], "full_dd": pm_full["maxdd"],
            "cagr_2025": pm_25["cagr"], "sr_2025": pm_25["sr"],
            "cagr_2026": pm_26["cagr"], "sr_2026": pm_26["sr"],
            "gross_ann": pm_full["gross_ann"], "fund_ann": pm_full["fund_ann"], "cost_ann": pm_full["cost_ann"],
            "to_daily": pm_full["to_daily"], "avg_legs": pm_full["avg_legs"],
        })

    # Honest DSR & Orthogonality audit
    n_trials = len(all_trials)
    sr_list = [p["sr"] / np.sqrt(365.0) for p in all_trials if np.isfinite(p.get("sr", np.nan))]
    sr_trials_std = float(np.std(sr_list, ddof=1)) if len(sr_list) > 2 else None
    print(f"\n=== MULTIPLE-TESTING DSR & ORTHOGONALITY AUDIT (N_trials={n_trials}, cross-trial daily SR std={sr_trials_std:.4f}) ===")
    best_taker = max([r for r in sec2_rows if r["cost"] == "taker" and "delay" not in r["label"] and "2xcost" not in r["label"] and "active" not in r["label"]], key=lambda r: r["full_sr"])
    for lbl in [best_taker["label"], "PCA3_24h_taker", "PCA3_s1.5_ex0.0_24h_taker", "EXP4_s1.5_ex0.0_24h_taker", "EXP4_24h_betaNeut_taker", "EXP4_s1.5_ex0.0_24h_maker", "PCA3_24h_maker"]:
        if lbl in sims_dict:
            sim = sims_dict[lbl]
            pm_d = perf_metrics(sim[sim.index >= "2024-11-01"]["ret"], n_trials=n_trials, sr_trials_std=sr_trials_std, do_boot=True)
            ortho = orthogonality_regression(pm_d["daily_rets"], p1b_daily, btc_daily)
            print(f"  {lbl:30s} | SR {pm_d['sr']:+.2f} | SR* {pm_d['sr_star']:+.2f} | DSR {pm_d['dsr']:.3f} | "
                  f"alpha {ortho['alpha_ann']*100:+.1f}% (t={ortho['alpha_t']:+.2f}) | "
                  f"cBTC {ortho['corr_btc']:+.2f} | cP1B {ortho['corr_p1b']:+.2f}")

    top_lbl = best_taker["label"]
    print(f"\n=== QUARTERLY BREAKDOWN: {top_lbl} ===")
    ts = sims_dict[top_lbl][sims_dict[top_lbl].index >= "2024-11-01"]
    for q, g in ts.groupby(ts.index.to_period("Q")):
        pmq = perf_metrics(g["ret"], name=str(q), do_boot=False)
        print(f"  {str(q)}: ret {pmq['tot_ret']*100:+6.2f}% | SR {pmq['sr']:+5.2f} | DD {pmq['maxdd']*100:5.1f}% | "
              f"Gr {g['gross_ret'].sum()*100:+5.2f}% Fn {g['fund_ret'].sum()*100:+5.2f}% Cs {-g['cost_ret'].sum()*100:+5.2f}% | TO {g['turnover'].mean()*6:.2f}x/d")

    pd.DataFrame(sec1_rows).to_csv(f"{DATA_DIR}/pillar_a_factor_compare.csv", index=False)
    pd.DataFrame(sec2_rows).to_csv(f"{DATA_DIR}/pillar_a_ablation.csv", index=False)

    print("\n=== WINDOW SENSITIVITY (PCA_3F & EXPLICIT_4F, s_entry=1.50, ex=0.0, 24h taker) ===")
    for mode in ("PCA_3F", "EXPLICIT_4F"):
        for Wf, Wo in [(180, 90), (180, 180), (360, 180), (360, 360)]:
            r_np, b_m, e_m, _ = build_factor_residuals(rets_est, vol_np, coins, mode=mode, W_fac=Wf, refresh=6, use_lw=True)
            sm, hm, km, r2m = compute_ou_panel(r_np, W_ou=Wo, step=1)
            w_df = build_ou_target_weights(
                sm, hm, e_m, vol_ratio_np, fund_ann_np, ret7d_np, hist_cnt_np,
                coins, beta_mat=b_m, s_entry=1.50, s_exit=0.0, s_cap=3.5,
                max_hl_days=10.0, min_hl_days=0.5, max_per_side=6, leg_w=0.08, gross_cap=1.0,
                use_s_cap=True, use_catalyst_filter=True, use_fund_filter=True,
                rebalance_every=6, l1_band=0.02, start_bar=max(Wf, Wo)+6
            )
            w_df.index = grid
            sim = simulate_discrete_portfolio(w_df, open_df, close_df, fund_df, cost_taker, dl_set, equity_init=1000.0)
            pmf = summarize(sim, f"{mode}_Wf{Wf}_Wo{Wo}", start_ts="2025-01-01", do_boot=False)
            pm26 = summarize(sim, f"{mode}_Wf{Wf}_Wo{Wo}_26", start_ts="2026-01-01", do_boot=False)
            print(f"  {mode:11s} Wf={Wf} Wo={Wo}: 25-26 CAGR {pmf['cagr']*100:+6.1f}% (SR {pmf['sr']:+.2f}, DD {pmf['maxdd']*100:.1f}%) | "
                  f"2026 OOS CAGR {pm26['cagr']*100:+6.1f}% (SR {pm26['sr']:+.2f}) | TO {pmf['to_daily']:.2f}x/d")

    res3, b3, el3, s3, hl3, k3, r23, _ = cache["PCA_3F"]
    resE, bE, elE, sE, hlE, kE, r2E, _ = cache["EXPLICIT_4F"]
    pd.to_pickle({
        "pca3_resid": res3, "pca3_beta": b3, "pca3_elig": el3, "pca3_s": s3, "pca3_hl": hl3, "pca3_kap": k3, "pca3_r2": r23,
        "exp4_resid": resE, "exp4_beta": bE, "exp4_elig": elE, "exp4_s": sE, "exp4_hl": hlE, "exp4_kap": kE,
    }, f"{DATA_DIR}/factor_cache.pkl")
    print(f"\nSaved factor_cache.pkl. Total elapsed: {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
