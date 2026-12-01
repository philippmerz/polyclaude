import json,urllib.request,sys
H={'User-Agent':'Mozilla/5.0'}
want=set(sys.argv[1:])
for line in open('/tmp/events_slim.jsonl'):
    e=json.loads(line)
    if e['slug'] not in want: continue
    print('==',e['slug'],'vol',round(float(e.get('volume') or 0)))
    for m in e['markets']:
        if not m.get('acceptingOrders'): continue
        tok=json.loads(m['clobTokenIds'])[0]
        try: b=json.load(urllib.request.urlopen(urllib.request.Request(f"https://clob.polymarket.com/book?token_id={tok}",headers=H)))
        except Exception as ex: print("  ",m["groupItemTitle"],"book",ex); continue
        a=sorted(b['asks'],key=lambda x:float(x['price']))[:3]; bd=sorted(b['bids'],key=lambda x:-float(x['price']))[:3]
        print(f"  {m['groupItemTitle']:<22} bids {[(x['price'],round(float(x['size']))) for x in bd]} asks {[(x['price'],round(float(x['size']))) for x in a]}")
