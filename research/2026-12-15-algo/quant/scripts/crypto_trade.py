
"""WS1 trading check on walk-forward OOS model probabilities: take a side when model - (price + half-spread + fee) > margin.
Clustered by resolution day (all strikes/assets on one day share the same move). Slices: tails, horizon, weekend."""
import numpy as np, pandas as pd, sys
T=pd.read_pickle('data_local/crypto_oos.pkl')
T['day']=pd.to_datetime(T.end,unit='s').dt.date.astype(str)
T['wkend']=pd.to_datetime(T.t,unit='s').dt.dayofweek>=5
rng=np.random.default_rng(0)
def boot(g):
    u,inv=np.unique(g.day.values,return_inverse=True); s=np.bincount(inv,weights=g.ret.values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(2000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return g.ret.mean(),np.quantile(b,.05),np.quantile(b,.95)
def trade(T,q,mg,HS):
    fee=T.rate*(T.p*(1-T.p))**T.expo; cy=T.p+HS+fee; cn=1-T.p+HS+fee
    side=np.where(T[q]-cy>mg,1,np.where((1-T[q])-cn>mg,-1,0)); k=side!=0
    g=T[k].copy(); g['side']=side[k]
    g['ret']=np.where(g.side==1,(g.y-cy[k])/cy[k],((1-g.y)-cn[k])/cn[k]); return g
for q in ['qB','qD','qE']:
    for mg in [0.02,0.04,0.08]:
        g=trade(T.dropna(subset=[q]),q,mg,0.01)
        if len(g)<50: continue
        print(f"{q} m{mg}: n {len(g)} days {g.day.nunique()} ret/$ %+.3f [%+.3f,%+.3f]"%boot(g))
g=trade(T,'qE',0.04,0.01)
for nm,msk in [('tails p<.1|p>.9',(g.p<.1)|(g.p>.9)),('mid .1-.9',(g.p>=.1)&(g.p<=.9)),('h<12',g.hrs<12),('h>=24',g.hrs>=24),('weekend',g.wkend),('weekday',~g.wkend),('BTC/ETH',g.asset.isin(['BTC','ETH'])),('SOL/XRP',g.asset.isin(['SOL','XRP'])),('2026H2',g.m>=pd.Period('2026-07','M'))]:
    s=g[msk]
    if len(s)>30: print(f"  qE m.04 {nm}: n {len(s)} ret/$ %+.3f [%+.3f,%+.3f]"%boot(s))
