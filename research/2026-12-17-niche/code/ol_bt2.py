
import json,re,pandas as pd,numpy as np,datetime as dt,os,sys
P=json.load(open("data/oddlot_parsed2.json")); D={e["adsh"]:e for e in json.load(open("data/oddlot_docs2.json"))}
TODAY=pd.Timestamp("2026-12-16")
fundpat=re.compile(r"\b(fund|municipal|income trust|portfolio|capital corp|bdc|interval|investment corp|reit ii|properties trust)\b",re.I)
MON="(January|February|March|April|May|June|July|August|September|October|November|December)"
def load(t):
  fn=f"data/px/{t}.csv"
  if not os.path.exists(fn): return None
  h=pd.read_csv(fn,index_col=0); h.index=pd.to_datetime(h.index,utc=True).tz_convert(None).normalize()
  sp=h["Stock Splits"].replace(0,1.0); fac=sp[::-1].cumprod()[::-1].shift(-1).fillna(1.0)
  h["nom"]=h["Close"]*fac; return h
rows=[];skip={}
def sk(k): skip[k]=skip.get(k,0)+1
for e in P:
  d=D[e["adsh"]]; h0=d["offer_head"]; a=d["am_txt"]
  if not e.get("tickers"): sk("a_noticker"); continue
  if e["exch"] not in ("NYSE","Nasdaq"): sk("b_not NYSE/Nasdaq now"); continue
  if fundpat.search(e["name"]): sk("c_fund-like"); continue
  if not e["oddlot"]: sk("d_no odd-lot"); continue
  if e["type"]=="unknown" or not e.get("lo"): sk("e_price unparsed"); continue
  if re.search(r"not listed on (a|any) national securities exchange|no established (public )?trading market",h0,re.I): sk("f_unlisted at time"); continue
  title=h0[:2500]
  if re.search(r"preferred|series [a-d] |notes due|warrants|depositary units|debentures",title,re.I) and not re.search(r"common stock|common shares|ordinary shares",title[:1500],re.I): sk("g_non-common class"); continue
  if re.search(r"C\$|Cdn\$|Canadian dollars|CAD\s?\d",h0[:20000]): sk("h_non-USD"); continue
  hh=load(e["tickers"][0])
  if hh is None: sk("i_no prices"); continue
  d0=pd.Timestamp(e["date"]); after=hh[hh.index>d0]
  if len(after)<2 or (hh.index<=d0).sum()==0: sk("j_no px window"); continue
  T0=after.index[0]; entry=after.nom.iloc[0]
  # validate against the doc's stated last sale price
  m=re.search(r"(?:last reported sale price|closing price|last sale price|reported closing price)[^$]{0,160}?\$\s?([0-9]+(?:\.[0-9]+)?)",h0,re.I)
  docpx=float(m.group(1)) if m else None
  mdate=None
  if m:
    md=re.search(MON+r"\s+(\d{1,2}),\s+(\d{4})",h0[max(0,m.start()-200):m.end()],re.I)
    if md:
      try: mdate=pd.Timestamp(dt.datetime.strptime(f"{md.group(1)} {md.group(2)} {md.group(3)}","%B %d %Y"))
      except Exception: pass
  chk=None
  if docpx and mdate is not None:
    w=hh[hh.index<=mdate]
    if len(w): chk=w.nom.iloc[-1]/docpx-1
  if chk is not None and abs(chk)>0.05: sk("k_price feed mismatch vs filing"); continue
  if e.get("expire"): pay=pd.Timestamp(e["expire"])+pd.tseries.offsets.BDay(3)
  elif e.get("last_am"): pay=pd.Timestamp(e["last_am"])+pd.tseries.offsets.BDay(2)
  else: pay=T0+pd.Timedelta(days=35)
  if pay<=T0: pay=T0+pd.Timedelta(days=30)
  if pay>TODAY: sk("l_not finished"); continue
  evidence=bool(re.search(r"final results|accepted for (purchase|payment)|preliminary (count|results)|final amendment",a,re.I))
  G=e["lo"]; F=e["final"] if (e["final"] and G*0.98<=e["final"]<=e["hi"]*1.02) else None
  ex=hh[hh.index>=pay]; mkt_pay=ex.nom.iloc[0] if len(ex) else np.nan
  if e["terminated"]: status="terminated"
  elif evidence: status="completed"
  else: status="unverified"
  ratio=entry/G
  if not (0.3<ratio<3): sk("m_ratio implausible"); continue
  rows.append(dict(name=e["name"][:40],tk=e["tickers"][0],date=e["date"],T0=T0,pay=pay,type=e["type"],lo=G,hi=e["hi"],final=F,entry=entry,mkt_pay=mkt_pay,status=status,days=(pay-T0).days,pricechk=chk,cik=e["cik"]))
R=pd.DataFrame(rows); R.to_csv("results/oddlot_rows2.csv",index=False)
print("skips",dict(sorted(skip.items()))); print("usable",len(R),R.status.value_counts().to_dict(),"price-checked",R.pricechk.notna().sum())
R["mo"]=pd.to_datetime(R.date).dt.to_period("M")
def boot(x,g,n=5000,seed=0):
  rng=np.random.default_rng(seed); gs=pd.Series(np.asarray(x),index=np.asarray(g)).groupby(level=0).mean().values
  b=rng.choice(gs,(n,len(gs))).mean(1); return gs.mean(),np.percentile(b,5),np.percentile(b,95),len(gs)
def strat(slip=0.005,m=0.0,rule="final_else_min",unver="market",clusters="mo"):
  X=R.copy(); X["buy"]=X.entry*(1+slip)
  pay=np.where(X.final.notna()&(rule=="final_else_min"),X.final,X.lo)
  pay=np.where(X.status=="terminated",X.mkt_pay,pay)
  if unver=="market": pay=np.where(X.status=="unverified",X.mkt_pay,pay)
  X["pay_"]=pay
  X=X[(X.buy<=X.lo*(1-m))&X.pay_.notna()]
  X["ret"]=(X.pay_*99-X.buy*99-1.0)/(X.buy*99); X["usd"]=X.pay_*99-X.buy*99-1.0
  return X
out=[]
for slip in [0.005,0.01]:
  for m in [0.0,0.02]:
    for unver in ["market","assume_min"]:
      X=strat(slip,m,"final_else_min",unver)
      mu,lo,hi,nc=boot(X.ret,X.mo); mi,li,hi_,ni=boot(X.ret,X.cik)
      e_=X[pd.to_datetime(X.date)<"2018-01-01"].ret; l_=X[pd.to_datetime(X.date)>="2018-01-01"].ret
      out.append((slip,m,unver,len(X),nc,mu*100,lo*100,hi*100,li*100,X.ret.median()*100,(X.ret<0).mean()*100,X.usd.mean(),X.usd.median(),e_.mean()*100,len(e_),l_.mean()*100,len(l_)))
print("slip margin unverified n months mean% CI90(month) CI5(issuer) median% loss% $mean $median | <2018 | >=2018")
for o in out: print("%.3f %.2f %-10s %3d %3d %+.2f [%+.2f,%+.2f] %+.2f %+.2f %4.1f $%6.1f $%5.1f | %+.2f (%d) | %+.2f (%d)"%o)
X=strat()
print(X.sort_values("ret",ascending=False)[["tk","date","type","lo","final","entry","pay_","status","days","pricechk","ret"]].to_string())
