import json, os, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
D=pd.read_pickle("data/pendle_meta.pkl")
fred=pd.read_csv("data/fred_dtb3.csv"); fred.columns=["date","r"]; fred["date"]=pd.to_datetime(fred.date); fred["r"]=pd.to_numeric(fred.r,errors="coerce")
tb=fred.set_index("date").r.resample("D").ffill().ffill()/100
tb.index=tb.index.tz_localize("UTC")
out=[]; term=[]
for _,m in D[D.expired].iterrows():
    h=pd.DataFrame(json.load(open(f"data/pendle/hist/{m.chain}_{m.addr}.json"))["results"])
    h["t"]=pd.to_datetime(h.timestamp); h=h.sort_values("t").set_index("t")
    T=m.expiry
    pre=h[(h.index<=T)&(h.index>=T-pd.Timedelta(days=4))]
    if len(pre)==0 or "ptPrice" not in h: continue
    VT=pre.ptPrice.dropna().median()
    stable="stables" in m.cats
    term.append(dict(name=m["name"],chain=m.chain,addr=m.addr,expiry=T,stable=stable,VT=VT,maxtvl=m.maxtvl,cats=m.cats))
    hh=h[h.index<T]
    u=hh.underlyingApy.fillna(0).clip(-0.5,5)
    logu=np.log1p(u)/365
    cum_after=logu[::-1].cumsum()[::-1]   # sum from t to T-1
    for t,row in hh.iterrows():
        tau=(T-t).days
        if tau<1 or pd.isna(row.get("impliedApy")) or pd.isna(row.get("ptPrice")) or row.ptPrice<=0: continue
        i=row.impliedApy
        if not (-0.05<i<3): continue
        ru=np.expm1(cum_after[t]*365/tau)   # realized underlying APY (annualized, accounting units)
        tbw=tb[(tb.index>=t)&(tb.index<T)]
        tbr=np.expm1(np.log1p(tbw/365).sum()) if len(tbw) else np.nan
        rpt=VT/row.ptPrice-1
        ptacc=(1+i)**(-tau/365)
        out.append(dict(name=m["name"],chain=m.chain,addr=m.addr,expiry=T,t=t,tau=tau,stable=stable,cats=m.cats,tvl=row.get("tvl"),implied=i,ru=ru,
           ptret_usd=rpt,tb_ret=tbr,ptacc=ptacc,feeRate=m.feeRate,yt_acc=(np.expm1(cum_after[t]))/(1-ptacc)-1 if ptacc<0.9999 else np.nan))
E=pd.DataFrame(out); T_=pd.DataFrame(term)
E.to_pickle("data/pendle_entries.pkl"); T_.to_pickle("data/pendle_terminal.pkl")
print("entries",len(E),"markets",E.addr.nunique())
st=T_[T_.stable]
print("stable markets",len(st),"VT<0.98:",(st.VT<0.98).sum(),"VT<0.9:",(st.VT<0.9).sum(), "VT>1.5 (non-USD acct):",(st.VT>1.5).sum())
print(st[st.VT<0.98].sort_values("VT")[["name","chain","expiry","VT","maxtvl"]].head(30).to_string())