import httpx, json, time
c=httpx.Client(timeout=30)
mk=[]
for p in [1,2]:
    mk+=c.get("https://api.coingecko.com/api/v3/coins/markets",params=dict(vs_currency="usd",order="market_cap_desc",per_page=100,page=p)).json()
    time.sleep(3)
json.dump(mk,open("cg_top200.json","w"))
res=[]
for m in mk[:130]:
    for a in range(4):
        r=c.get(f"https://api.coingecko.com/api/v3/coins/{m['id']}/market_chart",params=dict(vs_currency="usd",days="365",interval="daily"))
        if r.status_code==200: break
        time.sleep(20)
    try: first=r.json()['prices'][0][0]
    except Exception: first=None
    res.append((m['market_cap_rank'],m['id'],m['symbol'],m['market_cap'],time.strftime('%Y-%m-%d',time.gmtime(first/1000)) if first else None))
    print(res[-1],flush=True)
    time.sleep(2.2)
json.dump(res,open("cg_first_dates.json","w"))
