"""Empirical calibration of the profit bound from the copytrade taker tape (19.1M taker orders >= $5,
31,010 binary markets resolved 1 Sep - 15 Dec 2026). Read-only; writes results/empirics.json + .txt.
Memory-lean numpy version (the box has ~7 GB free while sibling studies run).

 A  zero-sum decomposition per category (taker gross, fee, maker gross), share-weighted, c/share
 B  calibration of traded YES price (each market weight 1) and KL 'miscalibration information'
 C/D per-$ return by bought-side price bucket: taker (net of fee) and maker-to-resolution (no fee)
 E  walk-forward cell selection (cat x side-price bucket x horizon) for taker AND maker, strict:
    train = prints ts<T0 on markets closed<T0; test = prints ts in [T0,T1) on markets scheduled end<T1
 F  information decay: own-fill edge vs follower fill at +L, impact, CLV, by size bucket and category
"""
import json, sys, os, gc, numpy as np, pandas as pd, pyarrow.parquet as pq
CT = '/workspace/polyclaude-live/research/2026-12-15-algo/copytrade'
sys.path.insert(0, CT)
from core import load_markets
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results'); os.makedirs(OUT, exist_ok=True)
T = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); T.append(s)
tab = pq.read_table(os.path.join(CT, 'data', 'orders.parquet'),
                    columns=['mi','ts','d','p0','shares','cost','y0','closed','fee_rate','cat','edge','clv_300','clv_3600','fp_5','fp_30','fp_120','fp_600'])
def col(n, dt=None):
    a = tab.column(n).combine_chunks()
    a = a.to_numpy(zero_copy_only=False)
    return a.astype(dt) if dt else a
catc = tab.column('cat').combine_chunks(); CATS = catc.dictionary.to_pylist(); cat = catc.indices.to_numpy().astype(np.int8)
mi = col('mi', np.int32); ts = col('ts', np.int64); d = col('d', np.int8); p0 = col('p0', np.float32); sh = col('shares', np.float32)
cost = col('cost', np.float32); y0 = col('y0', np.int8); closed = col('closed', np.int64); fr = col('fee_rate', np.float32)
edge = col('edge', np.float32); clv = {h: col(f'clv_{h}', np.float32) for h in (300, 3600)}; fp = {L: col(f'fp_{L}', np.float32) for L in (5, 30, 120, 600)}
del tab, catc; gc.collect()
mk = load_markets(); NM = len(mk)
end = mk['end'].to_numpy().astype(np.float64)[mi]
N = len(mi); NC = len(CATS)
say('orders', N, 'markets', len(np.unique(mi)), 'cats', CATS)
q = np.where(d > 0, p0, 1 - p0).astype(np.float32)            # price of side taker bought
ys = np.where(d > 0, y0, 1 - y0).astype(np.int8)
fee = (fr * p0 * (1 - p0)).astype(np.float32)
ret_t = ((ys - q - fee) / q).astype(np.float32)                # taker per $, net of fee
ret_m = ((q - ys) / (1 - q)).astype(np.float32)                # maker per $ (bought other side at 1-q), makers pay no fee
tte = ((end - ts) / 3600.0).astype(np.float32)
R = {}

def wavg(x, w, m=None):
    if m is not None: x = x[m]; w = w[m]
    return float(np.sum(x.astype(np.float64) * w) / np.sum(w))
# ---- A
say('\n[A] zero-sum per category (share-weighted c/share; maker gross = -taker gross before fees)')
A = {}
for c in list(range(NC)) + [-1]:
    m = (cat == c) if c >= 0 else np.ones(N, bool)
    g = wavg(edge, sh, m) * 100; f = wavg(fee, sh, m) * 100; usd = float(cost[m].sum())
    name = CATS[c] if c >= 0 else 'ALL'
    A[name] = dict(orders=int(m.sum()), usd=usd, taker_gross_c=g, fee_c=f, taker_net_c=g - f, maker_gross_c=-g)
    say(f'{name:12s} n={m.sum():9d} usd={usd/1e6:8.1f}M taker_gross={g:+.2f} fee={f:.2f} taker_net={g-f:+.2f} maker_gross={-g:+.2f}')
R['A'] = A
# ---- B
say('\n[B] calibration of YES print price, each market weight 1 (spread over its prints)')
cnt = np.bincount(mi, minlength=NM); wm = (1.0 / cnt[mi]).astype(np.float32)
b = np.clip((p0 * 20).astype(np.int32), 0, 19)
B = []; kls = ws = 0
for k in range(20):
    m = b == k
    if m.sum() < 100: continue
    ww = wm[m]; pm = wavg(p0, wm, m); ym = wavg(y0.astype(np.float32), wm, m)
    yc = min(max(ym, 1e-6), 1 - 1e-6); kl = yc*np.log(yc/pm) + (1-yc)*np.log((1-yc)/(1-pm))
    B.append(dict(bin=k, p=pm, y=ym, w=float(ww.sum()), kl=kl)); kls += kl*ww.sum(); ws += ww.sum()
    say(f'p {k/20:.2f}-{(k+1)/20:.2f}: mean p={pm:.3f} realised={ym:.3f} gap={ym-pm:+.3f} KL={kl*1000:.2f} mnats wmkts={ww.sum():.0f}')
R['B'] = dict(bins=B, kl_avg_nats=kls/ws)
say(f'weighted mean KL = {kls/ws*1000:.2f} millinats per market-bet')
# ---- C/D
QB = np.array([0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0]); NQ = len(QB) - 1
qb = np.clip(np.searchsorted(QB, q, side='right') - 1, 0, NQ - 1).astype(np.int8)
HB = np.array([1, 24, 24*7]); hb = np.searchsorted(HB, tte, side='right').astype(np.int8)   # 0:<1h 1:1-24h 2:1-7d 3:>7d
def clustered(cell, val, mask, ncell):
    """market-clustered mean per cell: mean over markets of within-(market,cell) mean"""
    key = cell[mask].astype(np.int64) * NM + mi[mask]
    u, inv = np.unique(key, return_inverse=True)
    s = np.bincount(inv, weights=val[mask].astype(np.float64)); n = np.bincount(inv)
    mm = s / n; cu = (u // NM).astype(np.int64)
    k = np.bincount(cu, minlength=ncell); s1 = np.bincount(cu, weights=mm, minlength=ncell); s2 = np.bincount(cu, weights=mm*mm, minlength=ncell)
    with np.errstate(invalid='ignore', divide='ignore'):
        mean = s1 / k; var = (s2 - k*mean**2) / (k - 1); se = np.sqrt(var / k)
    return mean, se, k
say('\n[C/D] per-$ return by bought-side price bucket (market-clustered, %): [lo: taker net | maker]')
CD = {}
for c in [-1] + list(range(NC)):
    m = (cat == c) if c >= 0 else np.ones(N, bool)
    mt, st, kt = clustered(qb, ret_t, m, NQ); mm_, sm, _ = clustered(qb, ret_m, m, NQ)
    name = CATS[c] if c >= 0 else 'ALL'
    CD[name] = [dict(lo=float(QB[j]), hi=float(QB[j+1]), n_mkts=int(kt[j]), taker=float(mt[j]), taker_se=float(st[j]), maker=float(mm_[j]), maker_se=float(sm[j])) for j in range(NQ) if kt[j] >= 30]
    say(f'{name:11s}', ' '.join(f"[{r['lo']:.2f}:{100*r['taker']:+.1f}|{100*r['maker']:+.1f}]" for r in CD[name]))
R['CD'] = CD
# ---- E
NCELL = NC * NQ * 4; cell = (cat.astype(np.int32) * NQ + qb) * 4 + hb
folds = [('2026-10-01','2026-10-15'),('2026-10-15','2026-11-01'),('2026-11-01','2026-11-15'),('2026-11-15','2026-12-01'),('2026-12-01','2026-12-15')]
say('\n[E] walk-forward cell selection; select if train mean>=+4%, t>=2, >=30 markets (market-clustered)')
E = []
for role, val in (('taker', ret_t), ('maker', ret_m)):
    pooled = []
    for a, bnd in folds:
        T0 = pd.Timestamp(a, tz='UTC').timestamp(); T1 = pd.Timestamp(bnd, tz='UTC').timestamp()
        mtr = (ts < T0) & (closed < T0)
        mean, se, k = clustered(cell, val, mtr, NCELL)
        with np.errstate(invalid='ignore', divide='ignore'): t = mean / se
        sel = np.zeros(NCELL, bool); sel[(mean >= .04) & (t >= 2) & (k >= 30)] = True
        mte = (ts >= T0) & (ts < T1) & (end < T1) & sel[cell]
        idx = np.nonzero(mte)[0]
        if len(idx) == 0:
            E.append(dict(role=role, T0=a, cells=int(sel.sum()), n=0)); say(role, a, 'cells', int(sel.sum()), 'no signals'); continue
        key = (mi[idx].astype(np.int64) * 2 + (d[idx] > 0)) * NCELL + cell[idx]
        order = np.lexsort((ts[idx], key)); idx = idx[order]; key = key[order]
        first = np.r_[True, key[1:] != key[:-1]]; idx = idx[first]
        u, inv = np.unique(mi[idx], return_inverse=True); pm = np.bincount(inv, weights=val[idx].astype(np.float64)) / np.bincount(inv)
        r = dict(role=role, T0=a, cells=int(sel.sum()), n=int(len(idx)), mkts=int(len(u)), mean=float(pm.mean()), se=float(pm.std(ddof=1)/np.sqrt(len(u))) if len(u) > 1 else None,
                 cats=sorted({CATS[c] for c in np.unique(cell[sel[cell] & mtr] // (NQ*4))}) if False else None)
        E.append(r); pooled.append(pm)
        say(f"{role} T0={a} cells={r['cells']} signals={r['n']} mkts={r['mkts']} test mean={100*r['mean']:+.2f}% se={100*(r['se'] or 0):.2f}")
    if pooled:
        z = np.concatenate(pooled)
        E.append(dict(role=role, T0='pooled', mkts=int(len(z)), mean=float(z.mean()), se=float(z.std(ddof=1)/np.sqrt(len(z)))))
        say(f'{role} POOLED (market-fold units) n={len(z)} mean={100*z.mean():+.2f}% se={100*z.std(ddof=1)/np.sqrt(len(z)):.2f}')
R['E'] = E
# ---- F
say('\n[F] information decay (c/share, share-weighted): own=d(Y-p0); fol_L=d(Y-fp_L); imp_L=d(fp_L-p0); clv=d(mid(t+h)-p0)')
F = {}
SZ = [(0, 50, '<50'), (50, 500, '50-500'), (500, 5000, '500-5k'), (5000, 1e12, '>5k')]
groups = [('ALL', np.ones(N, bool))] + [(f'size {n}', (cost >= lo) & (cost < hi)) for lo, hi, n in SZ] + [(f'cat {CATS[c]}', cat == c) for c in range(NC)]
dd = d.astype(np.float32); own = dd * (y0 - p0)
for name, m in groups:
    row = dict(n=int(m.sum()), own=wavg(own, sh, m) * 100)
    for L in (5, 30, 120, 600):
        k = m & ~np.isnan(fp[L])
        row[f'own_sub{L}'] = wavg(own, sh, k) * 100
        row[f'fol{L}'] = wavg(dd * (y0 - fp[L]), sh, k) * 100
        row[f'imp{L}'] = wavg(dd * (fp[L] - p0), sh, k) * 100
        row[f'fill{L}'] = float(k.sum() / max(m.sum(), 1))
    for h in (300, 3600):
        k = m & ~np.isnan(clv[h]); row[f'clv{h}'] = wavg(clv[h], sh, k) * 100
    F[name] = row
    say(f"{name:18s} n={row['n']:9d} own={row['own']:+.2f} | " + ' '.join(f"L{L}:fol={row[f'fol{L}']:+.2f},imp={row[f'imp{L}']:+.2f}" for L in (5, 30, 120, 600)) + f" | clv5m={row['clv300']:+.2f} clv1h={row['clv3600']:+.2f}")
R['F'] = F
json.dump(R, open(os.path.join(OUT, 'empirics.json'), 'w'), indent=1, default=float)
open(os.path.join(OUT, 'empirics.txt'), 'w').write('\n'.join(T))
print('DONE', flush=True)
