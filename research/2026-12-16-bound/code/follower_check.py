"""Check whether the positive follower edge in culture/tech/politics (empirics F, share-weighted) survives
(i) equal weight per event (event-clustered SE) and (ii) the split negRisk-family (bracket) vs standalone binary,
since the >= $20k final-volume universe filter favours brackets the flow chased into."""
import sys, os, numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.compute as pc
CT = '/workspace/polyclaude-live/research/2026-12-15-algo/copytrade'; sys.path.insert(0, CT)
from core import load_markets
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
tab = pq.read_table(os.path.join(CT, 'data', 'orders.parquet'), columns=['mi','ts','d','p0','y0','fee_rate','cat','event','fp_5'])
CATS = tab.column('cat').combine_chunks().dictionary.to_pylist()
keep = np.isin(tab.column('cat').combine_chunks().indices.to_numpy(), [CATS.index(c) for c in ('culture','tech','politics','sports')])
df = tab.filter(keep).to_pandas(); del tab
mk = load_markets(); df['nr'] = mk['neg_risk'].fillna(False).astype(bool).to_numpy()[df.mi.values]
df['cat'] = df['cat'].astype(str); df['event'] = df['event'].astype(str)
f = df.fp_5; df['r'] = df.d * (df.y0 - f) - df.fee_rate * f * (1 - f)        # follower net c/share at +5s
df = df[f.notna()]
df['half'] = np.where(df.ts < pd.Timestamp('2026-11-01', tz='UTC').timestamp(), 'pre-Nov', 'Nov-Dec')
L = []
for (c, nr), g in df.groupby(['cat', 'nr']):
    e = g.groupby('event')['r'].mean()
    halves = '; '.join(f"{h}: {100*x.groupby('event')['r'].mean().mean():+.2f}c (ev {x.event.nunique()})" for h, x in g.groupby('half'))
    L.append(f"{c:9s} negRisk={str(nr):5s} orders={len(g):8d} events={len(e):5d} follower@5s net, equal-weight per event = {100*e.mean():+.2f}c +- {100*e.std(ddof=1)/np.sqrt(len(e)):.2f}  | {halves}")
open(os.path.join(OUT, 'follower_check.txt'), 'w').write('\n'.join(L)); print('\n'.join(L))
