
import json, urllib.request, datetime as dt
H={"User-Agent":"Mozilla/5.0"}
U=json.load(open('data_local/universe.json'))
def ts(s): return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
import random; random.seed(1)
pick=[u for u in U if u['end'].startswith('2025-07')][:1]+[u for u in U if u['end'].startswith('2025-11')][:1]+[u for u in U if u['end'].startswith('2026-11')][:1]
for u in pick:
    e=ts(u['end'])
    for fid in (1,5,60):
        url=f"https://clob.polymarket.com/prices-history?market={u['tok']}&startTs={e-3*86400}&endTs={e}&fidelity={fid}"
        try:
            h=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=30))['history']
            print(u['end'],u['asset'],u['kind'],fid,len(h),h[:2],h[-1:] if h else '')
        except Exception as ex: print(u['end'],fid,ex)
