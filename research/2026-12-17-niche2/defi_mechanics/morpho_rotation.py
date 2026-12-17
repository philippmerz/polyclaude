import json, numpy as np, pandas as pd, sys
SP=pd.read_pickle("data/morpho_sp.pkl"); TV=pd.read_pickle("data/morpho_tv.pkl")
L=json.load(open("data/morpho_vaults/list.json")); meta={(v["chain"]["id"],v["address"].lower()):v for v in L}
# recovery check of tail events
ev=json.load(open("data/morpho_tail_events.json"))
for e in ev[:8]:
    k=[c for c in SP.columns if meta.get(c,{}).get("name")==e[1] and c[0]==e[0]]
    for c in k:
        d=pd.Timestamp(e[2]); s=SP[c]
        try: print("  recov",e[1],e[2],"pre",round(s[:d].iloc[-2],4),"at",round(s[d],4),"+7d",round(s[d:].iloc[min(7,len(s[d:])-1)],4),"+30d",round(s[d:].iloc[min(30,len(s[d:])-1)],4),"last",round(s.dropna().iloc[-1],4))
        except Exception as ex: print("  recov err",ex)
R=(SP.shift(-1)/SP-1)
R=R.clip(lower=-1)
# cap absurd positive glitches
R=R.where(R<0.01, np.nan)   # >1%/day (=>3700% APY) treated as data glitch -> excluded
trail7=(SP/SP.shift(7))**(365/7)-1
age=SP.notna().cumsum()
res={}
def run(chain, minTV, k, hold_days, sw_cost_frac, sel="trail7", start="2024-07-01"):
    cols=[c for c in SP.columns if c[0]==chain]
    idx=SP.index[SP.index>=start]
    port=[]; cur=set(); daily=[]; nsw=0; last=None
    for i,d in enumerate(idx[:-1]):
        elig=[c for c in cols if TV.at[d,c]==TV.at[d,c] and TV.at[d,c]>=minTV and age.at[d,c]>=14 and trail7.at[d,c]==trail7.at[d,c] and R.at[d,c]==R.at[d,c]]
        if not elig: daily.append(np.nan); continue
        if last is None or (i-last)>=hold_days or not cur.issubset(set(elig)):
            if sel=="trail7": new=set(sorted(elig,key=lambda c:-trail7.at[d,c])[:k])
            elif sel=="all": new=set(elig)
            elif sel=="biggest": new=set(sorted(elig,key=lambda c:-TV.at[d,c])[:k])
            ch=len(new-cur); nsw+=ch; cost=sw_cost_frac*ch/max(len(new),1)
            cur=new; last=i
        else: cost=0
        r=np.mean([R.at[d,c] for c in cur if R.at[d,c]==R.at[d,c]] or [np.nan])
        daily.append(r-cost)
    return pd.Series(daily,index=idx[:-1]), nsw
import itertools
aave=None
out=[]
for chain in [1,8453]:
    for minTV in [1e6,1e7]:
        for sel,k,h in [("all",0,1),("biggest",1,30),("trail7",1,1),("trail7",1,7),("trail7",3,7),("trail7",5,30)]:
            for size,gas in [(130,0.05 if chain!=1 else 0.5),(13000,0.05 if chain!=1 else 0.5)]:
                s,nsw=run(chain,minTV,k,h,gas*2/size,sel)
                s=s.dropna()
                apy=(1+s).prod()**(365/len(s))-1 if len(s) else np.nan
                out.append(dict(chain=chain,minTV=minTV,sel=sel,k=k,hold=h,size=size,days=len(s),apy=apy,switches=nsw,ser=s))
                print(chain,int(minTV),sel,k,h,size,"days",len(s),"APY %.2f%%"%(apy*100),"switches",nsw,flush=True)
pd.to_pickle(out,"data/morpho_rot_results.pkl")