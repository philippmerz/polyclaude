
"""WS5: no-arbitrage consistency of crypto daily ladders at identical snapshot times.
(i) 'above' ladder must be non-increasing in strike; (ii) 'price on' buckets must sum to 1;
(iii) cross-family: bucket [a,b) = P(>a) - P(>b) where both families list the strikes for the same date.
Snapshot prices are not executable quotes: we report the gap distribution, then cost it with 2 x (half-spread 1c) per leg."""
import json, numpy as np, pandas as pd, collections, re
U={u['id']:u for u in json.load(open('data_local/universe.json'))}
P=collections.defaultdict(dict)
for l in open('data_local/pm_hist.jsonl'):
    o=json.loads(l); u=U.get(o['id'])
    if not u: continue
    for t,p in o['h']:
        P[(u['asset'],u['end'],int(t))][o['id']]=p
viol=[]; sums=[]; cross=[]
for (a,e,t),d in P.items():
    us=[U[i] for i in d]
    ab=sorted([(u['lo'],d[u['id']]) for u in us if u['kind']=='above'])
    for (k1,p1),(k2,p2) in zip(ab,ab[1:]):
        viol.append(p2-p1)      # >0 is a violation (higher strike priced richer)
    bk=[u for u in us if u['kind']=='bucket']
    if len(bk)>=5:
        s=sum(d[u['id']] for u in bk); sums.append((len(bk),s))
    abd=dict(ab)
    for u in bk:
        if u['lo'] and u['hi'] and u['lo'] in abd and u['hi'] in abd:
            cross.append(d[u['id']]-(abd[u['lo']]-abd[u['hi']]))
v=np.array(viol); s=np.array([x[1] for x in sums]); c=np.array(cross)
print('ladder pairs',len(v),' violations >1c: %.4f  >3c: %.4f  >5c: %.4f'%((v>0.01).mean(),(v>0.03).mean(),(v>0.05).mean()))
print('bucket-sum snapshots',len(s),' sum quantiles 1/5/50/95/99%%:',np.quantile(s,[.01,.05,.5,.95,.99]).round(3))
print('  |sum-1| > 4c (cost of 2 x N legs at 1c half-spread exceeds this for N>=2): %.3f'%(np.abs(s-1)>0.04).mean())
if len(c): print('cross-family pairs',len(c),' |gap| quantiles 50/90/99%%:',np.quantile(np.abs(c),[.5,.9,.99]).round(3),' share |gap|>3c (3 legs x 1c): %.3f'%(np.abs(c)>0.03).mean())
