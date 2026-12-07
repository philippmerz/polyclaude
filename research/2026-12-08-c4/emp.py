import json, math, time, urllib.request
def post(b): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",json.dumps(b).encode(),{"Content-Type":"application/json"})))
now=time.time()
def bars(coin):
    out=[];t=int((now-420*86400)*1000)
    while True:
        k=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":t}})
        if not k: break
        out+=k; t=k[-1]['t']+1
        if len(k)<500 or t>now*1000-3600e3: break
    return [(x['t'],float(x['o']),float(x['h']),float(x['l']),float(x['c'])) for x in out]
for coin,levels in [("HYPE",[50,55,65,70,75,80]),("BTC",[40000,45000,55000,60000,65000])]:
    b=bars(coin); S0={"HYPE":58.14,"BTC":47674.64}[coin]
    H=24*24  # 24 days
    print(coin,len(b),"bars",time.strftime('%Y-%m-%d',time.gmtime(b[0][0]/1000)))
    for L in levels:
        m=L/S0; hits=n=0
        for i in range(0,len(b)-H,24):
            s=b[i][4]; w=b[i+1:i+1+H]
            if m>1: hit=max(x[2] for x in w)>=s*m
            else: hit=min(x[3] for x in w)<=s*m
            hits+=hit; n+=1
        print(f"  level {L} ratio {m:.3f}: empirical 24d touch freq {hits/n:.3f} (n={n} overlapping)")
