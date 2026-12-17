import numpy as np, pandas as pd, warnings, json, sys
warnings.filterwarnings("ignore")
E=pd.read_pickle("data/pendle_entries.pkl"); T=pd.read_pickle("data/pendle_terminal.pkl")
vt=T.set_index("addr").VT
E["VT"]=E.addr.map(vt)
E["usd"]=(E.cats.str.contains("stables")|E.name.str.lower().str.contains("usd"))&(E.VT<1.5)
E=E[(E.tau%7==0)]
import sys
if "aug" in sys.argv:
    A=pd.read_pickle("data/pendle_delisted_entries.pkl")
    if "stress" in sys.argv:
        ex=pd.Timestamp("2025-12-11",tz="UTC"); st=[]
        for w in range(5,26):
            t=ex-pd.Timedelta(days=7*w); tau=7*w
            st.append(dict(name="sdeUSD-stress",chain=1,addr="sdeUSD",expiry=ex,t=t,tau=tau,usd=True,cats="delisted",tvl=2e6,implied=0.12,ptret_usd=0.05/((1.12)**(-tau/365))-1,tb_ret=0.042*tau/365,feeRate=0.002,VT=0.05))
        A=pd.concat([A,pd.DataFrame(st)])
    E=pd.concat([E,A],ignore_index=True)
E["em"]=E.expiry.dt.strftime("%Y-%m")
rng=np.random.default_rng(11)
def cost(df,size,gas):
    fee=df.feeRate.fillna(0.002).clip(0,0.05)*df.tau/365
    imp=0.001+0.5*size/df.tvl.clip(lower=1e4)
    return fee+imp+2*gas/size
def excess(df,size,gas):
    net=(1+df.ptret_usd)/(1+cost(df,size,gas))
    x=(net/(1+df.tb_ret))**(365/df.tau)-1
    return x.clip(-1,5)
def cboot(df,col,B=3000):
    mk=df.groupby(["em","addr"])[col].mean().reset_index()
    obs=mk[col].mean()
    groups=[g[col].values for _,g in mk.groupby("em")]
    bs=[]
    for b in range(B):
        pick=rng.integers(0,len(groups),len(groups)); a=np.concatenate([groups[j] for j in pick]); bs.append(a.mean())
    bs=np.array(bs)
    p=(bs<=0).mean() if obs>0 else (bs>=0).mean()
    return obs,np.percentile(bs,5),np.percentile(bs,95),p,len(mk),len(groups)
res=[]
def add(label,df,col):
    o,lo,hi,p,nm,ng=cboot(df,col); res.append(dict(variant=label,mean=o,ci5=lo,ci95=hi,p=p,markets=nm,months=ng,entries=len(df)))
for size,gas in [(130,0.15),(1300,0.15),(13000,0.15),(100000,0.15)]:
    sz=" size%d"%size
    base=E[E.usd&(E.tau>=30)&(E.tau<=180)].copy()
    base["x"]=excess(base,size,gas)
    v1=base[base.tvl>=1e6]; add("V1 USD-PT tvl>=1M"+sz,v1,"x")
    v2=base[(base.tvl>=1e5)&(base.tvl<5e6)]; add("V2 USD-PT small pool 0.1-5M"+sz,v2,"x")
    q=v1.groupby("t").implied.transform(lambda s: s>=s.quantile(0.8)); v3=v1[q.astype(bool)]; add("V3 USD-PT top-quintile implied"+sz,v3,"x")
    v4=v1[v1.cats.str.contains("blue-chips")]; add("V4 USD-PT blue-chip tag"+sz,v4,"x")
    late=E[E.usd&(E.tau>=7)&(E.tau<=14)&(E.tvl>=1e5)&(E.tvl<5e6)].copy(); late["x"]=excess(late,size,gas); add("V5 late-life 7-14d small pool"+sz,late,"x")
R=pd.DataFrame(res)
m=5; R["p_bonf"]=(R.p*m).clip(upper=1)
pd.set_option("display.width",250)
for c in ["mean","ci5","ci95"]: R[c]=(R[c]*100).round(2)
print(R[R.variant.str.contains("size1300|size130$|size13000")].to_string())
S=E[(E.tau>=30)&(E.tau<=180)&(E.tvl>=1e6)].copy(); S["spr"]=S.implied-S.ru
for lab,mask in [("USD",S.usd),("ETH",S.cats.str.contains("eth")&~S.usd),("BTC",S.cats.str.contains("btc")&~S.usd),("points",S.cats.str.contains("points")),("no-points",~S.cats.str.contains("points"))]:
    o,lo,hi,p,nm,ng=cboot(S[mask],"spr"); print("spread implied-realized",lab,"mean %.2f%% CI90 [%.2f,%.2f] p=%.3f markets %d"%(o*100,lo*100,hi*100,p,nm))
Y=E[(E.tau>=30)&(E.tau<=180)&(E.tvl>=1e6)&E.yt_acc.notna()].copy(); Y["yt"]=Y.yt_acc.clip(-1,10)
for lab,mask in [("all",Y.tau>0),("points",Y.cats.str.contains("points")),("no-points",~Y.cats.str.contains("points"))]:
    o,lo,hi,p,nm,ng=cboot(Y[mask],"yt"); print("YT hold-to-maturity return (acct units, excl points)",lab,"mean %.1f%% CI90 [%.1f,%.1f] markets %d"%(o*100,lo*100,hi*100,nm))
U=T[(T.VT<1.5)&(T.stable|T.name.str.lower().str.contains("usd"))&(T.maxtvl>=1e6)]
print("USD markets maxtvl>=1M:",len(U),"VT<0.99:",(U.VT<0.99).sum(),"VT<0.95:",(U.VT<0.95).sum(),"VT<0.5:",(U.VT<0.5).sum())
print(U[U.VT<0.99].sort_values("VT")[["name","chain","expiry","VT","maxtvl"]].to_string())
R.to_csv("out_pendle_variants_%s.csv"%("_".join(sys.argv[1:]) or "base"),index=False)
# by expiry year, V1 size 1300
b=E[E.usd&(E.tau>=30)&(E.tau<=180)&(E.tvl>=1e6)].copy(); b["x"]=excess(b,1300,0.15); b["y"]=b.expiry.dt.year
for y,g in b.groupby("y"):
    o,lo,hi,p,nm,ng=cboot(g,"x"); print("V1 by expiry year",y,"excess %.2f%% CI90 [%.2f,%.2f] markets %d"%(o*100,lo*100,hi*100,nm))
