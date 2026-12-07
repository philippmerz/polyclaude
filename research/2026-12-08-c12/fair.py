import json,re,time,math,httpx,statistics,calendar
from math import log,sqrt,erf
N=lambda x:0.5*(1+erf(x/sqrt(2)))
c=httpx.Client(timeout=60); H="https://api.hyperliquid.xyz/info"
def post(j):
    for a in range(6):
        r=c.post(H,json=j)
        if r.status_code==200: return r.json()
        time.sleep(3)
lad=json.load(open('ladders.json'))
names={'Bitcoin':'BTC','Ethereum':'ETH','Solana':'SOL','XRP':'XRP','Dogecoin':'DOGE','Hyperliquid':'HYPE','BNB':'BNB','Ethena':'ENA','Chainlink':'LINK','Zcash':'ZEC','Pump.fun':'PUMP','Aster':'ASTER','Plasma':'XPL','Uniswap':'UNI','Lighter':'LIT','Monero':'XMR','Kinetiq':'KNTQ','edgeX':'EDGEX','Sui':'SUI','Avalanche':'AVAX','Cap':'CAP','LAB':'LAB','$ANSEM':'ANSEM','$PONS':'PONS','CASHCAT':'CASHCAT','World Liberty Financial':'WLFI'}
meta=post({"type":"meta"})['universe']; hl={u['name'] for u in meta}
mids=post({"type":"allMids"})
Tend=calendar.timegm((2027,1,1,5,0,0)); now=time.time(); T=(Tend-now)/86400/365
gam=httpx.Client(timeout=30)
rows=[]
for L in lad:
    m=re.match(r'What price will (.*) hit in',L['title']); nm=m.group(1) if m else 'Monero'
    coin=names.get(nm)
    for cand in (coin,'k'+(coin or '')):
        if cand in hl: coin=cand; break
    else:
        print('NO HL',nm,coin); continue
    ev=gam.get("https://gamma-api.polymarket.com/events",params={"slug":L['slug']}).json()[0]
    st=calendar.timegm(time.strptime(ev['startDate'][:19],'%Y-%m-%dT%H:%M:%S'))
    if 'December' in L['title']: st=max(st,calendar.timegm((2026,12,1,5,0,0)))
    cs=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1d","startTime":int(st*1000),"endTime":int(now*1000)}})
    if not cs: print('no candles',coin); continue
    hi=max(float(x['h']) for x in cs); lo=min(float(x['l']) for x in cs)
    d=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1d","startTime":int((now-95*86400)*1000),"endTime":int(now*1000)}})
    cl=[float(x['c']) for x in d]; r=[log(cl[i]/cl[i-1]) for i in range(1,len(cl))]
    s30=statistics.pstdev(r[-30:])*sqrt(365); s90=statistics.pstdev(r)*sqrt(365)
    sig=max(s30,s90)*0.85+min(s30,s90)*0.15
    S=float(mids[coin]) * (1000 if coin.startswith('k') else 1)
    if coin.startswith('k'): hi*=1000; lo*=1000
    for q,slug in L['markets']:
        mm=re.search(r'\$([\d,\.]+)',q)
        if not mm: continue
        K=float(mm.group(1).replace(',',''))
        up=('dip' not in q.lower())
        done=(hi>=K) if up else (lo<=K)
        def touch(s):
            b=log(K/S); v=s*sqrt(T)
            if up and b<=0 or (not up and b>=0): return 1.0
            return min(1.0,2*N(-abs(b)/v))
        p=1.0 if done else touch(sig)
        rows.append(dict(asset=nm,coin=coin,q=q,slug=slug,K=K,up=up,S=S,sig=round(sig,3),done=done,p=round(p,4),p_hi=round(1.0 if done else touch(sig*1.3),4),p_lo=round(1.0 if done else touch(sig*0.75),4)))
    time.sleep(0.3)
json.dump(rows,open('fairs.json','w'),indent=1)
print('T_years',round(T,4),'rows',len(rows))
for x in rows: print(f"{x['asset'][:10]:10s} {'UP ' if x['up'] else 'DIP'} K={x['K']:<10g} S={x['S']:<10.4g} sig={x['sig']:.2f} done={int(x['done'])} p={x['p']:.4f} [{x['p_lo']:.4f},{x['p_hi']:.4f}]")
