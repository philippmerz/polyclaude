import httpx,json
c=httpx.Client(timeout=60); out=[]
for off in range(0,2100,100):
    r=c.get("https://gamma-api.polymarket.com/events",params=dict(tag_slug="crypto",closed="false",end_date_min="2027-01-06T00:00:00Z",end_date_max="2027-12-31T23:59:59Z",limit=100,offset=off,order="endDate",ascending="true")).json()
    if not isinstance(r,list) or not r: break
    out+=r
json.dump(out,open('long_events.json','w'))
print(len(out))
for e in out: print((e.get('endDate') or '')[:10], round(float(e.get('volume') or 0)), len(e.get('markets',[])), e['title'][:95])
