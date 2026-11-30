import httpx, json, asyncio, sys, datetime as dt, os
M=json.load(open("closed_5k.json"))
def p(t):
    try: return dt.datetime.fromisoformat(t.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc)
    except: return None
sel=[]
EMP=set(json.load(open("empty_ids.json")))
for m in M:
    if m.get("series"): continue
    try:
        oc=json.loads(m["outcomes"]); op=[float(x) for x in json.loads(m["outcomePrices"])]; tok=json.loads(m["clobTokenIds"])
    except Exception: continue
    if oc!=["Yes","No"] or sorted(op)!=[0.0,1.0]: continue
    a,b=p(m["createdAt"] or ""),p(m["closedTime"] or m["endDate"] or "")
    if not a or not b or (b-a).days<10: continue
    if m["id"] in EMP: sel.append((m["id"],tok[0]))
print(len(sel),file=sys.stderr)
out_path="hist2.jsonl"
done=set()
if os.path.exists(out_path):
    for l in open(out_path): done.add(json.loads(l)["id"])
async def one(c,sem,mid,tok,f):
    async with sem:
        for t in range(3):
            try:
                r=await c.get("https://clob.polymarket.com/prices-history",params=dict(market=tok,interval="all",fidelity=720),timeout=30)
                h=r.json().get("history",[]); break
            except Exception: h=None; await asyncio.sleep(1+t)
        if h is None: return
        f.write(json.dumps({"id":mid,"h":[[x["t"],x["p"]] for x in h]})+"\n")
async def main():
    sem=asyncio.Semaphore(24)
    with open(out_path,"a") as f:
        async with httpx.AsyncClient(http2=False) as c:
            todo=[s for s in sel if s[0] not in done]
            for i in range(0,len(todo),500):
                await asyncio.gather(*[one(c,sem,m,t,f) for m,t in todo[i:i+500]]); f.flush()
                print(i,file=sys.stderr)
asyncio.run(main())
