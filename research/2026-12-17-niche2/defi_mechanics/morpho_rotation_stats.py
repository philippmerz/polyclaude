import json, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
SP=pd.read_pickle("data/morpho_sp.pkl"); TV=pd.read_pickle("data/morpho_tv.pkl")
R=(SP.shift(-1)/SP-1).clip(lower=-1); R=R.where(R<0.01,np.nan)
T7=(SP/SP.shift(7))**(365/7)-1; T30=(SP/SP.shift(30))**(365/30)-1; AGE=SP.notna().cumsum()
idx=SP.index; start=np.searchsorted(idx,pd.Timestamp("2024-07-01"))
def run(chain,minTV,k,h,size,gas,sel):
    cols=[i for i,c in enumerate(SP.columns) if c[0]==chain]
    r=R.values[:,cols]; tv=TV.values[:,cols]; t7=T7.values[:,cols]; ag=AGE.values[:,cols]; t30=T30.values[:,cols]
    cur=[];last=-999;out=[];sw=0
    for i in range(start,len(idx)-1):
        el=np.where((tv[i]>=minTV)&(ag[i]>=30)&~np.isnan(t7[i])&~np.isnan(r[i])&(t7[i]<=CAP)&(np.nan_to_num(t30[i],nan=9)<=CAP))[0]
        if len(el)==0: out.append(np.nan); continue
        cost=0
        if i-last>=h or not set(cur).issubset(el):
            if sel=="trail7": new=list(el[np.argsort(-t7[i,el])[:k]])
            else: new=list(el[np.argsort(-tv[i,el])[:k]])
            ch=len(set(new)-set(cur)); sw+=ch; cost=(2*gas/size)*ch/len(new); cur=new; last=i
        out.append(np.nanmean(r[i,cur])-cost)
    return pd.Series(out,index=idx[start:-1]),sw
def ann(s): s=s.dropna(); return (1+s).prod()**(365/len(s))-1
def boot(x, months, B=4000, rng=np.random.default_rng(1)):
    # month-block bootstrap of annualized mean excess
    df=pd.DataFrame({"x":x,"m":months}).dropna(); g=[v.values for _,v in df.groupby("m")["x"]]
    means=[]
    for b in range(B):
        pick=rng.integers(0,len(g),len(g)); arr=np.concatenate([g[j] for j in pick]); means.append(arr.mean()*365)
    means=np.array(means); obs=df.x.mean()*365
    p=(means<=0).mean() if obs>0 else (means>=0).mean()
    return obs,np.percentile(means,[5,95]),p,len(g)
rows=[]
import sys
CAP=float(sys.argv[1]) if len(sys.argv)>1 else 0.4
for chain in [1,8453,42161]:
    for minTV in [5e5,1e6,5e6,1e7]:
        for size,gas in [(130,0.05),(1300,0.05),(13000,0.05)]:
            g = gas if chain!=1 else 0.3
            base,_=run(chain,minTV,1,30,size,g,"biggest")
            for k,h in [(1,1),(1,7),(3,7),(5,30)]:
                s,sw=run(chain,minTV,k,h,size,g,"trail7")
                x=(s-base)
                obs,ci,p,nm=boot(x.values,[d.strftime("%Y-%m") for d in x.index])
                rows.append(dict(chain=chain,minTV=minTV,size=size,k=k,h=h,apy=ann(s),base_apy=ann(base),excess=obs,ci5=ci[0],ci95=ci[1],p=p,months=nm,switches=sw,minday=s.min()))
df=pd.DataFrame(rows)
# Holm across all variants
m=len(df); order=df.p.sort_values().index; adj={}
running=0
for r,i in enumerate(order):
    running=max(running,min(1,(m-r)*df.p[i])); adj[i]=running
df["p_holm"]=pd.Series(adj)
pd.set_option("display.width",250); pd.set_option("display.max_rows",200)

df.to_csv("out_morpho_rotation_cap.csv",index=False)