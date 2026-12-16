
import pandas as pd,numpy as np
R=pd.read_csv("results/oddlot_rows2.csv")
R=R[~((R.tk=="IVT")&(R.date=="2014-03-14"))]         # unlisted at the time (non-traded REIT)
R=R[~((R.tk=="SEER")&(R.date=="2026-11-30"))]        # still in flight on 16 Dec 2026
R=R.drop_duplicates(["tk","date"])
ov={("JOE","2015-08-24"):("completed",18.0),("ANEB","2025-12-22"):("completed",3.5),("FIS","2010-07-06"):("unverified",None),("UTMD","2026-09-24"):("unverified",None)}
for (t,d),(st,f) in ov.items():
  m=(R.tk==t)&(R.date==d); R.loc[m,"status"]=st
  if f: R.loc[m,"final"]=f
R["mo"]=pd.to_datetime(R.date).dt.to_period("M")
def boot(x,g,n=10000,seed=1):
  rng=np.random.default_rng(seed); gs=pd.Series(np.asarray(x),index=np.asarray(g)).groupby(level=0).mean().values
  b=rng.choice(gs,(n,len(gs))).mean(1); return gs.mean(),np.percentile(b,5),np.percentile(b,95),len(gs)
res=[]
for slip in [0.005,0.01,0.02]:
 for unv in ["market","min"]:
  X=R.copy(); X["buy"]=X.entry*(1+slip)
  pay=np.where(X.final.notna(),X.final,X.lo)
  pay=np.where(X.status=="terminated",X.mkt_pay,pay)
  if unv=="market": pay=np.where(X.status=="unverified",X.mkt_pay,pay)
  X["pay_"]=pay; X=X[(X.buy<=X.lo)&X.pay_.notna()].copy()
  X["ret"]=(X.pay_*99-X.buy*99-1)/(X.buy*99); X["usd"]=X.pay_*99-X.buy*99-1
  for lab,Y in [("all",X),("exANEB",X[X.tk!="ANEB"]),("<2018",X[pd.to_datetime(X.date)<"2018"]),(">=2018",X[pd.to_datetime(X.date)>="2018"])]:
    mu,lo,hi,nc=boot(Y.ret,Y.mo)
    res.append((slip,unv,lab,len(Y),nc,mu*100,lo*100,hi*100,Y.ret.median()*100,(Y.ret<0).mean()*100,Y.usd.mean(),Y.usd.median(),Y.days.median(),(Y.buy*99).median()))
print("slip unverified subset n clusters mean% CI90 median% loss% $mean $median days capital$/event(median)")
for r in res: print("%.3f %-6s %-7s %3d %3d %+6.2f [%+6.2f,%+6.2f] %+5.2f %4.1f $%6.1f $%5.1f %3.0f $%6.0f"%r)
X=R[(R.entry*1.005<=R.lo)]
yr=X.groupby(pd.to_datetime(X.date).dt.year).size()
print("qualifying events per year:",yr.to_dict(),"mean 2019-2026: %.1f"%(yr[yr.index>=2019].sum()/8))
print("all odd-lot offers (any price) per year 2019-2026: %.1f"%(len(R[pd.to_datetime(R.date).dt.year>=2019])/8))
R.to_csv("results/oddlot_final_rows.csv",index=False)
