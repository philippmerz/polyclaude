import requests,json,sys
G="https://gamma-api.polymarket.com"; C="https://clob.polymarket.com"
for slug in sys.argv[1:]:
    e=requests.get(G+"/events",params={"slug":slug},timeout=20).json()[0]
    print("==",slug,"vol24",round(e.get('volume24hr') or 0),"liq",round(e.get('liquidity') or 0))
    for m in e['markets']:
        if m.get('closed'): continue
        tok=json.loads(m['clobTokenIds'])[0]
        b=requests.get(C+"/book",params={"token_id":tok},timeout=20).json()
        bids=sorted([(float(x['price']),float(x['size'])) for x in b.get('bids',[])],reverse=True)[:3]
        asks=sorted([(float(x['price']),float(x['size'])) for x in b.get('asks',[])])[:3]
        print(f"  {(m.get('groupItemTitle') or m['question'])[:40]:40} bid {bids[:2]} ask {asks[:2]} feesEnabled={m.get('feesEnabled')} negRisk={m.get('negRisk')}")
