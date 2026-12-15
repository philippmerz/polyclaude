"""Fetch ALL markets (no volume filter) of closed events with a given tag, end in [a,b].
Avoids the final-volume look-ahead of the copytrade universe. Usage: data_fetch_events.py <tag_slug> <out.json> [start] [end]"""
import sys, os, json
sys.path.insert(0,'/workspace/polyclaude-live/research/2026-12-15-algo/copytrade')
from common import GAMMA, get_json, RateLimiter
from fetch_markets import ts, iso, parse
from datetime import datetime, timezone
lim=RateLimiter(10)
tag=sys.argv[1]; out=sys.argv[2]
a=datetime.fromisoformat(sys.argv[3] if len(sys.argv)>3 else '2026-08-01').replace(tzinfo=timezone.utc).timestamp()
b=datetime.fromisoformat(sys.argv[4] if len(sys.argv)>4 else '2026-12-14').replace(tzinfo=timezone.utc).timestamp()
evs=[]; t=a
while t<b:
    off=0; u=min(t+3*86400,b)
    while True:
        rows=get_json(f'{GAMMA}/events',dict(tag_slug=tag,closed='true',limit=100,offset=off,end_date_min=iso(t),end_date_max=iso(u)),lim)
        evs+=rows; off+=len(rows)
        if len(rows)<100: break
    t=u
print('events',len(evs),file=sys.stderr)
mk=[];seen=set()
for e in evs:
    for m in e.get('markets') or []:
        m.setdefault('events',[{'slug':e.get('slug'),'ticker':e.get('ticker')}])
        p=parse(m)
        if p and p['cid'] not in seen:
            seen.add(p['cid']); p['ev_end']=ts(e.get('endDate')); p['ev_title']=e.get('title'); mk.append(p)
json.dump(mk,open(out,'w')); print('markets',len(mk))
