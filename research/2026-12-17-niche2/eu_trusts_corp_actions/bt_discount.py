import pandas as pd, numpy as np, itertools, json
from scipy import stats
p=pd.read_pickle("data/mir_panel_raw.pkl")
p=p[p.stype.astype(str).str.contains("Ordinary|Class A",na=False)].copy()
fac=np.where(p.ccy.astype(str).str.strip()=="GBX",100,1)
p["disc"]=p.price/(p.navps*fac)-1
p["ym"]=pd.PeriodIndex(p.date,freq="M")
p=p.dropna(subset=["ym","isin"]).sort_values("ym").drop_duplicates(["isin","ym"],keep="last")
P=p.pivot(index="ym",columns="isin",values="price")
D=p.pivot(index="ym",columns="isin",values="disc")
N=p.pivot(index="ym",columns="isin",values="navps")
TA=p.pivot(index="ym",columns="isin",values="ta")
cat=p.groupby("isin").cat.last()
D=D.where(D.abs()<0.8)
months=D.index
print("months",len(months),months[0],months[-1],"isins",D.shape[1],"avg valid/month",D.notna().sum(1).mean().round(1))
# forward price return over h months with delisting handling
def fwd(h,lag,mode):
    R=pd.DataFrame(index=months,columns=P.columns,dtype=float)
    Pv=P.values; Nv=N.values; Dv=D.values
    T=len(months)
    for t in range(T):
        e=t+lag; x=e+h
        if x>=T: continue
        pe=Pv[e]; out=np.full(P.shape[1],np.nan)
        for j in range(P.shape[1]):
            if not np.isfinite(pe[j]): continue
            seg=Pv[e+1:x+1,j]
            if np.isfinite(seg[-1]): out[j]=seg[-1]/pe[j]-1; continue
            # disappeared: last available
            idx=np.where(np.isfinite(seg))[0]
            lastp=seg[idx[-1]] if len(idx) else pe[j]
            if mode=="lastprice": out[j]=lastp/pe[j]-1
            else:
                # exit at last NAV-implied price (wind-up/merger at NAV) minus 2% costs
                k=(e+1+idx[-1]) if len(idx) else e
                dd=Dv[k,j] if np.isfinite(Dv[k,j]) else 0
                out[j]=lastp/(1+dd)*0.98/pe[j]-1
        R.iloc[t]=out
    return R
# costs per name: SDRT on buy if GB ISIN, spread by size
isins=D.columns
sdrt=pd.Series([0.005 if i.startswith("GB") else 0.0 for i in isins],index=isins)
def spread(ta):
    # full round-trip spread assumption (GBP total assets); conservative LSE investment-trust typical values
    return np.where(ta>1e9,0.004,np.where(ta>3e8,0.008,np.where(ta>1e8,0.015,0.03)))
SPR=pd.DataFrame(spread(TA.reindex(columns=isins).ffill().values),index=months,columns=isins)
# signals
Dm=D.rolling(12,min_periods=9).mean(); Ds=D.rolling(12,min_periods=9).std()
Z=(D-Dm)/Ds
secmean=D.T.groupby(cat.reindex(isins)).transform("mean").T
SREL=D-secmean
CH3=D-D.shift(3)
sigs={"absdisc":-D,"z12":-Z,"secrel":-SREL,"chg3":-CH3}
res=[]; series={}
for (sn,S),h,q,lag in itertools.product(sigs.items(),[1,3,6],[0.1,0.2],[0,1]):
    R=fwd(h,lag,"nav")
    rows=[]
    for t in range(len(months)):
        s=S.iloc[t]; r=R.iloc[t]; ok=s.notna()&r.notna()
        if ok.sum()<40: continue
        s=s[ok]; r=r[ok]; n=max(5,int(len(s)*q)); top=s.nlargest(n).index
        cost=(sdrt[top]+SPR.iloc[min(t+lag,len(months)-1)][top]+0.001).mean()
        rows.append((months[t],r[top].mean(),r.mean(),cost,n))
    if not rows: continue
    df=pd.DataFrame(rows,columns=["ym","long","univ","cost","n"]).set_index("ym")
    # per-month annualised excess vs universe, net of costs (cost per holding period)
    df["xs_gross"]=(df.long-df.univ)
    df["xs_net"]=df.xs_gross-df.cost
    series[(sn,h,q,lag)]=df
    # use non-overlapping start months (every h) average across h offsets -> monthly-equivalent
    m_g=df.xs_gross.mean()*12/h; m_n=df.xs_net.mean()*12/h
    # block bootstrap by quarter-blocks of start months (blocks of max(3,h))
    x=df.xs_net.values; B=max(3,h); nb=int(np.ceil(len(x)/B)); rng=np.random.default_rng(0); bs=[]
    for _ in range(4000):
        st=rng.integers(0,len(x)-B+1,nb); bs.append(np.concatenate([x[s:s+B] for s in st])[:len(x)].mean()*12/h)
    bs=np.array(bs); lo,hi=np.percentile(bs,[5,95]); pval=(bs<=0).mean()
    res.append(dict(sig=sn,h=h,q=q,lag=lag,T=len(df),n=int(df.n.mean()),ann_gross_xs=m_g,ann_cost=df.cost.mean()*12/h,ann_net_xs=m_n,ci90_lo=lo,ci90_hi=hi,p_one=pval,
      long_abs_ann=df.long.mean()*12/h-df.cost.mean()*12/h, univ_ann=df.univ.mean()*12/h))
R=pd.DataFrame(res)
m=len(R); R=R.sort_values("p_one"); R["holm_p"]=np.minimum(1,np.maximum.accumulate((m-np.arange(m))*R.p_one.values)); R["bonf_p"]=np.minimum(1,R.p_one*m)
pd.set_option("display.width",250)
print(R.round(4).to_string(index=False))
R.to_csv("results_discount_variants.csv",index=False)
pd.to_pickle(series,"data/disc_series.pkl")
