import json, collections, numpy as np
m=json.load(open("data/morpho_liqs.json"))
names={"8453":"base","42161":"arbitrum","1":"ethereum","137":"polygon","130":"unichain","999":"hyperevm","10":"optimism"}
summ={}
for ch,items in m.items():
    R=[]
    for it in items:
        d=it["data"] or {}; mk=it["market"]
        la,ca=mk["loanAsset"],mk["collateralAsset"]
        try:
            rep=int(d["repaidAssets"])/10**la["decimals"]*(la["price"] or {}).get("usd",0)
            sz=int(d["seizedAssets"])/10**ca["decimals"]*(ca["price"] or {}).get("usd",0)
            bd=int(d.get("badDebtAssets") or 0)/10**la["decimals"]*(la["price"] or {}).get("usd",0)
        except Exception as e: continue
        R.append(dict(ts=it["timestamp"],rep=rep,bonus=sz-rep,bd=bd,liq=(d.get("liquidator") or "").lower(),pair=(ca["symbol"],la["symbol"])))
    if not R: continue
    rep=np.array([r["rep"] for r in R]); bon=np.array([r["bonus"] for r in R])
    c=collections.Counter(r["liq"] for r in R); cb=collections.Counter()
    for r in R: cb[r["liq"]]+=max(r["bonus"],0)
    tb=sum(cb.values()) or 1
    print(names[ch],"n",len(R),"repaid$ p10/50/90",np.percentile(rep,[10,50,90]).round(1),"sum bonus$",round(bon.sum()),"badDebt$",round(sum(r["bd"] for r in R)),
      "liquidators",len(c),"top1/top3/top5 count share",[round(sum(n for _,n in c.most_common(k))/len(R),2) for k in (1,3,5)],
      "top1/top3 bonus share",[round(sum(v for _,v in cb.most_common(k))/tb,2) for k in (1,3)])
    small=[r for r in R if r["rep"]<500]
    if small:
        cs=collections.Counter(r["liq"] for r in small)
        print("   <$500 liqs",len(small),"bonus sum$",round(sum(r["bonus"] for r in small),1),"distinct liquidators",len(cs),"top3 share",round(sum(n for _,n in cs.most_common(3))/len(small),2))