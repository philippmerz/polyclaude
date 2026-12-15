
"""Hyperliquid public info API: perp universe, hourly funding history and 1h candles for the most liquid perps."""
import json, urllib.request, time, numpy as np, concurrent.futures as cf
U="https://api.hyperliquid.xyz/info"
def q(body):
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(U,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"}),timeout=60))
        except Exception as e:
            time.sleep(3*(k+1)**2)
    print("giving up",body,flush=True); return []
meta,ctx=q({"type":"metaAndAssetCtxs"})
coins=[(a['name'],float(c['dayNtlVlm']),float(c['openInterest'])*float(c['markPx']),float(c['funding'])) for a,c in zip(meta['universe'],ctx) if not a.get('isDelisted')]
coins.sort(key=lambda x:-x[1])
top=coins[:60]
print('n perps',len(coins),'top5',[(c[0],round(c[1]/1e6),round(c[3]*24*365*100,1)) for c in top[:5]])
spot=q({"type":"spotMeta"})
print('spot tokens sample',[t['name'] for t in spot['tokens']][:40])
start=int((time.time()-270*86400)*1000)
def fund(c):
    out=[]; s=start
    while True:
        d=q({"type":"fundingHistory","coin":c,"startTime":s})
        if not d: break
        out+=d; s=d[-1]['time']+1
        if len(d)<500: break
        time.sleep(0.6)
    return c,[[x['time']//1000,float(x['fundingRate']),float(x.get('premium',0))] for x in out]
def cand(c):
    out=[]; s=start
    while True:
        d=q({"type":"candleSnapshot","req":{"coin":c,"interval":"1h","startTime":s,"endTime":int(time.time()*1000)}})
        if not d: break
        out+=d; s=d[-1]['t']+1
        if len(d)<5000: break
    return c,[[x['t']//1000,float(x['c']),float(x['v'])] for x in out]
F={};C={}
with cf.ThreadPoolExecutor(2) as ex:
    for c,v in ex.map(fund,[t[0] for t in top]): F[c]=v
    for c,v in ex.map(cand,[t[0] for t in top]): C[c]=v
json.dump({'top':top,'F':F,'C':C,'spot':[t['name'] for t in spot['tokens']]},open('data_local/hl.json','w'))
print('fetched',len(F),sum(len(v) for v in F.values()),sum(len(v) for v in C.values()))
