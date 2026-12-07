import httpx, json, time
c=httpx.Client(timeout=30); U="https://api.hyperliquid.xyz/info"
def post(b):
    for a in range(5):
        r=c.post(U,json=b)
        if r.status_code==200: return r.json()
        time.sleep(5*(a+1))
    raise SystemExit(r.text)
m,ctx=post({"type":"metaAndAssetCtxs"})
coins=[(u['name'],float(x['dayNtlVlm'])) for u,x in zip(m['universe'],ctx) if not u.get('isDelisted')]
coins=[n for n,v in sorted(coins,key=lambda t:-t[1])][:90]
now=int(time.time()*1000); start=now-150*86400*1000
out={}
for n in coins:
    f=[]; t=start
    while t<now:
        d=post({"type":"fundingHistory","coin":n,"startTime":t})
        if not d: break
        f+=[(x['time'],float(x['fundingRate'])) for x in d]
        t=d[-1]['time']+1
        if len(d)<500: break
        time.sleep(0.6)
    k=post({"type":"candleSnapshot","req":{"coin":n,"interval":"1d","startTime":start}})
    out[n]={"f":f,"c":[(x['t'],float(x['o']),float(x['c'])) for x in k]}
    print(n,len(f),len(k),flush=True); time.sleep(0.6)
json.dump(out,open("hl_funding_150d.json","w"))
