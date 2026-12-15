"""Evaluate weather_full rows: calibration over ALL brackets (no volume filter) and three pre-registered rules,
event-clustered; plus the same rules restricted to high-volume brackets to show the selection artefact."""
import os, json, numpy as np, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
R = pd.DataFrame(json.load(open(os.path.join(ROOT, 'results', 'weather_full_rows.json'))))
T = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); T.append(s)
say(f"rows {len(R)}; events {R.event.nunique()}; brackets {R.cid.nunique()}; winners per event: {R[R.h==R.h.max()].groupby('event').y.sum().value_counts().to_dict()}")
def ev_stat(df, col):
    e = df.groupby('event')[col].mean(); return len(e), e.mean(), e.std(ddof=1) / np.sqrt(max(len(e), 2))
QB = [0, .02, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .98, 1.0]
for h in sorted(R.h.unique(), reverse=True):
    g = R[(R.h == h) & R['last'].notna()].copy(); g['b'] = pd.cut(g['last'], QB, include_lowest=True)
    say(f'\n-- tau = t0 - {h}h: calibration of last print, all brackets (n_brackets, mean price, realised)')
    for b, x in g.groupby('b', observed=True):
        say(f'   {str(b):14s} n={len(x):4d} ev={x.event.nunique():3d} price={x["last"].mean():.3f} realised={x.y.mean():.3f}')
    vt = g.groupby('event').vol_usd_in_window.transform(lambda v: v >= v.max() * 0.5)
    hv = g[vt]
    say(f'   restricted to each event\'s high-volume brackets (>=50% of event max): n={len(hv)} mean price={hv["last"].mean():.3f} realised={hv.y.mean():.3f}; others: n={len(g[~vt])} price={g[~vt]["last"].mean():.3f} realised={g[~vt].y.mean():.3f}')
    # rules at executable follower prints
    s = g.copy()
    s['ey'] = s.exec_yes; s['cn'] = 1 - s.exec_no
    s['r_yes'] = (s.y - s.ey - s.rate * s.ey * (1 - s.ey)) / s.ey
    s['r_no'] = ((1 - s.y) - s.cn - s.rate * s.cn * (1 - s.cn)) / s.cn
    r1 = s[(s['last'] >= .15) & (s['last'] < .40) & s.ey.notna()]
    n, m, se = ev_stat(r1, 'r_yes'); say(f'   S1 buy YES on brackets last in [0.15,0.40): events={n} signals={len(r1)} per-$={100*m:+.1f}% +-{100*se:.1f}')
    fav = s.loc[s.groupby('event')['last'].idxmax()]
    r2 = fav[(fav['last'] >= .6) & (fav['last'] < .95) & fav.cn.notna()]
    n, m, se = ev_stat(r2, 'r_no'); say(f'   S2 buy NO on the favourite (last in [0.60,0.95)): events={n} per-$={100*m:+.1f}% +-{100*se:.1f}')
    r3 = s[(s['last'] < .10) & (s['last'] > .005) & s.ey.notna()]
    n, m, se = ev_stat(r3, 'r_yes'); say(f'   S3 buy YES on longshots (last in (0.005,0.10)): events={n} signals={len(r3)} per-$={100*m:+.1f}% +-{100*se:.1f}')
    r4 = s[(s['last'] >= .6) & (s['last'] < .95) & s.ey.notna()]
    n, m, se = ev_stat(r4, 'r_yes'); say(f'   S4 buy YES on favourites (last in [0.60,0.95)): events={n} per-$={100*m:+.1f}% +-{100*se:.1f}')
open(os.path.join(ROOT, 'results', 'weather_full.txt'), 'w').write('\n'.join(T))
