import json,re,asyncio,httpx,sys,os
M=json.load(open("closed_5k.json"))
TICK={"bitcoin":"BTC-USD","ethereum":"ETH-USD","solana":"SOL-USD","xrp":"XRP-USD","dogecoin":"DOGE-USD","bnb":"BNB-USD","hyperliquid":"HYPE32196-USD","chainlink":"LINK-USD","ethena":"ENA-USD",
"nvidia":"NVDA","tesla":"TSLA","meta":"META","google":"GOOGL","amazon":"AMZN","microsoft":"MSFT","apple":"AAPL","palantir":"PLTR","netflix":"NFLX","opendoor":"OPEN","rocket-lab":"RKLB","airbnb":"ABNB","hood":"HOOD","ewy":"EWY",
"spy":"SPY","sp-500":"^GSPC","xauusd":"GC=F","what-will-gold-gc":"GC=F","gold":"GC=F","xagusd":"SI=F","will-silver-si":"SI=F","silver":"SI=F","crude-oil-cl":"CL=F","wti-crude-oil":"CL=F","ng":"NG=F","natural-gas":"NG=F"}
sel=[]
for m in M:
    s=m.get("series") or ""
    if not re.search(r"hit-price-(monthly|weekly)|hit-month|-hit$|monthly-hit",s): continue
    if "mrbeast" in s or "gas-price" in s: continue
    base=re.sub(r"-hit.*$","",s)
    t=TICK.get(base)
    if not t: continue
    try:
        oc=json.loads(m["outcomes"]); op=[float(x) for x in json.loads(m["outcomePrices"])]; tok=json.loads(m["clobTokenIds"])
    except: continue
    if oc!=["Yes","No"] or sorted(op)!=[0.0,1.0]: continue
    sel.append(dict(id=m["id"],tok=tok[0],tick=t,series=s,q=m["question"],git=m.get("groupItemTitle"),start=m.get("startDate") or m["createdAt"],created=m["createdAt"],end=m["endDate"],closed=m["closedTime"],yes=int(op[0]==1.0),fee=m.get("takerBaseFee") or 0,vol=m.get("volumeNum"),desc=m["desc"][:300]))
print(len(sel),file=sys.stderr)
import os
json.dump(sel,open("touch_markets.json","w"))
async def one(c,sem,m,f):
    async with sem:
        for t in range(3):
            try:
                r=await c.get("https://clob.polymarket.com/prices-history",params=dict(market=m["tok"],interval="all",fidelity=720),timeout=30)
                h=r.json().get("history",[]);break
            except Exception: h=None; await asyncio.sleep(1)
        if h is not None: f.write(json.dumps({"id":m["id"],"h":[[x["t"],x["p"]] for x in h]})+"\n")
async def main():
    sem=asyncio.Semaphore(24)
    with open("touch_hist.jsonl","w") as f:
        async with httpx.AsyncClient() as c:
            for i in range(0,len(sel),500):
                await asyncio.gather(*[one(c,sem,m,f) for m in sel[i:i+500]]); print(i,file=sys.stderr)
asyncio.run(main())
