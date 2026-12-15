"""Statistics helpers: cluster-robust t, empirical-Bayes shrinkage, BH-FDR, cluster bootstrap."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats as st


def cluster_t(x, clusters):
    """Mean of x and its cluster-robust (CR0) standard error / t-stat."""
    x = np.asarray(x, float); n = len(x)
    if n < 2: return np.nan, np.nan, np.nan
    m = x.mean()
    s = pd.Series(x - m).groupby(np.asarray(clusters)).sum().to_numpy()
    G = len(s)
    se = np.sqrt((s ** 2).sum()) / n * np.sqrt(G / max(G - 1, 1))
    return m, se, (m / se if se > 0 else np.nan)


def eb_shrink(m, se):
    """Normal-normal empirical Bayes: m_i ~ N(mu_i, se_i^2), mu_i ~ N(mu0, tau^2).
    Method-of-moments tau^2; returns posterior means, posterior sds, tau."""
    m = np.asarray(m, float); se = np.asarray(se, float)
    ok = np.isfinite(m) & np.isfinite(se) & (se > 0)
    w = 1 / se[ok] ** 2
    mu0 = np.sum(w * m[ok]) / np.sum(w)
    tau2 = max(np.var(m[ok]) - np.mean(se[ok] ** 2), 0.0)
    B = tau2 / (tau2 + se ** 2) if tau2 > 0 else np.zeros_like(se)
    post = mu0 + B * (m - mu0)
    psd = np.sqrt(B * se ** 2) if tau2 > 0 else np.zeros_like(se)
    return post, psd, np.sqrt(tau2), mu0


def bh(p, q=0.1):
    """Benjamini-Hochberg: boolean mask of discoveries at FDR q."""
    p = np.asarray(p, float); n = np.sum(np.isfinite(p))
    out = np.zeros(len(p), bool)
    if n == 0: return out
    pf = np.where(np.isfinite(p), p, 2.0)
    order = np.argsort(pf); ranked = pf[order]
    thr = q * np.arange(1, len(p) + 1) / n
    below = np.nonzero(ranked <= thr)[0]
    if len(below): out[order[:below[-1] + 1]] = True
    return out


def one_sided_p(t):
    return st.norm.sf(np.asarray(t, float))


def cluster_bootstrap_mean(x, clusters, B=2000, seed=0):
    """95% CI of the mean of x, resampling clusters."""
    x = np.asarray(x, float); c = pd.Series(np.asarray(clusters))
    codes, uniq = pd.factorize(c)
    sums = np.bincount(codes, weights=x); cnts = np.bincount(codes)
    rng = np.random.default_rng(seed); G = len(uniq)
    bs = []
    for _ in range(B):
        k = rng.integers(0, G, G)
        bs.append(sums[k].sum() / max(cnts[k].sum(), 1))
    return np.percentile(bs, [2.5, 97.5])
