import numpy as np, pandas as pd, json, re
CT='/workspace/polyclaude-live/research/2026-12-15-algo/copytrade/data/'
M=json.load(open(CT+'markets.json'))
B='/workspace/polyclaude-live/research/2026-12-16-deep/data/maker_base.parquet'
o=pd.read_parquet(B,columns=['mi','ts','d','q','cat','event','tte_h','mk','mo_300','mo_3600','fold','cost','fee_rate','negrisk'])
w=o[o.cat=='weather'].copy()
w['qq']=[M[i]['q'] for i in w.mi.values]
print('weather orders',len(w),'markets',w.mi.nunique(),'events',w.event.nunique())
print(pd.Series([M[i]['q'] for i in w.mi.unique()]).sample(15,random_state=2).to_string())
print(w.groupby(w.ts//(86400*14)).agg(n=('mk','size'),mk=('mk',lambda s:100*s.mean()),mkts=('mi','nunique')).to_string())
# token-side: is the token bought YES-of-bracket or NO-of-bracket? d>0 => taker long YES
w['side']=np.where(w.d>0,'YES','NO')
w['qb']=pd.cut(w.q,[0,.05,.15,.35,.65,.85,.95,1.0001]).astype(str)
t=w.groupby(['side','qb']).agg(n=('mk','size'),ev=('event','nunique'),mk=('mk',lambda s:100*s.mean()),takerNet=('mk',lambda s:0)).reset_index()
fee=w.fee_rate*w.q*(1-w.q)
w['tk_net']=-w.mk-fee      # taker P&L/share after fee
t=w.groupby(['fold','side','qb']).agg(n=('mk','size'),ev=('event','nunique'),maker_c=('mk',lambda s:100*s.mean()),taker_net_c=('tk_net',lambda s:100*s.mean()),taker_perUSD=('tk_net','mean'),q=('q','mean')).reset_index()
t['taker_perUSD']=100*t.taker_perUSD/t.q
pd.set_option('display.width',250); print(t.round(2).to_string())
