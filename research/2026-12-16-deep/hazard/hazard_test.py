"""Deadline ('by X') markets, end 1 Jul - 14 Dec 2026, all markets with >= $1k traded BEFORE the decision time (no final-volume filter
beyond a $1k floor). Decision at fraction f of [created, end]; skip if already closed. Hazard view: compare YES price with the
empirical conditional YES rate; trade NO when YES in band. Two fill proxies (first NO-buy print after t; worst NO-buy print within 1h + 1c)."""
import json, glob, numpy as np, pandas as pd
DD='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
M={m['cid']:m for m in json.load(open(DD+'deadline_markets.json'))}
T=pd.concat([pd.read_parquet(f) for f in glob.glob(DD+'deadline_tapes/*.parquet')]); T['cid']=T.cid.astype(str)
T['yp']=np.where(T.oi==0,T.price,1-T.price); T['usd']=T.price*T['size']
T['noBuy']=np.where(T.buy,T.oi==1,T.oi==0)
rows=[]
for cid,g in T.groupby('cid'):
    m=M.get(cid)
    if not m or not m.get('start') or not m.get('end'): continue
    g=g.sort_values('ts'); t0=m['start']; t1=m['end']; Y=1-m['win']; cl=m['closed'] or t1
    for f in (0.5,0.75,0.9):
        t=t0+f*(t1-t0)
        if cl<=t: continue
        pre=g[g.ts<t]
        if pre.usd.sum()<1000 or not len(pre) or pre.ts.values[-1]<t-86400: continue
        p=pre.yp.values[-1]
        post=g[(g.ts>=t)&g.noBuy]
        a=post[post.ts<t+6*3600]; w=post[post.ts<t+3600]
        r=dict(cid=cid,ev=m['event'],f=f,p=p,Y=Y,rem_d=(t1-t)/86400)
        if len(a): r['fill1']=1-a.yp.values[0]
        if len(w): r['fillw']=min(0.995,(1-w.yp.values).max()+0.01)
        rows.append(r)
R=pd.DataFrame(rows); R['pb']=pd.cut(R.p,[0,.05,.15,.3,.5,.7,1]).astype(str)
def cl_(x,col):
    x=x.dropna(subset=[col]); fee=0.01*x[col]*(1-x[col]); pnl=(1-x.Y)-x[col]-fee
    e=pd.DataFrame(dict(ev=x.ev,p=pnl)).groupby('ev').p.agg(['sum','count']); n=e['count'].sum()
    if n<20: return f'n={n}'
    mu=e['sum'].sum()/n; se=np.sqrt(((e['sum']-mu*e['count'])**2).sum())/n
    return f'n={n} ev={len(e)} NO pnl {100*mu:+.2f}c t={mu/se:+.2f} per$ {100*pnl.sum()/x[col].sum():+.1f}%'
print('rows',len(R),'markets',R.cid.nunique(),'YES rate',R.Y.mean().round(3))
print(R.groupby(['pb']).apply(lambda x:pd.Series(dict(n=len(x),p=x.p.mean(),yes=x.Y.mean()))).round(3).to_string())
for (pb),x in R.groupby('pb'):
    print(pb,'| first-print:',cl_(x,'fill1'),'| worst-1h:',cl_(x,'fillw'))
for f,x in R[(R.p>=0.05)&(R.p<0.5)].groupby('f'):
    print('f',f,'| first-print:',cl_(x,'fill1'),'| worst-1h:',cl_(x,'fillw'))
