"""Audit of empirics.py section E/F with (i) EVENT-clustered statistics (brackets of one event are
mutually exclusive, so markets are not independent), (ii) the follower's achievable fill at +L
(first same-direction taker print >= t+L) instead of the leader's own price, (iii) per-share and
per-$ metrics, winsorised and raw, and (iv) per-category attribution of the selected cells.
Writes results/empirics2.txt, results/e2_signals.csv.gz (test signals; small, derived)."""
import json, sys, os, gc, numpy as np, pandas as pd, pyarrow.parquet as pq
CT = '/workspace/polyclaude-live/research/2026-12-15-algo/copytrade'
sys.path.insert(0, CT)
from core import load_markets
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
T = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); T.append(s)
tab = pq.read_table(os.path.join(CT, 'data', 'orders.parquet'),
                    columns=['mi','ts','d','p0','cost','y0','closed','fee_rate','cat','event','fp_30','fp_600','dep_30'])
def col(n, dt=None):
    a = tab.column(n).combine_chunks().to_numpy(zero_copy_only=False); return a.astype(dt) if dt else a
catc = tab.column('cat').combine_chunks(); CATS = catc.dictionary.to_pylist(); cat = catc.indices.to_numpy().astype(np.int8)
evc = tab.column('event').combine_chunks(); ev = evc.indices.to_numpy().astype(np.int32); EVN = evc.dictionary.to_pylist()
mi = col('mi', np.int32); ts = col('ts', np.int64); d = col('d', np.int8); p0 = col('p0', np.float32)
y0 = col('y0', np.int8); closed = col('closed', np.int64); fr = col('fee_rate', np.float32)
fpL = {30: col('fp_30', np.float32), 600: col('fp_600', np.float32)}; dep30 = col('dep_30', np.float32); cost = col('cost', np.float32)
del tab, catc, evc; gc.collect()
mk = load_markets(); NM = len(mk); end = mk['end'].to_numpy().astype(np.float64)[mi]
N = len(mi); NC = len(CATS); NE = int(ev.max()) + 1
q = np.where(d > 0, p0, 1 - p0).astype(np.float32); ys = np.where(d > 0, y0, 1 - y0).astype(np.int8)
QB = np.array([0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0]); NQ = len(QB) - 1
qb = np.clip(np.searchsorted(QB, q, side='right') - 1, 0, NQ - 1).astype(np.int8)
tte = ((end - ts) / 3600.0).astype(np.float32); hb = np.searchsorted(np.array([1, 24, 168]), tte, side='right').astype(np.int8)
NCELL = NC * NQ * 4; cell = (cat.astype(np.int32) * NQ + qb) * 4 + hb
def cname(c):
    h = c % 4; b = (c // 4) % NQ; k = c // (4 * NQ)
    return f"{CATS[k]}|q{QB[b]:.2f}-{QB[b+1]:.2f}|{['<1h','1-24h','1-7d','>7d'][h]}"
def ev_clustered(cellv, val, mask, ncell):
    key = cellv[mask].astype(np.int64) * NE + ev[mask]
    u, inv = np.unique(key, return_inverse=True)
    mm = np.bincount(inv, weights=val[mask].astype(np.float64)) / np.bincount(inv); cu = (u // NE)
    k = np.bincount(cu, minlength=ncell); s1 = np.bincount(cu, weights=mm, minlength=ncell); s2 = np.bincount(cu, weights=mm*mm, minlength=ncell)
    with np.errstate(invalid='ignore', divide='ignore'):
        mean = s1 / k; se = np.sqrt((s2 - k*mean**2) / (k - 1) / k)
    return mean, se, k
folds = [('2026-10-01','2026-10-15'),('2026-10-15','2026-11-01'),('2026-11-01','2026-11-15'),('2026-11-15','2026-12-01'),('2026-12-01','2026-12-15')]
rows = []
def run(role, L):
    if role == 'taker':
        f = fpL[L]; qf = np.where(d > 0, f, 1 - f).astype(np.float32)
        feef = fr * f * (1 - f)
        with np.errstate(invalid='ignore', divide='ignore'):
            val = ((ys - qf - feef) / qf).astype(np.float32); vsh = (ys - qf - feef).astype(np.float32)
        ok = ~np.isnan(val) & (qf > 0.01) & (qf < 0.99)
    else:   # maker at the print price (counterparty of the taker), no fee
        val = ((q - ys) / (1 - q)).astype(np.float32); vsh = (q - ys).astype(np.float32); ok = np.ones(N, bool)
    vw = np.clip(val, -1, 3)      # winsorised per-$ (caps lottery wins at +300%)
    tag = f'{role}{"@+"+str(L)+"s" if role=="taker" else "@print"}'
    say(f'\n== {tag}: select cells with event-clustered train mean(winsorised per-$)>=+4%, t>=2, >=30 events')
    allp = []
    for a, bnd in folds:
        T0 = pd.Timestamp(a, tz='UTC').timestamp(); T1 = pd.Timestamp(bnd, tz='UTC').timestamp()
        mtr = (ts < T0) & (closed < T0) & ok
        mean, se, k = ev_clustered(cell, vw, mtr, NCELL)
        with np.errstate(invalid='ignore', divide='ignore'): t = mean / se
        sel = (mean >= .04) & (t >= 2) & (k >= 30)
        idx = np.nonzero((ts >= T0) & (ts < T1) & (end < T1) & ok & sel[cell])[0]
        if len(idx) == 0: say(tag, a, 'no signals'); continue
        key = (mi[idx].astype(np.int64) * 2 + (d[idx] > 0)) * NCELL + cell[idx]
        o = np.lexsort((ts[idx], key)); idx = idx[o]; key = key[o]; idx = idx[np.r_[True, key[1:] != key[:-1]]]
        u, inv = np.unique(ev[idx], return_inverse=True)
        pe = np.bincount(inv, weights=vw[idx].astype(np.float64)) / np.bincount(inv)
        pe_raw = np.bincount(inv, weights=val[idx].astype(np.float64)) / np.bincount(inv)
        psh = np.bincount(inv, weights=vsh[idx].astype(np.float64)) / np.bincount(inv)
        say(f"{tag} T0={a} cells={sel.sum()} signals={len(idx)} events={len(u)} perEvent winsor={100*pe.mean():+.2f}%±{100*pe.std(ddof=1)/np.sqrt(len(u)):.2f} raw={100*pe_raw.mean():+.2f}% c/sh={100*psh.mean():+.2f}±{100*psh.std(ddof=1)/np.sqrt(len(u)):.2f}")
        # attribution by category
        cc = cat[idx]; att = []
        for c in np.unique(cc):
            m = cc == c; uu, ii = np.unique(ev[idx][m], return_inverse=True); x = np.bincount(ii, weights=vw[idx][m].astype(np.float64)) / np.bincount(ii)
            att.append(f'{CATS[c]}:{len(uu)}ev {100*x.mean():+.1f}%')
        say('   by cat:', '; '.join(att))
        allp.append(pe)
        for j in idx:
            rows.append((tag, a, EVN[ev[j]], CATS[cat[j]], int(ts[j]), float(q[j]), int(ys[j]), float(val[j]), float(vsh[j]), float(dep30[j]) if role == 'taker' else float(cost[j])))
        if a == folds[-1][0]:
            top = np.argsort(-np.where(sel, mean, -9))[:25]
            say('   last-fold selected cells (train mean, t, events):', '; '.join(f'{cname(c)} {100*mean[c]:+.0f}% t{t[c]:.1f} n{k[c]}' for c in top if sel[c]))
    if allp:
        z = np.concatenate(allp); say(f'{tag} POOLED event-fold units n={len(z)} mean={100*z.mean():+.2f}% se={100*z.std(ddof=1)/np.sqrt(len(z)):.2f}')
for role, L in [('taker', 30), ('taker', 600), ('maker', 0)]:
    run(role, L)
pd.DataFrame(rows, columns=['rule','fold','event','cat','ts','q_leader','win','ret_per_usd','ret_per_share','depth_or_cost']).to_csv(os.path.join(OUT, 'e2_signals.csv.gz'), index=False)
open(os.path.join(OUT, 'empirics2.txt'), 'w').write('\n'.join(T)); print('DONE', flush=True)
