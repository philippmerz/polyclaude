
"""Fetch 3h-bucket (12h for old markets) YES price history over the last 72h of each daily crypto market.
Source: data-api v2 /prices-history. Output: data_local/pm_hist.jsonl  (not committed)."""
import json, urllib.request, datetime as dt, concurrent.futures as cf, os, sys, time
H={"User-Agent":"Mozilla/5.0"}
D='data_local/'
U=json.load(open(sys.argv[1] if len(sys.argv)>1 else D+'universe.json'))
out=sys.argv[2] if len(sys.argv)>2 else D+'pm_hist.jsonl'
bucket=int(sys.argv[3]) if len(sys.argv)>3 else 10800
def ts(s): return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
done=set()
if os.path.exists(out):
    for l in open(out): done.add(json.loads(l)['id'])
def one(u):
    e=ts(u['end'])
    url=f"https://data-api.polymarket.com/v2/prices-history?token_id={u['tok']}&start={e-3*86400}&end={e}&bucket_seconds={bucket}"
    for k in range(4):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=30))
            return {'id':u['id'],'h':[[x['timestamp'],x['price']] for x in d['data']]}
        except Exception as ex:
            time.sleep(1.5*(k+1))
    return None
todo=[u for u in U if u['id'] not in done]
print('todo',len(todo),flush=True)
n=0
with open(out,'a') as f, cf.ThreadPoolExecutor(12) as ex:
    for r in ex.map(one,todo):
        n+=1
        if r: f.write(json.dumps(r)+'\n')
        if n%1000==0: print(n,flush=True); f.flush()
print('done',n)
