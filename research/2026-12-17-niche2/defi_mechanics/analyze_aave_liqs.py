import json, requests, collections, time, numpy as np
d=json.load(open("data/aave_liq_logs.json"))
rows=[]
for ch,v in d.items():
    for l in v["logs"]:
        t=l["topics"]; x=l["data"][2:]
        rows.append(dict(chain=ch,block=int(l["blockNumber"],16),tx=l["transactionHash"],li=int(l["logIndex"],16),
          coll="0x"+t[1][-40:],debt="0x"+t[2][-40:],user="0x"+t[3][-40:],
          debtAmt=int(x[0:64],16),collAmt=int(x[64:128],16),liquidator="0x"+x[128+24:192]))
assets=sorted({(r["chain"],a) for r in rows for a in (r["coll"],r["debt"])})
keys=",".join(f"{c}:{a}" for c,a in assets)
pr=requests.get("https://coins.llama.fi/prices/current/"+keys,timeout=60).json()["coins"]
for r in rows:
    pc=pr.get(f"{r['chain']}:{r['coll']}"); pd=pr.get(f"{r['chain']}:{r['debt']}")
    r["collSym"]=pc and pc["symbol"]; r["debtSym"]=pd and pd["symbol"]
    r["collUsd"]=pc and r["collAmt"]/10**pc["decimals"]*pc["price"]
    r["debtUsd"]=pd and r["debtAmt"]/10**pd["decimals"]*pd["price"]
json.dump(rows,open("data/aave_liq_rows.json","w"))
for ch in ["base","arbitrum"]:
    R=[r for r in rows if r["chain"]==ch and r["debtUsd"]]
    du=np.array([r["debtUsd"] for r in R]); bonus=np.array([r["collUsd"]-r["debtUsd"] for r in R])
    print(ch,"n",len(R),"debt$ pct10/50/90/99",np.percentile(du,[10,50,90,99]).round(2),"sum debt$",du.sum().round(0),"sum gross bonus$",bonus.sum().round(0))
    for lo,hi in [(0,10),(10,100),(100,500),(500,5000),(5000,1e12)]:
        m=(du>=lo)&(du<hi); print("  bucket",lo,hi,"n",m.sum(),"median bonus$",np.median(bonus[m]).round(3) if m.sum() else None, "sum bonus$", bonus[m].sum().round(1))
    c=collections.Counter(r["liquidator"] for r in R)
    tot=len(R); top=c.most_common(5)
    print("  liquidators",len(c),"top5 share by count",[ (a[:10],n,round(n/tot,3)) for a,n in top])
    cb=collections.Counter()
    for r in R: cb[r["liquidator"]]+=r["collUsd"]-r["debtUsd"]
    tb=sum(cb.values()); print("  top5 share by bonus$",[(a[:10],round(v/tb,3)) for a,v in cb.most_common(5)])
    users=collections.Counter(r["user"] for r in R); print("  distinct borrowers",len(users),"max liqs per borrower",users.most_common(3))
    pairs=collections.Counter((r["collSym"],r["debtSym"]) for r in R); print("  pairs",pairs.most_common(6))