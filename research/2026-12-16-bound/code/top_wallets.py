"""Profile of the most profitable TAKER wallets in the copytrade tape (31k markets, Sep-Dec 2026):
what do the winners do? (net USD = sum shares*(edge) - fees at their own fills; maker activity is invisible)."""
import sys, os, gc, numpy as np, pandas as pd, pyarrow.parquet as pq
CT = '/workspace/polyclaude-live/research/2026-12-15-algo/copytrade'; sys.path.insert(0, CT)
from core import load_markets
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
tab = pq.read_table(os.path.join(CT, 'data', 'orders.parquet'), columns=['mi','ts','wallet','d','p0','shares','cost','edge','fee_rate','cat','fp_5'])
wc = tab.column('wallet').combine_chunks(); WN = wc.dictionary.to_pylist(); w = wc.indices.to_numpy()
cc = tab.column('cat').combine_chunks(); CATS = cc.dictionary.to_pylist(); cat = cc.indices.to_numpy()
mi = tab.column('mi').to_numpy(); ts = tab.column('ts').to_numpy(); p0 = tab.column('p0').to_numpy().astype(np.float64)
sh = tab.column('shares').to_numpy().astype(np.float64); cost = tab.column('cost').to_numpy().astype(np.float64)
edge = tab.column('edge').to_numpy().astype(np.float64); fr = tab.column('fee_rate').to_numpy().astype(np.float64)
d = tab.column('d').to_numpy().astype(np.float64); fp5 = tab.column('fp_5').to_numpy().astype(np.float64)
del tab; gc.collect()
mk = load_markets(); end = mk['end'].to_numpy().astype(np.float64)[mi]
pnl = sh * edge - sh * fr * p0 * (1 - p0)
NW = len(WN)
tot = np.bincount(w, weights=pnl, minlength=NW); vol = np.bincount(w, weights=cost, minlength=NW); n = np.bincount(w, minlength=NW)
top = np.argsort(-tot)[:15]
lines = [f'wallets {np.count_nonzero(n)}; total taker net PnL of all wallets: {tot.sum()/1e6:+.2f}M USD on {vol.sum()/1e9:.2f}B; top-15 below',
         f'share of total positive PnL earned by top 1% of wallets: {np.sort(tot[tot>0])[::-1][:max(1,int(0.01*np.count_nonzero(n)))].sum()/tot[tot>0].sum():.2f}']
for k in top:
    m = w == k
    tte = end[m] - ts[m]
    cm = np.bincount(cat[m], weights=cost[m], minlength=len(CATS)); topc = ', '.join(f'{CATS[j]} {cm[j]/cm.sum():.0%}' for j in np.argsort(-cm)[:2])
    imp5 = np.nanmean((d[m] * (fp5[m] - p0[m]))) * 100
    q = np.where(d[m] > 0, p0[m], 1 - p0[m])
    lines.append(f"{WN[k][:10]}… net={tot[k]:+,.0f} USD vol={vol[k]:,.0f} ROI={tot[k]/vol[k]:+.1%} orders={n[k]} median_order={np.median(cost[m]):,.0f} "
                 f"median_q={np.median(q):.2f} median_tte={np.median(tte)/3600:.1f}h share_tte<5min={np.mean(tte<300):.0%} markets={len(np.unique(mi[m]))} cats=[{topc}] imp@5s={imp5:+.2f}c")
open(os.path.join(OUT, 'top_wallets.txt'), 'w').write('\n'.join(lines)); print('\n'.join(lines))
