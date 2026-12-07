# C15: same-event touch-by-year-end cross-venue check: HL HIP-4 priceTouch vs Polymarket 2026 ladders
import httpx,json,re
c=httpx.Client(timeout=30); H="https://api.hyperliquid.xyz/info"
om=c.post(H,json={"type":"outcomeMeta"}).json()
hl={}
for o in om['outcomes']:
    d=o.get('description','')
    m=re.search(r'perp:(\w+)\|.*target:([\d.]+)\|time:(\d+)',d)
    if 'priceTouch' in o['name'] and m and m.group(3).startswith('20270101'):
        b=c.post(H,json={"type":"l2Book","coin":f"#{o['outcome']}0"}).json()
        lv=b.get('levels',[[],[]])
        bid=(float(lv[0][0]['px']),float(lv[0][0]['sz'])) if lv[0] else None
        ask=(float(lv[1][0]['px']),float(lv[1][0]['sz'])) if lv[1] else None
        hl[(m.group(1),float(m.group(2)))]=(bid,ask,o['outcome'])
G="https://gamma-api.polymarket.com"
out=[]
for (a,K),(bid,ask,oid) in sorted(hl.items()):
    name={'BTC':'bitcoin','HYPE':'hyperliquid','ETH':'ethereum','SOL':'solana'}.get(a)
    if not name: print('skip',a,K); continue
    rows=[]
    for dirn in ['reach','dip-to']:
        q=f"will-{name}-{dirn}-{int(K) if K==int(K) else K}-by-december-31-2026"
        ms=c.get(G+"/markets",params={"slug":q}).json()
        if not ms:
            ms=[m for m in c.get(G+"/public-search",params={"q":q.replace('-',' ')}).json().get('events',[]) for m in m.get('markets',[]) if m.get('slug','').startswith(q) and not m.get('closed')]
        for m in ms:
            if m.get('closed'): continue
            t=json.loads(m['clobTokenIds'])
            bk=c.get("https://clob.polymarket.com/book",params={"token_id":t[0]}).json()
            bids=sorted(bk.get('bids',[]),key=lambda x:-float(x['price'])); asks=sorted(bk.get('asks',[]),key=lambda x:float(x['price']))
            rows.append((dirn,m['slug'][:60],bids[0] if bids else None,asks[0] if asks else None))
    print(a,K,'HL bid/ask',bid,ask)
    for r in rows: print('   PM',r[0],'bid',r[2],'ask',r[3],r[1])
    out.append(dict(asset=a,K=K,hl_bid=bid,hl_ask=ask,pm=[(r[0],r[1],r[2],r[3]) for r in rows]))
json.dump(out,open('xvenue.json','w'),indent=1)
