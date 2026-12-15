
import sys, os, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pricers.empirical_touch import EmpiricalTouch
from pricers.digital import touch_prob

def test_gaussian_paths_match_reflection():
    # On simulated GBM the empirical pricer should approximate the reflection formula (discretely monitored, hourly).
    rng = np.random.default_rng(3)
    n = 24 * 365 * 3 * 60 // 60  # 3 years of hourly points expressed as minutes grid below
    t = np.arange(n, dtype=np.int64) * 3600
    sig_h = 0.01
    lp = np.cumsum(rng.standard_normal(n) * sig_h)
    et = EmpiricalTouch(t, 100 * np.exp(lp), step_h=6)
    tt = t[-1] - 1
    S = 100 * math.exp(lp[-1])
    for H, dist in [(24, 0.05), (168, 0.12)]:
        K = S * math.exp(dist)
        emp = et.prob(tt, S, K, H, lookback_days=900)
        sig_ann = et.sigma_h(tt) * math.sqrt(24 * 365.25)
        ref = touch_prob(S, K, H / (24 * 365.25), sig_ann, mu=0.5 * sig_ann**2, monitor_dt=1 / (24 * 365.25))
        assert abs(emp - ref) < 0.06, (H, emp, ref)

def test_monotone_in_distance():
    rng = np.random.default_rng(4)
    n = 24 * 400
    t = np.arange(n, dtype=np.int64) * 3600
    lp = np.cumsum(rng.standard_t(3, n) * 0.006)
    et = EmpiricalTouch(t, 100 * np.exp(lp))
    S = 100 * math.exp(lp[-1])
    ps = [et.prob(t[-1], S, S * math.exp(d), 72) for d in (0.01, 0.03, 0.06)]
    assert ps[0] >= ps[1] >= ps[2]
