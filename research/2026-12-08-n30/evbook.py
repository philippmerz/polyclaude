import sys,httpx,json
sys.path.insert(0,'/workspace/polyclaude-live/scripts'); import pm_net; pm_net.install()
c=httpx.Client(timeout=30)
def lvl(b,side,n=3):
    xs=b.get(side,[]); xs=sorted(xs,key=lambda x:float(x['price']),reverse=(side=='bids'))
    return [(float(x['price']),round(float(x['size']))) for x in xs[:n]]
for slug in sys.argv[1:]:
    e=c.get('https://gamma-api.polymarket.com/events',params={'slug':slug}).json()[0]
    print('==',slug,'vol',int(float(e.get('volume') or 0)))
    for m in e['markets']:
        if m.get('closed'): continue
        toks=json.loads(m['clobTokenIds'])
        b=c.get('https://clob.polymarket.com/book',params={'token_id':toks[0]}).json()
        print(f"  {(m.get('groupItemTitle') or m['question'])[:40]:40s} YES bid {lvl(b,'bids')} ask {lvl(b,'asks')}")
