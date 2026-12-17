import json, os, collections, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
M=json.load(open("data/pendle/markets.json"))
now=pd.Timestamp("2026-12-17",tz="UTC")
rows=[]
for m in M:
    fn=f"data/pendle/hist/{m['chainId']}_{m['address']}.json"
    if not os.path.exists(fn): continue
    h=json.load(open(fn)).get("results") or []
    if not h: continue
    df=pd.DataFrame(h); df["timestamp"]=pd.to_datetime(df["timestamp"])
    exp=pd.Timestamp(m["expiry"])
    rows.append(dict(chain=m["chainId"],addr=m["address"],name=m["name"],expiry=exp,expired=exp<now,cats=",".join(m.get("categoryIds") or []),
       n=len(df),start=df.timestamp.min(),end=df.timestamp.max(),maxtvl=df.tvl.max(),feeRate=(m.get("details") or {}).get("feeRate")))
D=pd.DataFrame(rows)
print(len(D),"with hist; expired",D.expired.sum())
print(D.groupby("expired").apply(lambda x: pd.Series({"n":len(x),"stables":x.cats.str.contains("stables").sum(),"maxtvl>1M":(x.maxtvl>1e6).sum()})))
print(D[D.expired].chain.value_counts().to_dict())
print("end-expiry gap days (expired):",((D[D.expired].expiry-D[D.expired].end).dt.days).describe().round(1).to_dict())
print(D[D.expired].cats.str.split(",").explode().value_counts().head(20).to_dict())
bad=[n for n in D.name if any(s in n.lower() for s in ["xusd","deusd","usr","usdx","usd0","elixir","stream","yusd","cusd"])]
print("watch names", collections.Counter(bad).most_common(30))
D.to_pickle("data/pendle_meta.pkl")
