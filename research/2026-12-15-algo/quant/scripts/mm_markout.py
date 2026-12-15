
"""WS3(a): what does a passive maker earn on Polymarket fills before rewards?
For every taker print: maker P&L to resolution per share = -dir*(y - p_yes) where dir=+1 if taker acquired YES.
Short-horizon markout: vs the VWAP of prints 1h/6h later (a maker who could flatten there)."""
import json, glob, numpy as np, pandas as pd, sys, os
src=sys.argv[1] if len(sys.argv)>1 else 'data_local/trades_cache/'
meta=json.load(open(sys.argv[2])) if len(sys.argv)>2 else None   # {cid_prefix: y}
rows=json.load(open('data_local/calib_rows.json'))
Y={r['cid'][:20]:r['y'] for r in rows}; CAT={r['cid'][:20]:r['cat'] for r in rows}; RATE={r['cid'][:20]:r['rate'] for r in rows}
if meta: Y.update({k:v['y'] for k,v in meta.items()}); CAT.update({k:v.get('cat','crypto_daily') for k,v in meta.items()}); RATE.update({k:v.get('rate',0) for k,v in meta.items()})
out=[]
for fn in glob.glob(src+'*.json'):
    k=os.path.basename(fn)[:-5]
    if k not in Y: continue
    tr=json.load(open(fn))
    if len(tr)<5: continue
    a=np.array([[z[0],(1 if (z[1]=='BUY')==(z[2]==0) else -1), z[3] if z[2]==0 else 1-z[3], z[4]] for z in tr],dtype=float)
    a=a[np.argsort(a[:,0])]
    y=Y[k]
    for hz in (3600,6*3600):
        j=np.searchsorted(a[:,0],a[:,0]+hz)
        fut=np.where(j<len(a),a[np.minimum(j,len(a)-1),2],np.nan)
        a=np.c_[a,fut]
    for t,d,p,s,f1,f6 in a:
        fee=RATE[k]*p*(1-p)
        out.append((k,CAT[k],t,d,p,s,-d*(y-p),-d*(f1-p),-d*(f6-p),fee))
df=pd.DataFrame(out,columns='m cat t dir p size res mk1h mk6h fee'.split())
df['usd']=df.p.where(df.dir<0,1-df.p)*df['size']   # maker's capital at risk ~ cost of the side the maker bought
print('markets',df.m.nunique(),'prints',len(df))
def w(g,c): return np.average(g[c].dropna(),weights=g.loc[g[c].notna(),'size'])
print('size-weighted maker P&L per share: to resolution %.4f | 1h markout %.4f | 6h markout %.4f'%(w(df,'res'),w(df,'mk1h'),w(df,'mk6h')))
df['pb']=pd.cut(df.p,[0,.05,.15,.35,.65,.85,.95,1])
print(df.groupby('pb',observed=True).apply(lambda g: pd.Series({'n':len(g),'res':w(g,'res'),'mk1h':w(g,'mk1h'),'fee_rebate_20%':(g.fee*0.2).mean()})).round(4).to_string())
print(df.groupby('cat').apply(lambda g: pd.Series({'mkts':g.m.nunique(),'res':w(g,'res'),'mk1h':w(g,'mk1h')})).round(4).to_string())
# bootstrap by market
rng=np.random.default_rng(0)
gm=df.groupby('m').apply(lambda g: pd.Series({'s':(g.res*g['size']).sum(),'n':g['size'].sum()}))
b=[gm.iloc[rng.integers(0,len(gm),len(gm))].pipe(lambda x: x.s.sum()/x.n.sum()) for _ in range(2000)]
print('maker P&L to resolution per share CI90 [%.4f, %.4f] (market-clustered)'%tuple(np.quantile(b,[.05,.95])))
