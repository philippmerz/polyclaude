import pandas as pd, numpy as np, json
exec(open("bt_discount3.py").read().split("def mret")[0].replace("MODE=sys.argv[1] if len(sys.argv)>1 else \"drop\"","MODE='drop'"))
mp=json.load(open("data/isin_map.json")); ch=json.load(open("data/yf_chart.json"))
px={}
for i,tk in mp.items():
    if not tk: continue
    s=tk.replace("/","-").rstrip(".")+".L"
    if s in ch and ch[s]["a"]:
        ser=pd.Series(ch[s]["a"],index=pd.to_datetime(ch[s]["t"],unit="s").normalize(),dtype=float).dropna()
        ser=ser[~ser.index.duplicated()]
        px[i]=ser
A=pd.DataFrame(px).sort_index(); A=A[A.index>="2020-10-01"]
print("daily names",A.shape)
days=A.index
sdrt=pd.Series({i:(0.005 if i.startswith("GB") else 0.0) for i in D.columns})
SPR=pd.DataFrame(np.where(TA>1e9,0.004,np.where(TA>3e8,0.008,np.where(TA>1e8,0.015,0.03))),index=TA.index,columns=TA.columns)
def nth_day_after(ym,k):
    me=ym.to_timestamp(how="end").normalize()
    idx=np.searchsorted(days,me,side="right")-1  # last trading day <= month end
    j=idx+k; return days[j] if 0<=j<len(days) else None
res={}
for k in [0,1,2,5,10]:
  for hold in [21,63]:
    for q in [0.1,0.2]:
        rows=[]
        for t in range(T-1):
            ym=months[t]; d0=nth_day_after(ym,k)
            if d0 is None: continue
            i0=days.get_loc(d0); i1=i0+hold
            if i1>=len(days): continue
            s=(-D.iloc[t]).reindex(A.columns).dropna()
            a0=A.iloc[i0]; a1=A.iloc[i1]; r=(a1/a0-1)
            ok=s.index[r.reindex(s.index).notna()]
            if len(ok)<30: continue
            s=s[ok]; n=max(5,int(len(s)*q)); top=s.nlargest(n).index
            cost=(sdrt[top]+SPR.iloc[t].reindex(top).fillna(0.03)).mean()+0.001
            rows.append((ym,r[top].mean(),r[ok].mean(),cost))
        df=pd.DataFrame(rows,columns=["ym","port","univ","cost"]).set_index("ym")
        step=max(1,hold//21)
        # non-overlapping only (every 'step' months)
        dfn=df.iloc[::step]
        x=(dfn.port-dfn.univ).values; c=dfn.cost.values
        # turnover approx: full cost each holding period is conservative for h=1; report gross and net-of-full-cost
        rng=np.random.default_rng(2); B=3; nb=int(np.ceil(len(x)/B))
        bs=[np.concatenate([x[s0:s0+B] for s0 in rng.integers(0,len(x)-B+1,nb)])[:len(x)].mean()*12/step for _ in range(3000)]
        res[(k,hold,q)]=dict(N=len(x),gross_xs_ann=x.mean()*12/step,ci_lo=np.percentile(bs,5),ci_hi=np.percentile(bs,95),fullcost_ann=c.mean()*12/step)
R=pd.DataFrame(res).T; R.index.names=["lag_days","hold_days","q"]; print(R.round(4).to_string())
R.to_csv("results_lag_daily.csv")
