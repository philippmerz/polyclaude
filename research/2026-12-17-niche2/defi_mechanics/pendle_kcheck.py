import json, requests, time, os, datetime, pandas as pd
S=requests.Session()
CH={1:"ethereum",42161:"arbitrum",8453:"base",999:"hyperliquid",56:"bsc",146:"sonic",10:"optimism",5000:"mantle",80094:"berachain",9745:"plasma",143:"monad",4663:"unknown",196:"xlayer"}
RPC={1:"https://ethereum-rpc.publicnode.com",42161:"https://arb1.arbitrum.io/rpc",8453:"https://base-rpc.publicnode.com",56:"https://bsc-rpc.publicnode.com",146:"https://sonic-rpc.publicnode.com",999:"https://rpc.hyperliquid.xyz/evm",9745:"https://plasma-rpc.publicnode.com"}
sel_SY="0xafd27bf5"; sel_yt="0x76d5de85"
def ecall(c,to,data):
    if c not in RPC: return None
    try:
        r=S.post(RPC[c],json={"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":to,"data":data},"latest"]},timeout=30).json()
        return "0x"+r["result"][-40:] if r.get("result") and len(r["result"])>=66 else None
    except Exception: return None
def llama(c,addr,ts):
    key=f"{CH.get(c,'x')}:{addr}"
    for k in range(3):
        try:
            j=S.get(f"https://coins.llama.fi/prices/historical/{int(ts)}/{key}?searchWidth=12h",timeout=30).json()
            v=j.get("coins",{}).get(key); return v["price"] if v else None
        except Exception: time.sleep(2)
T=pd.read_pickle("data/pendle_terminal.pkl")
M={m["address"]:m for m in json.load(open("data/pendle/markets.json"))}
rows=[]
U=T[(T.VT<1.5)&(T.stable|T.name.str.lower().str.contains("usd"))&(T.maxtvl>=3e5)]
for _,t in U.iterrows():
    m=M[t.addr]; ua=m["underlyingAsset"].split("-")[1]
    h=pd.DataFrame(json.load(open(f"data/pendle/hist/{t.chain}_{t.addr}.json"))["results"]); h["t"]=pd.to_datetime(h.timestamp)
    pre=h[(h.t<=t.expiry)&(h.t>=t.expiry-pd.Timedelta(days=4))]
    syT=pre.syPrice.median() if "syPrice" in pre else None
    pl=llama(t.chain,ua,t.expiry.timestamp())
    rows.append(dict(src="listed",chain=t.chain,addr=t.addr,name=t["name"],expiry=t.expiry,VT=t.VT,underlying=ua,syT=syT,llamaT=pl,k=(pl/syT if pl and syT else None),maxtvl=t.maxtvl))
    time.sleep(0.15)
miss=json.load(open("data/pendle_missing.json"))
for m in miss:
    if "usd" not in m["symbol"].lower() or not m.get("expiry") or not m.get("VT"): continue
    exp=pd.Timestamp(m["expiry"])
    if exp>pd.Timestamp("2026-12-17",tz="UTC"): continue
    sy=ecall(m["chain"],m["address"],sel_SY); ua=ecall(m["chain"],sy,sel_yt) if sy else None
    pl=llama(m["chain"],ua,exp.timestamp()) if ua else None
    # pendle price of underlying at T
    pp=None
    if ua:
        try:
            j=S.get(f"https://api-v2.pendle.finance/core/v4/{m['chain']}/prices/{ua}/ohlcv?time_frame=day",timeout=60).json()
            ls=[l.split(",") for l in j["results"].strip().split("\n")[1:]]
            pre=[float(l[4]) for l in ls if exp.timestamp()-5*86400<=float(l[0])<=exp.timestamp()]
            pp=sorted(pre)[len(pre)//2] if pre else None
        except Exception: pass
    rows.append(dict(src="missing",chain=m["chain"],addr=m["address"],name=m["symbol"],expiry=exp,VT=m["VT"],underlying=ua,syT=pp,llamaT=pl,k=(pl/pp if pl and pp else None),first=m.get("first")))
    time.sleep(0.3)
K=pd.DataFrame(rows); K.to_pickle("data/pendle_kcheck.pkl")
print(len(K),"have k:",K.k.notna().sum())
print(K[K.k.notna()&((K.k<0.97)|(K.k>1.03))][["src","chain","name","expiry","VT","syT","llamaT","k"]].to_string())
print(K[K.k.isna()][["src","chain","name","expiry","VT"]].head(40).to_string())
