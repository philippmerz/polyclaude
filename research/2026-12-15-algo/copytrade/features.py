"""Build data/orders.parquet: one row per taker order with outcome, CLV and copy-fill features.

Columns added
  edge        d*(Y0 - p0): per-share resolution edge at the trader's own price
  clv_<h>     d*(mid(t+h) - p0): closing-line value h seconds later (mid = avg of last
              aggressor buy/sell prints), capped at market close - 60 s
  fp_<L>      YES-price of the first same-direction taker print at >= t+L (our fill), NaN if
              none within 1 h;  dep_<L>  same-direction USD printed in the 10 min after it
  first_seen  first order timestamp of the wallet anywhere in the dataset; prior_n order count
"""
from __future__ import annotations
import os, sys, time
import numpy as np, pandas as pd
from core import load_markets, load_fills, make_orders, Tape, DATA

HORIZONS = [300, 3600, 6 * 3600, 86400]
LATENCIES = [5, 30, 120, 600]
MIN_COST = 5.0   # USDC; smaller taker orders only feed the price tape


def build(parts=None, out='orders.parquet', nchunks=4):
    t0 = time.time()
    mk = load_markets()
    chunks = [build_chunk(mk, parts, (k, nchunks), t0) for k in range(nchunks)]
    from pandas.api.types import union_categoricals
    cats = {c: union_categoricals([ch[c] for ch in chunks], ignore_order=True) for c in ('cat', 'event', 'wallet')}
    for ch in chunks:
        for c in cats:
            ch[c] = pd.Categorical(ch[c], categories=cats[c].categories)
    o = pd.concat(chunks, ignore_index=True)
    del chunks
    o = o.sort_values('ts', kind='stable')
    o['prior_n'] = o.groupby('wallet', observed=True).cumcount().astype(np.int32)
    o['first_seen'] = o.groupby('wallet', observed=True)['ts'].transform('min')
    o = o.drop(columns=['tx']).reset_index(drop=True)
    o.to_parquet(os.path.join(DATA, out), compression='zstd')
    print('done', len(o), round(time.time() - t0), file=sys.stderr)
    return o


def build_chunk(mk, parts, chunk, t0):
    fills = load_fills(mk, parts, chunk)
    print('fills', len(fills), round(time.time() - t0), file=sys.stderr)
    T = Tape(fills)
    o = make_orders(fills)
    del fills
    print('orders', len(o), round(time.time() - t0), file=sys.stderr)
    mi = o['mi'].to_numpy(np.int64); ts = o['ts'].to_numpy(np.int64); d = o['d'].to_numpy(); p0 = o['p0'].to_numpy()
    closed = mk['closed'].to_numpy()[mi].astype(np.int64)
    o['y0'] = mk['y0'].to_numpy()[mi]
    o['closed'] = closed
    o['fee_rate'] = mk['fee_rate'].to_numpy()[mi]
    o['cat'] = pd.Categorical(mk['cat'].to_numpy()[mi])
    o['event'] = pd.Categorical(mk['event'].fillna(mk['cid']).to_numpy()[mi])
    o['edge'] = d * (o['y0'] - p0)
    o = o[ts < closed]   # post-close prints (redemption-time noise) are not decisions
    mi = o['mi'].to_numpy(np.int64); ts = o['ts'].to_numpy(np.int64); d = o['d'].to_numpy(); p0 = o['p0'].to_numpy()
    closed = o['closed'].to_numpy()
    for h in HORIZONS:
        tq = np.minimum(ts + h, closed - 60)
        o[f'clv_{h}'] = (d * (T.mid(mi, tq) - p0)).astype(np.float32)
    for L in LATENCIES:
        fp = np.full(len(o), np.nan); dep = np.full(len(o), np.nan)
        for s in (1, -1):
            k = d == s
            p, fts, dp = T.fill(s, mi[k], ts[k] + L)
            p = np.where(fts < closed[k], p, np.nan)
            fp[k] = p; dep[k] = dp
        o[f'fp_{L}'] = fp.astype(np.float32); o[f'dep_{L}'] = dep.astype(np.float32)
        ofp = np.full(len(o), np.nan)      # opposite-direction fill, for fading
        for s in (1, -1):
            k = d == s
            p, fts, _ = T.fill(-s, mi[k], ts[k] + L)
            ofp[k] = np.where(fts < closed[k], p, np.nan)
        o[f'ofp_{L}'] = ofp.astype(np.float32)
    # keep orders of >= MIN_COST USDC (signal-relevant); compact dtypes
    o = o[o['cost'] >= MIN_COST].drop(columns=['gross', 'nfill'])
    for c in ('shares', 'cost', 'edge', 'fee_rate'):
        o[c] = o[c].astype(np.float32)
    o['y0'] = o['y0'].astype(np.int8); o['closed'] = o['closed'].astype(np.int64)
    o['wallet'] = o['wallet'].cat.remove_unused_categories()
    print('chunk', chunk, len(o), round(time.time() - t0), file=sys.stderr, flush=True)
    return o.reset_index(drop=True)


if __name__ == '__main__':
    build(int(sys.argv[1]) if len(sys.argv) > 1 else None)
