
import json,requests,pandas as pd,numpy as np,collections,itertools,sys
U="https://api.hyperliquid.xyz/info"
fee={}
for dx in ["xyz","io","para","flx","vntl","hyna","km","cash","mkts","abcd"]:
  m=requests.post(U,json={"type":"meta","dex":dx},timeout=30).json()
  for a in m["universe"]:
    s=float(a.get("deployerFeeScale") or 1.0); gm=a.get("growthMode")=="enabled"
    base=0.00045*(0.1 if gm else 1.0)
    fee[a["name"]]=base*(1+s) if s<=1 else base*2*s
json.dump(fee,open("data/fee_model.json","w"))
F=json.load(open("data/fund_multi.json")); C=json.load(open("data/candles_multi.json"))
bk=json.load(open("results/books_multi_snapshot.json"))
def ser(c):
  df=pd.DataFrame(F[c]); t=pd.to_datetime(df.time,unit="ms",utc=True).dt.floor("h")
  f=pd.Series(df.fundingRate.astype(float).values,index=t).groupby(level=0).last()
  cd=pd.DataFrame(C.get(c,[]),columns=list("tohlcv"))
  px=pd.Series(cd.c.values,index=pd.to_datetime(cd.t,unit="ms",utc=True)).groupby(level=0).last() if len(cd) else pd.Series(dtype=float)
  return f,px
g=collections.defaultdict(list)
for c in F:
  if F[c]: g[c.split(":")[1]].append(c)
pairs=[(u,a,b) for u,cs in g.items() for a,b in itertools.combinations(sorted(cs),2)]
def cost(c):  # one-way cost fraction: taker fee + half spread (snapshot), floor 2bp half-spread
  hs=max((bk.get(c) or {}).get("spread_bp",30)/2,2)/1e4
  return fee.get(c,0.0009)+hs
def run(theta,lb,hold_min_days=1,exit_frac=0.5):
  rows=[]
  for u,a,b in pairs:
    fa,pa=ser(a); fb,pb=ser(b)
    df=pd.concat([fa,fb,pa,pb],axis=1,keys=["fa","fb","pa","pb"],sort=True)
    df=df.dropna(subset=["fa","fb"])
    if len(df)<lb+48: continue
    df["pa"]=df.pa.ffill(); df["pb"]=df.pb.ffill()
    df=df.dropna()
    if len(df)<lb+48: continue
    sp=df.fa-df.fb
    tr=sp.rolling(lb).mean()
    ra=df.pa.pct_change().fillna(0); rb=df.pb.pct_change().fillna(0)
    pos=0; pnl=[]; ca,cb=cost(a),cost(b)
    for i,t in enumerate(df.index):
      # hourly accrual for position held during hour ending t (pos set at previous decision)
      h=pos*(sp.iloc[i]) + pos*(-ra.iloc[i]+rb.iloc[i])   # short a long b when pos=+1
      tc=0
      if t.hour==0 and not np.isnan(tr.iloc[i]):    # daily decision at 00Z, uses data up to t
        s=tr.iloc[i]*8760
        new=pos
        if pos==0 and abs(s)>theta: new=int(np.sign(s))
        elif pos!=0 and (np.sign(s)!=pos or abs(s)<theta*exit_frac): new=0 if abs(s)<=theta else int(np.sign(s))
        if new!=pos:
          tc=abs(new-pos)*(ca+cb)
          pos=new
      pnl.append((t,u,a,b,h-tc,pos))
    rows+=pnl
  r=pd.DataFrame(rows,columns=["t","u","a","b","pnl","pos"])
  return r
out=[]
allres={}
for theta in [0.1,0.2,0.3,0.5]:
  for lb in [24,72,168]:
    r=run(theta,lb)
    allres[(theta,lb)]=r
    # per-pair-hour pnl as fraction of one-leg notional; capital per active pair = 2 legs / leverage 3 => 0.667 notional
    r["wk"]=r.t.dt.to_period("W")
    act=r[r.pos!=0]
    wk=r.groupby("wk").agg(pnl=("pnl","sum"),n=("pos",lambda x:(x!=0).sum()/168))
    wk=wk[wk.n>0]
    ret=wk.pnl/(wk.n*0.667)    # weekly return on deployed capital
    m=ret.mean(); 
    bs=[ret.sample(len(ret),replace=True).mean() for _ in range(2000)]
    half=len(ret)//2
    out.append((theta,lb,len(ret),act.shape[0]//24,m*100,np.percentile(bs,5)*100,np.percentile(bs,95)*100,ret.iloc[:half].mean()*100,ret.iloc[half:].mean()*100, r.pnl.sum()))
print("theta lb weeks pairdays meanwk% ci5 ci95 firsthalf secondhalf totalpnl(notional units)")
for o in out: print("%.1f %3d %3d %5d %+.3f [%+.3f,%+.3f] H1 %+.3f H2 %+.3f tot %+.3f"%o)
import pickle; pickle.dump({k:v for k,v in allres.items()},open("data/xdf_res.pkl","wb"))
