
import json,pandas as pd,numpy as np
D=json.load(open("data/hl_listings.json"))
rows=[]
first=min(v["c"][0][0] for v in D.values() if v["c"])
for c,v in D.items():
  cs=v["c"]
  if len(cs)<3: continue
  t0=pd.to_datetime(cs[0][0],unit="ms")
  if cs[0][0]<first+60*86400000: continue   # skip launch batch
  cl=np.array([x[2] for x in cs]); vol=np.array([x[3] for x in cs])
  f=pd.Series([x[1] for x in v.get("f",[])],index=pd.to_datetime([x[0] for x in v.get("f",[])],unit="ms")) if v.get("f") else pd.Series(dtype=float)
  e=1  # entry at close of day index 1 (first full day after listing day)
  for H in [7,14,30]:
    if len(cl)>e+H:
      r=cl[e+H]/cl[e]-1
      fsum=f[(f.index>pd.to_datetime(cs[e][0],unit="ms")+pd.Timedelta(days=1))&(f.index<=pd.to_datetime(cs[e][0],unit="ms")+pd.Timedelta(days=1+H))].sum() if len(f) else 0.0
      # short pnl: -r (price) + funding received (positive funding pays shorts) - fees/slip 2*(0.045%+0.10%)
      pnl=-r+fsum-2*(0.00045+0.001)
      rows.append(dict(c=c,t0=t0,H=H,r=r,fund=fsum,pnl=pnl,delisted=v["delisted"],vol1=vol[e]))
R=pd.DataFrame(rows); R.to_csv("results/hl_listing_rows.csv",index=False)
R["mo"]=R.t0.dt.to_period("M")
def boot(x,g,n=4000):
  gs=pd.Series(x.values,index=g.values).groupby(level=0).mean(); b=[gs.sample(len(gs),replace=True).mean() for _ in range(n)]
  return gs.mean(),np.percentile(b,5),np.percentile(b,95),len(gs)
print("listings (post-launch):",R[R.H==7].c.nunique(),"range",R.t0.min().date(),R.t0.max().date())
for H in [7,14,30]:
  X=R[R.H==H]
  m,lo,hi,n=boot(X.pnl,X.mo)
  med=X.pnl.median()
  split=X.t0<pd.Timestamp("2025-06-01")
  print("H=%2d n=%d months=%d short pnl mean %+.1f%% CI90[%+.1f,%+.1f] median %+.1f%%  | price -r %+.1f%% funding %+.2f%% | pre-Jun25 %+.1f%% (n%d) post %+.1f%% (n%d) | win %.0f%%"%(H,len(X),n,m*100,lo*100,hi*100,med*100,-X.r.mean()*100,X.fund.mean()*100,X.pnl[split].mean()*100,split.sum(),X.pnl[~split].mean()*100,(~split).sum(),(X.pnl>0).mean()*100))
X=R[R.H==30]; print("worst 5 (30d):"); print(X.nsmallest(5,"pnl")[["c","t0","r","fund","pnl"]].to_string())
