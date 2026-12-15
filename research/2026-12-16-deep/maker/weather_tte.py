import numpy as np, pandas as pd, json, pyarrow.parquet as pq, pyarrow.compute as pc
CT='/workspace/polyclaude-live/research/2026-12-15-algo/copytrade/data/'
M=json.load(open(CT+'markets.json'))
end=np.array([m['end'] or np.nan for m in M],float)
t=pq.read_table(CT+'orders.parquet',columns=['mi','ts','d','p0','y0','fee_rate','cat','event','edge','fp_30','fp_600','cost'],filters=[('cat','==','weather')]).to_pandas()
t['end']=end[t.mi.values]; t=t[t.end<=pd.Timestamp('2026-12-14',tz='UTC').timestamp()]
t['tte_h']=(t.end-t.ts)/3600; t['q']=np.where(t.d>0,t.p0,1-t.p0)
Y=np.where(t.d>0,t.y0,1-t.y0)  # outcome of token the taker bought
t['Y']=Y
fee=lambda q,r: r*q*(1-q)
t['net0']=Y-t.q-fee(t.q,t.fee_rate)
for L in (30,600):
    fq=np.where(t.d>0,t[f'fp_{L}'],1-t[f'fp_{L}'])
    t[f'net{L}']=Y-fq-fee(fq,t.fee_rate)
t['tb']=pd.cut(t.tte_h,[-1e9,0,6,12,24,48,1e9]).astype(str)
t['qb']=pd.cut(t.q,[0,.05,.15,.35,.65,.85,1.0001]).astype(str)
t['fold']=np.where(t.ts<pd.Timestamp('2026-10-15',tz='UTC').timestamp(),1,2)
def cl(x,col):
    x=x.dropna(subset=[col]); e=x.groupby('event')[col].agg(['sum','count']); n=e['count'].sum()
    if n<30: return np.nan,np.nan,n
    m=e['sum'].sum()/n; se=np.sqrt(((e['sum']-m*e['count'])**2).sum())/n; return 100*m,m/se,n
rows=[]
for (tb,qb),x in t.groupby(['tb','qb']):
    r=dict(tb=tb,qb=qb,n=len(x),ev=x.event.nunique())
    for col in ('net0','net30','net600'):
        m,tt,n=cl(x,col); r[col]=m; r['t_'+col]=tt
    for f in (1,2):
        m,tt,n=cl(x[x.fold==f],'net600'); r[f'f{f}_net600']=m
    rows.append(r)
pd.set_option('display.width',250)
print(pd.DataFrame(rows).round(2).to_string())
t.to_parquet('/workspace/polyclaude-live/research/2026-12-16-deep/data/weather_orders.parquet')
