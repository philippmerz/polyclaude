
import pickle,pandas as pd,numpy as np,json,collections
exec(open("code/xdf_bt.py").read().split("out=[]")[0])
def run2(theta,lb,exit_frac=0.5):
  rows=[]
  for u,a,b in pairs:
    fa,pa=ser(a); fb,pb=ser(b)
    df=pd.concat([fa,fb,pa,pb],axis=1,keys=["fa","fb","pa","pb"],sort=True).dropna(subset=["fa","fb"])
    df["pa"]=df.pa.ffill(); df["pb"]=df.pb.ffill(); df=df.dropna()
    if len(df)<lb+48: continue
    sp=df.fa-df.fb; tr=sp.rolling(lb).mean()
    ra=df.pa.pct_change().fillna(0); rb=df.pb.pct_change().fillna(0)
    pos=0; F_=P_=T_=0; ca,cb=cost(a),cost(b); n=0; trades=0
    for i,t in enumerate(df.index):
      F_+=pos*sp.iloc[i]; P_+=pos*(-ra.iloc[i]+rb.iloc[i]); n+=abs(pos)
      if t.hour==0 and not np.isnan(tr.iloc[i]):
        s=tr.iloc[i]*8760; new=pos
        if pos==0 and abs(s)>theta: new=int(np.sign(s))
        elif pos!=0 and (np.sign(s)!=pos or abs(s)<theta*exit_frac): new=0 if abs(s)<=theta else int(np.sign(s))
        if new!=pos: T_+=abs(new-pos)*(ca+cb); trades+=abs(new-pos); pos=new
    if n: rows.append((u,a,b,n//24,trades,F_*100,P_*100,T_*100))
  return rows
for th,lb in [(0.2,168),(0.5,168),(0.1,72)]:
  rr=run2(th,lb); print("== theta",th,"lb",lb," u a b days trades funding% price% cost%")
  tot=np.array([r[5:] for r in rr]).sum(0); print("TOTAL funding %+.2f price %+.2f cost %.2f (pct of one-leg notional, summed over pairs)"%tuple(tot))
  for r in sorted(rr,key=lambda r:-r[3])[:12]: print("%-8s %-13s %-13s %4d %3d F %+.2f P %+.2f C %.2f"%r)
