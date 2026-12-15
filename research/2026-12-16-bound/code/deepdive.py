"""Deep-dives on the two cells that survived the event-clustered walk-forward audit:
 (a) weather temperature brackets (favourite overpricing), (b) crypto up/down candles near expiry.
Event-clustered tables of taker-at-follower-fill (+5s/+30s) return per $ and win rate vs price."""
import sys, os, gc, numpy as np, pandas as pd, pyarrow.parquet as pq
CT = '/workspace/polyclaude-live/research/2026-12-15-algo/copytrade'; sys.path.insert(0, CT)
from core import load_markets
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
T = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); T.append(s)
import pyarrow.compute as pc
tab = pq.read_table(os.path.join(CT, 'data', 'orders.parquet'), columns=['mi','ts','d','p0','cost','y0','closed','fee_rate','cat','event','fp_5','fp_30','dep_30'])
catc = tab.column('cat').combine_chunks(); CATS = catc.dictionary.to_pylist()
keep = np.isin(catc.indices.to_numpy(), [CATS.index('weather'), CATS.index('crypto_updown')])
tab = tab.filter(keep); df = tab.to_pandas(); del tab; gc.collect()
df['cat'] = df['cat'].astype(str); df['event'] = df['event'].astype(str)
mk = load_markets(); df['end'] = mk['end'].to_numpy()[df.mi.values]; df['q_text'] = mk['q'].to_numpy()[df.mi.values]
df['tte'] = df['end'] - df['ts']
for L in (0, 5, 30):
    f = df['p0'] if L == 0 else df[f'fp_{L}']
    qf = np.where(df.d > 0, f, 1 - f); fee = df.fee_rate * f * (1 - f)
    ys = np.where(df.d > 0, df.y0, 1 - df.y0); df['ys'] = ys
    df[f'q{L}'] = qf; df[f'r{L}'] = (ys - qf - fee) / qf
QB = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0]
def table(g, L, label):
    g = g[~g[f'r{L}'].isna() & (g[f'q{L}'] > 0.005) & (g[f'q{L}'] < 0.995)].copy()
    g['b'] = pd.cut(g[f'q{L}'], QB, labels=False, include_lowest=True)
    out = []
    for b, h in g.groupby('b'):
        e = h.groupby('event').agg(r=(f'r{L}', 'mean'), w=('ys', 'mean'), q=(f'q{L}', 'mean'))
        if len(e) < 15: continue
        out.append(f"[{QB[int(b)]:.2f}-{QB[int(b)+1]:.2f}] ev={len(e)} q={e.q.mean():.3f} win={e.w.mean():.3f} r={100*e.r.mean():+.1f}%±{100*e.r.std(ddof=1)/np.sqrt(len(e)):.1f}")
    say(label); [say('   ' + x) for x in out]
w = df[df.cat == 'weather']
say('WEATHER: markets', w.mi.nunique(), 'events', w.event.nunique(), 'taker USD', round(w.cost.sum()), 'span', pd.to_datetime(w.ts.min(), unit='s'), pd.to_datetime(w.ts.max(), unit='s'))
say('example questions:', '; '.join(w.q_text.drop_duplicates().head(4)))
for lo, hi, nm in [(0, 6*3600, 'tte<6h'), (6*3600, 24*3600, 'tte 6-24h'), (24*3600, 1e9, 'tte>24h'), (-1e9, 1e9, 'all')]:
    table(w[(w.tte >= lo) & (w.tte < hi)], 30, f'weather taker@+30s, {nm}: per-event mean')
# monthly stability of the core weather signal: buy side priced 0.15-0.40 (i.e. against the favourite) at follower fill +30s
ww = w[~w.r30.isna() & (w.q30 >= .15) & (w.q30 < .40)].copy(); ww['mon'] = pd.to_datetime(ww.ts, unit='s').dt.to_period('M')
for m, h in ww.groupby('mon'):
    e = h.groupby('event')['r30'].mean(); say(f'weather 0.15-0.40 side by month {m}: events={len(e)} r={100*e.mean():+.1f}%±{100*e.std(ddof=1)/np.sqrt(len(e)):.1f}')
ww2 = w[~w.r30.isna() & (w.q30 >= .70) & (w.q30 < .95)].copy(); ww2['mon'] = pd.to_datetime(ww2.ts, unit='s').dt.to_period('M')
for m, h in ww2.groupby('mon'):
    e = h.groupby('event')['r30'].mean(); say(f'weather favourite 0.70-0.95 side by month {m}: events={len(e)} r={100*e.mean():+.1f}%±{100*e.std(ddof=1)/np.sqrt(len(e)):.1f}')
say('weather depth printed in 10 min after the follower fill (USD), median/p25 for q 0.15-0.40:', ww.dep_30.median(), ww.dep_30.quantile(.25))
u = df[df.cat == 'crypto_updown']
say('\nUPDOWN: markets', u.mi.nunique(), 'taker USD', round(u.cost.sum()))
for lo, hi, nm in [(0, 30, 'last 30s'), (30, 90, '30-90s'), (90, 300, '90-300s'), (300, 900, '5-15min')]:
    table(u[(u.tte >= lo) & (u.tte < hi)], 5, f'updown taker@+5s, {nm} before end')
open(os.path.join(OUT, 'deepdive.txt'), 'w').write('\n'.join(T)); print('DONE')
