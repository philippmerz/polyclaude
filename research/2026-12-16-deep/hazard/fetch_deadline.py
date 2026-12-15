"""Closed binary markets with end in [2026-06-01, 2026-12-14], vol>=1000, deadline wording. No look-ahead on final volume beyond the $1k floor;
the analysis additionally requires >=$1k traded BEFORE the decision time."""
import sys, json, re
sys.path.insert(0,'/workspace/polyclaude-live/research/2026-12-15-algo/copytrade')
from common import GAMMA, get_json, RateLimiter
from fetch_markets import ts, iso, parse
from datetime import datetime, timezone
lim=RateLimiter(10)
PAT=re.compile(r'\b(by|before)\b\s+(end of\s+)?(january|february|march|april|may|june|july|august|september|october|november|december|\d{4}|the end|q[1-4]|dec|nov|oct|sep|tomorrow|friday|monday|sunday)',re.I)
out=[];seen=set()
def walk(a,b):
    off=0;got=[]
    while True:
        rows=get_json(f'{GAMMA}/markets',dict(closed='true',limit=100,offset=off,end_date_min=iso(a),end_date_max=iso(b),volume_num_min=1000,order='id',ascending='true'),lim)
        got+=rows; off+=len(rows)
        if len(rows)<100: break
        if off>=1900:
            m=(a+b)/2; walk(a,m); walk(m,b); return
    for m in got:
        if not PAT.search(m.get('question') or ''): continue
        p=parse(m)
        if p and p['cid'] not in seen:
            seen.add(p['cid']); p['tags']=[t.get('slug') for t in ((m.get('events') or [{}])[0].get('tags') or [])]; p['created']=ts(m.get('createdAt')); out.append(p)
    print(iso(a),len(got),len(out),file=sys.stderr,flush=True)
t=datetime(2026,6,1,tzinfo=timezone.utc).timestamp(); E=datetime(2026,12,14,tzinfo=timezone.utc).timestamp()
while t<E: walk(t,min(t+5*86400,E)); t+=5*86400
json.dump(out,open('/workspace/polyclaude-live/research/2026-12-16-deep/data/deadline_markets.json','w')); print('markets',len(out))
