
"""WS4: Hyperliquid funding carry. (1) per-coin funding statistics, (2) delta-neutral spot/perp carry,
(3) cross-sectional funding factor (short high-funding / long low-funding perps), daily rebalance, price P&L included, taker costs."""
import json, numpy as np, pandas as pd
H=json.load(open('data_local/hl.json'))
F={c:pd.Series({t:r for t,r,_ in v}) for c,v in H['F'].items() if v}
C={c:pd.Series({t:p for t,p,_ in v}) for c,v in H['C'].items() if v}
f=pd.DataFrame(F); f.index=pd.to_datetime(f.index,unit='s').floor('h'); f=f.groupby(level=0).last()
px=pd.DataFrame(C); px.index=pd.to_datetime(px.index,unit='s').floor('h'); px=px.groupby(level=0).last()
idx=f.index.intersection(px.index); f=f.loc[idx]; px=px.loc[idx]
print('hours',len(idx),idx.min(),idx.max(),'coins',f.shape[1])
apr=f.mean()*24*365*100
st=pd.DataFrame({'apr%':apr.round(1),'pos_frac':(f>0).mean().round(2),'p10_apr':(f.quantile(.1)*24*365*100).round(1)})
print(st.sort_values('apr%',ascending=False).head(10).to_string())
print('BTC/ETH/HYPE/SOL monthly APR%:'); print((f[['BTC','ETH','HYPE','SOL']].resample('ME').mean()*24*365*100).round(1).T.to_string())
for c in ['BTC','ETH','HYPE','SOL']:
    fr=f[c].dropna(); n=30*24; rets=[]
    for i in range(0,len(fr)-n,24*7):
        rets.append(fr.iloc[i:i+n].sum()-2*(0.0007+0.00045))
    r=np.array(rets)/(1+1/3)
    print(f"carry {c} hold 30d: mean {r.mean()*100:.2f}%/period (APR on capital {r.mean()*365/30*100:.1f}%), worst {r.min()*100:.2f}%, n {len(r)}")
ret=px.pct_change().fillna(0)
fd=f.resample('D').sum()
rd=(1+ret).resample('D').prod()-1
liq=[c for c,_,_,_ in H['top'][:40] if c in f.columns]
for look in [1,3,7]:
  for k in [3,5]:
    sig=fd[liq].rolling(look).mean().shift(1)
    pnl=[]; prev=None
    for d in sig.index[look+15:]:
        s=sig.loc[d].dropna()
        if len(s)<2*k: continue
        sh=s.nlargest(k).index; lo=s.nsmallest(k).index
        w=pd.Series(0.0,index=liq); w[sh]=-1/(2*k); w[lo]=1/(2*k)
        g=(w*rd.loc[d,liq].fillna(0)).sum() - (w*fd.loc[d,liq].fillna(0)).sum()
        to=(w-prev).abs().sum() if prev is not None else w.abs().sum(); prev=w
        pnl.append((d,g-to*0.00045))
    p=pd.Series(dict(pnl)); half=len(p)//2
    print(f"XS funding look {look}d k {k}: daily {p.mean()*1e4:.1f}bp  Sharpe {p.mean()/p.std()*np.sqrt(365):.2f}  H1 {p.iloc[:half].mean()*1e4:.1f}bp H2 {p.iloc[half:].mean()*1e4:.1f}bp  maxDD {((1+p).cumprod()/(1+p).cumprod().cummax()-1).min()*100:.1f}%  days {len(p)}")
x=fd[liq].shift(1).stack(); y=fd[liq].stack(); j=pd.concat([x,y],axis=1).dropna()
print('funding persistence corr(day d-1, day d): %.2f'%j.corr().iloc[0,1])
