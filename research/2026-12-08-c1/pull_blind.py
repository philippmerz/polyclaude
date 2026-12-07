import httpx, json, sys
# price-blind pull: store full JSON to a raw file (not printed); print only identity fields
G="https://gamma-api.polymarket.com"
out=[]
for tag in ["crypto"]:
    off=0
    while True:
        r=httpx.get(f"{G}/events",params=dict(tag_slug=tag,closed="false",active="true",limit=100,offset=off,end_date_max="2027-01-05T00:00:00Z",end_date_min="2026-12-08T00:00:00Z"),timeout=30)
        ev=r.json()
        if isinstance(ev,dict): print("ERR",off,str(ev)[:200]); break
        if not ev: break
        out+=ev; off+=100
        if off>3000: break
json.dump(out,open("raw_events.json","w"))
rows=[]
for e in out:
    t=e.get("title","")
    if any(k in t.lower() for k in ["up or down","price of","above","between","hit","what price","dip","reach"]) : continue
    v=float(e.get("volume") or 0); l=float(e.get("liquidity") or 0)
    rows.append((l,v,e["endDate"][:10],t,e["slug"],len(e.get("markets",[]))))
rows.sort(reverse=True)
for l,v,d,t,s,n in rows[:120]:
    print(f"{l:9.0f} {v:10.0f} {d} n={n:2d} {t} | {s}")
print(len(out),"events total")
