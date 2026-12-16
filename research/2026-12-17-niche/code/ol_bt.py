
import json,re,pandas as pd,numpy as np,datetime as dt,os,sys
P=json.load(open("data/oddlot_parsed2.json"))
fundpat=re.compile(r"\b(fund|municipal|income trust|portfolio|capital corp|bdc|interval|investment corp|reit ii|properties trust)\b",re.I)
def load(t):
  fn=f"data/px/{t}.csv"
  if not os.path.exists(fn): return None
  h=pd.read_csv(fn,index_col=0); h.index=pd.to_datetime(h.index,utc=True).tz_convert(None).normalize()
  # nominal price: undo later splits
  sp=h["Stock Splits"].replace(0,1.0)
  fac=sp[::-1].cumprod()[::-1].shift(-1).fillna(1.0)  # product of splits strictly after each date
  h["nom"]=h["Close"]*fac
  return h
rows=[];skip={}
def sk(k): skip[k]=skip.get(k,0)+1
for e in P:
  if not e.get("tickers"): sk("noticker"); continue
  if e["exch"] not in ("NYSE","Nasdaq"): sk("not NYSE/Nasdaq now"); continue
  if fundpat.search(e["name"]): sk("fund-like"); continue
  if not e["oddlot"]: sk("no odd-lot text"); continue
  if e["type"]=="unknown" or not e.get("lo"): sk("price unparsed"); continue
  h=load(e["tickers"][0])
  if h is None: sk("no prices"); continue
  d0=pd.Timestamp(e["date"])
  after=h[h.index>d0]
  if len(after)<2: sk("no px after"); continue
  T0=after.index[0]; entry=after.nom.iloc[0]
  pre=h[h.index<=d0]
  if len(pre)==0: sk("no px before"); continue
  # payment date
  if e.get("expire"): pay=pd.Timestamp(e["expire"])+pd.tseries.offsets.BDay(3)
  elif e.get("last_am"): pay=pd.Timestamp(e["last_am"])+pd.tseries.offsets.BDay(2)
  else: pay=T0+pd.Timedelta(days=35)
  if pay<=T0: pay=T0+pd.Timedelta(days=30)
  G=e["lo"]; F=e["final"] if (e["final"] and G*0.98<=e["final"]<=e["hi"]*1.02) else None
  if e["terminated"]:
    ex=h[h.index>=pay]; payoff=ex.nom.iloc[0] if len(ex) else np.nan; status="terminated"
  else:
    payoff=F if F else G; status="completed"
  # sanity: nominal price ratio vs offer (detect split mismatch)
  ratio=entry/G
  if not (0.3<ratio<3): sk("price/offer ratio implausible"); continue
  rows.append(dict(name=e["name"][:40],tk=e["tickers"][0],date=e["date"],T0=T0,pay=pay,type=e["type"],lo=G,hi=e["hi"],final=F,payoff=payoff,entry=entry,pre=pre.nom.iloc[-1],status=status,days=(pay-T0).days))
R=pd.DataFrame(rows); R.to_csv("results/oddlot_rows.csv",index=False)
print("skips",skip); print("usable",len(R),"| dutch",(R.type=="dutch").sum(),"fixed",(R.type=="fixed").sum(),"| final parsed",R.final.notna().sum(),"| terminated",(R.status=="terminated").sum())
print("median days held",R.days.median(),"median entry/G %.3f"%(R.entry/R.lo).median(), "median pre-ann/G %.3f"%(R.pre/R.lo).median())
R["mo"]=pd.to_datetime(R.date).dt.to_period("M")
def boot(x,g,n=5000):
  gs=pd.Series(np.asarray(x),index=np.asarray(g)).groupby(level=0).mean(); b=[gs.sample(len(gs),replace=True).mean() for _ in range(n)]
  return gs.mean(),np.percentile(b,5),np.percentile(b,95),len(gs)
out=[]
for slip in [0.0025,0.005,0.01]:
  for m in [0.0,0.01,0.02]:
    for pay_rule in ["final_else_min","min_only"]:
      X=R.copy()
      X["buy"]=X.entry*(1+slip)
      X["pay_"]=np.where((X.status=="completed")&(pay_rule=="min_only"),X.lo,X.payoff)
      X=X[X.buy<=X.lo*(1-m)]   # enter only with a guaranteed margin (decided from known lo and T0 close)
      if len(X)<5: continue
      sh=99
      X["ret"]=(X.pay_*sh-X.buy*sh-1.0)/(X.buy*sh)
      X["usd"]=X.pay_*sh-X.buy*sh-1.0
      mu,lo,hi,nc=boot(X.ret,X.mo)
      early=X[pd.to_datetime(X.date)<"2018-01-01"].ret; late=X[pd.to_datetime(X.date)>="2018-01-01"].ret
      out.append((slip,m,pay_rule,len(X),nc,mu*100,lo*100,hi*100,X.ret.median()*100,(X.ret<0).mean()*100,X.usd.mean(),X.days.median(),early.mean()*100,len(early),late.mean()*100,len(late),X.ret.min()*100))
print("slip margin payrule n months mean% CI90 median% lossrate% $/event(99sh) medDays | <2018 mean (n) | >=2018 mean (n) | worst%")
for o in out: print("%.4f %.2f %-15s %3d %3d %+.2f [%+.2f,%+.2f] %+.2f %4.1f $%6.1f %3.0f | %+.2f (%d) | %+.2f (%d) | %+.1f"%o)
X=R[R.entry*1.005<=R.lo]
print("events/yr with entry<=min (slip .5%):",X.groupby(pd.to_datetime(X.date).dt.year).size().to_dict())
print(X.sort_values("date").tail(15)[["name","date","type","lo","hi","final","entry","payoff","status","days"]].to_string())
