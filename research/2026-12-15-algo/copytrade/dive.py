"""Deep dive on the only rule that survived latency in both folds: follow the top-K wallets by
formation-period PnL ('naive_pnl_top').  Rolling 2-week test windows, K sensitivity, breakdown
by category / price bucket, wallet concentration, and a longshot-excluded variant."""
from __future__ import annotations
import sys
import numpy as np, pandas as pd
from backtest import load, period, wallet_table, signals, evaluate, fmt, ts
from core import per_share_pnl

o = load('orders.parquet')
START = ts('2026-08-01')
T0S = ['2026-10-01', '2026-10-15', '2026-11-01', '2026-11-15', '2026-12-01']
STEP = 14 * 86400
rows = []
for f0 in T0S:
    t0 = ts(f0); t1 = min(t0 + STEP, ts('2026-12-15'))
    A = period(o, START, t0, True); B = period(o, t0, t1, False)
    W = wallet_table(A)
    for K in (10, 25, 50, 100, 200):
        ws = set(W.sort_values('pnl', ascending=False).index[:K])
        sig = signals(B, ws)
        for L in (30, 600):
            r = evaluate(sig, L, t0, t1)
            r10 = evaluate(sig, L, t0, t1, cmin=0.10, cmax=0.90)
            rows.append(dict(f0=f0, K=K, L=L, n=r.get('n', 0), r=r.get('mean_r'), r_lo=r.get('ci', (np.nan,))[0],
                             ps=r.get('ps'), t=r.get('t'), r_c10=r10.get('mean_r'), ps_c10=r10.get('ps'), n_c10=r10.get('n', 0)))
        if K == 50:
            s = sig.copy()
            p = s['fp_30'].to_numpy(np.float64)
            pnl, c = per_share_pnl(s['d'].to_numpy(), p, s['y0'].to_numpy(), s['fee_rate'].to_numpy())
            s['r'] = pnl / c; s['c'] = c
            s = s[np.isfinite(p) & (c >= .03) & (c <= .97)]
            s['usd'] = s['r'] * 5
            print(f'\n## {f0}  K=50 L30  n={len(s)}  total $ (5/sig)={s.usd.sum():+.1f}')
            print(' by cat:', s.groupby('cat', observed=True)['usd'].agg(['size', 'sum']).query('size>20').round(1).to_dict('index'))
            s['cb'] = pd.cut(s['c'], [0, .1, .3, .5, .7, .9, 1])
            print(' by price:', s.groupby('cb', observed=True)['usd'].agg(['size', 'sum', 'mean']).round(2).to_dict('index'))
            byw = s.groupby('wallet', observed=True)['usd'].sum().sort_values()
            print(f' wallets={len(byw)} top3 $={byw.tail(3).sum():+.1f} bottom3 $={byw.head(3).sum():+.1f} ex-top3 $={byw.iloc[:-3].sum():+.1f}')
R = pd.DataFrame(rows)
pd.set_option('display.width', 250)
print(R.round(4).to_string())
R.to_csv('results/dive_naive_pnl.csv', index=False)
for L in (30, 600):
    for K in (10, 25, 50, 100, 200):
        x = R[(R.K == K) & (R.L == L)]
        print(f'L={L} K={K}: windows>0 {int((x.r > 0).sum())}/{len(x)}  mean r {x.r.mean()*100:+.2f}%  mean ps {x.ps.mean()*100:+.2f}c  c10-90 r {x.r_c10.mean()*100:+.2f}%')
