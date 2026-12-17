import json, numpy as np, pandas as pd, requests, warnings
warnings.filterwarnings("ignore")
# deUSD price at sdeUSD expiry (11 Dec 2025) from DefiLlama
try:
    j=requests.get("https://coins.llama.fi/prices/historical/1765411200/ethereum:0x15700b564ca08d9439c58ca5053166e8317aa138?searchWidth=24h",timeout=30).json()
    print("deUSD llama @2025-12-11:",j)
except Exception as e: print("deUSD fetch fail",e)
K=pd.read_pickle("data/pendle_kcheck.pkl"); K=K[K.src=="missing"]
corr={"PT-xUSD-18DEC2025":0.101178,"PT-USDX-26MAR2026":0.011818}
fred=pd.read_csv("data/fred_dtb3.csv"); fred.columns=["date","r"]; fred["date"]=pd.to_datetime(fred.date); fred["r"]=pd.to_numeric(fred.r,errors="coerce")
tb=(fred.set_index("date").r.resample("D").ffill().ffill()/100); tb.index=tb.index.tz_localize("UTC")
rows=[]
for _,k in K.iterrows():
    j=json.load(open(f"data/pendle/missing/{k.chain}_{k.addr}.json"))
    ls=[l.split(",") for l in j["results"].strip().split("\n")[1:]]
    VT=corr.get(k["name"],k.VT)
    for l in ls:
        t=pd.Timestamp(int(float(l[0])),unit="s",tz="UTC"); p=float(l[4]); tau=(k.expiry-t).days
        if tau<30 or tau>180 or tau%7 or p<=0: continue
        tbw=tb[(tb.index>=t)&(tb.index<k.expiry)]; tbr=np.expm1(np.log1p(tbw/365).sum())
        rows.append(dict(name=k["name"],chain=k.chain,addr=k.addr,expiry=k.expiry,t=t,tau=tau,usd=True,cats="delisted",tvl=2e6,implied=(1/p)**(365/tau)-1 if p<1.2 else 0.05,ptret_usd=VT/p-1,tb_ret=tbr,feeRate=0.002,VT=VT))
A=pd.DataFrame(rows); A.to_pickle("data/pendle_delisted_entries.pkl")
print("delisted USD entries",len(A),"markets",A.addr.nunique())
