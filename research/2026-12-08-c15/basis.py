# Compare crash-day lows: HL perp (trade 1m candles) vs Binance spot BTCUSDT / futures HYPEUSDT 1m lows
import httpx,time,json
c=httpx.Client(timeout=30)
def hl(coin,s,e):
    out=[];t=s
    while t<e:
        k=c.post("https://api.hyperliquid.xyz/info",json={"type":"candleSnapshot","req":{"coin":coin,"interval":"1m","startTime":t,"endTime":min(e,t+4000*60000)}}).json()
        if not k: break
        out+=k; t=k[-1]['t']+60000
    return {x['t']:float(x['l']) for x in out}
def bn(sym,s,e,fut=False):
    url="https://fapi.binance.com/fapi/v1/klines" if fut else "https://data-api.binance.vision/api/v3/klines"
    out=[];t=s
    while t<e:
        k=c.get(url,params=dict(symbol=sym,interval="1m",startTime=t,endTime=e,limit=1000)).json()
        if not isinstance(k,list) or not k: print('bn err',str(k)[:200]); break
        out+=k; t=k[-1][0]+60000
    return {x[0]:float(x[3]) for x in out}
e=int(time.time()*1000); s=e-5*86400*1000   # HL 1m retains ~5000 bars
res={}
for coin,sym,fut in [("BTC","BTCUSDT",False),("HYPE","HYPEUSDT",True)]:
    a=hl(coin,s,e); b=bn(sym,s,e,fut)
    common=sorted(set(a)&set(b))
    d=[(a[t]-b[t])/b[t] for t in common]
    mins=(min(a.values()),min(b.values()))
    # minute where HL low is below Binance low by most
    worst=sorted(common,key=lambda t:(a[t]-b[t])/b[t])[:5]
    res[coin]=dict(n=len(common),hl_min=mins[0],bn_min=mins[1],
        frac_hl_below=sum(x<0 for x in d)/len(d),
        worst=[(time.strftime('%m-%d %H:%M',time.localtime(t/1000)),a[t],b[t]) for t in worst])
    print(coin,json.dumps(res[coin]))
json.dump(res,open('basis.json','w'),indent=1)
