import json,sys,collections,random
R=json.load(open("touch_rows.json"))
def run(lo,hi,filt,label,hs=0.01):
    T=[]
    for r in R:
        if not (lo<=r["p"]<hi) or not filt(r): continue
        p=r["p"]; c=(1-p)+.1*min(p,1-p)+hs
        T.append((r,((1-r["yes"])-c)/c))
    if len(T)<30: return
    byev=collections.defaultdict(list)
    for r,x in T: byev[r["ev"]].append(x)
    evs=list(byev); random.seed(0)
    bs=sorted(sum(sum(byev[e]) for e in s)/sum(len(byev[e]) for e in s) for s in ([random.choice(evs) for _ in evs] for _ in range(500)))
    print(f"{label:28} [{lo:.2f},{hi:.2f}) n={len(T):5d} ev={len(evs):4d} PM={sum(r['p'] for r,_ in T)/len(T):.3f} hit={sum(r['yes'] for r,_ in T)/len(T):.3f} NOret/$={sum(x for _,x in T)/len(T):+.3f} CI90=[{bs[25]:+.3f},{bs[475]:+.3f}]")
E=1780272000
F={"all":lambda r:True,"early":lambda r:r["end"]<E,"late":lambda r:r["end"]>=E,"crypto":lambda r:r["crypto"],"noncrypto":lambda r:not r["crypto"],
"monthly":lambda r:not r["weekly"],"weekly":lambda r:r["weekly"],"up":lambda r:not r["down"],"down":lambda r:r["down"],"late-monthly":lambda r:r["end"]>=E and not r["weekly"],"late-noncrypto":lambda r:r["end"]>=E and not r["crypto"]}
for lo,hi in [(0.3,0.5),(0.5,0.9),(0.3,0.9)]:
    for k,f in F.items(): run(lo,hi,f,k)
    print()
print("=== robustness [0.5,0.9)")
for v in (20000,50000,150000): run(0.5,0.9,lambda r,v=v:r["vol"]>=v,f"minvol{v}")
for f in (0.15,0.35,0.55,0.75): run(0.5,0.9,lambda r,f=f:r["f"]==f,f"f={f}")
for t in sorted({r["tick"] for r in R}): run(0.5,0.9,lambda r,t=t:r["tick"]==t,t)
import datetime as dt
for q in ["2025-06","2025-09","2025-12","2026-03","2026-06","2026-09"]:
    a=dt.datetime.fromisoformat(q+"-01").replace(tzinfo=dt.timezone.utc).timestamp(); b=a+92*86400
    run(0.5,0.9,lambda r,a=a,b=b:a<=r["end"]<b,"quarter "+q)
print("=== direction x asset")
for lab,f in [("crypto-up",lambda r:r["crypto"] and not r["down"]),("crypto-down",lambda r:r["crypto"] and r["down"]),("noncrypto-up",lambda r:(not r["crypto"]) and not r["down"]),("noncrypto-down",lambda r:(not r["crypto"]) and r["down"]),
  ("eq-up",lambda r:(not r["crypto"]) and r["tick"] not in ("GC=F","SI=F","CL=F","NG=F") and not r["down"]),("eq-down",lambda r:(not r["crypto"]) and r["tick"] not in ("GC=F","SI=F","CL=F","NG=F") and r["down"])]:
    run(0.5,0.9,f,lab); run(0.3,0.5,f,lab)
