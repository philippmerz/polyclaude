import requests, json, datetime as dt
from concurrent.futures import ThreadPoolExecutor
ms=json.load(open('/tmp/pm_earn_closed.json'))
def ts(s): return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
def go(m):
    try:
        op=json.loads(m['outcomePrices']); y=float(op[0])
        if y not in (0.0,1.0): return None
        E=ts(m['end'])
        h=requests.get('https://clob.polymarket.com/prices-history',params={'market':m['tok'],'startTs':E-72*3600,'endTs':E,'fidelity':60},timeout=20).json().get('history',[])
        def at(t):
            c=[p for p in h if p['t']<=t]; return c[-1]['p'] if c else None
        return {'slug':m['slug'],'y':y,'p24':at(E-24*3600),'p6':at(E-6*3600),'p2':at(E-2*3600),'vol':float(m.get('vol') or 0)}
    except Exception as ex: return None
with ThreadPoolExecutor(16) as ex: res=[r for r in ex.map(go,ms) if r]
json.dump(res,open('bt_hist.json','w'))
print(len(res))
