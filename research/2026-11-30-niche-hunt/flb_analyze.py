import json, sys, random, collections, math, datetime as dt
rows=json.load(open("flb_rows.json"))
B=[(0,.02),(.02,.05),(.05,.10),(.10,.20),(.20,.35),(.35,.50),(.50,.65),(.65,.80),(.80,.90),(.90,.95),(.95,.98),(.98,1.001)]
SPLIT=dt.datetime(2026,6,1,tzinfo=dt.timezone.utc).timestamp()
def filt(r,args):
    for a in args:
        k,v=a.split("=")
        if k=="k" and r["k"]!=float(v): return False
        if k=="cat" and r["cat"]!=v: return False
        if k=="notcat" and r["cat"]==v: return False
        if k=="dl" and r["dl"]!=(v=="1"): return False
        if k=="neg" and r["neg"]!=(v=="1"): return False
        if k=="period" and ((r["end"]<SPLIT)!=(v=="early")): return False
        if k=="minvol" and r["vol"]<float(v): return False
    return True
import os
FEE=(lambda r: float(os.environ["FEE"])) if os.environ.get("FEE") else (lambda r: r["fee"])
args=sys.argv[1:]
S=[r for r in rows if filt(r,args)]
print("N",len(S),"events",len({r['ev'] for r in S}),args)
print(f"{'bucket':>11} {'N':>5} {'ev':>5} {'mean_p':>7} {'yes%':>6} {'p-yes(pp)':>9} {'ci90':>15} {'NOnet/$':>8} {'YESnet/$':>8}")
random.seed(1)
for lo,hi in B:
    R=[r for r in S if lo<=r["p"]<hi]
    if len(R)<15: continue
    byev=collections.defaultdict(list)
    for r in R: byev[r["ev"]].append(r)
    evs=list(byev)
    def stat(sample):
        n=sum(len(byev[e]) for e in sample)
        return sum(r["p"]-r["yes"] for e in sample for r in byev[e])/n
    d=stat(evs)
    bs=sorted(stat([random.choice(evs) for _ in evs]) for _ in range(400))
    mp=sum(r["p"] for r in R)/len(R); yr=sum(r["yes"] for r in R)/len(R)
    # net per $ for buying NO at (1-p)+fee+0.005 half-spread
    cno=[(1-r["p"])+FEE(r)*min(r["p"],1-r["p"])+0.005 for r in R]
    no_ret=sum(((1-r["yes"])-c)/c for r,c in zip(R,cno))/len(R)
    cy=[r["p"]+FEE(r)*min(r["p"],1-r["p"])+0.005 for r in R]
    y_ret=sum((r["yes"]-c)/c for r,c in zip(R,cy))/len(R)
    print(f"{lo:.2f}-{hi:.2f} {len(R):5d} {len(evs):5d} {mp:7.3f} {yr*100:6.1f} {d*100:9.2f} [{bs[20]*100:6.2f},{bs[380]*100:6.2f}] {no_ret:8.3f} {y_ret:8.3f}")
