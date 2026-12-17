import pandas as pd, numpy as np, itertools
ib=pd.read_pickle("data/ibindex.pkl"); adj=pd.read_pickle("data/se_adj.pkl")
P={};NR={};NC={}
for k,d in ib.items():
    d=d.set_index(d.date.dt.normalize()).sort_index(); d=d[~d.index.duplicated()]
    P[k]=d.productPrice; NR[k]=d.netAssetValuePrice; NC[k]=d.netAssetValueCalculatedPrice
P=pd.DataFrame(P); NR=pd.DataFrame(NR); NC=pd.DataFrame(NC)
A=pd.DataFrame(adj).reindex(P.index).ffill(limit=3)
# reported NAV lagged 45 calendar days (~32 trading days) to avoid publication look-ahead
NRl=NR.shift(32)
NCv=NC.where(NC.diff().ne(0).astype(float).rolling(20).sum()>5)  # calc NAV must actually move
disc={"calc":P/NCv-1,"rep45":P/NRl-1}
small={"SVOL B","TRAC B","LINC","CRED A","VEFAB","VNV","BURE","ORES"}
spr=pd.Series({k:(0.005 if k in small else 0.0015) for k in P.columns})
comm=0.0005
R=A.pct_change(fill_method=None)
def sig_z(D,w):
    m=D.rolling(w,min_periods=int(w*0.8)).mean(); s=D.rolling(w,min_periods=int(w*0.8)).std(); return -(D-m)/s
def run(S,k,reb):
    days=P.index; dates=pd.Series(days,index=days)
    if reb=="M": rb=dates.groupby(days.to_period("M")).first().values
    else: rb=dates.groupby(days.to_period("Q")).first().values
    w=pd.Series(0.0,index=P.columns); rows=[]; cur=None
    rbset=set(pd.to_datetime(rb))
    for t in range(1,len(days)):
        d=days[t]
        r=R.iloc[t]
        avail=r.notna()&A.iloc[t-1].notna()
        if w.sum()>0:
            ww=w[avail&(w>0)]
            port=(ww*r[ww.index]).sum()/ww.sum() if ww.sum()>0 else 0.0
        else: port=np.nan
        univ=r[avail].mean()
        cost=0.0
        if days[t-1] in rbset:
            s=S.iloc[t-2] if t>=2 else None   # signal known at close t-2, trade at close t-1
            if s is not None:
                s=s[avail].dropna()
                if len(s)>=6:
                    neww=pd.Series(0.0,index=P.columns); neww[s.nlargest(k).index]=1.0/k
                    turn=(neww-w).abs()
                    cost=(turn*(spr/2+comm)).sum()
                    w=neww
        if np.isfinite(port): rows.append((d,port,univ,cost))
        # drift
        if w.sum()>0:
            g=w*(1+r.fillna(0)); w=g/g.sum()
    df=pd.DataFrame(rows,columns=["d","port","univ","cost"]).set_index("d"); df.index=pd.DatetimeIndex(df.index)
    return df
res=[]; ser={}
for (dn,D),wnd,k,reb in itertools.product(disc.items(),[250,750],[3,5],["M","Q"]):
    S=sig_z(D,wnd); df=run(S,k,reb); ser[(dn,wnd,k,reb)]=df
    df=df[df.index>="2016-01-01"]
    x=(df.port-df.univ-df.cost)
    mx=x.groupby(df.index.to_period("M")).sum().values
    rng=np.random.default_rng(3); B=3; nb=int(np.ceil(len(mx)/B))
    bs=np.array([np.concatenate([mx[s0:s0+B] for s0 in rng.integers(0,len(mx)-B+1,nb)])[:len(mx)].mean()*12 for _ in range(4000)])
    half=len(mx)//2
    res.append(dict(disc=dn,win=wnd,k=k,reb=reb,months=len(mx),net_xs=mx.mean()*12,ci_lo=np.percentile(bs,5),ci_hi=np.percentile(bs,95),p=(bs<=0).mean(),
        cost=df.cost.sum()/len(mx)*12,abs_net=(df.port-df.cost).groupby(df.index.to_period("M")).sum().mean()*12,univ=df.univ.groupby(df.index.to_period("M")).sum().mean()*12,
        h1=mx[:half].mean()*12,h2=mx[half:].mean()*12))
Rr=pd.DataFrame(res); m=len(Rr); Rr=Rr.sort_values("p"); Rr["holm"]=np.minimum(1,np.maximum.accumulate((m-np.arange(m))*Rr.p.values))
pd.set_option("display.width",250); print(Rr.round(4).to_string(index=False)); Rr.to_csv("results_se_holdco.csv",index=False)
cur=(P/NCv-1).iloc[-1].round(3); print("current discounts (calc NAV):",cur.to_dict())
