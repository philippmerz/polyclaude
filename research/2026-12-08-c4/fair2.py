import json, math, time, urllib.request, statistics
def post(b): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",json.dumps(b).encode(),{"Content-Type":"application/json"})))
N=lambda x: 0.5*(1+math.erf(x/math.sqrt(2)))
f=json.load(open('blind_fair.json')); T=f['T_years']
def touch(S,H,v,mart=True):
    b=math.log(H/S); s=v*math.sqrt(T); mu=-v*v/2 if mart else 0
    if b<0: b=-b; mu=-mu   # down barrier: mirror
    return N((-b+mu*T)/s)+math.exp(2*mu*b/(v*v))*N((-b-mu*T)/s)
print("BTC calibration (Deribit smile vols):")
for H,(v,p0) in f['btc'].items(): print(H,"driftless",p0,"martingale",round(touch(f['S_btc'],float(H),v),4))
now=time.time()
k=post({"type":"candleSnapshot","req":{"coin":"HYPE","interval":"1d","startTime":int((now-200*86400)*1000)}})
c=[float(x['c']) for x in k]; r=[math.log(b/a) for a,b in zip(c,c[1:])]
for n in [30,60,90,180]: print("HYPE daily RV",n,round(statistics.pstdev(r[-n:])*math.sqrt(365),3))
lam=0.94; var=statistics.pvariance(r[:30])
for x in r[30:]: var=lam*var+(1-lam)*x*x
print("EWMA",round(math.sqrt(var*365),3))
k2=post({"type":"candleSnapshot","req":{"coin":"BTC","interval":"1d","startTime":int((now-200*86400)*1000)}})
cb=[float(x['c']) for x in k2]; rb=[math.log(b/a) for a,b in zip(cb,cb[1:])]
for n in [30,90]: print("BTC daily RV",n,round(statistics.pstdev(rb[-n:])*math.sqrt(365),3))
