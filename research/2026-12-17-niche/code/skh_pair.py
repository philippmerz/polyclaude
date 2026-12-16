
import json,pandas as pd,numpy as np
F1=json.load(open("data/fund1.json")); C=json.load(open("data/candles_multi.json"))
def f(c): 
  df=pd.DataFrame(F1[c]); return pd.Series(df.fundingRate.astype(float).values,index=pd.to_datetime(df.time,unit="ms",utc=True).dt.floor("h")).groupby(level=0).last()
def p(c):
  cd=pd.DataFrame(C[c],columns=list("tohlcv")); return pd.Series(cd.c.values,index=pd.to_datetime(cd.t,unit="ms",utc=True)).groupby(level=0).last()
df=pd.concat([f("xyz:SKHX"),f("xyz:SKHY"),p("xyz:SKHX"),p("xyz:SKHY")],axis=1,keys=["fx","fy","px","py"],sort=True).dropna()
df["ratio"]=df.px/df.py
print(df.index[0],df.index[-1],len(df))
print("ratio describe",df.ratio.describe().round(3).to_dict())
sp=(df.fx-df.fy)
print("spread APR overall %.1f%%"%(sp.mean()*876000))
print((sp.resample("ME").mean()*876000).round(1).to_dict())
lr=np.log(df.ratio)
for h in [24,168]:
  d=lr.diff(h).dropna(); print("log-ratio %dh change sd %.2f%%"%(h,d.std()*100))
wk=lr.resample("W").last().diff().dropna(); fw=(sp.resample("W").sum()).reindex(wk.index)
tot=fw-wk  # short SKHX long SKHY weekly: funding - ratio change
print("weekly static pair: mean %+.3f%% sd %.2f%% n %d (funding %+.3f%%, ratio drift %+.3f%%)"%(tot.mean()*100,tot.std()*100,len(tot),fw.mean()*100,-wk.mean()*100))
