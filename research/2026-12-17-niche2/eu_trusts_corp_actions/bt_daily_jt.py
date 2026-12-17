import pandas as pd, numpy as np, json, itertools
exec(open("lag_daily.py").read().split("res={}")[0])
secmean=D.T.groupby(cat.reindex(D.columns)).transform("mean").T
sigs={"absdisc":-D,"secrel":-(D-secmean)}
LAG=2
def run(S,h,q):
    # monthly steps: entry day = month-end + LAG trading days
    ent=[]
    for t in range(T):
        d0=nth_day_after(months[t],LAG); ent.append(days.get_loc(d0) if d0 is not None else None)
    cohorts=[]; prevw=pd.Series(0.0,index=A.columns); rows=[]
    for t in range(T-1):
        if ent[t] is None or ent[t+1] is None: continue
        s=S.iloc[t].reindex(A.columns).dropna(); a0=A.iloc[ent[t]]
        s=s[a0.reindex(s.index).notna()]
        if len(s)<30: continue
        n=max(5,int(len(s)*q)); cohorts.append(list(s.nlargest(n).index)); cohorts=cohorts[-h:]
        if len(cohorts)<h: continue
        w=pd.Series(0.0,index=A.columns)
        for c in cohorts:
            for i in c: w[i]+=1/len(c)/h
        r=A.iloc[ent[t+1]]/A.iloc[ent[t]]-1
        ok=r.notna()
        ww=w[ok]; port=(ww*r[ok]).sum()/ww.sum()
        univ=r[ok&a0.notna()].mean()
        dw=w-prevw; buys=dw.clip(lower=0); sells=(-dw).clip(lower=0)
        spr=SPR.iloc[t].reindex(A.columns).fillna(0.03)
        cost=(buys*(sdrt.reindex(A.columns).fillna(0)+spr/2+0.0005)).sum()+(sells*(spr/2+0.0005)).sum()
        g=w*(1+r.fillna(0)); prevw=g/g.sum()
        rows.append((months[t],port,univ,cost,dw.abs().sum()/2))
    return pd.DataFrame(rows,columns=["ym","port","univ","cost","turn"]).set_index("ym")
out=[]
for (sn,S),h,q in itertools.product(sigs.items(),[1,3],[0.1,0.2]):
    df=run(S,h,q); x=(df.port-df.univ-df.cost).values
    rng=np.random.default_rng(5); B=3; nb=int(np.ceil(len(x)/B))
    bs=np.array([np.concatenate([x[s0:s0+B] for s0 in rng.integers(0,len(x)-B+1,nb)])[:len(x)].mean()*12 for _ in range(4000)])
    hf=len(x)//2
    out.append(dict(sig=sn,h=h,q=q,months=len(x),turn=df.turn.mean(),gross_xs=(df.port-df.univ).mean()*12,cost=df.cost.mean()*12,net_xs=x.mean()*12,ci_lo=np.percentile(bs,5),ci_hi=np.percentile(bs,95),p=(bs<=0).mean(),h1=x[:hf].mean()*12,h2=x[hf:].mean()*12,long_net_abs=(df.port-df.cost).mean()*12,univ=df.univ.mean()*12))
R=pd.DataFrame(out); print(R.round(4).to_string(index=False)); R.to_csv("results_daily_jt_lag2.csv",index=False)
