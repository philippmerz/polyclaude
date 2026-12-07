import requests,json,datetime as dt,re,sys
G="https://gamma-api.polymarket.com"
now=dt.datetime.now(dt.timezone.utc)
days=int(sys.argv[1]) if len(sys.argv)>1 else 14
base={"active":"true","closed":"false","limit":100,"end_date_min":now.strftime('%Y-%m-%dT%H:%M:%SZ'),"end_date_max":(now+dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')}
evs={};cur=None
for i in range(300):
    p=dict(base)
    if cur: p["after_cursor"]=cur
    r=requests.get(G+"/events/keyset",params=p,timeout=30).json()
    for e in r.get('events',[]): evs[e['slug']]=e
    cur=r.get('next_cursor')
    if not cur or not r.get('events'): break
evs=sorted(evs.values(),key=lambda e:-(e.get('volume24hr') or 0))
json.dump([{k:e.get(k) for k in ['slug','title','endDate','volume24hr','liquidity','negRisk']}|{'n':len(e.get('markets',[]))} for e in evs],open(f'/tmp/pm_evs{days}.json','w'))
print(len(evs))
