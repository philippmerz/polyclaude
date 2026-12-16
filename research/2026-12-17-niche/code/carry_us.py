
import json,pandas as pd,numpy as np,yfinance as yf,os,sys
F=json.load(open("data/fund_xyz_all.json")); fee=json.load(open("data/fee_model.json"))
cache="data/yf_qtype.json"; qt=json.load(open(cache)) if os.path.exists(cache) else {}
for c in F:
  t=c.split(":")[1]
  if t in qt: continue
  try: i=yf.Ticker(t).info; qt[t]=[i.get("quoteType"),i.get("exchange")]
  except Exception: qt[t]=[None,None]
json.dump(qt,open(cache,"w"))
US={"NYQ","NMS","NGM","NCM","ASE","NAS","NYS","PCX","BTS"}
BAD={"GOLD","CL","SPCX","BIRD","BOT","SHAZ","QNT","STRC","ICE","CBRS"}
hed=[c for c in F if F[c] and c.split(":")[1] not in BAD and qt.get(c.split(":")[1],[None])[0]=="EQUITY" and qt[c.split(":")[1]][1] in US]
print(len(F),"xyz assets;",len(hed),"hedgeable US common stocks/ADRs:",",".join(x.split(":")[1] for x in hed))
S={}
for c in hed:
  df=pd.DataFrame(F[c]); S[c]=pd.Series(df.fundingRate.astype(float).values,index=pd.to_datetime(df.time,unit="ms",utc=True).dt.floor("h")).groupby(level=0).last()
M=pd.DataFrame(S).sort_index()
mon=M.resample("MS").mean()*24*30.4   # funding earned by a short over the month, fraction of notional
cnt=M.resample("MS").count()
mon[cnt<24*20]=np.nan
trail=mon.shift(1)   # previous full month mean = ex-ante signal
rows=[]
for k in [3,5,10,"all"]:
  prev=set(); rets=[]
  for t in mon.index[1:]:
    sig=trail.loc[t].dropna(); avail=mon.loc[t].dropna()
    sig=sig[sig.index.isin(avail.index)]
    if len(sig)<3: continue
    sel=list(sig.sort_values(ascending=False).index[: (len(sig) if k=="all" else k)])
    r=avail[sel].mean()
    turn=len(set(sel)-prev)/len(sel); prev=set(sel)
    c=np.mean([fee.get(x,0.0009) for x in sel])+0.0005+0.0004   # perp fee + stock comm + spreads/basis, one way
    r_net=r-2*turn*c
    rets.append((t,r,r_net,len(sel)))
    if k==5: print("  ",t.date(),[x.split(":")[1] for x in sel])
  R=pd.DataFrame(rets,columns=["t","gross","net","n"]).set_index("t")
  cap=1.5; cash=0.04/12
  exc=R.net/cap-cash
  b=[exc.sample(len(exc),replace=True).mean() for _ in range(5000)]
  print("k=%s months=%d gross funding %.2f%%/mo  net %.2f%%/mo  on capital(1.5x) %.2f%%/mo  excess over 4%% cash %.2f%%/mo CI90[%.2f,%.2f]  (%.1f%%/yr) | H1 %.2f H2 %.2f"%(k,len(R),R.gross.mean()*100,R.net.mean()*100,(R.net/cap).mean()*100,exc.mean()*100,np.percentile(b,5)*100,np.percentile(b,95)*100,exc.mean()*1200,exc.iloc[:len(exc)//2].mean()*100,exc.iloc[len(exc)//2:].mean()*100))
  if k==5: print(R.assign(exc=exc).round(4).to_string())
# share of hours each name had funding exactly at the floor (5.5% APR baseline)
base=(M.round(9)==0.00000625).mean().sort_values()
print("frac of hours at 5.475%% baseline (median over names): %.2f"%base.median())
