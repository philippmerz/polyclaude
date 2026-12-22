#!/usr/bin/env python3
"""Institutional-grade performance metrics and circular block-bootstrap CIs for 4h bar series."""
import numpy as np
import pandas as pd

BARS_PER_YEAR = 6 * 365  # 2190 4h bars per year

def perf_metrics(bar_rets, bars_per_year=BARS_PER_YEAR):
    r = np.asarray(bar_rets, dtype=np.float64)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 10:
        return {"n_bars": n, "ann_ret": np.nan, "cagr": np.nan, "sharpe": np.nan, "max_dd": np.nan, "ann_vol": np.nan}
    mean_r = float(np.mean(r))
    std_r = float(np.std(r, ddof=1))
    ann_ret = mean_r * bars_per_year
    ann_vol = std_r * np.sqrt(bars_per_year)
    sharpe = (mean_r / std_r * np.sqrt(bars_per_year)) if std_r > 1e-12 else 0.0
    eq = np.cumprod(1.0 + np.clip(r, -0.99, 10.0))
    years = n / bars_per_year
    cagr = float(eq[-1] ** (1.0 / years) - 1.0) if (years > 0 and eq[-1] > 0) else -1.0
    peak = np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:]
    dd = eq / peak - 1.0
    max_dd = float(np.min(dd))
    return {
        "n_bars": n,
        "years": years,
        "total_ret": float(eq[-1] - 1.0),
        "ann_ret": ann_ret,
        "cagr": cagr,
        "ann_vol": ann_vol,
        "sharpe": sharpe,
        "max_dd": max_dd,
        "calmar": (cagr / abs(max_dd)) if abs(max_dd) > 1e-9 else 0.0,
    }

def block_bootstrap_ci(bar_rets, block_size=18, n_boot=2000, seed=42, bars_per_year=BARS_PER_YEAR):
    """Circular block bootstrap 95% CIs on arithmetic annualized return, CAGR, and Sharpe."""
    r = np.asarray(bar_rets, dtype=np.float64)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < block_size * 2:
        return {"ann_ret_ci": (np.nan, np.nan), "cagr_ci": (np.nan, np.nan), "sharpe_ci": (np.nan, np.nan)}
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block_size))
    r_ext = np.concatenate([r, r[:block_size]])
    starts = rng.integers(0, n, size=(n_boot, n_blocks))
    offsets = np.arange(block_size)[None, None, :]
    idx = (starts[:, :, None] + offsets).reshape(n_boot, -1)[:, :n]
    samp = r_ext[idx]  # (n_boot, n)

    means = samp.mean(axis=1)
    stds = samp.std(axis=1, ddof=1)
    ann_rets = means * bars_per_year
    sharpes = np.where(stds > 1e-12, means / stds * np.sqrt(bars_per_year), 0.0)
    # Fast log-sum for CAGR
    log_eq = np.log1p(np.clip(samp, -0.99, 10.0)).sum(axis=1)
    years = n / bars_per_year
    cagrs = np.expm1(log_eq / years)

    return {
        "ann_ret_ci": (float(np.percentile(ann_rets, 2.5)), float(np.percentile(ann_rets, 97.5))),
        "cagr_ci": (float(np.percentile(cagrs, 2.5)), float(np.percentile(cagrs, 97.5))),
        "sharpe_ci": (float(np.percentile(sharpes, 2.5)), float(np.percentile(sharpes, 97.5))),
        "p_pos": float(np.mean(ann_rets > 0)),
    }

def trade_bootstrap_ci(trade_rets, n_boot=2000, seed=42):
    """IID bootstrap 95% CI on mean trade return."""
    r = np.asarray(trade_rets, dtype=np.float64)
    r = r[np.isfinite(r)]
    if len(r) < 5:
        return (np.nan, np.nan), np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(r), size=(n_boot, len(r)))
    means = r[idx].mean(axis=1)
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))), float(np.mean(means > 0))
