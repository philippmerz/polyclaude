import httpx, json, sys, re
d=[e for e in json.load(open(sys.argv[1])) if isinstance(e,dict)]
pat=sys.argv[2]
c=httpx.Client(timeout=20)
def side(t):
    b=c.get("https://clob.polymarket.com/book",params={"token_id":t}).json()
    bids=sorted([(float(x['price']),float(x['size'])) for x in b.get('bids',[])],reverse=True)[:4]
    asks=sorted([(float(x['price']),float(x['size'])) for x in b.get('asks',[])])[:4]
    return bids,asks
for e in d:
    if e['slug'] not in sys.argv[3:]: continue
    for m in e['markets']:
        if m.get('closed'): continue
        q=m.get('groupItemTitle') or m['question']
        if not re.search(pat,q): continue
        y,n=json.loads(m['clobTokenIds'])
        yb,ya=side(y); nb,na=side(n)
        print(f"{e['title'][:45]:45s} [{q}] id {m['id']}\n   YES bid {yb[:2]} ask {ya[:2]}\n   NO  bid {nb[:2]} ask {na[:4]}")
