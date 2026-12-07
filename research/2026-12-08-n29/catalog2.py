import sys, json, httpx
sys.path.insert(0, '/workspace/polyclaude-live/scripts')
import pm_net; pm_net.install()
c = httpx.Client(timeout=30)
out={}
cur=None
for p in range(400):
    params=dict(closed='false', limit=100, end_date_min='2026-12-08T00:00:00Z', end_date_max='2027-01-10T00:00:00Z')
    if cur: params['after_cursor']=cur
    r=c.get('https://gamma-api.polymarket.com/events/keyset', params=params)
    j=r.json()
    if p==0: print(type(j), list(j)[:5] if isinstance(j,dict) else '')
    ev=j.get('events',[]) if isinstance(j,dict) else j
    for e in ev:
        out[e['slug']]=dict(title=e.get('title'), end=e.get('endDate'), vol=float(e.get('volume') or 0), liq=float(e.get('liquidity') or 0), n=len(e.get('markets',[]) or []), tags=[t.get('slug') for t in (e.get('tags') or [])], created=e.get('createdAt'))
    cur=j.get('next_cursor') if isinstance(j,dict) else None
    if not cur or not ev: break
json.dump(out, open('/workspace/polyclaude-live/research/2026-12-08-n29/catalog.json','w'))
print(len(out), p)
