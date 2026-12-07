import httpx, json, time, math, statistics, collections, sys
c=httpx.Client(timeout=60)
H="https://api.hyperliquid.xyz/info"
def post(j):
    for a in range(6):
        r=c.post(H,json=j)
        if r.status_code==200: return r.json()
        time.sleep(3*(a+1))
    return []
ev=json.load(open('unlock_events.json'))
DAY=86400
def candles(coin):
    r=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1d","startTime":1730419200000,"endTime":int(time.time()*1000)}})
    return {int(x['t'])//1000//DAY*DAY: float(x['c']) for x in r}
btc=candles('BTC')
rows=[]
cache={}
MIN=float(sys.argv[1]) if len(sys.argv)>1 else 0.02
for slug,v in ev.items():
    big=[e for e in v['events'] if e['prev']>0 and e['n']/e['prev']>=MIN and e['ts']<time.time()-4*DAY]
    if not big: continue
    coin=v['hl']
    if coin not in cache: cache[coin]=candles(coin); time.sleep(0.4)
    px=cache[coin]
    for e in big:
        d=e['ts']//DAY*DAY; a=d-30*DAY; b=d+3*DAY
        if a not in px or b not in px or a not in btc or b not in btc: continue
        fr=post({"type":"fundingHistory","coin":coin,"startTime":a*1000,"endTime":b*1000}); time.sleep(0.3)
        fsum=sum(float(x['fundingRate']) for x in fr) if fr else 0.0   # short receives +fsum
        ex=(px[b]/px[a]-1)-(btc[b]/btc[a]-1)
        short_net=-ex+fsum-0.001
        # also post window T+3 -> T+30
        b2=d+30*DAY
        post_ex=(px[b2]/px[b]-1)-(btc[b2]/btc[b]-1) if b2 in px and b2 in btc else None
        rows.append(dict(slug=slug,coin=coin,date=time.strftime('%Y-%m-%d',time.gmtime(d)),pct=e['n']/e['prev'],cat=e['cat'],ex=ex,f=fsum,net=short_net,post=post_ex))
        print(rows[-1],flush=True)
json.dump(rows,open(f'study_rows_{MIN}.json','w'))
def summ(rs,lab):
    if len(rs)<3: print(lab,'n',len(rs)); return
    n=[r['net'] for r in rs]; m=statistics.mean(n); s=statistics.pstdev(n)
    wk=collections.defaultdict(list)
    for r in rs: wk[r['date'][:7]].append(r['net'])
    wm=[statistics.mean(x) for x in wk.values()]
    tw=statistics.mean(wm)/(statistics.pstdev(wm)/math.sqrt(len(wm))) if len(wm)>2 and statistics.pstdev(wm)>0 else 0
    po=[r['post'] for r in rs if r['post'] is not None]
    print(f"{lab:28s} n={len(rs):3d} short-net mean {m*100:6.2f}% med {statistics.median(n)*100:6.2f}% t={m/(s/math.sqrt(len(n))):5.2f} t_month={tw:5.2f} | excess {statistics.mean(r['ex'] for r in rs)*100:6.2f}% funding {statistics.mean(r['f'] for r in rs)*100:5.2f}% | post T+3..30 excess {statistics.mean(po)*100 if po else float('nan'):6.2f}%")
summ(rows,'ALL')
summ([r for r in rows if r['date']<'2026'],'2025')
summ([r for r in rows if r['date']>='2026'],'2026')
summ([r for r in rows if r['cat'] in ('insiders','privateSale')],'insiders/private')
summ([r for r in rows if r['cat'] not in ('insiders','privateSale')],'other')
summ([r for r in rows if r['pct']>=0.05],'>=5%')
