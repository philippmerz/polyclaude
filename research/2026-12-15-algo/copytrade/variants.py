"""Variant strategies, all evaluated walk-forward with backtest.evaluate:

  consensus   >=2 distinct formation-selected wallets buy the same side of a market in B;
              enter after the 2nd one (latency L from its order)
  category    wallet skill estimated per (wallet, category) on A; copy only in that category
  fresh_size  large buy orders from wallets new to the dataset (informed-flow detection);
              no wallet selection, thresholds fixed a priori, reported on A and B separately
  size_flow   all large taker buys (any wallet) by size bucket: is size itself a signal?
"""
from __future__ import annotations
import sys, json, os
import numpy as np, pandas as pd
from backtest import FOLDS, LAT, ts, load, period, wallet_table, select, signals, evaluate, fmt
from stats import bh, one_sided_p
from core import DATA


def consensus(B, wallets, k=2, window=2 * 86400):
    s = signals(B, wallets).sort_values('ts')
    if s.empty: return s
    s = s.assign(rank=s.groupby(['mi', 'd'], observed=True).cumcount() + 1)
    first_ts = s.groupby(['mi', 'd'], observed=True)['ts'].transform('min')
    hit = s[(s['rank'] == k) & (s['ts'] - first_ts <= window)]
    return hit


def category_sets(A, min_units=10, k=10):
    out = set()
    for cat, Ac in A.groupby('cat', observed=True):
        if len(Ac) < 1000: continue
        W = wallet_table(Ac, min_units=min_units)
        if len(W) < 20: continue
        Wq = W[(W['units'] >= 15) & (W['bothside'] < 0.5)]
        disc = Wq.index[bh(one_sided_p(Wq['e_t'].to_numpy()), 0.10)]
        top = W[W['units'] >= min_units].sort_values('e_post', ascending=False).index[:k]
        out |= {(w, cat) for w in set(disc) | set(top)}
    return out


def fresh_size(o, t0, t1, min_cost, fresh_days=3, max_prior=5):
    x = period(o, t0, t1, False); x = x[x['buy']]
    x = x[(x['cost'] >= min_cost) & (x['ts'] - x['first_seen'] <= fresh_days * 86400) & (x['prior_n'] < max_prior)]
    return x.drop_duplicates(['wallet', 'mi', 'd'])


def size_flow(o, t0, t1, lo, hi):
    x = period(o, t0, t1, False)
    x = x[x['buy'] & (x['cost'] >= lo) & (x['cost'] < hi)]
    return x.drop_duplicates(['wallet', 'mi', 'd'])


def show(name, sig, t0, t1, out, Ls=(None, 5, 30, 120, 600), fade=False):
    res = {}
    print(f'-- {name}: signals={len(sig)}')
    for L in Ls:
        r = evaluate(sig, L, t0, t1, fade=fade); res['own' if L is None else f'L{L}'] = r
        print(f"   {'own' if L is None else f'L{L}':5s} {fmt(r)}")
    out[name] = res


def main(name='orders.parquet'):
    o = load(name)
    allres = {}
    for fs, f0, f1 in FOLDS:
        a, t0, t1 = ts(fs), ts(f0), ts(f1)
        print(f'\n### fold {fs}..{f0} -> {f1}')
        res = allres.setdefault(f0, {})
        A = period(o, a, t0, True)
        B = period(o, t0, t1, False)
        W = wallet_table(A); S = select(W)
        for setname in ('eb_top', 'clv_eb_top', 'res_bh10', 'naive_pnl_top'):
            ws = S[setname] if setname != 'eb_top' else set(W[W['units'] >= 10].sort_values('e_post', ascending=False).index[:200])
            show(f'consensus2[{setname}{"200" if setname == "eb_top" else ""}]', consensus(B, ws), t0, t1, res)
        cs = category_sets(A)
        Bc = B[[(w, c) in cs for w, c in zip(B['wallet'], B['cat'])]] if len(cs) else B.iloc[:0]
        show(f'category_skill (pairs={len(cs)})', signals(Bc, set(Bc['wallet'])), t0, t1, res)
        for lab, (u, v) in {'A': (a, t0), 'B': (t0, t1)}.items():
            for mc in (1000, 5000, 20000):
                fs_ = fresh_size(o, u, v, mc)
                show(f'fresh_size>={mc} [{lab}]', fs_, u, v, res, Ls=(None, 30, 600))
                show(f'FADE fresh_size>={mc} [{lab}]', fs_, u, v, res, Ls=(30, 600), fade=True)
        for lo, hi in ((10, 100), (100, 1000), (1000, 10000), (10000, 1e12)):
            show(f'size_flow {lo}-{hi} [B]', size_flow(o, t0, t1, lo, hi), t0, t1, res, Ls=(None, 30, 600))
    json.dump(allres, open(os.path.join(DATA, 'variants_results.json'), 'w'), default=str, indent=1)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'orders.parquet')
