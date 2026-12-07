import httpx,json,time,calendar
c=httpx.Client(timeout=30)
rows=json.load(open('books.json'))
sym={'Bitcoin':'BTCUSDT','Ethereum':'ETHUSDT','Solana':'SOLUSDT','XRP':'XRPUSDT','Hyperliquid':'HYPEUSDT','Zcash':'ZECUSDT','Uniswap':'UNIUSDT','Avalanche':'AVAXUSDT','Ethena':'ENAUSDT','Pump.fun':'PUMPUSDT','Dogecoin':'DOGEUSDT','BNB':'BNBUSDT','Chainlink':'LINKUSDT','Sui':'SUIUSDT'}
cache={}
def kl(s,start):
    out=[]; st=start
    while True:
        r=c.get("https://data-api.binance.vision/api/v3/klines",params=dict(symbol=s,interval="1h",startTime=st,limit=1000))
        d=r.json() if r.status_code==200 else []
        if not isinstance(d,list) or not d: break
        out+=d; st=d[-1][0]+3600000
        if len(d)<1000: break
    return out
res=[]
for x in rows:
    cand=(x['done'] and x['yes_ask']<=0.95) or (not x['done'] and (x['e_yes']>=0.04 or x['e_no']>=0.04))
    if not cand: continue
    m=c.get("https://gamma-api.polymarket.com/markets",params={"slug":x['slug']}).json()[0]
    st=m.get('startDate') or m.get('createdAt'); st=calendar.timegm(time.strptime(st[:19],'%Y-%m-%dT%H:%M:%S'))
    s=sym.get(x['asset'])
    src=(m.get('description') or '')
    srcname='Binance' if 'Binance' in src else ('Coinbase' if 'Coinbase' in src else ('Hyperliquid' if 'Hyperliquid' in src else '?'))
    if not s: res.append((x['slug'],'no binance sym',srcname)); continue
    key=(s,st//3600)
    k=kl(s,st*1000)
    hi=max(float(z[2]) for z in k) if k else None; lo=min(float(z[3]) for z in k) if k else None
    done=(hi>=x['K']) if x['up'] else (lo<=x['K'])
    x.update(start=time.strftime('%Y-%m-%d %H:%M',time.gmtime(st)),bn_hi=hi,bn_lo=lo,done2=done,src=srcname)
    res.append(x)
    print(f"{x['asset'][:9]:9s} {'UP ' if x['up'] else 'DIP'} K={x['K']:<8g} start {x['start']} src {srcname:8s} hi {hi} lo {lo} done2={done} | YESask {x['yes_ask']} NOask {x['no_ask']} ({x['no_ask_sz']}) p={x['p']} pband {x['p_lo']},{x['p_hi']}")
json.dump(res,open('recheck.json','w'),indent=1,default=str)
