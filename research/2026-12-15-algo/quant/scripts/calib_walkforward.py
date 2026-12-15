
"""WS2: walk-forward calibration models on point-in-time snapshots.
Train at month m only on snapshots whose market RESOLVED before m (closedTime < m) -> no look-ahead.
Models: M0 market price; M1 Platt (logit p); M2 logistic w/ features; M3 LightGBM (monotone in p).
Trading: take the side the model favours if edge > fee + half-spread + margin; P&L per $ staked, event-clustered bootstrap."""
import json, numpy as np, pandas as pd, datetime as dt, sys, warnings
from sklearn.linear_model import LogisticRegression
import lightgbm as lgb
warnings.filterwarnings('ignore')
HS=float(sys.argv[1]) if len(sys.argv)>1 else 0.015    # assumed half-spread (prob units)
df=pd.DataFrame(json.load(open('data_local/calib_rows.json')))
df['ev']=df.ev.fillna(df.id).astype(str)
eps=1e-4
df['lp']=np.log(np.clip(df.p,eps,1-eps)/(1-np.clip(df.p,eps,1-eps)))
df['lhz']=np.log(df.hz); df['lage']=np.log1p(df.age); df['levn']=np.log(df.evn)
df['m']=pd.to_datetime(df.t,unit='s').dt.to_period('M')
df['clm']=pd.to_datetime(df.cl,unit='s')
cats=sorted(df.cat.unique())
for c in cats: df['c_'+c]=(df.cat==c).astype(int)
F2=['lp','lhz','dp7','vol_p','lage','levn','neg','deadline']+['c_'+c for c in cats]
df['lp_lhz']=df.lp*df.lhz; df['lp_dead']=df.lp*df.deadline
F2b=F2+['lp_lhz','lp_dead']
months=sorted(df.m.unique())
out=[]
for m in months[6:]:
    start=m.to_timestamp()
    tr=df[(df.clm<start)&(pd.to_datetime(df.t,unit='s')<start)]
    te=df[df.m==m].copy()
    if len(tr)<3000 or len(te)==0: continue
    te['q0']=te.p
    m1=LogisticRegression(C=1.0).fit(tr[['lp']],tr.y); te['q1']=m1.predict_proba(te[['lp']])[:,1]
    m2=LogisticRegression(C=0.3,max_iter=2000).fit(tr[F2b],tr.y); te['q2']=m2.predict_proba(te[F2b])[:,1]
    mono=[1 if f=='lp' else 0 for f in F2]
    g=lgb.LGBMClassifier(n_estimators=300,learning_rate=0.03,num_leaves=15,min_child_samples=200,subsample=0.8,subsample_freq=1,
                         colsample_bytree=0.8,monotone_constraints=mono,verbose=-1).fit(tr[F2],tr.y)
    te['q3']=g.predict_proba(te[F2])[:,1]
    out.append(te)
T=pd.concat(out)
def ll(q,y): q=np.clip(q,1e-4,1-1e-4); return -np.mean(y*np.log(q)+(1-y)*np.log(1-q))
print(f"OOS rows {len(T)} markets {T.id.nunique()} events {T.ev.nunique()} months {T.m.nunique()} ({T.m.min()}..{T.m.max()})")
for k in ['q0','q1','q2','q3']:
    print(k,'logloss %.4f brier %.4f'%(ll(T[k],T.y),np.mean((T[k]-T.y)**2)))
rng=np.random.default_rng(0)
def boot(g, col='ret', n=2000):
    ev=g.ev.values; u,inv=np.unique(ev,return_inverse=True)
    s=np.bincount(inv,weights=g[col].values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(n,len(u)))
    b=s[idx].sum(1)/c[idx].sum(1)
    return g[col].mean(), np.quantile(b,0.05), np.quantile(b,0.95)
def trade(T,qcol,margin):
    fee=T.rate*(T.p*(1-T.p))**T.expo
    cost_y=T.p+HS+fee; cost_n=(1-T.p)+HS+fee
    ey=T[qcol]-cost_y; en=(1-T[qcol])-cost_n
    side=np.where(ey>margin,1,np.where(en>margin,-1,0))
    g=T[side!=0].copy(); s=side[side!=0]
    cy=cost_y[side!=0]; cn=cost_n[side!=0]
    g['ret']=np.where(s==1,(g.y-cy)/cy,((1-g.y)-cn)/cn)
    g['side']=s
    g['rpd']=g.ret/np.maximum(g.lock,1)  # per day of lock-up
    return g
print(f"\nTrading (half-spread {HS}, fee per market feeSchedule):")
for q in ['q1','q2','q3']:
    for mg in [0.02,0.04,0.08]:
        g=trade(T,q,mg)
        if len(g)<30: print(q,mg,'n',len(g)); continue
        mu,lo,hi=boot(g)
        hz=g.groupby('hz').ret.mean().round(3).to_dict()
        print(f"{q} margin {mg}: n {len(g)} ev {g.ev.nunique()} YES-share {np.mean(g.side==1):.2f} mean ret/$ {mu:+.3f} CI90 [{lo:+.3f},{hi:+.3f}] median lock {g.lock.median():.0f}d  by hz {hz}")
# stability by half / by category for best model
g=trade(T,'q3',0.04)
g['half']=np.where(g.m<T.m.unique()[len(T.m.unique())//2],'H1','H2')
print('\nq3 m.04 by half:',g.groupby('half').ret.agg(['mean','count']).round(3).to_dict())
print('by cat:',g.groupby('cat').ret.agg(['mean','count']).round(3).to_dict())
print('by side:',g.groupby('side').ret.agg(['mean','count']).round(3).to_dict())
print('by month:',g.groupby('m').ret.mean().round(3).to_dict())
T.to_pickle('data_local/calib_oos.pkl')
