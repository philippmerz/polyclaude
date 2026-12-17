import pandas as pd, numpy as np, itertools, sys
MODE=sys.argv[1] if len(sys.argv)>1 else "drop"
p=pd.read_pickle("data/mir_panel_raw.pkl")
p=p[p.stype.astype(str).str.contains("Ordinary|Class A",na=False)].copy()
p=p[(p.price>0)&(p.navps>0)]
p=p[~p.cat.astype(str).str.contains("VCT",na=False)&~p.name.astype(str).str.contains("VCT",na=False)]
fac=np.where(p.ccy.astype(str).str.strip()=="GBX",100,1)
p["disc"]=p.price/(p.navps*fac)-1
p["ym"]=pd.PeriodIndex(p.date,freq="M")
p=p.dropna(subset=["ym","isin"]).sort_values("ym").drop_duplicates(["isin","ym"],keep="last")
p=p[p.disc.abs()<0.8]
P=p.pivot(index="ym",columns="isin",values="price"); D=p.pivot(index="ym",columns="isin",values="disc")
TA=p.pivot(index="ym",columns="isin",values="ta").ffill()
cat=p.groupby("isin").cat.last()
months=P.index; T=len(months); isins=P.columns
# monthly returns with exit handling
def mret(mode):
    R=P.shift(-1)/P-1   # return from t to t+1 (indexed at t)
    gone=P.notna()&P.shift(-1).isna()
    if mode=="nav":  # exit at NAV*(1-2%) => price/(1+disc)*0.98
        R=R.where(~gone,(1/(1+D))*0.98-1)
    elif mode=="lastprice": R=R.where(~gone,0.0)
    else: pass  # drop: missing next price -> NaN, excluded and weight renormalised
    # last month of sample: undefined
    R.iloc[-1]=np.nan
    return R
sdrt=pd.Series([0.005 if i.startswith("GB") else 0.0 for i in isins],index=isins)
SPR=pd.DataFrame(np.where(TA>1e9,0.004,np.where(TA>3e8,0.008,np.where(TA>1e8,0.015,0.03))),index=TA.index,columns=TA.columns).reindex(columns=isins)
Dm=D.rolling(12,min_periods=9).mean(); Ds=D.rolling(12,min_periods=9).std(); Z=(D-Dm)/Ds
secmean=D.T.groupby(cat.reindex(isins)).transform("mean").T
sigs={"absdisc":-D,"z12":-Z,"secrel":-(D-secmean),"chg3":-(D-D.shift(3))}
def run(S,h,q,lag,mode):
    R=mret(mode); W=pd.DataFrame(0.0,index=months,columns=isins); U=pd.DataFrame(0.0,index=months,columns=isins)
    cohorts=[]
    out=[]
    prevw=pd.Series(0.0,index=isins)
    for t in range(T-1):
        # form cohort with signal at t-lag (lag months of delay)
        s=S.iloc[t-lag] if t-lag>=0 else None
        if s is not None:
            ok=s.notna()&P.iloc[t].notna()
            if ok.sum()>=40:
                ss=s[ok]; n=max(5,int(len(ss)*q)); cohorts.append(set(ss.nlargest(n).index))
            else: cohorts.append(set())
        cohorts=cohorts[-h:]
        live=[c for c in cohorts if c]
        if len(live)<h: continue
        w=pd.Series(0.0,index=isins)
        for c in live:
            cl=[i for i in c if np.isfinite(P.iloc[t][i])]
            for i in cl: w[i]+=1/len(cl)/h
        r=R.iloc[t]
        if r[w>0].isna().all(): continue
        univ=r[P.iloc[t].notna()].mean()
        ww=w[r.notna()]; port=(ww*r[r.notna()]).sum()/ww.sum() if ww.sum()>0 else np.nan
        dw=(w-prevw); buys=dw.clip(lower=0); sells=(-dw).clip(lower=0)
        spr=SPR.iloc[t].fillna(0.03)
        cost=(buys*(sdrt+spr/2)).sum()+(sells*spr/2).sum()
        out.append((months[t],port,univ,cost,(w>0).sum(),dw.abs().sum()/2))
        # drift weights
        g=w*(1+r.fillna(0)); prevw=g/g.sum() if g.sum()>0 else g
        cohorts=[set(i for i in c if np.isfinite(P.iloc[t+1][i])) if t+1<T else c for c in cohorts]
    return pd.DataFrame(out,columns=["ym","port","univ","cost","n","turn"]).set_index("ym")
def boot(x,B=3,n=4000):
    rng=np.random.default_rng(1); nb=int(np.ceil(len(x)/B)); bs=np.empty(n)
    for k in range(n):
        st=rng.integers(0,len(x)-B+1,nb); bs[k]=np.concatenate([x[s:s+B] for s in st])[:len(x)].mean()*12
    return bs
res=[]; ser={}
for (sn,S),h,q,lag in itertools.product(sigs.items(),[1,3,6],[0.1,0.2],[0,1]):
    df=run(S,h,q,lag,MODE); ser[(sn,h,q,lag)]=df
    x=(df.port-df.univ-df.cost).dropna().values
    bs=boot(x); lo,hi=np.percentile(bs,[5,95])
    res.append(dict(sig=sn,h=h,q=q,lag=lag,T=len(x),n=int(df.n.mean()),turn_m=df.turn.mean(),gross_xs=(df.port-df.univ).mean()*12,cost=df.cost.mean()*12,net_xs=x.mean()*12,ci_lo=lo,ci_hi=hi,p=(bs<=0).mean(),
       long_net_abs=(df.port-df.cost).mean()*12,univ=df.univ.mean()*12))
R=pd.DataFrame(res); m=len(R)
R=R.sort_values("p"); R["holm"]=np.minimum(1,np.maximum.accumulate((m-np.arange(m))*R.p.values))
pd.set_option("display.width",250); print(R.round(4).head(20).to_string(index=False)); print("...worst:"); print(R.round(4).tail(5).to_string(index=False))
R.to_csv(f"results_discount_variants_{MODE}.csv",index=False); pd.to_pickle(ser,"data/disc_series.pkl")
# sensitivity of best to exit mode
b=R.iloc[0]; S=sigs[b.sig]
df=run(S,int(b.h),b.q,int(b.lag),"nav"); x=(df.port-df.univ-df.cost).values
print("best with exit=NAV*0.98 (optimistic): net_xs",x.mean()*12, np.percentile(boot(x),[5,95]))
# half-sample stability of best
d0=ser[(b.sig,int(b.h),b.q,int(b.lag))]; xx=(d0.port-d0.univ-d0.cost); hlf=len(xx)//2
print("halves",xx.iloc[:hlf].mean()*12,xx.iloc[hlf:].mean()*12)
