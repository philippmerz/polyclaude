
"""Intraday/weekly variance clock ("business time") for crypto.

Var(log S_T/S_t) = L * sum_{m in (t,T]} w(m), where w(minute-of-week) is a seasonal variance profile
normalised to mean 1, estimated ONLY from data before the evaluation date, and L the per-minute variance level.
"""
from __future__ import annotations
import numpy as np

MOW = 7 * 24 * 60
YEAR_MIN = 365.25 * 24 * 60

def minute_of_week(ts: np.ndarray) -> np.ndarray:
    # 1970-01-01 was a Thursday; shift so Monday 00:00 UTC = 0
    return ((ts // 60) + 3 * 1440) % MOW

def fit_profile(ts: np.ndarray, close: np.ndarray, smooth: int = 30) -> np.ndarray:
    """Seasonal variance weights per minute-of-week from 1m log-returns (robust: squared returns winsorised)."""
    r = np.diff(np.log(close))
    ok = np.diff(ts) == 60
    r, m = r[ok], minute_of_week(ts[1:][ok])
    r2 = np.minimum(r * r, np.quantile(r * r, 0.999))
    s = np.bincount(m, weights=r2, minlength=MOW)
    n = np.bincount(m, minlength=MOW).astype(float)
    w = s / np.maximum(n, 1)
    k = np.ones(smooth) / smooth  # circular moving average
    w = np.convolve(np.concatenate([w[-smooth:], w, w[:smooth]]), k, mode="same")[smooth:-smooth]
    return w / w.mean()

def clock_minutes(profile: np.ndarray, t0: int, t1: int) -> float:
    """Seasonally-weighted number of minutes between epoch seconds t0<t1."""
    if t1 <= t0:
        return 0.0
    m0, n = int(((t0 // 60) + 3 * 1440) % MOW), int((t1 - t0) // 60)
    full, rem = divmod(n, MOW)
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([profile, profile]))])
    return full * profile.sum() + (cs[m0 + rem] - cs[m0])

def effective_T(profile: np.ndarray, t0: int, t1: int) -> float:
    """Year-fraction to plug into Black-Scholes with an annualised vol quoted on calendar time."""
    return clock_minutes(profile, t0, t1) / YEAR_MIN
