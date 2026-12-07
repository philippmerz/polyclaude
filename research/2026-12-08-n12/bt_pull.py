# Pull closed PM "beat quarterly earnings" markets (tag earnings) for a base-rate / calibration backtest.
import requests, json, time
out=[]; off=0
while True:
    r=requests.get('https://gamma-api.polymarket.com/events',params={'tag_slug':'earnings','closed':'true','limit':100,'offset':off,'order':'endDate','ascending':'false'}).json()
    if not r: break
    for e in r:
        if 'quarterly-earnings' not in e.get('slug',''): continue
        for m in e.get('markets',[]):
            out.append({'slug':e['slug'],'end':m.get('endDate'),'q':m.get('question'),'outcomePrices':m.get('outcomePrices'),'tok':json.loads(m['clobTokenIds'])[0],'vol':m.get('volume'),'closedTime':m.get('closedTime')})
    off+=100
    if off>=3000: break
json.dump(out,open('/tmp/pm_earn_closed.json','w'))
print(len(out), out[0]['end'] if out else None, out[-1]['end'] if out else None)
