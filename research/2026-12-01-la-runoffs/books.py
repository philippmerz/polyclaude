import json,urllib.request,sys
for s in sys.argv[1:]:
    e=json.load(open(f'ev_{s}.json'))[0]
    print('==',e['title'],'vol',round(float(e.get('volume') or 0)))
    for m in e['markets']:
        if m.get('closed'): continue
        toks=json.loads(m['clobTokenIds'])
        try: b=json.load(urllib.request.urlopen(urllib.request.Request(f'https://clob.polymarket.com/book?token_id={toks[0]}',headers={'User-Agent':'Mozilla/5.0'})))
        except Exception: continue
        bids=sorted(b.get('bids',[]),key=lambda x:-float(x['price']))[:3];asks=sorted(b.get('asks',[]),key=lambda x:float(x['price']))[:3]
        print(f"  {m.get('groupItemTitle'):16s} YES bids {[(x['price'],round(float(x['size']))) for x in bids]} asks {[(x['price'],round(float(x['size']))) for x in asks]} vol {round(float(m.get('volume') or 0))} last {m.get('lastTradePrice')}")
