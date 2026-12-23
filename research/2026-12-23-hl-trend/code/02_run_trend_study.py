#!/usr/bin/env python3
"""
Hyperliquid TSMOM, Volatility-Managed Trend & Breakout Study (<$1k Bankroll).
Strict causality (signal at close[t] -> entry at open[t+1]), survivorship-free
(45 delisted perps included in Universe B), exact HL Tier 0 fees (4.5bp taker / 1.5bp maker),
live L2 empirical half-spreads, exact hourly HL funding rates, week-cluster bootstrap CI90/CI95,
and Deflated Sharpe Ratio (DSR) over ALL 28 pre-declared variants.
"""
import json
import math
import os
import pickle
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
RES_DIR = os.path.join(ROOT, "results")
os.makedirs(RES_DIR, exist_ok=True)

UNIFIED_PATH = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data/panel_4h_unified.pkl"
MAJORS_EXT_PATH = os.path.join(DATA_DIR, "majors_1d_extended.pkl")
EXTRA_FUND_PATH = os.path.join(DATA_DIR, "extra_top20_fund_4h.pkl")

RF_ANN = 0.045
TAKER_BPS = 4.5
MAKER_BPS = 1.5
MAX_LEG = 0.15
GROSS_CAP_BASE = 1.00
VOL_TARGET = 0.40
VOL_FLOOR = 0.20
ANN_DAYS = 365.0
RNG = np.random.default_rng(42)


def norm_cdf(x):
    return float(stats.norm.cdf(x))


def norm_ppf(p):
    return float(stats.norm.ppf(p))


def build_daily_panels():
    """Build aligned daily UTC panels for Universe A (2023-05..2026-12) and Universe B (2024-09..2026-12)."""
    with open(UNIFIED_PATH, "rb") as f:
        pan = pickle.load(f)
    with open(MAJORS_EXT_PATH, "rb") as f:
        mext = pickle.load(f)
    extra_f = {}
    if os.path.exists(EXTRA_FUND_PATH):
        with open(EXTRA_FUND_PATH, "rb") as f:
            extra_f = pickle.load(f)

    # Merge extra funding into 4h panel first
    f4h = pan["fund_4h"].copy()
    for c, s4h in extra_f.items():
        if c in f4h.columns:
            s_al = s4h.reindex(f4h.index)
            f4h[c] = f4h[c].combine_first(s_al)

    # Build Universe B daily panel (2024-09-09 .. 2026-12-22) from 4h unified panel
    # Resample 4h OHLCV strictly per UTC calendar day [00:00, 24:00)
    o4, h4, l4, c4, v4 = pan["open"], pan["high"], pan["low"], pan["close"], pan["vol_usd"]
    # Drop partial first/last days with <6 valid bars for BTC
    open_b = o4.resample("1D", label="left", closed="left").first()
    high_b = h4.resample("1D", label="left", closed="left").max()
    low_b = l4.resample("1D", label="left", closed="left").min()
    close_b = c4.resample("1D", label="left", closed="left").last()
    vol_b = v4.resample("1D", label="left", closed="left").sum(min_count=1)
    fund_b = f4h.resample("1D", label="left", closed="left").sum(min_count=1)
    # Track funding availability mask for audit
    fund_cnt_b = f4h.resample("1D", label="left", closed="left").count()
    # Slice clean full days from 2024-09-10 to 2026-12-21 (exclude partial tail)
    sl_b = slice("2024-09-10", "2026-12-21")
    open_b = open_b.loc[sl_b]
    high_b = high_b.loc[sl_b]
    low_b = low_b.loc[sl_b]
    close_b = close_b.loc[sl_b]
    vol_b = vol_b.loc[sl_b]
    fund_b = fund_b.loc[sl_b]
    fund_cnt_b = fund_cnt_b.loc[sl_b]

    # Also record worst intraday 4h bar move per day for liquidation stress audit
    h4_ret = (h4 / o4 - 1.0).resample("1D", label="left", closed="left").max().loc[sl_b]
    l4_ret = (l4 / o4 - 1.0).resample("1D", label="left", closed="left").min().loc[sl_b]

    # Spread map: empirical live L2 half-spread (bps); conservative 5.0bp half-spread fallback if missing
    sp_map = pan["spread_bps_map"]
    half_spr = {}
    for c in close_b.columns:
        full_sp = sp_map.get(c, np.nan)
        if full_sp is None or not np.isfinite(full_sp):
            half_spr[c] = 5.0 / 10000.0
        else:
            half_spr[c] = (float(full_sp) / 2.0) / 10000.0

    # Build Universe A daily extended panel (2023-05-01 .. 2026-12-21)
    majors = ["BTC", "ETH", "SOL", "HYPE"]
    idx_a = pd.date_range("2023-05-01", "2026-12-21", freq="1D", tz="UTC")
    open_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    high_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    low_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    close_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    vol_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    fund_a = pd.DataFrame(index=idx_a, columns=majors, dtype=float)
    for c in majors:
        df = mext["candles"][c].reindex(idx_a)
        open_a[c] = df["o"]
        high_a[c] = df["h"]
        low_a[c] = df["l"]
        close_a[c] = df["c"]
        vol_a[c] = df["vol_usd"]
        # Combine early 1h funding (2023-05-12..2024-09-09) + panel_4h daily funding (2024-09-10..2026-12-21)
        s_f = pd.Series(index=idx_a, dtype=float)
        if c in mext["fund_early_1h"] and len(mext["fund_early_1h"][c]) > 0:
            s_early = mext["fund_early_1h"][c].resample("1D", label="left", closed="left").sum(min_count=1)
            s_f = s_f.combine_first(s_early.reindex(idx_a))
        if c in fund_b.columns:
            s_f = s_f.combine_first(fund_b[c].reindex(idx_a))
        fund_a[c] = s_f

    pan_a = dict(open=open_a, high=high_a, low=low_a, close=close_a, vol_usd=vol_a, fund=fund_a,
                 half_spr=half_spr, delisted_set=set())
    pan_b = dict(open=open_b, high=high_b, low=low_b, close=close_b, vol_usd=vol_b, fund=fund_b,
                 fund_cnt=fund_cnt_b, half_spr=half_spr, delisted_set=pan["delisted_set"],
                 h4_ret=h4_ret, l4_ret=l4_ret)
    return pan_a, pan_b


def compute_listing_age(close_df):
    valid = close_df.notna()
    return valid.cumsum()


def build_eligible_mask(pan, top_n=None, min_age=30):
    """Strictly ex-ante eligibility mask evaluated at close[t]."""
    close_df = pan["close"]
    vol_df = pan["vol_usd"]
    age = compute_listing_age(close_df)
    elig = close_df.notna() & (age >= min_age)
    if top_n is not None:
        # Trailing 30d mean daily USD volume (strictly backward looking)
        trail_vol = vol_df.rolling(30, min_periods=15).mean()
        trail_vol_masked = trail_vol.where(elig)
        ranks = trail_vol_masked.rank(axis=1, ascending=False, method="first")
        elig = elig & (ranks <= top_n)
    return elig


def sig_tsmom(close_df, lookback, mode="LS"):
    ret = close_df / close_df.shift(lookback) - 1.0
    s = np.sign(ret)
    if mode == "LF":
        s = s.clip(lower=0.0)
    return s


def sig_tsmom_ens(close_df, lookbacks=(7, 14, 30, 60), mode="LS"):
    parts = [np.sign(close_df / close_df.shift(L) - 1.0) for L in lookbacks]
    s = sum(parts) / float(len(parts))
    if mode == "LF":
        s = s.clip(lower=0.0)
    return s


def sig_donchian(high_df, low_df, close_df, entry_n, exit_n, mode="LS"):
    """Causal Donchian breakout: compare close[t] against [t-N .. t-1] channels."""
    hi_in = high_df.shift(1).rolling(entry_n, min_periods=entry_n).max()
    lo_in = low_df.shift(1).rolling(entry_n, min_periods=entry_n).min()
    hi_ex = high_df.shift(1).rolling(exit_n, min_periods=exit_n).max()
    lo_ex = low_df.shift(1).rolling(exit_n, min_periods=exit_n).min()
    T, C = close_df.shape
    cl = close_df.values
    hi_i, lo_i, hi_e, lo_e = hi_in.values, lo_in.values, hi_ex.values, lo_ex.values
    out = np.zeros((T, C), dtype=float)
    pos = np.zeros(C, dtype=float)
    for t in range(T):
        for j in range(C):
            c_t = cl[t, j]
            if not np.isfinite(c_t):
                pos[j] = 0.0
                out[t, j] = 0.0
                continue
            p = pos[j]
            if p > 0:
                if np.isfinite(lo_e[t, j]) and c_t < lo_e[t, j]:
                    p = 0.0
            elif p < 0:
                if np.isfinite(hi_e[t, j]) and c_t > hi_e[t, j]:
                    p = 0.0
            if np.isfinite(hi_i[t, j]) and c_t > hi_i[t, j]:
                p = 1.0
            elif mode == "LS" and np.isfinite(lo_i[t, j]) and c_t < lo_i[t, j]:
                p = -1.0
            pos[j] = p
            out[t, j] = p
    return pd.DataFrame(out, index=close_df.index, columns=close_df.columns)


def sig_dual_ema(close_df, fast=10, slow=30, mode="LS"):
    ef = close_df.ewm(span=fast, adjust=False, min_periods=fast).mean()
    es = close_df.ewm(span=slow, adjust=False, min_periods=slow).mean()
    s = np.sign(ef - es)
    if mode == "LF":
        s = s.clip(lower=0.0)
    return s


def compute_target_weights(sig_df, pan, elig_df, max_leg=MAX_LEG, gross_cap=GROSS_CAP_BASE,
                           vol_target=VOL_TARGET, deadzone_frac=0.0, fund_cap_ann=None):
    """Volatility-managed causal target weights evaluated at close[t]."""
    cl = pan["close"]
    ret_cc = cl.pct_change(fill_method=None)
    sigma = (ret_cc.rolling(30, min_periods=15).std() * np.sqrt(ANN_DAYS)).clip(lower=VOL_FLOOR)
    n_elig = elig_df.sum(axis=1).replace(0, np.nan)
    # Inverse-vol scaling normalized by eligible universe size
    w = sig_df.where(elig_df, 0.0).fillna(0.0)
    scale = (vol_target / n_elig.values[:, None]) / sigma.values
    scale = np.where(np.isfinite(scale), scale, 0.0)
    w_val = w.values * scale

    # Funding-aware overlay (trailing 3d ann funding strictly known at close[t])
    if fund_cap_ann is not None:
        f_trail = (pan["fund"].rolling(3, min_periods=1).mean() * ANN_DAYS).fillna(0.0).values
        # Skip/zero longs paying > +fund_cap_ann or shorts paying < -fund_cap_ann
        block_long = (w_val > 0) & (f_trail > fund_cap_ann)
        block_short = (w_val < 0) & (f_trail < -fund_cap_ann)
        w_val = np.where(block_long | block_short, 0.0, w_val)

    # Apply per-leg cap and portfolio gross cap
    w_val = np.clip(w_val, -max_leg, max_leg)
    gross = np.sum(np.abs(w_val), axis=1, keepdims=True)
    g_mult = np.where(gross > gross_cap, gross_cap / np.maximum(gross, 1e-12), 1.0)
    w_val = w_val * g_mult

    # Optional L1 no-trade hysteresis deadzone (keeps previous weight if |dw| < deadzone_frac * max_leg)
    if deadzone_frac > 0.0:
        T, C = w_val.shape
        dz = deadzone_frac * max_leg
        w_dz = np.zeros_like(w_val)
        prev = np.zeros(C)
        elig_v = elig_df.values
        for t in range(T):
            for j in range(C):
                if not elig_v[t, j]:
                    prev[j] = 0.0
                else:
                    tgt = w_val[t, j]
                    if abs(tgt - prev[j]) >= dz or (tgt == 0.0 and abs(prev[j]) > 0):
                        prev[j] = tgt
                w_dz[t, j] = prev[j]
        gross = np.sum(np.abs(w_dz), axis=1, keepdims=True)
        w_dz = w_dz * np.where(gross > gross_cap, gross_cap / np.maximum(gross, 1e-12), 1.0)
        w_val = w_dz

    return pd.DataFrame(w_val, index=cl.index, columns=cl.columns)


def simulate(w_tgt_df, pan, start_date, end_date, fee_bps_side=TAKER_BPS,
             spread_mult=1.0, delay_bars=1, discrete_eq=None, min_trade_usd=10.0):
    """
    Strict causal simulation:
      delay_bars=1 => signal close[t] executes at open[t+1], earning open[t+2]/open[t+1] - 1 and funding[t+1].
      delay_bars=2 => 1-bar delayed stress test (executes at open[t+2]).
    Handles delisting force-exit at final valid close[last_t].
    """
    op = pan["open"].values
    cl = pan["close"].values
    fn = pan["fund"].fillna(0.0).values
    dates = pan["close"].index
    coins = list(pan["close"].columns)
    T, C = cl.shape
    half_spr = np.array([pan["half_spr"].get(c, 5.0 / 10000.0) for c in coins]) * spread_mult
    cost_1way = (fee_bps_side / 10000.0) + half_spr

    # Shift target weights strictly forward by delay_bars
    w_raw = w_tgt_df.values
    w_exec = np.zeros_like(w_raw)
    w_exec[delay_bars:] = w_raw[:-delay_bars]

    # Last valid bar per coin (for delisting force-close)
    last_valid = np.full(C, -1, dtype=int)
    for j in range(C):
        ok = np.where(np.isfinite(cl[:, j]) & np.isfinite(op[:, j]))[0]
        if len(ok) > 0:
            last_valid[j] = ok[-1]

    idx_start = int(dates.searchsorted(pd.Timestamp(start_date, tz="UTC")))
    idx_end = int(dates.searchsorted(pd.Timestamp(end_date, tz="UTC"), side="right"))

    n_len = idx_end - idx_start
    r_price = np.zeros(n_len)
    r_fund = np.zeros(n_len)
    r_cost = np.zeros(n_len)
    r_turn = np.zeros(n_len)
    r_gross = np.zeros(n_len)
    r_nlegs = np.zeros(n_len)
    min_liq_move = 0.0

    w_held = np.zeros(C)
    eq = float(discrete_eq) if discrete_eq is not None else 1.0

    for k, t in enumerate(range(idx_start, idx_end)):
        tgt = w_exec[t].copy()
        # Cannot hold coins that have already delisted or have no valid open[t]
        for j in range(C):
            if t > last_valid[j] or not np.isfinite(op[t, j]):
                tgt[j] = 0.0

        if discrete_eq is not None:
            # Apply exact HL $10 min leg & $10 min rebalance notional threshold
            new_w = w_held.copy()
            for j in range(C):
                tgt_usd = tgt[j] * eq
                cur_usd = w_held[j] * eq
                if tgt[j] == 0.0:
                    new_w[j] = 0.0
                elif abs(tgt_usd) < min_trade_usd:
                    new_w[j] = 0.0
                elif abs(tgt_usd - cur_usd) < min_trade_usd:
                    new_w[j] = w_held[j]
                else:
                    new_w[j] = tgt[j]
            tgt = new_w

        dw = tgt - w_held
        cost_t = float(np.sum(np.abs(dw) * cost_1way))
        turn_t = float(np.sum(np.abs(dw)))
        r_cost[k] = -cost_t
        r_turn[k] = turn_t
        r_gross[k] = float(np.sum(np.abs(tgt)))
        r_nlegs[k] = float(np.sum(np.abs(tgt) > 1e-8))

        # Price return from open[t] to open[t+1] (or close[t] if delisting/final bar)
        p_ret = np.zeros(C)
        w_drifted = tgt.copy()
        for j in range(C):
            if abs(tgt[j]) < 1e-12:
                w_drifted[j] = 0.0
                continue
            if t == last_valid[j] or t + 1 >= T or not np.isfinite(op[t + 1, j]):
                # Force exit at close[t] paying exit fee+spread
                if np.isfinite(cl[t, j]) and np.isfinite(op[t, j]) and op[t, j] > 0:
                    p_ret[j] = cl[t, j] / op[t, j] - 1.0
                r_cost[k] -= abs(tgt[j]) * cost_1way[j]
                r_turn[k] += abs(tgt[j])
                w_drifted[j] = 0.0
            else:
                p_ret[j] = op[t + 1, j] / op[t, j] - 1.0
                w_drifted[j] = tgt[j] * (1.0 + p_ret[j])

        # Clip single-coin short blowup at equity -100% check via port return
        pr_t = float(np.sum(tgt * p_ret))
        fn_t = float(-np.sum(tgt * fn[t]))  # HL: positive funding => longs pay shorts
        r_price[k] = pr_t
        r_fund[k] = fn_t
        tot_t = pr_t + fn_t + r_cost[k]
        if tot_t < min_liq_move:
            min_liq_move = tot_t

        denom = max(1.0 + tot_t, 1e-6)
        w_held = w_drifted / denom
        if discrete_eq is not None:
            eq = max(eq * (1.0 + tot_t), 0.01)

    idx = dates[idx_start:idx_end]
    df = pd.DataFrame({
        "price": r_price, "fund": r_fund, "cost": r_cost,
        "ret": r_price + r_fund + r_cost,
        "turn": r_turn, "gross": r_gross, "nlegs": r_nlegs,
    }, index=idx)
    return df, min_liq_move, eq


def block_bootstrap_ci(ret_s, n_boot=10000):
    """ISO-week cluster bootstrap CI90 and CI95 on annualized arithmetic mean return & Sharpe."""
    if len(ret_s) < 14:
        return (np.nan, np.nan), (np.nan, np.nan), np.nan
    wk = ret_s.index.strftime("%G-W%V")
    wk_sum = ret_s.groupby(wk).sum().values
    n_w = len(wk_sum)
    if n_w < 4:
        return (np.nan, np.nan), (np.nan, np.nan), np.nan
    idx = RNG.integers(0, n_w, size=(n_boot, n_w))
    b_means = wk_sum[idx].mean(axis=1) * 52.0
    ci90 = (float(np.quantile(b_means, 0.05)), float(np.quantile(b_means, 0.95)))
    ci95 = (float(np.quantile(b_means, 0.025)), float(np.quantile(b_means, 0.975)))
    p_pos = float(np.mean(b_means > 0))
    return ci90, ci95, p_pos


def calc_metrics(df, btc_ret=None):
    r = df["ret"].values
    n = len(r)
    yrs = n / ANN_DAYS
    eq = np.cumprod(1.0 + np.clip(r, -0.999, None))
    cagr = float(eq[-1] ** (1.0 / yrs) - 1.0) if yrs > 0 and eq[-1] > 0 else -1.0
    mu = float(np.mean(r)) * ANN_DAYS
    sd = float(np.std(r, ddof=1)) * math.sqrt(ANN_DAYS) if n > 2 else np.nan
    sr = (mu / sd) if sd and sd > 1e-12 else 0.0
    sr_ex = ((mu - RF_ANN) / sd) if sd and sd > 1e-12 else 0.0
    pk = np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:]
    dd = eq / pk - 1.0
    mdd = float(dd.min())
    calmar = (cagr / abs(mdd)) if abs(mdd) > 1e-9 else 0.0
    skew = float(stats.skew(r)) if n > 10 and np.std(r) > 1e-12 else 0.0
    kurt = float(stats.kurtosis(r, fisher=False)) if n > 10 and np.std(r) > 1e-12 else 3.0
    out = dict(
        days=n, cagr=cagr, ann_mean=mu, ann_vol=sd, sharpe=sr, sharpe_ex=sr_ex,
        maxdd=mdd, calmar=calmar, worst_day=float(r.min()),
        price_ann=float(df["price"].mean() * ANN_DAYS),
        fund_ann=float(df["fund"].mean() * ANN_DAYS),
        cost_ann=float(df["cost"].mean() * ANN_DAYS),
        turn_yr=float(df["turn"].sum() / yrs / 2.0) if yrs > 0 else 0.0,
        avg_gross=float(df["gross"].mean()), avg_legs=float(df["nlegs"].mean()),
        skew=skew, kurt=kurt,
        corr_btc=np.nan, alpha_ann=np.nan, alpha_t=np.nan, beta_btc=np.nan,
    )
    if btc_ret is not None:
        b = btc_ret.reindex(df.index).fillna(0.0).values
        if np.std(b) > 1e-12 and np.std(r) > 1e-12:
            out["corr_btc"] = float(np.corrcoef(r, b)[0, 1])
            X = np.column_stack([np.ones(n), b])
            coef, _, _, _ = np.linalg.lstsq(X, r, rcond=None)
            resid = r - X @ coef
            s2 = np.sum(resid ** 2) / max(n - 2, 1)
            cov = s2 * np.linalg.inv(X.T @ X)
            se_a = math.sqrt(max(cov[0, 0], 1e-24))
            out["alpha_ann"] = float(coef[0] * ANN_DAYS)
            out["beta_btc"] = float(coef[1])
            out["alpha_t"] = float(coef[0] / se_a)
    return out


def calc_dsr(sr_obs, all_srs, n_obs, skew, kurt):
    """Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014) across ALL variants tested."""
    n_trials = len(all_srs)
    sr_std = float(np.std(all_srs, ddof=1)) if n_trials > 1 else 0.0
    euler = 0.5772156649
    if n_trials <= 1 or sr_std <= 1e-12:
        sr_star = 0.0
    else:
        z1 = norm_ppf(1.0 - 1.0 / n_trials)
        z2 = norm_ppf(1.0 - 1.0 / (n_trials * math.e))
        sr_star = sr_std * ((1.0 - euler) * z1 + euler * z2)
    # Convert annualized Sharpe to daily Sharpe for variance formula
    sr_d = sr_obs / math.sqrt(ANN_DAYS)
    sr_star_d = sr_star / math.sqrt(ANN_DAYS)
    denom_sq = 1.0 - skew * sr_d + ((kurt - 1.0) / 4.0) * (sr_d ** 2)
    if denom_sq <= 1e-12:
        return 0.0, sr_star
    z = (sr_d - sr_star_d) * math.sqrt(max(n_obs - 1, 1)) / math.sqrt(denom_sq)
    return norm_cdf(z), sr_star


def main():
    print("Building daily panels...")
    pan_a, pan_b = build_daily_panels()
    print(f"Panel A (Majors): {pan_a['close'].shape} {pan_a['close'].index[0].date()} .. {pan_a['close'].index[-1].date()}")
    print(f"Panel B (All HL): {pan_b['close'].shape} {pan_b['close'].index[0].date()} .. {pan_b['close'].index[-1].date()}, delisted={len(pan_b['delisted_set'])}")

    # Verify funding coverage on ex-ante Top-10 and Top-20
    elig_a = build_eligible_mask(pan_a, top_n=None, min_age=30)
    elig_b10 = build_eligible_mask(pan_b, top_n=10, min_age=30)
    elig_b20 = build_eligible_mask(pan_b, top_n=20, min_age=30)
    f_cov_10 = float((pan_b["fund_cnt"].values[elig_b10.loc["2024-10-09":].index.get_indexer(pan_b["close"].index)] > 0).mean()) if False else float((pan_b["fund_cnt"].where(elig_b10).loc["2024-10-09":] > 0).sum().sum() / max(elig_b10.loc["2024-10-09":].sum().sum(), 1))
    f_cov_20 = float((pan_b["fund_cnt"].where(elig_b20).loc["2024-10-09":] > 0).sum().sum() / max(elig_b20.loc["2024-10-09":].sum().sum(), 1))
    print(f"Funding coverage on active ex-ante slots (2024-10-09..2026-12-21): Top-10={f_cov_10*100:.2f}%, Top-20={f_cov_20*100:.2f}%")

    # Pre-check how many delisted coins actually entered Top-10 / Top-20
    dl_in_b10 = [c for c in pan_b["delisted_set"] if c in elig_b10.columns and elig_b10[c].loc["2024-10-09":].any()]
    dl_in_b20 = [c for c in pan_b["delisted_set"] if c in elig_b20.columns and elig_b20[c].loc["2024-10-09":].any()]
    print(f"Delisted coins that actually entered ex-ante Top-10: {sorted(dl_in_b10)}")
    print(f"Delisted coins that actually entered ex-ante Top-20: {sorted(dl_in_b20)}")

    # Benchmarks
    # BTC perpetual Buy & Hold (1.0x long, incl. funding)
    w_btc_a = pd.DataFrame(0.0, index=pan_a["close"].index, columns=pan_a["close"].columns)
    w_btc_a["BTC"] = 1.0
    btc_a_is, _, _ = simulate(w_btc_a, pan_a, "2023-07-01", "2025-12-31")
    btc_a_oos, _, _ = simulate(w_btc_a, pan_a, "2026-01-01", "2026-12-21")
    btc_a_full, _, _ = simulate(w_btc_a, pan_a, "2023-07-01", "2026-12-21")

    w_btc_b = pd.DataFrame(0.0, index=pan_b["close"].index, columns=pan_b["close"].columns)
    w_btc_b["BTC"] = 1.0
    btc_b_is, _, _ = simulate(w_btc_b, pan_b, "2024-10-09", "2025-12-31")
    btc_b_oos, _, _ = simulate(w_btc_b, pan_b, "2026-01-01", "2026-12-21")
    btc_b_full, _, _ = simulate(w_btc_b, pan_b, "2024-10-09", "2026-12-21")

    # EW Top-10 and EW Top-20 Buy & Hold (1.0x gross)
    w_ew10 = elig_b10.astype(float).div(elig_b10.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    w_ew20 = elig_b20.astype(float).div(elig_b20.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    ew10_is, _, _ = simulate(w_ew10, pan_b, "2024-10-09", "2025-12-31")
    ew10_oos, _, _ = simulate(w_ew10, pan_b, "2026-01-01", "2026-12-21")
    ew10_full, _, _ = simulate(w_ew10, pan_b, "2024-10-09", "2026-12-21")
    ew20_is, _, _ = simulate(w_ew20, pan_b, "2024-10-09", "2025-12-31")
    ew20_oos, _, _ = simulate(w_ew20, pan_b, "2026-01-01", "2026-12-21")
    ew20_full, _, _ = simulate(w_ew20, pan_b, "2024-10-09", "2026-12-21")

    # Build pre-declared 28-variant grid
    specs = []
    # Universe A (19 variants)
    for L in (7, 14, 30, 60):
        for mode in ("LS", "LF"):
            specs.append((f"A_TSMOM_{L}d_{mode}", "A", "TSMOM", sig_tsmom(pan_a["close"], L, mode), 0.0, None))
    for mode in ("LS", "LF"):
        specs.append((f"A_TSMOM_ENS_{mode}", "A", "TSMOM_ENS", sig_tsmom_ens(pan_a["close"], (7,14,30,60), mode), 0.0, None))
    for (ein, eout) in ((14, 7), (20, 10), (30, 15)):
        for mode in ("LS", "LF"):
            specs.append((f"A_DON_{ein}_{eout}_{mode}", "A", "DONCHIAN", sig_donchian(pan_a["high"], pan_a["low"], pan_a["close"], ein, eout, mode), 0.0, None))
    for mode in ("LS", "LF"):
        specs.append((f"A_EMA_10_30_{mode}", "A", "EMA_DZ", sig_dual_ema(pan_a["close"], 10, 30, mode), 0.25, None))
    specs.append(("A_TSMOM_ENS_LS_FUND50", "A", "FUND_OVL", sig_tsmom_ens(pan_a["close"], (7,14,30,60), "LS"), 0.0, 0.50))

    # Universe B Top-10 (7 variants)
    specs.append(("B10_TSMOM_30d_LS", "B10", "TSMOM", sig_tsmom(pan_b["close"], 30, "LS"), 0.0, None))
    specs.append(("B10_TSMOM_30d_LF", "B10", "TSMOM", sig_tsmom(pan_b["close"], 30, "LF"), 0.0, None))
    specs.append(("B10_TSMOM_ENS_LS", "B10", "TSMOM_ENS", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), 0.0, None))
    specs.append(("B10_TSMOM_ENS_LF", "B10", "TSMOM_ENS", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LF"), 0.0, None))
    specs.append(("B10_DON_20_10_LF", "B10", "DONCHIAN", sig_donchian(pan_b["high"], pan_b["low"], pan_b["close"], 20, 10, "LF"), 0.0, None))
    specs.append(("B10_EMA_10_30_LS", "B10", "EMA_DZ", sig_dual_ema(pan_b["close"], 10, 30, "LS"), 0.25, None))
    specs.append(("B10_TSMOM_ENS_LS_FUND50", "B10", "FUND_OVL", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), 0.0, 0.50))

    # Universe B Top-20 (2 variants)
    specs.append(("B20_TSMOM_ENS_LS", "B20", "TSMOM_ENS", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), 0.0, None))
    specs.append(("B20_TSMOM_ENS_LF", "B20", "TSMOM_ENS", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LF"), 0.0, None))

    print(f"Total pre-declared variants in DSR grid: {len(specs)}")
    rows = []
    dfs_oos = {}
    dfs_full = {}
    w_map = {}
    for name, univ, fam, sig_df, dz, fcap in specs:
        if univ == "A":
            pan, elig, is_s, btc_is, btc_oos, btc_f = pan_a, elig_a, "2023-07-01", btc_a_is["ret"], btc_a_oos["ret"], btc_a_full["ret"]
        elif univ == "B10":
            pan, elig, is_s, btc_is, btc_oos, btc_f = pan_b, elig_b10, "2024-10-09", btc_b_is["ret"], btc_b_oos["ret"], btc_b_full["ret"]
        else:
            pan, elig, is_s, btc_is, btc_oos, btc_f = pan_b, elig_b20, "2024-10-09", btc_b_is["ret"], btc_b_oos["ret"], btc_b_full["ret"]
        wt = compute_target_weights(sig_df, pan, elig, max_leg=MAX_LEG, gross_cap=GROSS_CAP_BASE,
                                    vol_target=VOL_TARGET, deadzone_frac=dz, fund_cap_ann=fcap)
        w_map[name] = (wt, pan, is_s)
        df_is, liq_is, _ = simulate(wt, pan, is_s, "2025-12-31")
        df_oos, liq_oos, _ = simulate(wt, pan, "2026-01-01", "2026-12-21")
        df_full, liq_f, _ = simulate(wt, pan, is_s, "2026-12-21")
        dfs_oos[name] = df_oos
        dfs_full[name] = df_full
        mi = calc_metrics(df_is, btc_is)
        mo = calc_metrics(df_oos, btc_oos)
        mf = calc_metrics(df_full, btc_f)
        ci90_o, ci95_o, ppos_o = block_bootstrap_ci(df_oos["ret"])
        ci90_f, ci95_f, ppos_f = block_bootstrap_ci(df_full["ret"])
        rows.append(dict(
            name=name, univ=univ, family=fam, is_start=is_s,
            is_cagr=mi["cagr"], is_sr=mi["sharpe"], is_mdd=mi["maxdd"], is_turn=mi["turn_yr"],
            oos_cagr=mo["cagr"], oos_sr=mo["sharpe"], oos_sr_ex=mo["sharpe_ex"], oos_mdd=mo["maxdd"], oos_calmar=mo["calmar"],
            oos_px=mo["price_ann"], oos_fn=mo["fund_ann"], oos_cs=mo["cost_ann"],
            oos_turn=mo["turn_yr"], oos_gross=mo["avg_gross"], oos_legs=mo["avg_legs"],
            oos_corr_btc=mo["corr_btc"], oos_alpha=mo["alpha_ann"], oos_alpha_t=mo["alpha_t"], oos_beta=mo["beta_btc"],
            oos_ci90_lo=ci90_o[0], oos_ci90_hi=ci90_o[1], oos_ci95_lo=ci95_o[0], oos_ci95_hi=ci95_o[1], oos_ppos=ppos_o,
            oos_skew=mo["skew"], oos_kurt=mo["kurt"], oos_days=mo["days"], oos_worst_day=mo["worst_day"],
            full_cagr=mf["cagr"], full_sr=mf["sharpe"], full_mdd=mf["maxdd"], full_calmar=mf["calmar"],
            full_px=mf["price_ann"], full_fn=mf["fund_ann"], full_cs=mf["cost_ann"],
            full_turn=mf["turn_yr"], full_gross=mf["avg_gross"], full_alpha=mf["alpha_ann"], full_alpha_t=mf["alpha_t"],
            full_ci90_lo=ci90_f[0], full_ci90_hi=ci90_f[1], full_ci95_lo=ci95_f[0], full_ci95_hi=ci95_f[1], full_ppos=ppos_f,
            full_skew=mf["skew"], full_kurt=mf["kurt"], full_days=mf["days"], full_worst_day=mf["worst_day"],
        ))

    res_df = pd.DataFrame(rows)
    # Compute DSR across ALL 28 variants (both OOS and Full)
    oos_srs = res_df["oos_sr"].values
    full_srs = res_df["full_sr"].values
    dsr_oos_list, dsr_full_list = [], []
    sr_star_oos = 0.0
    sr_star_full = 0.0
    for _, r in res_df.iterrows():
        d_o, sr_star_oos = calc_dsr(r["oos_sr"], oos_srs, r["oos_days"], r["oos_skew"], r["oos_kurt"])
        d_f, sr_star_full = calc_dsr(r["full_sr"], full_srs, r["full_days"], r["full_skew"], r["full_kurt"])
        dsr_oos_list.append(d_o)
        dsr_full_list.append(d_f)
    res_df["oos_dsr"] = dsr_oos_list
    res_df["full_dsr"] = dsr_full_list
    res_df.to_csv(os.path.join(RES_DIR, "grid_28_variants.csv"), index=False)

    # Benchmarks table
    bmarks = []
    for bname, d_is, d_oos, d_f in [
        ("BM_CASH_4.5", None, None, None),
        ("BM_BTC_PERP_2023_2026", btc_a_is, btc_a_oos, btc_a_full),
        ("BM_BTC_PERP_2024_2026", btc_b_is, btc_b_oos, btc_b_full),
        ("BM_EW_TOP10_2024_2026", ew10_is, ew10_oos, ew10_full),
        ("BM_EW_TOP20_2024_2026", ew20_is, ew20_oos, ew20_full),
    ]:
        if bname == "BM_CASH_4.5":
            bmarks.append(dict(name=bname, is_cagr=0.045, is_sr=0.0, is_mdd=0.0, oos_cagr=0.045, oos_sr=0.0, oos_mdd=0.0, full_cagr=0.045, full_sr=0.0, full_mdd=0.0, oos_fn=0.0, oos_px=0.0, oos_cs=0.0))
        else:
            mi, mo, mf = calc_metrics(d_is), calc_metrics(d_oos), calc_metrics(d_f)
            bmarks.append(dict(
                name=bname, is_cagr=mi["cagr"], is_sr=mi["sharpe"], is_mdd=mi["maxdd"],
                oos_cagr=mo["cagr"], oos_sr=mo["sharpe"], oos_mdd=mo["maxdd"], oos_px=mo["price_ann"], oos_fn=mo["fund_ann"], oos_cs=mo["cost_ann"],
                full_cagr=mf["cagr"], full_sr=mf["sharpe"], full_mdd=mf["maxdd"],
            ))
    bm_df = pd.DataFrame(bmarks)
    bm_df.to_csv(os.path.join(RES_DIR, "benchmarks.csv"), index=False)

    # Stress tests & discrete $500/$1,000 sims on key representative variants
    pick_names = [
        "A_TSMOM_ENS_LS", "A_TSMOM_ENS_LF", "A_TSMOM_30d_LS", "A_DON_20_10_LS", "A_EMA_10_30_LS",
        "B10_TSMOM_ENS_LS", "B10_TSMOM_ENS_LF", "B10_TSMOM_30d_LS", "B10_EMA_10_30_LS", "B10_TSMOM_ENS_LS_FUND50",
        "B20_TSMOM_ENS_LS", "B20_TSMOM_ENS_LF",
    ]
    # Also add top-2 by OOS Sharpe and top-2 by Full Sharpe if not already included
    for col in ["oos_sr", "full_sr"]:
        for nm in res_df.sort_values(col, ascending=False)["name"].head(2):
            if nm not in pick_names:
                pick_names.append(nm)

    stress_rows = []
    for nm in pick_names:
        wt, pan, is_s = w_map[nm]
        for test_lbl, kw in [
            ("base_taker_1x", dict(fee_bps_side=TAKER_BPS, spread_mult=1.0, delay_bars=1, discrete_eq=None)),
            ("delay_1d_open_t2", dict(fee_bps_side=TAKER_BPS, spread_mult=1.0, delay_bars=2, discrete_eq=None)),
            ("stress_2x_spread", dict(fee_bps_side=TAKER_BPS, spread_mult=2.0, delay_bars=1, discrete_eq=None)),
            ("maker_1.5bp_0spr", dict(fee_bps_side=MAKER_BPS, spread_mult=0.0, delay_bars=1, discrete_eq=None)),
            ("discrete_500_min10", dict(fee_bps_side=TAKER_BPS, spread_mult=1.0, delay_bars=1, discrete_eq=500.0)),
            ("discrete_1000_min10", dict(fee_bps_side=TAKER_BPS, spread_mult=1.0, delay_bars=1, discrete_eq=1000.0)),
        ]:
            do, _, eq_o = simulate(wt, pan, "2026-01-01", "2026-12-21", **kw)
            df_, _, eq_f = simulate(wt, pan, is_s, "2026-12-21", **kw)
            mo, mf = calc_metrics(do), calc_metrics(df_)
            stress_rows.append(dict(
                name=nm, test=test_lbl,
                oos_cagr=mo["cagr"], oos_sr=mo["sharpe"], oos_mdd=mo["maxdd"], oos_cs=mo["cost_ann"], oos_turn=mo["turn_yr"],
                full_cagr=mf["cagr"], full_sr=mf["sharpe"], full_mdd=mf["maxdd"], end_eq=eq_o,
            ))
    st_df = pd.DataFrame(stress_rows)
    st_df.to_csv(os.path.join(RES_DIR, "stress_tests.csv"), index=False)

    # Quarterly breakdown (2025 Q1..Q4, 2026 Q1..Q4) for top picks + BTC + EW10
    q_rows = []
    q_cands = [("BM_BTC_PERP", btc_b_full), ("BM_EW_TOP10", ew10_full)]
    for nm in ["A_TSMOM_ENS_LS", "A_TSMOM_ENS_LF", "B10_TSMOM_ENS_LS", "B10_TSMOM_ENS_LF", "B20_TSMOM_ENS_LS",
               res_df.sort_values("oos_sr", ascending=False)["name"].iloc[0]]:
        if nm not in [x[0] for x in q_cands]:
            q_cands.append((nm, dfs_full[nm]))
    for nm, dfq in q_cands:
        sub = dfq.loc["2025-01-01":"2026-12-21"]
        q_lbl = sub.index.to_period("Q").astype(str)
        row = {"name": nm}
        for ql, g in sub.groupby(q_lbl):
            row[ql] = float(np.prod(1.0 + g["ret"].values) - 1.0)
        q_rows.append(row)
    q_df = pd.DataFrame(q_rows)
    q_df.to_csv(os.path.join(RES_DIR, "quarterly_returns.csv"), index=False)

    # Sensitivity memo: 1.5x gross cap on B10/B20 + unconstrained leg cap (33%/1.0x) on Majors A
    memo_rows = []
    for nm, pan, elig, is_s, sig_df, mleg, gcap in [
        ("A_TSMOM_ENS_LS_33cap_1x", pan_a, elig_a, "2023-07-01", sig_tsmom_ens(pan_a["close"], (7,14,30,60), "LS"), 0.33, 1.0),
        ("A_TSMOM_30d_LS_33cap_1x", pan_a, elig_a, "2023-07-01", sig_tsmom(pan_a["close"], 30, "LS"), 0.33, 1.0),
        ("B10_TSMOM_ENS_LS_1.5x", pan_b, elig_b10, "2024-10-09", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), 0.15, 1.5),
        ("B20_TSMOM_ENS_LS_1.5x", pan_b, elig_b20, "2024-10-09", sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), 0.15, 1.5),
    ]:
        wt = compute_target_weights(sig_df, pan, elig, max_leg=mleg, gross_cap=gcap, vol_target=VOL_TARGET * gcap)
        do, liq_o, _ = simulate(wt, pan, "2026-01-01", "2026-12-21")
        df_, liq_f, _ = simulate(wt, pan, is_s, "2026-12-21")
        mo, mf = calc_metrics(do), calc_metrics(df_)
        memo_rows.append(dict(name=nm, oos_cagr=mo["cagr"], oos_sr=mo["sharpe"], oos_mdd=mo["maxdd"], oos_gross=mo["avg_gross"], full_cagr=mf["cagr"], full_sr=mf["sharpe"], full_mdd=mf["maxdd"], worst_day=mf["worst_day"]))
    memo_df = pd.DataFrame(memo_rows)
    memo_df.to_csv(os.path.join(RES_DIR, "sensitivity_caps.csv"), index=False)

    # Save summary metadata JSON
    meta = dict(
        n_variants=len(specs),
        sr_star_oos=sr_star_oos, sr_star_full=sr_star_full,
        f_cov_top10=f_cov_10, f_cov_top20=f_cov_20,
        delisted_in_top10=sorted(dl_in_b10), delisted_in_top20=sorted(dl_in_b20),
        panel_a_range=[str(pan_a["close"].index[0].date()), str(pan_a["close"].index[-1].date())],
        panel_b_range=[str(pan_b["close"].index[0].date()), str(pan_b["close"].index[-1].date())],
    )
    with open(os.path.join(RES_DIR, "summary_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)

    # Print crisp console summary
    print("")
    print("=== BENCHMARKS ===")
    print(bm_df[["name","is_cagr","is_sr","is_mdd","oos_cagr","oos_sr","oos_mdd","oos_fn","full_cagr","full_sr","full_mdd"]].to_string(index=False))
    print("")
    print("=== TOP 12 BY OOS SHARPE (out of %d; SR*_OOS=%.2f, SR*_Full=%.2f) ===" % (len(specs), sr_star_oos, sr_star_full))
    cols = ["name","is_cagr","is_sr","oos_cagr","oos_sr","oos_mdd","oos_dsr","oos_ppos","oos_alpha_t","oos_px","oos_fn","oos_cs","oos_turn","oos_gross"]
    print(res_df.sort_values("oos_sr", ascending=False).head(12)[cols].to_string(index=False))
    print("")
    print("=== BOTTOM 6 BY OOS SHARPE ===")
    print(res_df.sort_values("oos_sr", ascending=True).head(6)[cols].to_string(index=False))
    print("")
    print("=== FULL-SAMPLE TOP 8 BY SHARPE ===")
    fcols = ["name","is_cagr","is_sr","oos_cagr","oos_sr","full_cagr","full_sr","full_mdd","full_dsr","full_alpha_t","full_turn"]
    print(res_df.sort_values("full_sr", ascending=False).head(8)[fcols].to_string(index=False))
    print("")
    print("=== QUARTERLY RETURNS ===")
    print(q_df.to_string(index=False))
    print("")
    print("=== CAP SENSITIVITY MEMO ===")
    print(memo_df.to_string(index=False))

if __name__ == "__main__":
    main()
