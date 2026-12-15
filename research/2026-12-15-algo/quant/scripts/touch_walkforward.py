
"""Touch-ladder (H5) re-test, strictly walk-forward: the Nov-30 audit fitted fairYES = a + b p + c model on ALL rows
(in-sample) and then lost live. Here the fair is refitted each week on markets that ENDED before that week, and only
the following week is traded. Taker NO at (1-p) + fee + half-spread; clustered by end-week (one underlying move per week)."""
import json, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.special import logit
R=pd.DataFrame(json.load(open('/workspace/polyclaude-live/research/2026-11-30-niche-hunt/touch_rows.json')))
R=R.rename(columns={'mod':'model'})
R['wk']=pd.to_datetime(R.end,unit='s').dt.to_period('W')
e=1e-3
R['lp']=logit(R.p.clip(e,1-e)); R['lm']=logit(R.model.clip(e,1-e)); R['dn']=R.down.astype(int); R['cr']=R.crypto.astype(int); R['wkly']=R.weekly.astype(int)
F=['lp','lm','dn','cr','wkly']
out=[]
weeks=sorted(R.wk.unique())
for w in weeks:
    s=w.start_time.timestamp()
    tr=R[R.end<s]; te=R[R.wk==w].copy()
    if len(tr)<2000: continue
    m=LogisticRegression(C=1.0,max_iter=1000).fit(tr[F],tr.yes); te['q']=m.predict_proba(te[F])[:,1]
    lin=np.polyfit(tr.p, tr.yes,1)  # 1-D shrink y ~ p (sanity)
    te['qlin']=np.polyval(lin,te.p)
    out.append(te)
T=pd.concat(out)
rng=np.random.default_rng(0)
def boot(g):
    u,inv=np.unique(g.wk.astype(str).values,return_inverse=True); s=np.bincount(inv,weights=g.ret.values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(4000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return g.ret.mean(),np.quantile(b,.05),np.quantile(b,.95),len(u)
print('OOS rows',len(T),'weeks',T.wk.nunique(),T.wk.min(),'..',T.wk.max())
for HS in [0.01,0.02]:
  for band in [(0.5,0.9),(0.3,0.9)]:
    for q in ['q','qlin']:
      for mg in [0.0,0.04]:
        g=T[(T.p>=band[0])&(T.p<band[1])].copy()
        fee=0.05*g.p*(1-g.p)
        c=1-g.p+HS+fee
        g=g[(1-g[q])-c>mg].copy(); g['ret']=((1-g.yes)-c[g.index])/c[g.index]
        if len(g)<30: continue
        print(f"HS {HS} band {band} {q} m{mg}: n {len(g)} ret/$ %+.3f CI90 [%+.3f,%+.3f] weeks %d"%boot(g))
g=T[(T.p>=0.5)&(T.p<0.9)].copy(); c=1-g.p+0.01+0.05*g.p*(1-g.p); g=g[(1-g.q)-c>0.04].copy(); g['ret']=((1-g.yes)-c[g.index])/c[g.index]
g['half']=np.where(g.end<g.end.median(),'H1','H2')
print('by half',g.groupby('half').ret.agg(['mean','count']).round(3).to_dict())
print('by month',g.groupby(pd.to_datetime(g.end,unit='s').dt.to_period('M')).ret.mean().round(2).to_dict())
wk=g.groupby('wk').ret.mean(); print('weekly: share positive %.2f, worst week %.2f, 5th pct %.2f'%((wk>0).mean(),wk.min(),wk.quantile(.05)))
print('crypto vs non', g.groupby('cr').ret.agg(['mean','count']).round(3).to_dict())
