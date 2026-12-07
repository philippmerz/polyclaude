import requests, json, datetime as dt
from concurrent.futures import ThreadPoolExecutor
ms=json.load(open('/tmp/pm_earn_closed.json'))
def ts(s): return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
def go(m):
    try:
        y=float(json.loads(m['outcomePrices'])[0])
        if y not in (0.0,1.0): return None
        E=ts(m['end'])
        h=requests.get('https://clob.polymarket.com/prices-history',params={'market':m['tok'],'startTs':E-8*86400,'endTs':E,'fidelity':60},timeout=20).json().get('history',[])
        def at(t):
            c=[p for p in h if p['t']<=t]; return c[-1]['p'] if c else None
        return {'slug':m['slug'],'end':m['end'],'y':y,**{f'p{k}':at(E-k*3600) for k in (120,72,48,24)}}
    except Exception: return None
with ThreadPoolExecutor(16) as ex: res=[r for r in ex.map(go,ms) if r]
json.dump(res,open('bt_hist2.json','w')); print(len(res))
