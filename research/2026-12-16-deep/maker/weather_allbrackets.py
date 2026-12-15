"""Weather re-test on ALL brackets of 1,500 randomly sampled events (no volume selection).
Decision times t0-48h, -24h, -12h, -6h (t0 = scheduled end). Price = last taker print of the token in the 2h before decision.
Fill = first taker BUY print of that token after the decision (within 2h), + fee 0.01*p(1-p). Clustered by event."""
import json, glob, numpy as np, pandas as pd
DD='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
M={m['cid']:m for m in json.load(open(DD+'weather_markets.json'))}
T=pd.concat([pd.read_parquet(f) for f in glob.glob(DD+'weather_tapes/*.parquet')]); T['cid']=T.cid.astype(str)
T['yp']=np.where(T.oi==0,T.price,1-T.price)       # YES price
T['tokbuyYES']=np.where(T.buy,T.oi==0,T.oi==1)    # taker acquires YES?
print('fills',len(T),'markets with fills',T.cid.nunique(),'of',len(open(DD+'weather_cids.txt').read().split()))
rows=[]
for cid,g in T.groupby('cid'):
    m=M[cid]; end=m['end']; Y=1-m['win']
    if 'temperature' not in (m['q'] or '').lower(): continue
    g=g.sort_values('ts'); ts=g.ts.values
    for h in (48,24,12,6):
        t=end-h*3600
        pre=g[(ts<t)&(ts>=t-7200)]
        if not len(pre): continue
        p=pre.yp.values[-1]
        post=g[(ts>=t)&(ts<t+7200)]
        for side in ('YES','NO'):
            q=p if side=='YES' else 1-p
            b=post[post.tokbuyYES==(side=='YES')]
            if not len(b): continue
            f=b.price.values[0]; y=Y if side=='YES' else 1-Y
            rows.append(dict(cid=cid,ev=m['event'],h=h,side=side,q=q,fill=f,ret=(y-f-0.01*f*(1-f))/(f+0.01*f*(1-f)),pnl=y-f-0.01*f*(1-f)))
R=pd.DataFrame(rows); R['qb']=pd.cut(R.q,[0,.05,.15,.35,.65,.85,.95,1]).astype(str)
def cl(x):
    e=x.groupby('ev').pnl.agg(['sum','count']); n=e['count'].sum(); m=e['sum'].sum()/n; se=np.sqrt(((e['sum']-m*e['count'])**2).sum())/n
    return pd.Series(dict(n=n,ev=len(e),pnl_c=100*m,t=m/se if se>0 else np.nan,perUSD=100*x.pnl.sum()/(x.fill.sum())))
pd.set_option('display.width',200)
print(R.groupby(['h','qb']).apply(cl).round(2).to_string())
print('pooled by qb'); print(R.groupby('qb').apply(cl).round(2).to_string())
