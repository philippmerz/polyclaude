import json,sys,collections,random,math
R=json.load(open("touch_rows.json"))
flt=sys.argv[1:] 
def ok(r):
    for a in flt:
        k,v=a.split("=")
        if k=="crypto" and r["crypto"]!=(v=="1"): return False
        if k=="weekly" and r["weekly"]!=(v=="1"): return False
        if k=="down" and r["down"]!=(v=="1"): return False
        if k=="period" and ((r["end"]<1780272000)!=(v=="early")): return False  # 2026-06-01
        if k=="minvol" and r["vol"]<float(v): return False
    return True
R=[r for r in R if ok(r)]
print("N",len(R),"markets",len({r['id'] for r in R}),flt)
def ll(p,y): p=min(max(p,1e-3),1-1e-3); return -(y*math.log(p)+(1-y)*math.log(1-p))
for name,key in [("PM","p"),("model","mod")]:
    print(f"{name:6} brier={sum((r[key]-r['yes'])**2 for r in R)/len(R):.4f} logloss={sum(ll(r[key],r['yes']) for r in R)/len(R):.4f}")
print("PM-price buckets: N meanPM meanModel hit%")
for lo,hi in [(0,.03),(.03,.08),(.08,.15),(.15,.3),(.3,.5),(.5,.7),(.7,.9),(.9,1)]:
    B=[r for r in R if lo<=r["p"]<hi]
    if len(B)<20: continue
    print(f"  {lo:.2f}-{hi:.2f} {len(B):5d} {sum(r['p'] for r in B)/len(B):.3f} {sum(r['mod'] for r in B)/len(B):.3f} {sum(r['yes'] for r in B)/len(B):.3f}")
print("Strategy: trade toward model when |model-PM|>d; cost fee .1*min(p,1-p)+.01 half-spread")
for d in (0.03,0.05,0.08,0.12):
    tr=[]
    for r in R:
        p=r["p"]; fee=.1*min(p,1-p)+.01
        if r["mod"]-p>d:  c=p+fee; tr.append((r,(r["yes"]-c)/c, "Y"))
        elif p-r["mod"]>d: c=(1-p)+fee; tr.append((r,((1-r["yes"])-c)/c,"N"))
    for side in "YN":
        T=[x for x in tr if x[2]==side]
        if len(T)<20: continue
        byev=collections.defaultdict(list)
        for r,x,_ in T: byev[r["ev"]].append(x)
        evs=list(byev); random.seed(0)
        bs=sorted(sum(sum(byev[e]) for e in s)/sum(len(byev[e]) for e in s) for s in ([random.choice(evs) for _ in evs] for _ in range(500)))
        print(f"  d={d:.2f} side={side} n={len(T):5d} ev={len(evs):4d} ret/$={sum(x for _,x,_ in T)/len(T):+.3f} CI90=[{bs[25]:+.3f},{bs[475]:+.3f}] avgPM={sum(r['p'] for r,_,_ in T)/len(T):.3f} avgMod={sum(r['mod'] for r,_,_ in T)/len(T):.3f}")
