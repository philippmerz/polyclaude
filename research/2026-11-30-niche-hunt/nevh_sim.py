"""'Nothing ever happens' strategy sim: buy NO on deadline-type ('by/before <date>') one-off markets
when YES in [lo,hi) at endDate-k days. $1 stake per market. Cost = (1-p) + fee*min(p,1-p) + hs.
Reports per-period stats, monthly P&L, event-cluster bootstrap CI of mean return."""
import json,sys,collections,random,datetime as dt
k=float(sys.argv[1]); lo=float(sys.argv[2]); hi=float(sys.argv[3]); minvol=float(sys.argv[4]); hs=float(sys.argv[5]); fee=0.10
R=[r for r in json.load(open("flb_rows.json")) if r["k"]==k and r["dl"] and lo<=r["p"]<hi and r["vol"]>=minvol]
out=[]
for r in R:
    c=(1-r["p"])+fee*min(r["p"],1-r["p"])+hs
    ret=((1-r["yes"])-c)/c
    out.append((r,ret))
def summ(L,label):
    if not L: return
    byev=collections.defaultdict(list)
    for r,x in L: byev[r["ev"]].append(x)
    evs=list(byev); random.seed(0)
    m=sum(x for _,x in L)/len(L)
    bs=sorted(sum(sum(byev[e]) for e in s)/sum(len(byev[e]) for e in s) for s in ([random.choice(evs) for _ in evs] for _ in range(1000)))
    hit=sum(1 for r,_ in L if r["yes"])/len(L)
    print(f"{label:>14} n={len(L):4d} ev={len(evs):4d} meanP={sum(r['p'] for r,_ in L)/len(L):.3f} YES-hit={hit:.3f} ret/$={m:+.3f} CI90=[{bs[50]:+.3f},{bs[950]:+.3f}]")
summ(out,"all")
for per in ["2025H2","2026H1","2026H2"]:
    def p(r):
        d=dt.datetime.utcfromtimestamp(r["end"]); return f"{d.year}H{1 if d.month<=6 else 2}"
    summ([(r,x) for r,x in out if p(r)==per],per)
for c in sorted({r["cat"] for r,_ in out}):
    summ([(r,x) for r,x in out if r["cat"]==c],c)
mon=collections.defaultdict(list)
for r,x in out: mon[dt.datetime.utcfromtimestamp(r["end"]).strftime("%Y-%m")].append(x)
print("monthly mean ret/$ (n):"," ".join(f"{m}:{sum(v)/len(v):+.2f}({len(v)})" for m,v in sorted(mon.items())))
