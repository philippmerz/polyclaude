import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import to_yes_space, make_orders, Tape, per_share_pnl, taker_fee_per_share, fee_rate
from stats import cluster_t, eb_shrink, bh


def test_yes_space():
    d, p0 = to_yes_space([0, 0, 1, 1], [True, False, True, False], [.3, .3, .3, .3])
    assert list(d) == [1, -1, -1, 1]
    assert np.allclose(p0, [.3, .3, .7, .7])


def test_fee():
    assert abs(taker_fee_per_share(.05, .5) * 100 - 1.25) < 1e-9     # docs table: 100 sh @ 50c -> $1.25
    assert abs(taker_fee_per_share(.01, .3) * 100 - .21) < 1e-9
    assert fee_rate({'fees': False, 'fee_type': 'sports_fees_v3'}) == 0
    assert fee_rate({'fees': True, 'fee_type': 'politics_fees'}) == .01


def test_pnl():
    pnl, c = per_share_pnl([1, -1], [.4, .4], [1, 1])
    assert np.allclose(c, [.4, .6]) and np.allclose(pnl, [.6, -.6])


def _fills():
    return pd.DataFrame(dict(mi=[0, 0, 0, 0, 1], ts=[100, 110, 200, 300, 105], d=np.array([1, -1, 1, -1, 1], np.int8),
                             p0=np.array([.50, .48, .55, .53, .9], np.float32), size=np.float32(10),
                             wallet=pd.Categorical(['a', 'b', 'c', 'a', 'z']), tx=['t1', 't2', 't3', 't4', 't5']))


def test_tape_lookups():
    T = Tape(_fills())
    assert np.isclose(T.mid([0], [150])[0], (.50 + .48) / 2)
    assert np.isnan(T.mid([0], [50])[0])                 # nothing before
    p, ts, depth = T.fill(1, np.array([0]), np.array([101]))
    assert np.isclose(p[0], .55) and ts[0] == 200         # next aggressor buy
    p, ts, _ = T.fill(1, np.array([0]), np.array([201]))
    assert np.isnan(p[0])                                 # no later buy in market 0 (must not leak into market 1)
    p, ts, _ = T.fill(1, np.array([0]), np.array([101]), max_wait=50)
    assert np.isnan(p[0])


def test_orders():
    f = pd.DataFrame(dict(mi=[0, 0, 0], ts=[1, 1, 2], d=np.array([1, 1, -1], np.int8), p0=np.array([.5, .6, .6], np.float32),
                          size=np.float32([10, 10, 5]), buy=[True, True, False], wallet=pd.Categorical(['a', 'a', 'a']), tx=np.array([1, 1, 2], np.int64)))
    o = make_orders(f)
    assert len(o) == 2
    r = o[o['tx'] == 1].iloc[0]
    assert r['d'] == 1 and np.isclose(r['shares'], 20) and np.isclose(r['p0'], .55)


def test_stats():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, 1000)
    m, se, t = cluster_t(x, np.arange(1000))
    assert abs(se - 1 / np.sqrt(1000)) < .01
    m, se, t = cluster_t(np.r_[np.ones(10), -np.ones(10)], np.r_[np.zeros(10), np.ones(10)])
    assert se > .5                                         # perfectly clustered -> huge se
    post, psd, tau, mu0 = eb_shrink(rng.normal(0, 1, 500), np.ones(500))
    assert tau < .2 and np.abs(post).max() < .5          # pure noise shrinks to ~0
    p = np.r_[np.full(10, 1e-6), rng.uniform(size=990)]
    assert bh(p, .05)[:10].all() and bh(p, .05).sum() < 20
