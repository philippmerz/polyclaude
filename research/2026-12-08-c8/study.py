import httpx, json, time, math, statistics, collections
c=httpx.Client(timeout=60); H="https://api.hyperliquid.xyz/info"
def post(j):
    for a in range(6):
        r=c.post(H,json=j)
        if r.status_code==200: return r.json()
        time.sleep(3*(a+1))
    return []
DAY=86400
uni=post({"type":"meta"})['universe']
btc={int(x['t'])//1000//DAY*DAY: float(x['c']) for x in post({"type":"candleSnapshot","req":{"coin":"BTC","interval":"1d","startTime":1704067200000,"endTime":int(time.time()*1000)}})}
rows=[]
for u in uni:
    coin=u['name']
    cs=post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1d","startTime":1704067200000,"endTime":int(time.time()*1000)}}); time.sleep(0.35)
    if not cs: continue
    px={int(x['t'])//1000//DAY*DAY: (float(x['o']),float(x['c'])) for x in cs}
    d0=min(px)
    if d0<1735689600: continue   # listed before 2025: skip (can't tell if new)
    a=d0+DAY; b=a+30*DAY
    if b not in px or a not in btc or b not in btc: continue
    fr=post({"type":"fundingHistory","coin":coin,"startTime":a*1000,"endTime":b*1000}); time.sleep(0.35)
    f=sum(float(x['fundingRate']) for x in fr) if fr else 0
    ex=(px[b][1]/px[a][1]-1)-(btc[b]/btc[a]-1)
    mx=max(px[t][1] for t in px if a<=t<=b)/px[a][1]-1
    rows.append(dict(coin=coin,list=time.strftime('%Y-%m-%d',time.gmtime(d0)),ex=ex,f=f,net=-ex+f-0.001,maxup=mx,delisted=u.get('isDelisted',False)))
    print(rows[-1],flush=True)
json.dump(rows,open('rows.json','w'))
def summ(rs,lab):
    if len(rs)<3: print(lab,len(rs)); return
    n=[r['net'] for r in rs]; m=statistics.mean(n); s=statistics.pstdev(n)
    g=collections.defaultdict(list)
    for r in rs: g[r['list'][:7]].append(r['net'])
    wm=[statistics.mean(x) for x in g.values()]
    tw=statistics.mean(wm)/(statistics.pstdev(wm)/math.sqrt(len(wm))) if len(wm)>2 else 0
    n.sort()
    print(f"{lab:10s} n={len(rs)} net mean {m*100:.1f}% med {statistics.median(n)*100:.1f}% t={m/(s/math.sqrt(len(n))):.2f} t_month={tw:.2f} worst10% {statistics.mean(n[:max(1,len(n)//10)])*100:.1f}% | ex {statistics.mean(r['ex'] for r in rs)*100:.1f}% fund {statistics.mean(r['f'] for r in rs)*100:.1f}% hit {sum(1 for x in n if x>0)/len(n):.2f}")
summ(rows,'ALL'); summ([r for r in rows if r['list']<'2025-10'],'H1(<Oct25)'); summ([r for r in rows if r['list']>='2025-10'],'H2(>=Oct25)')
