import httpx,json,time,statistics,math,collections
c=httpx.Client(timeout=30); DAY=86400
rows=json.load(open('rows.json'))
def cs(coin):
    for a in range(5):
        r=c.post("https://api.hyperliquid.xyz/info",json={"type":"candleSnapshot","req":{"coin":coin,"interval":"1d","startTime":1704067200000,"endTime":int(time.time()*1000)}})
        if r.status_code==200: return r.json()
        time.sleep(4)
    return []
out=[]
for r in rows:
    k=cs(r['coin']); time.sleep(0.4)
    px={int(x['t'])//1000//DAY*DAY:(float(x['h']),float(x['c'])) for x in k}
    d0=min(px); a=d0+DAY; b=a+30*DAY
    e=px[a][1]; hs=[px[t][0] for t in px if a<t<=b]; cl=px[b][1]
    mx=max(hs)/e-1; raw=cl/e-1
    res={}
    for lev,liq in ((1,0.90),(0.5,1.85),(0.33,2.8)):
        # return on margin: margin = notional/lev
        pnl=-1.0 if mx>=liq else (-raw+r['f']-0.001)*lev
        res[lev]=max(pnl,-1.0)
    out.append(dict(coin=r['coin'],list=r['list'],raw=raw,mx=mx,**{f"m{k}":v for k,v in res.items()}))
json.dump(out,open('liq_rows.json','w'))
for lev in (1,0.5,0.33):
    n=[o[f"m{lev}"] for o in out]; m=statistics.mean(n); s=statistics.pstdev(n)
    g=collections.defaultdict(list)
    for o in out: g[o['list'][:7]].append(o[f"m{lev}"])
    wm=[statistics.mean(x) for x in g.values()]; tw=statistics.mean(wm)/(statistics.pstdev(wm)/math.sqrt(len(wm)))
    liqs=sum(1 for o in out if o[f"m{lev}"]==-1.0)
    h1=[o[f"m{lev}"] for o in out if o['list']<'2025-10']; h2=[o[f"m{lev}"] for o in out if o['list']>='2025-10']
    print(f"lev {lev}: return on margin mean {m*100:.1f}% med {statistics.median(n)*100:.1f}% t={m/(s/math.sqrt(len(n))):.2f} t_month={tw:.2f} liquidations {liqs}/{len(n)} | H1 {statistics.mean(h1)*100:.1f}% (n{len(h1)}) H2 {statistics.mean(h2)*100:.1f}% (n{len(h2)})")
print('raw unhedged 30d mean', statistics.mean(o['raw'] for o in out)*100, 'median', statistics.median(o['raw'] for o in out)*100)
