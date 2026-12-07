import httpx,json
c=httpx.Client(timeout=20)
ev=c.get("https://gamma-api.polymarket.com/markets",params={"slug":"over-4-coins-launched-in-2026-end-the-year-in-the-top-100"}).json()[0]
print(ev['question'],ev['endDate'],ev.get('volume'),ev.get('liquidity'))
print(ev['description'][:1500])
toks=json.loads(ev['clobTokenIds']); 
for name,t in zip(json.loads(ev['outcomes']),toks):
    b=c.get("https://clob.polymarket.com/book",params={"token_id":t}).json()
    print(name,'asks',sorted([(float(a['price']),float(a['size'])) for a in b['asks']])[:6],'bids',sorted([(float(a['price']),float(a['size'])) for a in b['bids']],reverse=True)[:4])
