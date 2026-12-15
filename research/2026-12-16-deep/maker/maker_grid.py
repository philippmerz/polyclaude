import numpy as np, pandas as pd
B='/workspace/polyclaude-live/research/2026-12-16-deep/data/maker_base.parquet'
o=pd.read_parquet(B,columns=['q','cat','event','tte_h','mk','mo_300','mo_3600','fold','cost','shares'])
o['qb']=pd.cut(o.q,[0,.15,.35,.65,.85,1.0001]).astype(str)
o['tb']=pd.cut(o.tte_h,[-1e9,0,6,24,168,1e9]).astype(str)
# off-tick (multi-level sweep proxy): avg price not on 0.01 grid
o['sweep']=(np.abs(o.q*100-np.round(o.q*100))>0.02)
def cl(x):
    e=x.groupby('event',observed=True).mk.agg(['sum','count']); n=e['count'].sum(); m=e['sum'].sum()/n
    se=np.sqrt(((e['sum']-m*e['count'])**2).sum())/n if len(e)>1 else np.nan
    return m,se,len(e),n
rows=[]
for (c,qb,tb),x in o.groupby(['cat','qb','tb'],observed=True):
    r=dict(cat=c,qb=qb,tb=tb)
    for f in (1,2):
        y=x[x.fold==f]
        if len(y)<200: r[f'm{f}']=np.nan; r[f't{f}']=np.nan; r[f'ev{f}']=0; continue
        m,se,ne,n=cl(y); r[f'm{f}']=100*m; r[f't{f}']=m/se if se>0 else np.nan; r[f'ev{f}']=ne; r[f'n{f}']=n
        r[f'pu{f}']=100*y.mk.mean()/(1-y.q).mean()
    rows.append(r)
R=pd.DataFrame(rows); R.to_csv('grid.csv',index=False)
print('cells',len(R),'with both folds',R.dropna(subset=['t1','t2']).shape[0])
S=R[(R.t1>2)&(R.ev1>=20)].sort_values('t1',ascending=False)
print('fold1 t>2 cells:',len(S),' of which fold2 t>2:',(S.t2>2).sum(),' fold2 >0:',(S.m2>0).sum())
pd.set_option('display.width',250)
print(S.round(2).to_string())
w=o[o.cat=='weather']
print('weather sweep vs single:'); print(w.groupby(['fold','sweep']).agg(n=('mk','size'),mk=('mk',lambda s:100*s.mean()),mo5=('mo_300',lambda s:100*s.mean())).round(2))
print('all sweep vs single:'); print(o.groupby(['fold','sweep']).agg(n=('mk','size'),mk=('mk',lambda s:100*s.mean())).round(2))
# weather concentration
ew=w.groupby('event').mk.sum().sort_values()
print('weather events',len(ew),'top10 share of total maker pnl/share-sum', ew.tail(10).sum()/ew.sum(), 'total',ew.sum())
