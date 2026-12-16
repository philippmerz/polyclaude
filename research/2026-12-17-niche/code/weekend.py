
import json,pandas as pd,numpy as np,datetime as dt
C=json.load(open("data/candles_xyz.json")); fee=json.load(open("data/fee_model.json"))
excl_comm={"xyz:SILVER","xyz:GOLD","xyz:BRENTOIL","xyz:CL","xyz:NATGAS"}
asia={"xyz:SKHX","xyz:SMSN","xyz:KIOXIA","xyz:CXMT","xyz:MINIMAX","xyz:UNITREE","xyz:SPCX","xyz:PURRDAT","xyz:STRC"}
idx={"xyz:XYZ100","xyz:SP500"}
hol=[dt.date(2026,1,19),dt.date(2026,2,16),dt.date(2026,5,25),dt.date(2026,9,7),dt.date(2026,4,3),dt.date(2026,6,19),dt.date(2026,7,3),dt.date(2026,11,27)]
def dst(d):  # US DST
  y=d.year; m2=dt.date(y,3,8); m2+=dt.timedelta((6-m2.weekday())%7); n1=dt.date(y,11,1); n1+=dt.timedelta((6-n1.weekday())%7)
  return m2<=d<n1
rows=[]
for c,v in C.items():
  if c in excl_comm or c in asia: continue
  df=pd.DataFrame(v,columns=list("tohlcv")); s=pd.Series(df.c.values,index=pd.to_datetime(df.t,unit="ms",utc=True)).groupby(level=0).last()
  # candle start time index; close of candle starting at h = price at h+1h
  px=pd.Series(s.values,index=s.index+pd.Timedelta(hours=1))
  for fri in pd.date_range(s.index[0].date(),s.index[-1].date(),freq="W-FRI"):
    f=fri.date(); mon=f+dt.timedelta(3)
    if f in hol or mon in hol: continue
    off=0 if dst(f) else 1
    tF=pd.Timestamp(f,tz="UTC")+pd.Timedelta(hours=20+off)
    tE=pd.Timestamp(mon,tz="UTC")-pd.Timedelta(hours=1)   # Sun 23:00 UTC
    tM=pd.Timestamp(mon,tz="UTC")+pd.Timedelta(hours=8)     # Mon 08:00 UTC
    tO=pd.Timestamp(mon,tz="UTC")+pd.Timedelta(hours=14+off) # 30 min after open
    tO2=pd.Timestamp(mon,tz="UTC")+pd.Timedelta(hours=20+off) # Mon close
    try: pF,pE,pM,pO,pO2=[px.loc[t] for t in (tF,tE,tM,tO,tO2)]
    except KeyError: continue
    rows.append(dict(c=c,grp="idx" if c in idx else "stk",wk=str(f),w=np.log(pE/pF),r_m=np.log(pM/pE),r_o=np.log(pO/pE),r_close=np.log(pO2/pO),fee=fee.get(c,0.0009)))
R=pd.DataFrame(rows); R.to_csv("results/weekend_rows.csv",index=False)
print(len(R),"asset-weekends;",R.wk.nunique(),"weekends;",R.c.nunique(),"assets")
import statsmodels.api as sm
for g in ["stk","idx"]:
  X=R[R.grp==g]
  for y in ["r_m","r_o"]:
    m=sm.OLS(X[y],sm.add_constant(X.w)).fit(cov_type="cluster",cov_kwds={"groups":pd.factorize(X.wk)[0]})
    print(g,y,"beta %+.3f (t %.2f) n %d  sd(w) %.2f%% sd(y) %.2f%%"%(m.params.w,m.tvalues.w,len(X),X.w.std()*100,X[y].std()*100))
# fade/follow strategy
def boot(x,groups,n=4000):
  gs=pd.Series(x.values,index=groups.values).groupby(level=0).mean()
  b=[gs.sample(len(gs),replace=True).mean() for _ in range(n)]
  return gs.mean(),np.percentile(b,5),np.percentile(b,95),len(gs)
print("strategy: pos=-sign(w) if |w|>k, exit at y; net of 2x(fee+2bp)")
for g in ["stk","idx"]:
  for y in ["r_m","r_o"]:
    for k in [0.0,0.01,0.02,0.03]:
      X=R[(R.grp==g)&(R.w.abs()>k)]
      if len(X)<20: continue
      pnl=-np.sign(X.w)*X[y]-2*(X.fee+0.0002)
      m,lo,hi,n=boot(pnl,X.wk)
      print(g,y,"k=%.2f n=%d wks=%d mean %+.3f%% CI90 [%+.3f,%+.3f]"%(k,len(X),n,m*100,lo*100,hi*100))
