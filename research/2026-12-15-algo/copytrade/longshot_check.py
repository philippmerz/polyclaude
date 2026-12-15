"""Is the per-$ profit of 'follow top-PnL wallets' just a price-bucket effect?  Copy-everyone
baseline (first buy per wallet/market/side, fill at first same-side print >= t+30s, fees in)
by category and entry-price bucket, per half of the sample."""
import numpy as np, pandas as pd
from backtest import load, period, signals, ts
from core import per_share_pnl
o = load('orders.parquet')
for lab, a, b in [('Aug15-Oct15', '2026-08-15', '2026-10-15'), ('Oct15-Dec15', '2026-10-15', '2026-12-15')]:
    B = period(o, ts(a), ts(b), False)
    s = B[B['buy']].drop_duplicates(['wallet', 'mi', 'd'])
    p = s['fp_30'].to_numpy(np.float64)
    pnl, c = per_share_pnl(s['d'].to_numpy(), p, s['y0'].to_numpy(), s['fee_rate'].to_numpy())
    s = s.assign(r=pnl / c, c=c, ps=pnl)[np.isfinite(p) & (c >= .03) & (c <= .97)]
    s['cb'] = pd.cut(s['c'], [0, .1, .2, .3, .5, .7, .9, 1])
    g = s.groupby(['cat', 'cb'], observed=True).agg(n=('r', 'size'), r=('r', 'mean'), ps=('ps', 'mean'), ev=('event', 'nunique'))
    print('\n##', lab); print(g[g.n > 2000].round(4).to_string())
