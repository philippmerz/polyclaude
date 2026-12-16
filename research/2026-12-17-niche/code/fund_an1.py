
import json,pandas as pd,numpy as np
d=json.load(open("data/fund1.json"))
rows=[]
for c,v in d.items():
  if not v: continue
  df=pd.DataFrame(v); df["t"]=pd.to_datetime(df.time,unit="ms",utc=True); df["f"]=df.fundingRate.astype(float); df["prem"]=df.premium.astype(float)
  df=df.set_index("t")
  full=df.f.mean()*8760
  last30=df.f[df.index>=df.index[-1]-pd.Timedelta(days=30)].mean()*8760
  last90=df.f[df.index>=df.index[-1]-pd.Timedelta(days=90)].mean()*8760
  m=df.f.resample("ME").mean()*8760
  pos=(df.f>0.00000626).mean()
  rows.append((c,len(df),str(df.index[0].date()),full,last90,last30,pos," ".join("%+.0f"%(x*100) for x in m.values[-8:])))
rows.sort(key=lambda r:-r[3])
print("coin n start fullAPR last90 last30 frac>base | monthly APR% last 8")
for r in rows: print("%-14s %5d %s %+6.0f%% %+6.0f%% %+6.0f%% %.2f | %s"%(r[0],r[1],r[2],r[3]*100,r[4]*100,r[5]*100,r[6],r[7]))
