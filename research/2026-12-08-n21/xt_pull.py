# Pull Trump Truth Social posts from the public PM tracker (xtracker.polymarket.com) — the resolution source.
import requests,json,sys
U='https://xtracker.polymarket.com/api/users/realDonaldTrump/posts'
r=requests.get(U,params={'limit':5},timeout=30).json()
print(list(r.keys()), {k:v for k,v in r['data'][0].items() if k!='content'})
for params in [{'limit':5000},{'limit':1000,'startDate':'2026-10-01T00:00:00Z','endDate':'2026-12-08T00:00:00Z'}]:
    d=requests.get(U,params=params,timeout=60).json()
    print(params, len(d.get('data',[])), d['data'][-1].get('createdAt') if d.get('data') else None, [k for k in d if k!='data'])
