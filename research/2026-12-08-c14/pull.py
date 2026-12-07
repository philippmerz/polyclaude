import httpx,json,time
c=httpx.Client(timeout=60); H="https://api.hyperliquid.xyz/info"; now=int(time.time()*1000)
def post(j):
    for a in range(6):
        r=c.post(H,json=j)
        if r.status_code==200: return r.json()
        time.sleep(3)
out={}
for coin in ['xyz:BRENTOIL','xyz:CL','xyz:SKHX','xyz:MU','io:SKHX','xyz:GOLD','xyz:NVDA','xyz:SP500']:
    f=[]; st=now-120*86400000
    while st<now:
        r=post({"type":"fundingHistory","coin":coin,"startTime":st})
        if not r: break
        f+=r; st=r[-1]['time']+1
        if len(r)<500: break
        time.sleep(0.3)
    cs=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":now-120*86400000,"endTime":now}})
    out[coin]=dict(f=[(x['time'],float(x['fundingRate']),float(x.get('premium',0))) for x in f],c=[(x['t'],float(x['o']),float(x['c'])) for x in cs])
    print(coin,len(f),len(cs),flush=True)
json.dump(out,open('hip3_hist.json','w'))
