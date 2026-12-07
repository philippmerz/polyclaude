import json, math, statistics, collections
d=json.load(open('hl_funding_150d.json'))
DAY=86400000
res=collections.defaultdict(list)
for coin,v in d.items():
    if coin in ('BTC','ETH'): pass
    f=v['f']; c=v['c']
    if len(c)<30: continue
    # hourly funding bucketed by day start
    fd=collections.defaultdict(float)
    for t,r in f: fd[t//DAY*DAY]+=r
    days=[x[0] for x in c]; close={x[0]:x[2] for x in c}
    for i in range(7,len(days)-7,7):   # non-overlapping weekly samples
        d0=days[i]
        tr=sum(fd.get(days[j],0) for j in range(i-6,i+1))/7*365*100   # trailing 7d funding APR %
        fwd_px=close[days[i+7]]/close[d0]-1
        fwd_f=-sum(fd.get(days[j],0) for j in range(i+1,i+8))  # long receives -rate
        net=fwd_px+fwd_f-0.0009
        b='<-100' if tr<-100 else '-100..-30' if tr<-30 else '-30..0' if tr<0 else '0..11' if tr<=11.5 else '>11'
        res[b].append((net,fwd_px,fwd_f,coin))
for b in ['<-100','-100..-30','-30..0','0..11','>11']:
    x=res[b]
    if not x: continue
    n=[a[0] for a in x]; m=statistics.mean(n); s=statistics.pstdev(n)
    print(f"{b:10s} n={len(x):4d} coins={len(set(a[3] for a in x)):3d} net mean {m*100:6.2f}% med {statistics.median(n)*100:6.2f}% t={m/(s/math.sqrt(len(n))) if s else 0:5.2f} | px {statistics.mean(a[1] for a in x)*100:6.2f}% fund {statistics.mean(a[2] for a in x)*100:5.2f}%")
# market-adjusted (subtract BTC weekly return same date)
print("--- BTC-beta-1 adjusted (net - BTC fwd 7d px) ---")
b=d['BTC']['c']; bc={x[0]:x[2] for x in b}; bd=[x[0] for x in b]
res2=collections.defaultdict(list)
for coin,v in d.items():
    f=v['f']; c=v['c']
    if len(c)<30 or coin=='BTC': continue
    fd=collections.defaultdict(float)
    for t,r in f: fd[t//DAY*DAY]+=r
    days=[x[0] for x in c]; close={x[0]:x[2] for x in c}
    for i in range(7,len(days)-7,7):
        d0=days[i]; d7=days[i+7]
        if d0 not in bc or d7 not in bc: continue
        tr=sum(fd.get(days[j],0) for j in range(i-6,i+1))/7*365*100
        net=close[d7]/close[d0]-1-sum(fd.get(days[j],0) for j in range(i+1,i+8))-0.0009-(bc[d7]/bc[d0]-1)
        b_='<-30' if tr<-30 else '-30..0' if tr<0 else '0..11' if tr<=11.5 else '>11'
        res2[b_].append((net,d0))
for k in ['<-30','-30..0','0..11','>11']:
    n=[a[0] for a in res2[k]]; m=statistics.mean(n); s=statistics.pstdev(n)
    wk=collections.defaultdict(list)
    for a in res2[k]: wk[a[1]].append(a[0])
    wm=[statistics.mean(v) for v in wk.values()]; 
    tw=statistics.mean(wm)/(statistics.pstdev(wm)/math.sqrt(len(wm))) if len(wm)>2 else 0
    print(f"{k:8s} n={len(n)} mean {m*100:.2f}% t_naive={m/(s/math.sqrt(len(n))):.2f} weeks={len(wm)} t_weekclustered={tw:.2f}")
