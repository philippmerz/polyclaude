
import math, sys, os, random
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pricers.digital import *
from pricers.volclock import fit_profile, clock_minutes, effective_T, MOW

def test_digital_is_minus_dcdk_flat():
    S, K, T, s = 100, 105, 0.1, 0.6
    assert abs(digital_above_smile(S, K, T, lambda k: s) - digital_above(S, K, T, s)) < 1e-6

def test_skew_analytic_matches_numeric():
    S, T, s0, a = 100, 0.05, 0.7, -0.002  # vol falls 0.2 vol-pts per $ of strike
    vol = lambda k: s0 + a * (k - S)
    for K in (90, 100, 110):
        num = digital_above_smile(S, K, T, vol)
        ana = digital_above_skew(S, K, T, vol(K), a)
        assert abs(num - ana) < 1e-6
        assert num > digital_above(S, K, T, vol(K))  # negative skew raises P(above)

def test_buckets_sum_to_one():
    S, T, s = 45000, 2 / 365, 0.7
    edges = [None] + list(range(40000, 50001, 1000)) + [None]
    tot = sum(bucket(S, edges[i], edges[i + 1], T, s) for i in range(len(edges) - 1))
    assert abs(tot - 1) < 1e-12

def test_touch_zero_drift_reflection():
    # driftless log-price (mu = sigma^2/2): P(hit) = 2 N(-b / (sigma sqrt T))
    S, B, T, s = 100, 110, 0.25, 0.5
    p = touch_prob(S, B, T, s, mu=0.5 * s * s)
    assert abs(p - 2 * ncdf(-math.log(B / S) / (s * math.sqrt(T)))) < 1e-12

def test_touch_monte_carlo_with_drift():
    rng = np.random.default_rng(0)
    S, T, s, mu, n, steps = 100.0, 0.1, 0.8, 0.3, 20000, 2000
    dt = T / steps
    z = rng.standard_normal((n, steps)).astype(np.float32)
    lp = np.cumsum((mu - 0.5 * s * s) * dt + s * math.sqrt(dt) * z, axis=1)
    for B in (110.0, 92.0):
        hit = (lp.max(1) >= math.log(B / S)).mean() if B > S else (lp.min(1) <= math.log(B / S)).mean()
        cont = touch_prob(S, B, T, s, mu)
        disc = touch_prob(S, B, T, s, mu, monitor_dt=dt)  # BGK correction for the discrete MC
        assert abs(disc - hit) < 0.015, (B, hit, cont, disc)
        assert cont >= disc

def test_touch_dominates_terminal():
    S, T, s = 100, 0.05, 0.6
    assert touch_prob(S, 108, T, s) >= digital_above(S, 108, T, s)
    assert touch_prob(S, 93, T, s) >= 1 - digital_above(S, 93, T, s)

def test_fee():
    assert abs(taker_fee(0.5, 0.01, 1) - 0.0025) < 1e-12
    assert abs(taker_fee(0.5, 0.25, 2) - 0.015625) < 1e-12

def test_volclock_flat_profile():
    prof = np.ones(MOW)
    assert abs(clock_minutes(prof, 0, 3600) - 60) < 1e-9
    assert abs(clock_minutes(prof, 120, 120 + 9 * 86400) - 9 * 1440) < 1e-6

def test_volclock_recovers_seasonality():
    rng = np.random.default_rng(1)
    n = 8 * MOW
    ts = np.arange(n, dtype=np.int64) * 60
    true = np.where(((ts // 3600) % 24 >= 13) & ((ts // 3600) % 24 < 21), 2.0, 0.5)
    r = rng.standard_normal(n) * 1e-3 * np.sqrt(true)
    prof = fit_profile(ts, 100 * np.exp(np.cumsum(r)), smooth=1)
    hours = (np.arange(MOW) // 60 + 0) % 24  # minute-of-week starts Monday 00:00 UTC
    assert prof[(hours >= 14) & (hours < 20)].mean() > 2.5 * prof[(hours >= 1) & (hours < 11)].mean()
