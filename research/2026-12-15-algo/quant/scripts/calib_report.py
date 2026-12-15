
"""WS2 robustness on the walk-forward OOS predictions: spread sensitivity, one snapshot per market, recent window,
capital-lockup-adjusted return, and the rule restricted to the NO side (the only side that carries the edge)."""
import numpy as np, pandas as pd
T=pd.read_pickle('data_local/calib_oos.pkl')
rng=np.random.default_rng(1)
def boot(g,col='ret',n=2000):
    u,inv=np.unique(g.ev.values,return_inverse=True); s=np.bincount(inv,weights=g[col].values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(n,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return g[col].mean(),np.quantile(b,.05),np.quantile(b,.95)
def trade(T,q,margin,HS,no_only=False):
    fee=T.rate*(T.p*(1-T.p))**T.expo; cy=T.p+HS+fee; cn=1-T.p+HS+fee
    ey=T[q]-cy; en=(1-T[q])-cn
    side=np.where((ey>margin)&(not no_only),1,np.where(en>margin,-1,0))
    g=T[side!=0].copy(); s=side[side!=0]
    g['ret']=np.where(s==1,(g.y-cy[side!=0])/cy[side!=0],((1-g.y)-cn[side!=0])/cn[side!=0]); g['side']=s
    g['ret_d']=g.ret/np.maximum(g.lock,1.0)
    return g
for HS in [0.01,0.015,0.025,0.035]:
    g=trade(T,'q2',0.04,HS,no_only=True)
    print('HS %.3f q2 NO-only m.04: n %d ev %d  ret/$ %+.3f [%+.3f,%+.3f]'%((HS,len(g),g.ev.nunique())+boot(g)))
g=trade(T,'q2',0.04,0.015,no_only=True)
g1=g.sort_values('hz').groupby('id').head(1)
print('one snapshot/market (shortest horizon): n %d ret/$ %+.3f [%+.3f,%+.3f]'%((len(g1),)+boot(g1)))
rec=g[g.m>=pd.Period('2026-06','M')]
print('Jun-Nov 2026 only: n %d ret/$ %+.3f [%+.3f,%+.3f]'%((len(rec),)+boot(rec)))
rec2=g[g.m>=pd.Period('2026-08','M')]
print('Aug-Nov 2026 only: n %d ret/$ %+.3f [%+.3f,%+.3f]'%((len(rec2),)+boot(rec2)))
print('per-day-of-lockup return: mean %.4f/day, median lock %.0fd'%(g.ret.sum()/np.maximum(g.lock,1).sum(), g.lock.median()))
print('by p bucket:',g.groupby(pd.cut(g.p,[0,.1,.2,.35,.5,.7,.9,1]),observed=True).ret.agg(['mean','count']).round(3).to_dict())
print('by hz:',g.groupby('hz').ret.agg(['mean','count']).round(3).to_dict())
print('by deadline:',g.groupby('deadline').ret.agg(['mean','count']).round(3).to_dict())
# Kelly on the population: per-trade return distribution for a NO buy at cost c: win (1-c)/c w.p. pi, lose -1
c=(1-g.p+0.015).values; win=(1-g.y).values
pi=win.mean(); cbar=c.mean(); b=(1-cbar)/cbar
print('population NO win rate %.3f at mean cost %.3f -> full Kelly fraction per independent bet %.3f'%(pi,cbar,(pi*b-(1-pi))/b))
