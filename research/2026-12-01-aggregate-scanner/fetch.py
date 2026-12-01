import json,urllib.request,time,gzip
H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}
def get(u):
    for i in range(5):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=90); b=r.read()
            if r.headers.get('Content-Encoding')=='gzip': b=gzip.decompress(b)
            return json.loads(b)
        except Exception as e: err=e; time.sleep(1+2*i)
    raise err
EK=['id','slug','title','endDate','negRisk','volume','liquidity','tags']
MK=['question','conditionId','slug','endDate','outcomes','clobTokenIds','groupItemTitle','groupItemThreshold','bestBid','bestAsk','lastTradePrice','volume','negRisk','negRiskOther','feeSchedule','feesEnabled','acceptingOrders','closed','orderMinSize','orderPriceMinTickSize','description']
cur=None;n=0;seen=set()
with open('/tmp/events_slim.jsonl','w') as f:
    while True:
        u="https://gamma-api.polymarket.com/events/keyset?active=true&closed=false&limit=200"+(f"&after_cursor={cur}" if cur else '')
        d=get(u); evs=d.get('events') or []
        for e in evs:
            if e['id'] in seen: continue
            seen.add(e['id'])
            s={k:e.get(k) for k in EK}; s['tags']=[t.get('slug') for t in (e.get('tags') or [])]
            s['description']=(e.get('description') or '')[:1500]
            s['markets']=[{k:(m.get(k) if k!='description' else (m.get('description') or '')[:1500]) for k in MK} for m in e.get('markets',[]) if not m.get('closed')]
            f.write(json.dumps(s)+'\n'); n+=1
        cur=d.get('next_cursor')
        if not cur or not evs: break
print('events',n)
