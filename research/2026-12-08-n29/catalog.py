import sys, json, httpx
sys.path.insert(0, '/workspace/polyclaude-live/scripts')
import pm_net; pm_net.install()
c = httpx.Client(timeout=30)
out={}
off=0
while off<20000:
    r = c.get('https://gamma-api.polymarket.com/events', params=dict(closed='false', limit=100, offset=off, end_date_min='2026-12-08T00:00:00Z', end_date_max='2027-01-10T00:00:00Z'))
    ev=r.json()
    if isinstance(ev,dict): print(ev); break
    if not ev: break
    for e in ev:
        out[e['slug']]=dict(title=e.get('title'), end=e.get('endDate'), vol=float(e.get('volume') or 0), liq=float(e.get('liquidity') or 0), n=len(e.get('markets',[])), tags=[t.get('slug') for t in e.get('tags',[])], created=e.get('createdAt'))
    off+=100
json.dump(out, open('/workspace/polyclaude-live/research/2026-12-08-n29/catalog.json','w'))
print(len(out))
