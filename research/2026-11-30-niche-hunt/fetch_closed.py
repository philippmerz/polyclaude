import httpx, json, datetime as dt, asyncio, sys
G="https://gamma-api.polymarket.com/markets"
KEEP=["id","question","conditionId","slug","endDate","startDate","createdAt","closedTime","outcomes","outcomePrices","clobTokenIds","volumeNum","negRisk","takerBaseFee","makerBaseFee","umaResolutionStatus","groupItemTitle","acceptingOrders","feesEnabled","feeSchedule"]
async def window(c,a,b,minvol,sem):
    out=[];off=0
    while True:
        async with sem:
            for t in range(4):
                try:
                    r=await c.get(G,params=dict(closed="true",limit=100,offset=off,volume_num_min=minvol,end_date_min=a,end_date_max=b),timeout=30)
                    d=r.json();break
                except Exception as e:
                    await asyncio.sleep(2); d=None
        if not isinstance(d,list): print("err",a,off,str(d)[:100],file=sys.stderr);break
        for m in d:
            row={k:m.get(k) for k in KEEP}
            ev=(m.get("events") or [{}])[0]
            row["ev_slug"]=ev.get("slug");row["ev_title"]=ev.get("title")
            row["series"]=(ev.get("series") or [{}])[0].get("slug") if ev.get("series") else None
            row["desc"]=(m.get("description") or "")[:700]
            out.append(row)
        if len(d)<100: break
        off+=100
        if off>=9900: print("cap",a,file=sys.stderr);break
    return out
async def main():
    minvol=float(sys.argv[1]); start=dt.date.fromisoformat(sys.argv[2]); end=dt.date.fromisoformat(sys.argv[3]); step=int(sys.argv[4])
    sem=asyncio.Semaphore(8); tasks=[]
    async with httpx.AsyncClient() as c:
        d=start
        while d<end:
            e=min(d+dt.timedelta(days=step),end)
            tasks.append(window(c,d.isoformat(),e.isoformat(),minvol,sem)); d=e
        res=await asyncio.gather(*tasks)
    seen=set();allm=[]
    for r in res:
        for m in r:
            if m["id"] in seen: continue
            seen.add(m["id"]);allm.append(m)
    json.dump(allm,open(sys.argv[5],"w"))
    print(len(allm))
asyncio.run(main())
