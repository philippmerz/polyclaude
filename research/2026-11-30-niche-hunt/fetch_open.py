import httpx, json, asyncio, sys
async def main():
    out=[];seen=set()
    async with httpx.AsyncClient() as c:
        for order in ["volume24hr","liquidity","startDate","endDate","volume"]:
          for asc in ["false","true"]:
            off=0
            while off<2000:
                r=await c.get("https://gamma-api.polymarket.com/events",params=dict(closed="false",active="true",limit=100,offset=off,order=order,ascending=asc),timeout=30)
                d=r.json()
                if not isinstance(d,list) or not d: break
                for e in d:
                    if e["id"] in seen: continue
                    seen.add(e["id"]); out.append(e)
                off+=100
    json.dump(out,open("open_events.json","w")); print(len(out))
asyncio.run(main())
