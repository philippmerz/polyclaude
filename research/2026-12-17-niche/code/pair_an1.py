
import json,pandas as pd,numpy as np,collections
d=json.load(open("data/fund_multi.json"))
S={}
for c,v in d.items():
  if not v: continue
  df=pd.DataFrame(v); t=pd.to_datetime(df.time,unit="ms",utc=True).dt.floor("h"); S[c]=pd.Series(df.fundingRate.astype(float).values,index=t).groupby(level=0).last()
g=collections.defaultdict(list)
for c in S: g[c.split(":")[1]].append(c)
res=[]
for u,cs in g.items():
  if len(cs)<2: continue
  for i in range(len(cs)):
    for j in range(i+1,len(cs)):
      a,b=S[cs[i]],S[cs[j]]
      df=pd.concat([a,b],axis=1,keys=["a","b"]).dropna()
      if len(df)<24*21: continue
      sp=df.a-df.b   # hourly spread; short a long b earns sp
      tr=sp.rolling(72).mean()
      fut=sp[::-1].rolling(24*7).mean()[::-1].shift(-1)  # next 7d mean
      x=pd.concat([tr,fut],axis=1,keys=["tr","fut"]).dropna()
      # sample once a day at 00Z to reduce overlap
      x=x[x.index.hour==0]
      if len(x)<10: continue
      sgn=np.sign(x.tr)
      earn=(sgn*x.fut)*24*7   # fraction of notional earned per 7d holding (one leg notional)
      big=x.tr.abs()*8760>0.3
      res.append((u,cs[i],cs[j],len(df)//24,sp.mean()*8760,sp.abs().mean()*8760,np.corrcoef(x.tr,x.fut)[0,1],earn.mean()*100,(earn[big].mean()*100 if big.sum() else np.nan),int(big.sum())))
res.sort(key=lambda r:-r[7])
print("u a b days meanSpreadAPR mean|sp|APR corr(tr72,fut7d) earn7d%_all earn7d%_if|tr|>30%APR n_big")
for r in res: print("%-8s %-12s %-12s %4d %+6.0f%% %6.0f%% %+.2f %+.3f%% %+.3f%% %d"%r)
