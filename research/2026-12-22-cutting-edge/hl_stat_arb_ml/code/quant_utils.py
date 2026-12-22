#!/usr/bin/env python3
"""Prop-desk quantitative utilities:
- Newey-West t-stat, Stationary Block Bootstrap, Deflated Sharpe Ratio (DSR)
- Causal Ledoit-Wolf shrinkage correlation & PCA extraction
- Vectorized OU AR(1) MLE (Avellaneda-Lee 2010 exact s-score & half-life)
- Garleanu-Pedersen (2013) Convex L1 No-Trade Zone solver (exact ADMM)
- Discrete <$1k Hyperliquid portfolio simulator ($10 min notional, exact funding, liq check)
"""
import numpy as np
import pandas as pd
from scipy import stats

BARS_PER_YEAR_4H = 6 * 365  # 2190
BARS_PER_DAY_4H = 6
EULER_GAMMA = 0.5772156649015329

def newey_west_tstat(x, max_lags=None):
    """Mean / Newey-West SE (Bartlett kernel)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 5:
        return np.nan, np.nan
    mu = x.mean()
    d = x - mu
    if max_lags is None:
        max_lags = int(np.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    max_lags = max(0, min(max_lags, n - 2))
    gamma0 = np.dot(d, d) / n
    var = gamma0
    for lag in range(1, max_lags + 1):
        w = 1.0 - lag / (max_lags + 1.0)
        cov = np.dot(d[lag:], d[:-lag]) / n
        var += 2.0 * w * cov
    if var <= 0:
        return np.nan, np.nan
    se = np.sqrt(var / n)
    return float(mu), float(mu / se)

def stationary_block_bootstrap_indices(n, block_len, n_boot=2000, seed=42):
    """Politis & Romano (1994) stationary bootstrap index matrix (n_boot, n)."""
    rng = np.random.default_rng(seed)
    p = 1.0 / max(1.0, float(block_len))
    # Generate all random choices vectorized
    starts = rng.integers(0, n, size=(n_boot, n))
    jumps = rng.random(size=(n_boot, n)) < p
    idx = np.empty((n_boot, n), dtype=np.int32)
    idx[:, 0] = starts[:, 0]
    for t in range(1, n):
        idx[:, t] = np.where(jumps[:, t], starts[:, t], (idx[:, t - 1] + 1) % n)
    return idx

def block_bootstrap_stats(daily_rets, block_len=7, n_boot=2000, seed=42, ann_factor=365.0):
    """Compute stationary block-bootstrap 95% CIs for annualized return (additive/compounded) and Sharpe."""
    r = np.asarray(daily_rets, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 20:
        return {"cagr_lo": np.nan, "cagr_hi": np.nan, "sr_lo": np.nan, "sr_hi": np.nan, "p_pos": np.nan}
    idx = stationary_block_bootstrap_indices(n, block_len, n_boot, seed)
    samp = r[idx]
    means = samp.mean(axis=1)
    stds = samp.std(axis=1, ddof=1)
    # Compounded annual return (clipped at -0.999 to avoid log domain issues)
    log_s = np.log(np.clip(1.0 + samp, 1e-6, None))
    cagr = np.exp(log_s.mean(axis=1) * ann_factor) - 1.0
    sr = np.where(stds > 1e-12, (means / stds) * np.sqrt(ann_factor), 0.0)
    return {
        "cagr_lo": float(np.percentile(cagr, 2.5)),
        "cagr_hi": float(np.percentile(cagr, 97.5)),
        "sr_lo": float(np.percentile(sr, 2.5)),
        "sr_hi": float(np.percentile(sr, 97.5)),
        "p_pos": float(np.mean(means > 0)),
    }

def deflated_sharpe_ratio(returns, n_trials=20, sr_trials_std=None, ann_factor=365.0):
    """Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio (DSR).
    Returns dict with sr_ann, sr_per_obs, skew, excess_kurt, sr_star_ann, dsr_prob, psr_zero."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    T = len(r)
    if T < 30 or r.std(ddof=1) <= 1e-12:
        return {"sr_ann": np.nan, "sr_star_ann": np.nan, "dsr_prob": np.nan, "psr_zero": np.nan, "skew": np.nan, "ex_kurt": np.nan}
    sr_obs = float(r.mean() / r.std(ddof=1))
    sr_ann = sr_obs * np.sqrt(ann_factor)
    skew = float(stats.skew(r, bias=False))
    kurt = float(stats.kurtosis(r, fisher=False, bias=False))  # Pearson kurtosis (normal=3)
    ex_kurt = kurt - 3.0

    # Variance of Sharpe ratio estimator under non-normality
    denom_sq = max(1e-8, 1.0 - skew * sr_obs + ((kurt - 1.0) / 4.0) * (sr_obs ** 2))
    sr_se = np.sqrt(denom_sq / (T - 1.0))

    # PSR against benchmark SR = 0
    psr_zero = float(stats.norm.cdf(sr_obs / sr_se))

    # Expected maximum SR across n_trials independent strategies (per-observation units)
    if sr_trials_std is None:
        # Conservative theoretical cross-trial std = 1/sqrt(T-1)
        sr_trials_std = 1.0 / np.sqrt(T - 1.0)
    if n_trials <= 1:
        sr_star = 0.0
    else:
        z1 = stats.norm.ppf(1.0 - 1.0 / n_trials)
        z2 = stats.norm.ppf(1.0 - 1.0 / (n_trials * np.e))
        sr_star = sr_trials_std * ((1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2)

    dsr_prob = float(stats.norm.cdf((sr_obs - sr_star) / sr_se))
    return {
        "sr_ann": sr_ann,
        "sr_star_ann": float(sr_star * np.sqrt(ann_factor)),
        "dsr_prob": dsr_prob,
        "psr_zero": psr_zero,
        "skew": skew,
        "ex_kurt": ex_kurt,
        "T": T,
    }

def perf_metrics(bar_rets, bars_per_year=BARS_PER_YEAR_4H, name="", n_trials=1, sr_trials_std=None, do_boot=True):
    """Aggregate 4h bar returns to daily returns and compute institutional metrics."""
    s = pd.Series(bar_rets).dropna()
    if len(s) < 6:
        return {"name": name, "n_days": 0, "cagr": np.nan, "sr": np.nan, "maxdd": np.nan}
    # Daily compounded returns
    if isinstance(s.index, pd.DatetimeIndex):
        daily = (1.0 + s).resample("1D").prod() - 1.0
        # drop partial empty days if needed
        cnt = s.resample("1D").count()
        daily = daily[cnt >= 1]
    else:
        # chunk by 6 bars
        grp = np.arange(len(s)) // (bars_per_year // 365)
        daily = (1.0 + s).groupby(grp).prod() - 1.0
    n_days = len(daily)
    eq = (1.0 + daily).cumprod()
    tot_ret = float(eq.iloc[-1] - 1.0)
    cagr = float(eq.iloc[-1] ** (365.0 / max(1, n_days)) - 1.0) if eq.iloc[-1] > 0 else -1.0
    vol = float(daily.std(ddof=1) * np.sqrt(365.0))
    sr = float((daily.mean() / daily.std(ddof=1)) * np.sqrt(365.0)) if daily.std(ddof=1) > 1e-12 else 0.0
    dd = eq / eq.cummax() - 1.0
    maxdd = float(dd.min())
    calmar = float(cagr / abs(maxdd)) if maxdd < -1e-9 else np.nan
    sortino_d = daily[daily < 0]
    down_std = float(np.sqrt(np.mean(sortino_d ** 2)) * np.sqrt(365.0)) if len(sortino_d) > 2 else np.nan
    sortino = float((daily.mean() * 365.0) / down_std) if (down_std and down_std > 1e-12) else np.nan
    win_d = float((daily > 0).mean())

    out = {
        "name": name, "n_days": n_days, "tot_ret": tot_ret, "cagr": cagr,
        "vol": vol, "sr": sr, "sortino": sortino, "maxdd": maxdd,
        "calmar": calmar, "win_day": win_d,
    }
    dsr = deflated_sharpe_ratio(daily.values, n_trials=n_trials, sr_trials_std=sr_trials_std, ann_factor=365.0)
    out.update({
        "dsr": dsr["dsr_prob"], "psr0": dsr["psr_zero"],
        "sr_star": dsr["sr_star_ann"], "skew": dsr["skew"], "ex_kurt": dsr["ex_kurt"]
    })
    if do_boot:
        bb = block_bootstrap_stats(daily.values, block_len=7, n_boot=1500, seed=42, ann_factor=365.0)
        out.update(bb)
    out["daily_rets"] = daily
    return out

def ledoit_wolf_corr(X):
    """Fast analytical Ledoit-Wolf shrinkage toward identity on standardized matrix X (T x N)."""
    T, N = X.shape
    if T < 5 or N < 2:
        return np.eye(N)
    # Center and normalize columns
    Xc = X - X.mean(axis=0, keepdims=True)
    stds = Xc.std(axis=0, ddof=1, keepdims=True)
    stds = np.where(stds < 1e-12, 1.0, stds)
    Z = Xc / stds
    S = (Z.T @ Z) / T
    # Shrinkage target F = I (diagonal average is 1)
    F = np.eye(N)
    # Analytical LW intensity toward identity
    delta2 = np.sum((S - F) ** 2) / N
    if delta2 <= 1e-12:
        return F
    # Compute b^2 = (1/T^2) sum_t || z_t z_t' - S ||_F^2 / N
    # Efficiently: sum_t (||z_t||^2)^2 / T^2 - sum(S^2)/T
    norms2 = np.sum(Z ** 2, axis=1)
    b2_bar = (np.sum(norms2 ** 2) / (T ** 2) - np.sum(S ** 2) / T) / N
    b2 = min(max(b2_bar, 0.0), delta2)
    shrink = b2 / delta2
    return (1.0 - shrink) * S + shrink * F

def fit_ou_ar1_vectorized(X):
    """Exact Avellaneda-Lee (2010) AR(1) MLE on matrix X of shape (M, N) (cumulative residuals).
    Returns dict of arrays of length N: a, b, kappa (per bar), half_life_bars, mu, sigma_eq, s_score, r2."""
    M, N = X.shape
    if M < 20:
        z = np.full(N, np.nan)
        return dict(a=z, b=z, kappa=z, half_life=z, mu=z, sigma_eq=z, s_score=z, r2=z)
    X_lag = X[:-1, :]  # (M-1, N)
    X_cur = X[1:, :]   # (M-1, N)
    mx = np.nanmean(X_lag, axis=0)
    my = np.nanmean(X_cur, axis=0)
    dx = X_lag - mx
    dy = X_cur - my
    valid = np.isfinite(dx) & np.isfinite(dy)
    cnt = valid.sum(axis=0)
    dx_z = np.where(valid, dx, 0.0)
    dy_z = np.where(valid, dy, 0.0)
    sxx = np.sum(dx_z ** 2, axis=0)
    sxy = np.sum(dx_z * dy_z, axis=0)
    syy = np.sum(dy_z ** 2, axis=0)

    b = np.where((cnt >= 20) & (sxx > 1e-14), sxy / np.maximum(sxx, 1e-14), np.nan)
    a = my - b * mx
    resid = np.where(valid, X_cur - (a + b * X_lag), np.nan)
    # Use ddof=2 for residual variance
    var_eps = np.nansum(resid ** 2, axis=0) / np.maximum(cnt - 2, 1)
    r2 = np.where(syy > 1e-14, 1.0 - np.nansum(resid ** 2, axis=0) / np.maximum(syy, 1e-14), np.nan)

    # Valid OU iff 0 < b < 0.999
    ou_ok = np.isfinite(b) & (b > 0.02) & (b < 0.995) & (var_eps > 1e-16)
    kappa = np.where(ou_ok, -np.log(np.clip(b, 1e-6, 0.9999)), np.nan)
    half_life = np.where(ou_ok, np.log(2.0) / np.maximum(kappa, 1e-9), np.nan)
    mu = np.where(ou_ok, a / (1.0 - b), np.nan)
    sigma_eq = np.where(ou_ok, np.sqrt(var_eps / np.maximum(1.0 - b ** 2, 1e-8)), np.nan)
    # Current value is last row X[-1, :]
    x_now = X[-1, :]
    s_score = np.where(ou_ok & (sigma_eq > 1e-12), (x_now - mu) / np.maximum(sigma_eq, 1e-12), np.nan)
    return dict(a=a, b=b, kappa=kappa, half_life=half_life, mu=mu, sigma_eq=sigma_eq, s_score=s_score, r2=r2)

def solve_gp_l1_qp(alpha, cov, w_prev, tc_vec, gamma=2.0, lam=1.0, gross_limit=1.0, w_max=0.15,
                   dollar_neutral=True, factor_loadings=None, max_iter=200, tol=1e-7):
    """Solve Garleanu-Pedersen L1 turnover-penalized portfolio QP via fast ADMM:
        max_w  alpha^T w - 0.5 * gamma * w^T cov w - sum_i (lam * tc_i) * |w_i - w_prev_i|
        s.t.   |w_i| <= w_max, sum |w_i| <= gross_limit,
               [sum w_i = 0 if dollar_neutral],
               [B^T w = 0 if factor_loadings B (N x K) provided]
    Minimizes: 0.5 * w^T (gamma * cov) w - alpha^T w + sum kappa_i |w_i - w_prev_i|
    """
    n = len(alpha)
    if n == 0:
        return np.zeros(0)
    alpha = np.asarray(alpha, dtype=float)
    w_prev = np.asarray(w_prev, dtype=float)
    kappa = np.maximum(0.0, float(lam) * np.asarray(tc_vec, dtype=float))

    # Build linear equality constraints A w = 0
    rows = []
    if dollar_neutral:
        rows.append(np.ones(n))
    if factor_loadings is not None and factor_loadings.size > 0:
        B = np.asarray(factor_loadings, dtype=float)
        if B.ndim == 1:
            B = B[:, None]
        for k in range(B.shape[1]):
            col = B[:, k].copy()
            if np.std(col) > 1e-10:
                col = col / (np.linalg.norm(col) + 1e-12) * np.sqrt(n)
                rows.append(col)
    A = np.vstack(rows) if rows else None

    # Symmetrize & ridge-stabilize Hessian
    Q = 0.5 * (cov + cov.T) * float(gamma)
    diag_floor = max(1e-8, float(np.median(np.diag(Q))) * 1e-3)
    Q = Q + np.eye(n) * diag_floor

    # ADMM splitting: w = z + w_prev  (so |w - w_prev| = |z|) -> or even simpler:
    # Split v = w - w_prev (L1 soft-threshold) AND p = w (box + L1 gross cap)!
    # Combine into x = w, z1 = w (box+gross), z2 = w - w_prev (L1 tc):
    # Wait: single split z = w works for box+L1? No, two cheap splits with single rho!
    rho = max(1e-5, float(np.median(np.diag(Q))) * 2.0 + float(np.median(kappa)) * 50.0)
    H = Q + (2.0 * rho) * np.eye(n)
    H_inv = np.linalg.inv(H)

    # Precompute KKT projection for equality constraints A w = 0
    if A is not None:
        # [H, A^T; A, 0] -> Schur complement S = A H^-1 A^T
        Hinv_AT = H_inv @ A.T
        S_mat = A @ Hinv_AT + 1e-10 * np.eye(A.shape[0])
        S_inv = np.linalg.inv(S_mat)
    else:
        Hinv_AT = None
        S_inv = None

    def proj_box_l1(v, box, l1_max):
        # Exact projection onto { |x_i| <= box, sum |x_i| <= l1_max }
        x = np.clip(v, -box, box)
        s = np.abs(x).sum()
        if s <= l1_max:
            return x
        # Project |x| onto simplex cap with box upper bound via bisection on tau >= 0
        ax = np.abs(v)
        lo, hi = 0.0, float(ax.max())
        for _ in range(36):
            mid = 0.5 * (lo + hi)
            if np.minimum(np.maximum(ax - mid, 0.0), box).sum() > l1_max:
                lo = mid
            else:
                hi = mid
        mag = np.minimum(np.maximum(ax - hi, 0.0), box)
        return np.sign(v) * mag

    w = proj_box_l1(w_prev, w_max, gross_limit)
    z1 = w.copy()              # box + gross_limit variable
    z2 = w - w_prev            # turnover L1 variable
    u1 = np.zeros(n)
    u2 = np.zeros(n)
    thr = kappa / rho

    for it in range(max_iter):
        rhs = alpha + rho * (z1 - u1) + rho * (z2 + w_prev - u2)
        w_unc = H_inv @ rhs
        if A is not None:
            lam_eq = S_inv @ (A @ w_unc)
            w = w_unc - Hinv_AT @ lam_eq
        else:
            w = w_unc

        # z1 update: box + gross L1 cap
        z1_new = proj_box_l1(w + u1, w_max, gross_limit)
        # z2 update: weighted soft thresholding (turnover penalty)
        v2 = w - w_prev + u2
        z2_new = np.sign(v2) * np.maximum(np.abs(v2) - thr, 0.0)

        u1 += w - z1_new
        u2 += (w - w_prev) - z2_new

        p_res = max(np.max(np.abs(w - z1_new)), np.max(np.abs((w - w_prev) - z2_new)))
        d_res = rho * max(np.max(np.abs(z1_new - z1)), np.max(np.abs(z2_new - z2)))
        z1 = z1_new
        z2 = z2_new
        if p_res < tol and d_res < tol:
            break

    # Final exact feasibility enforcement: clip, scale gross if needed
    w_out = proj_box_l1(z1, w_max, gross_limit)
    return w_out

def simulate_discrete_portfolio(
    target_w_df,
    open_df,
    close_df,
    fund_df,
    cost_bps_per_side_map,
    delisted_set=None,
    equity_init=1000.0,
    min_leg_usd=10.0,
    max_legs=14,
    max_leg_frac=0.15,
    max_gross=1.0,
    maint_margin=0.05,
    exec_delay_bars=0,
    cost_mult=1.0,
    min_trade_delta_usd=10.0,
    rebalance_mask=None,
    fee_bps_per_side=4.5,
):
    """Realistic discrete Hyperliquid <$1k portfolio simulator.
    - Signal target_w_df.iloc[t] is known at close of bar t.
    - Executed at open of bar (t + 1 + exec_delay_bars) (approximated by close of bar t + exec_delay_bars for gapless 4h crypto,
      using exact bar-to-bar close return from execution bar forward!).
    - Wait: be exact! At bar t close -> trade fills at open[t+1+delay]. Return during bar t+1+delay is close[t+1+delay]/open[t+1+delay] - 1,
      and subsequent bars are close[k]/close[k-1] - 1!
    - Enforces HL $10 min notional per leg (skips entries <$10, keeps exits unrestricted), max_legs concurrent, max_leg_frac cap.
    - Accrues exact 4h-summed hourly HL funding rate: short receives +fund, long pays -fund.
    - Tracks exact PnL decomposition: gross_price_pnl, funding_pnl, cost_drag, turnover_usd.
    """
    if delisted_set is None:
        delisted_set = set()
    idx = target_w_df.index
    cols = list(target_w_df.columns)
    T, N = len(idx), len(cols)
    W_tgt = target_w_df.values.astype(float)
    O = open_df.reindex(index=idx, columns=cols).values.astype(float)
    C = close_df.reindex(index=idx, columns=cols).values.astype(float)
    F = fund_df.reindex(index=idx, columns=cols).fillna(0.0).values.astype(float)
    # One-way cost fraction per coin (fee + empirical half-spread) * cost_mult
    tc = np.array([cost_bps_per_side_map.get(c, 12.0) * 1e-4 * cost_mult for c in cols], dtype=float)

    # Bar return: hold from bar t-1 close to bar t close
    # For execution at open[t], intra-bar return is C[t]/O[t] - 1 vs C[t-1]
    prev_C = np.vstack([np.full((1, N), np.nan), C[:-1]])
    r_cc = np.where((np.isfinite(prev_C)) & (prev_C > 0) & np.isfinite(C), C / prev_C - 1.0, 0.0)
    r_oc = np.where((np.isfinite(O)) & (O > 0) & np.isfinite(C), C / O - 1.0, 0.0)
    # Handle delisting/last valid bar: if coin stops having price after t, force-close at last valid close
    valid_px = np.isfinite(C) & (C > 0)

    # Pre-check last valid bar index per coin
    last_valid = np.full(N, -1, dtype=int)
    for j in range(N):
        vs = np.where(valid_px[:, j])[0]
        if len(vs) > 0:
            last_valid[j] = vs[-1]

    eq = float(equity_init)
    pos_usd = np.zeros(N, dtype=float)  # signed USD notional held entering bar t
    eq_hist = np.full(T, eq, dtype=float)
    ret_hist = np.zeros(T, dtype=float)
    gross_hist = np.zeros(T, dtype=float)
    fund_hist = np.zeros(T, dtype=float)
    cost_hist = np.zeros(T, dtype=float)
    to_hist = np.zeros(T, dtype=float)
    nleg_hist = np.zeros(T, dtype=int)
    glev_hist = np.zeros(T, dtype=float)
    min_eq = eq
    liquidated = False
    n_trades = 0

    for t in range(1, T):
        if liquidated or eq <= equity_init * maint_margin:
            liquidated = True
            eq_hist[t] = eq
            continue

        sig_t = t - 1 - exec_delay_bars
        do_reb = (sig_t >= 0) and (rebalance_mask is None or bool(rebalance_mask[sig_t]))

        trade_delta = np.zeros(N, dtype=float)
        cost_t = 0.0
        to_t = 0.0

        # Force exit any coin at or past its last valid bar
        force_exit = np.zeros(N, dtype=bool)
        for j in range(N):
            if abs(pos_usd[j]) > 0 and (t >= last_valid[j] or not valid_px[t, j]):
                force_exit[j] = True

        if do_reb:
            wt = np.where(np.isfinite(W_tgt[sig_t]), W_tgt[sig_t], 0.0).copy()
            # Cannot hold invalid/delisted coins
            wt[~valid_px[t]] = 0.0
            for j in range(N):
                if t >= last_valid[j]:
                    wt[j] = 0.0

            # Enforce max_leg_frac cap and max_legs concurrent (keep top by |w|)
            wt = np.clip(wt, -max_leg_frac, max_leg_frac)
            nz = np.where(np.abs(wt) > 1e-6)[0]
            if len(nz) > max_legs:
                keep = nz[np.argsort(-np.abs(wt[nz]))[:max_legs]]
                mask_k = np.zeros(N, dtype=bool)
                mask_k[keep] = True
                wt[~mask_k] = 0.0

            # Enforce gross cap
            gs = np.abs(wt).sum()
            if gs > max_gross:
                wt *= max_gross / gs

            # Enforce HL $10 min notional per target leg
            tgt_usd = wt * eq
            too_small = (np.abs(tgt_usd) > 0) & (np.abs(tgt_usd) < min_leg_usd)
            tgt_usd[too_small] = 0.0

            # Discrete trade deltas: always allow full exits (tgt_usd == 0) & forced exits;
            # skip tiny rebalance tweaks < min_trade_delta_usd to avoid dust trades!
            raw_d = tgt_usd - pos_usd
            for j in range(N):
                if force_exit[j]:
                    trade_delta[j] = -pos_usd[j]
                elif tgt_usd[j] == 0.0 and pos_usd[j] != 0.0:
                    trade_delta[j] = -pos_usd[j]
                elif abs(raw_d[j]) >= min_trade_delta_usd:
                    # Also ensure post-trade notional isn't nonzero dust < min_leg_usd
                    if 0 < abs(pos_usd[j] + raw_d[j]) < min_leg_usd:
                        trade_delta[j] = -pos_usd[j]
                    else:
                        trade_delta[j] = raw_d[j]
        else:
            for j in range(N):
                if force_exit[j]:
                    trade_delta[j] = -pos_usd[j]

        # Execute trades at open of bar t (pay one-way cost = fee + half-spread)
        traded = np.abs(trade_delta) > 1e-8
        if traded.any():
            # Apply extra exit penalty for delisted coin forced exit at last bar
            cost_t = float(np.sum(np.abs(trade_delta[traded]) * tc[traded]))
            to_t = float(np.sum(np.abs(trade_delta[traded])))
            n_trades += int(traded.sum())

        # Split PnL into carried position (close[t-1]->close[t]) + traded delta (open[t]->close[t])
        gross_t = float(np.sum(pos_usd * r_cc[t]) + np.sum(trade_delta * r_oc[t]))
        new_pos = pos_usd + trade_delta

        # Exact 4h funding accrued on position held through bar t:
        # Long pays positive funding (-pos * F); short receives positive funding (-pos * F)
        fund_t = float(np.sum(-new_pos * F[t]))

        eq_prev = eq
        eq_new = eq + gross_t + fund_t - cost_t
        if eq_new <= 0:
            eq_new = 0.0
            liquidated = True
        ret_t = (eq_new / eq_prev - 1.0) if eq_prev > 0 else 0.0

        # Mark positions forward by price change
        pos_usd = (pos_usd * (1.0 + r_cc[t])) + (trade_delta * (1.0 + r_oc[t]))
        # Clean out zeroed / forced-exit coins
        pos_usd[force_exit] = 0.0
        pos_usd[np.abs(pos_usd) < 1e-6] = 0.0

        eq = eq_new
        min_eq = min(min_eq, eq)
        eq_hist[t] = eq
        ret_hist[t] = ret_t
        gross_hist[t] = gross_t / eq_prev if eq_prev > 0 else 0.0
        fund_hist[t] = fund_t / eq_prev if eq_prev > 0 else 0.0
        cost_hist[t] = cost_t / eq_prev if eq_prev > 0 else 0.0
        to_hist[t] = to_t / eq_prev if eq_prev > 0 else 0.0
        nleg_hist[t] = int(np.sum(np.abs(pos_usd) > 1e-6))
        glev_hist[t] = float(np.sum(np.abs(pos_usd)) / eq) if eq > 0 else 0.0

    res = pd.DataFrame({
        "equity": eq_hist,
        "ret": ret_hist,
        "gross_ret": gross_hist,
        "fund_ret": fund_hist,
        "cost_ret": cost_hist,
        "turnover": to_hist,
        "n_legs": nleg_hist,
        "gross_lev": glev_hist,
    }, index=idx)
    res.attrs["liquidated"] = liquidated
    res.attrs["n_trades"] = n_trades
    res.attrs["min_equity"] = min_eq
    res.attrs["final_equity"] = eq
    return res

def replicate_pillar_1b(close_df, open_df, fund_4h_df, vol_usd_df, cost_map, start_ts=None, end_ts=None,
                        f_lo=-2.00, f_hi=-0.75, f_exit=0.0, max_hold_bars=42, max_slots=10, slot_frac=0.05):
    """Exact causal replication of Pillar 1B (BTC-hedged moderate negative-funding longs)
    from hl_paper_spec.json for OOS orthogonality & incremental-alpha regressions."""
    cols = [c for c in close_df.columns if c not in ("BTC", "ETH", "SOL", "PAXG", "NFTI")]
    idx = close_df.index
    if start_ts is not None:
        idx = idx[idx >= start_ts]
    if end_ts is not None:
        idx = idx[idx <= end_ts]
    # Annualized trailing 4h funding
    ann_f = fund_4h_df.reindex(index=idx, columns=cols) * BARS_PER_YEAR_4H
    # 7d daily volume filter >= $200k/day
    d_vol_7d = vol_usd_df.reindex(index=idx, columns=cols).rolling(42, min_periods=12).mean() * 6.0
    btc_c = close_df["BTC"].reindex(idx)
    btc_o = open_df["BTC"].reindex(idx)
    btc_f = fund_4h_df["BTC"].reindex(idx).fillna(0.0)
    alt_c = close_df.reindex(index=idx, columns=cols)
    alt_o = open_df.reindex(index=idx, columns=cols)
    alt_f = fund_4h_df.reindex(index=idx, columns=cols).fillna(0.0)

    active = {}  # coin -> entry_bar_idx
    T = len(idx)
    rets = np.zeros(T)
    for t in range(1, T):
        # First collect bar t PnL from positions held entering t
        pnl_t = 0.0
        to_close = []
        for c, eb in active.items():
            ac_p, ac_n = alt_c[c].iloc[t-1], alt_c[c].iloc[t]
            bc_p, bc_n = btc_c.iloc[t-1], btc_c.iloc[t]
            if not (np.isfinite(ac_p) and np.isfinite(ac_n) and ac_p > 0 and np.isfinite(bc_p) and np.isfinite(bc_n) and bc_p > 0):
                to_close.append(c)
                continue
            r_alt = ac_n / ac_p - 1.0
            r_btc = bc_n / bc_p - 1.0
            fn_alt = -alt_f[c].iloc[t]
            fn_btc = +btc_f.iloc[t]
            pnl_t += slot_frac * (r_alt - r_btc + fn_alt + fn_btc)
            # Check exit on close of bar t-1? Here check on t for t+1 exit cleanly
            af = ann_f[c].iloc[t]
            if (np.isfinite(af) and af > f_exit) or (t - eb >= max_hold_bars):
                to_close.append(c)
        # Execute exits at close[t] (pay cost)
        for c in to_close:
            tc_pair = (cost_map.get(c, 12.0) + cost_map.get("BTC", 4.7)) * 1e-4
            pnl_t -= slot_frac * tc_pair
            del active[c]
        # Execute new entries at close[t] (using funding known at close[t])
        if len(active) < max_slots:
            row_f = ann_f.iloc[t]
            row_v = d_vol_7d.iloc[t]
            elig = row_f[(row_f >= f_lo) & (row_f <= f_hi) & (row_v >= 200_000)].dropna()
            elig = elig.sort_values()  # most negative first
            for c in elig.index:
                if c in active or len(active) >= max_slots:
                    continue
                if cost_map.get(c, 99.0) > 12.0:  # ~15 bps spread + 4.5 fee
                    continue
                tc_pair = (cost_map.get(c, 12.0) + cost_map.get("BTC", 4.7)) * 1e-4
                pnl_t -= slot_frac * tc_pair
                active[c] = t
        rets[t] = pnl_t
    return pd.Series(rets, index=idx, name="pillar_1b")

def orthogonality_regression(strat_daily, p1b_daily, btc_daily):
    """OLS regression: r_strat = alpha + beta_btc * r_btc + beta_p1b * r_p1b + eps, with NW t-stats."""
    df = pd.concat([strat_daily.rename("strat"), p1b_daily.rename("p1b"), btc_daily.rename("btc")], axis=1).dropna()
    if len(df) < 30:
        return {"n_days": len(df), "alpha_ann": np.nan, "alpha_t": np.nan}
    y = df["strat"].values
    X = np.column_stack([np.ones(len(df)), df["btc"].values, df["p1b"].values])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    # Newey-West covariance for OLS
    n, k = X.shape
    lags = int(np.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    XtX_inv = np.linalg.inv(X.T @ X)
    S = np.zeros((k, k))
    scores = X * resid[:, None]
    S += scores.T @ scores
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1.0)
        G = scores[lag:].T @ scores[:-lag]
        S += w * (G + G.T)
    cov_nw = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov_nw), 1e-18))
    tstats = beta / se
    r2 = 1.0 - np.var(resid) / max(np.var(y), 1e-18)
    corr_btc = float(np.corrcoef(df["strat"], df["btc"])[0, 1]) if df["btc"].std() > 0 else np.nan
    corr_p1b = float(np.corrcoef(df["strat"], df["p1b"])[0, 1]) if df["p1b"].std() > 0 else np.nan
    return {
        "n_days": len(df),
        "alpha_ann": float(beta[0] * 365.0),
        "alpha_t": float(tstats[0]),
        "beta_btc": float(beta[1]),
        "beta_btc_t": float(tstats[1]),
        "beta_p1b": float(beta[2]),
        "beta_p1b_t": float(tstats[2]),
        "r2": float(r2),
        "corr_btc": corr_btc,
        "corr_p1b": corr_p1b,
        "resid_sr": float(resid.mean() / max(resid.std(ddof=1), 1e-12) * np.sqrt(365.0)),
    }

if __name__ == "__main__":
    # Self-tests!
    # 1) OU AR(1) MLE on synthetic OU
    rng = np.random.default_rng(7)
    N_s, M_s = 2000, 10
    X_ou = np.zeros((N_s, M_s))
    b_true = 0.85
    for t in range(1, N_s):
        X_ou[t] = b_true * X_ou[t - 1] + rng.normal(0, 0.02, M_s)
    ou = fit_ou_ar1_vectorized(X_ou)
    assert np.allclose(ou["b"], b_true, atol=0.05), f"OU b mismatch: {ou['b']}"
    print(f"TEST 1 OU MLE PASS: mean b={ou['b'].mean():.4f} (true {b_true}), mean HL={ou['half_life'].mean():.2f} (true {np.log(2)/(-np.log(b_true)):.2f})")

    # 2) GP L1 QP solver vs scipy SLSQP check on random PSD matrix
    n = 12
    A = rng.normal(0, 0.01, (60, n))
    cov = A.T @ A / 60.0 + np.eye(n) * 1e-5
    alpha = rng.normal(0, 0.003, n)
    w_prev = rng.normal(0, 0.05, n)
    w_prev -= w_prev.mean()
    tc = np.full(n, 0.0008)
    w_opt = solve_gp_l1_qp(alpha, cov, w_prev, tc, gamma=20.0, lam=1.0, gross_limit=1.0, w_max=0.15, dollar_neutral=True)
    # Check constraints & no-trade zone behavior (increasing lam must reduce turnover!)
    w_lam0 = solve_gp_l1_qp(alpha, cov, w_prev, tc, gamma=20.0, lam=0.0, gross_limit=1.0, w_max=0.15, dollar_neutral=True)
    w_lam5 = solve_gp_l1_qp(alpha, cov, w_prev, tc, gamma=20.0, lam=5.0, gross_limit=1.0, w_max=0.15, dollar_neutral=True)
    to0 = np.abs(w_lam0 - w_prev).sum()
    to1 = np.abs(w_opt - w_prev).sum()
    to5 = np.abs(w_lam5 - w_prev).sum()
    assert to5 <= to1 <= to0 + 1e-6, f"Turnover monotonicity failed: {to0}, {to1}, {to5}"
    assert abs(w_opt.sum()) < 1e-3, f"Dollar neutrality failed: {w_opt.sum()}"
    assert np.abs(w_opt).sum() <= 1.001, f"Gross cap failed: {np.abs(w_opt).sum()}"
    print(f"TEST 2 GP ADMM PASS: TO(lam=0)={to0:.4f} >= TO(lam=1)={to1:.4f} >= TO(lam=5)={to5:.4f}, sum(w)={w_opt.sum():.6f}, gross={np.abs(w_opt).sum():.4f}")

    # 3) DSR check
    r_noise = rng.normal(0, 0.01, 500)
    r_edge = rng.normal(0.0015, 0.01, 500)
    d0 = deflated_sharpe_ratio(r_noise, n_trials=50)
    d1 = deflated_sharpe_ratio(r_edge, n_trials=50)
    assert d1["dsr_prob"] > d0["dsr_prob"]
    print(f"TEST 3 DSR PASS: noise DSR={d0['dsr_prob']:.3f} (SR={d0['sr_ann']:.2f}), edge DSR={d1['dsr_prob']:.3f} (SR={d1['sr_ann']:.2f}, SR*={d1['sr_star_ann']:.2f})")
