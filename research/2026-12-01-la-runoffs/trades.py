import json,urllib.request,datetime,collections,sys
H={'User-Agent':'Mozilla/5.0'}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60))
def trades(cond,maxpages=10):
    out=[];cur=None
    for _ in range(maxpages):
        u=f"https://data-api.polymarket.com/v2/trades?condition={cond}&limit=500"+(f"&cursor={cur}" if cur else '')
        b=get(u); rows=b.get('data') or b.get('trades') or (b if isinstance(b,list) else [])
        out+=rows; cur=(b.get('pagination') or {}).get('next_cursor') if isinstance(b,dict) else None
        if not cur or not rows: break
    return out
for slug,names in [(a.split(':')[0],a.split(':')[1].split('|')) for a in sys.argv[1:]]:
    e=json.load(open(f'ev_{slug}.json'))[0]
    for m in e['markets']:
        if m.get('closed') or m['groupItemTitle'] not in names: continue
        tr=trades(m['conditionId'])
        if tr and len(sys.argv)<3: print('sample keys',list(tr[0].keys()))
        byday=collections.defaultdict(list)
        for t in tr:
            ts=t.get('timestamp') or t.get('match_time')
            ts=int(ts) if str(ts).isdigit() else int(datetime.datetime.fromisoformat(str(ts).replace('Z','+00:00')).timestamp())
            d=datetime.datetime.fromtimestamp(ts).strftime('%m-%d')
            yes = str(t.get('outcome','')).lower()=='yes' or t.get('outcomeIndex')==0
            p=float(t['price']) if yes else 1-float(t['price'])
            byday[d].append((p,float(t['size'])))
        print('==',slug,m['groupItemTitle'],'trades',len(tr))
        for d in sorted(byday)[-12:]:
            v=byday[d]; vw=sum(p*s for p,s in v)/sum(s for p,s in v)
            print('  ',d,'n',len(v),'YES-eq vwap %.3f min %.3f max %.3f sh %.0f'%(vw,min(p for p,s in v),max(p for p,s in v),sum(s for p,s in v)))
