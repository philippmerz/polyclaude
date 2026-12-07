import sys, json, httpx
sys.path.insert(0, '/workspace/polyclaude-live/scripts')
import pm_net; pm_net.install()
c = httpx.Client(timeout=30)
out = {}
for tag in ['mention-markets','mentions','earnings-calls']:
    off=0
    while True:
        r = c.get('https://gamma-api.polymarket.com/events', params=dict(tag_slug=tag, closed='false', active='true', limit=100, offset=off))
        if r.status_code!=200: break
        ev = r.json()
        if not ev: break
        for e in ev: out[e['slug']] = e
        off+=100
        if len(ev)<100: break
# also keyword search
for q in ['say','mention']:
    off=0
    while off<2000:
        r = c.get('https://gamma-api.polymarket.com/events', params=dict(closed='false', active='true', limit=100, offset=off, order='endDate', ascending='true', end_date_min='2026-12-07T00:00:00Z', end_date_max='2027-01-15T00:00:00Z'))
        ev=r.json()
        if not ev: break
        for e in ev:
            t=e.get('title','').lower()
            if ' say ' in t or 'mention' in t or 'said' in t: out[e['slug']]=e
        off+=100
    break
json.dump(out, open('mention_events_raw.json','w'))
for s,e in sorted(out.items(), key=lambda kv: kv[1].get('endDate','')):
    ms = e.get('markets',[])
    print(e.get('endDate','')[:16], s, len(ms), 'vol', int(float(e.get('volume',0) or 0)))
