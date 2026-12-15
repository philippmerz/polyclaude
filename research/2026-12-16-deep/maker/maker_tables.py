import numpy as np, pandas as pd, sys
B='/workspace/polyclaude-live/research/2026-12-16-deep/data/maker_base.parquet'
o=pd.read_parquet(B,columns=['q','cat','event','tte_h','mk','mo_300','mo_3600','mo_86400','align','gap_s','fold','negrisk','cost','fee_rate'])
o['qb']=pd.cut(o.q,[0,.05,.15,.3,.5,.7,.85,.95,1.0001])
o['tb']=pd.cut(o.tte_h,[-1e9,0,1,6,24,24*7,24*30,1e9])
o['ab']=pd.cut(o['align'],[-1.01,-.5,-.1,.1,.5,1.01])
o['gb']=pd.cut(o.gap_s.fillna(1e7),[-1,5,60,600,3600,1e12])
def tab(by):
    r=[]
    for f in (1,2):
        x=o[o.fold==f]
        g=x.groupby(by,observed=True)
        # event-clustered SE of mean mk
        ev=x.groupby([by,'event'],observed=True).mk.agg(['sum','count']).reset_index()
        for k,gg in g:
            e=ev[ev[by]==k]; n=e['count'].sum(); m=e['sum'].sum()/n
            ne=len(e); se=np.sqrt(((e['sum']-m*e['count'])**2).sum())/n if ne>1 else np.nan
            r.append(dict(seg=str(k),fold=f,n=len(gg),ev=ne,mk_c=100*m,se_c=100*se,mo5m_c=100*gg.mo_300.mean(),mo1h_c=100*gg.mo_3600.mean(),perUSD=100*gg.mk.mean()/(1-gg.q).mean()))
    d=pd.DataFrame(r).pivot(index='seg',columns='fold')
    return d[['n','mk_c','se_c','mo5m_c','mo1h_c','perUSD']].round(2)
pd.set_option('display.width',250)
for by in ['cat','qb','tb','ab','gb']:
    print('=== by',by); print(tab(by).to_string())
print('overall fold means',o.groupby('fold').mk.mean()*100)
