import requests, json, time, random
B="https://api-v2.pendle.finance/core"
S=requests.Session()
CH={1:"ethereum",42161:"arbitrum",8453:"base",999:"hyperliquid",56:"bsc",146:"sonic",10:"optimism",5000:"mantle",80094:"berachain",9745:"plasma",143:"monad"}
allm=[]
for c in CH:
    j=S.get(f"{B}/v1/markets/all?chainId={c}&isExpired=false",timeout=60).json()
    for m in j.get("markets",[]):
        m["chainId"]=c; allm.append(m)
print("active",len(allm))
import datetime
now=datetime.datetime.utcnow()
sel=[]
tiers=[(0,3e5),(3e5,1e6),(1e6,5e6),(5e6,1e12)]
random.seed(3)
st=[m for m in allm if "stables" in (m.get("categoryIds") or []) and m.get("details",{}).get("liquidity")]
for lo,hi in tiers:
    cand=[m for m in st if lo<=m["details"]["liquidity"]<hi]
    sel+=random.sample(cand,min(6,len(cand)))
res=[]
for m in sel:
    c=m["chainId"]; ua=m["underlyingAsset"].split("-")[1]; inp=(m.get("inputTokens") or [m["underlyingAsset"]])[0].split("-")[1]
    pr=S.get(f"https://coins.llama.fi/prices/current/{CH[c]}:{inp}",timeout=30).json()["coins"]
    if not pr: 
        print("noprice",m["name"],CH[c]); continue
    p=list(pr.values())[0]
    pt=m["pt"].split("-")[1]
    for usd in [130,1300,13000,100000]:
        amt=int(usd/p["price"]*10**p["decimals"])
        try:
            j=S.get(f"{B}/v2/sdk/{c}/convert",params=dict(receiver="0x000000000000000000000000000000000000dEaD",slippage=0.05,tokensIn=inp,amountsIn=str(amt),tokensOut=pt,enableAggregator="true"),timeout=90).json()
            d=j["routes"][0]["data"]
            res.append(dict(name=m["name"],chain=c,liq=m["details"]["liquidity"],implied=m["details"]["impliedApy"],expiry=m["expiry"],usd=usd,impact=d.get("priceImpact"),feeUsd=(d.get("fee") or {}).get("usd"),gas=d.get("gasUsed")))
        except Exception as e:
            res.append(dict(name=m["name"],chain=c,liq=m["details"]["liquidity"],usd=usd,err=str(j)[:150] if 'j' in dir() else str(e)))
        time.sleep(0.6)
json.dump(res,open("data/pendle_impact.json","w"))
for r in res: print(r)
