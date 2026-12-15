
"""Closed-form binary/range/touch pricers for Polymarket price markets.

Conventions: S spot, K strike, T years, sigma annualised lognormal vol, r=q=0 (crypto, ~0 carry over hours/days).
All prices are probabilities under the pricing measure (= undiscounted digital values).
"""
from __future__ import annotations
import math
from typing import Callable, Optional

SQ2 = math.sqrt(2.0)

def ncdf(x: float) -> float:
    return 0.5 * math.erfc(-x / SQ2)

def npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)

def d1d2(S: float, K: float, T: float, sigma: float, mu: float = 0.0):
    v = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (mu + 0.5 * sigma * sigma) * T) / v
    return d1, d1 - v

def bs_call(S, K, T, sigma, mu=0.0):
    if T <= 0 or sigma <= 0:
        return max(S - K, 0.0)
    d1, d2 = d1d2(S, K, T, sigma, mu)
    return S * math.exp(mu * T) * ncdf(d1) - K * ncdf(d2)

def digital_above(S: float, K: float, T: float, sigma: float, mu: float = 0.0) -> float:
    """P(S_T > K) under GBM with drift mu: N(d2)."""
    if T <= 0 or sigma <= 0:
        return 1.0 if S > K else 0.0
    return ncdf(d1d2(S, K, T, sigma, mu)[1])

def digital_above_smile(S: float, K: float, T: float, vol_of_k: Callable[[float], float], h_rel: float = 1e-4) -> float:
    """Digital under a smile = -dC/dK (call-spread limit), with sigma = vol_of_k(K).
    Equivalent to N(d2) - Vega(K) * dsigma/dK."""
    h = K * h_rel
    c_lo = bs_call(S, K - h, T, vol_of_k(K - h))
    c_hi = bs_call(S, K + h, T, vol_of_k(K + h))
    return min(1.0, max(0.0, (c_lo - c_hi) / (2 * h)))

def digital_above_skew(S, K, T, sigma, dsig_dk):
    """Analytic first-order skew correction: N(d2) - S*phi(d1)*sqrt(T)*dsigma/dK."""
    if T <= 0:
        return 1.0 if S > K else 0.0
    d1, d2 = d1d2(S, K, T, sigma)
    return min(1.0, max(0.0, ncdf(d2) - S * npdf(d1) * math.sqrt(T) * dsig_dk))

def bucket(S, lo: Optional[float], hi: Optional[float], T, sigma, mu=0.0, above: Callable = None) -> float:
    """P(lo <= S_T < hi); lo=None means -inf, hi=None means +inf."""
    f = above or (lambda k: digital_above(S, k, T, sigma, mu))
    pl = 1.0 if lo is None else f(lo)
    ph = 0.0 if hi is None else f(hi)
    return max(0.0, pl - ph)

def touch_prob(S: float, B: float, T: float, sigma: float, mu: float = 0.0, monitor_dt: float = 0.0) -> float:
    """P(path of GBM hits barrier B before T). Reflection principle with drift
    (nu = mu - sigma^2/2 for log-price). Optional Broadie-Glasserman-Kou continuity correction
    for discrete monitoring every monitor_dt years: B -> B*exp(+-0.5826 sigma sqrt(dt)) (away from spot)."""
    if (B >= S and S >= B) or T <= 0:
        return 1.0 if S == B else 0.0
    if monitor_dt > 0:
        adj = math.exp(0.5826 * sigma * math.sqrt(monitor_dt))
        B = B * adj if B > S else B / adj
    nu = mu - 0.5 * sigma * sigma
    sT = sigma * math.sqrt(T)
    if B > S:
        b = math.log(B / S)
        return min(1.0, ncdf((-b + nu * T) / sT) + math.exp(2 * nu * b / sigma**2) * ncdf((-b - nu * T) / sT))
    b = math.log(S / B)  # down barrier: reflect the problem (log-price -> -log-price, drift -> -nu)
    nu2 = -nu
    return min(1.0, ncdf((-b + nu2 * T) / sT) + math.exp(2 * nu2 * b / sigma**2) * ncdf((-b - nu2 * T) / sT))

def taker_fee(p: float, rate: float = 0.0, exponent: float = 1.0) -> float:
    """Polymarket 2026 taker fee per share: rate * (p(1-p))^exponent (feeSchedule)."""
    return rate * (p * (1 - p)) ** exponent
