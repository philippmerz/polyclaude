import json,collections,random
R=json.load(open("audit_rows_nolook.json"))
COM=("GC=F","SI=F","CL=F","NG=F")
def ret(r,fee="old"):
    p=r["p"]; f=.1*min(p,1-p) if fee=="old" else .07*p*(1-p)
    c=(1-p)+f+.01; return ((1-r["yes"])-c)/c
def run(filt,lab,key="week"):
    T=[r for r in R if .5<=r["p"]<.9 and filt(r)]
    if len(T)<15: print(lab,"n",len(T)); return
    cl=collections.defaultdict(list)
    for r in T: cl[int(r["end"]//(7*86400)) if key=="week" else r["ev"]].append(ret(r))
    ks=list(cl); random.seed(1)
    bs=sorted(sum(sum(cl[k]) for k in s)/sum(len(cl[k]) for k in s) for s in ([random.choice(ks) for _ in ks] for _ in range(2000)))
    # cluster-mean (each week equal weight)
    cm=sum(sum(v)/len(v) for v in cl.values())/len(cl)
    print(f"{lab:26} n={len(T):5d} clusters={len(ks):3d} PM={sum(r['p'] for r in T)/len(T):.3f} hit={sum(r['yes'] for r in T)/len(T):.3f} ret={sum(ret(r) for r in T)/len(T):+.3f} wk-eq={cm:+.3f} CI90wk=[{bs[100]:+.3f},{bs[1900]:+.3f}]")
eq=lambda r: (not r["crypto"]) and r["tick"] not in COM
run(lambda r:True,"all")
run(lambda r:True,"all(event-cluster)","ev")
run(lambda r:r["crypto"],"crypto")
run(lambda r:eq(r),"equities")
run(lambda r:eq(r) and r["weekly"],"equities weekly")
run(lambda r:eq(r) and not r["weekly"],"equities monthly")
run(lambda r:eq(r) and r["weekly"] and r["down"],"eq weekly down")
run(lambda r:eq(r) and r["weekly"] and not r["down"],"eq weekly up")
run(lambda r:r["tick"]=="ETH-USD","ETH")
run(lambda r:r["tick"]=="ETH-USD" and r["weekly"],"ETH weekly")
run(lambda r:r["tick"]=="ETH-USD" and r["down"],"ETH down")
run(lambda r:r["crypto"] and r["weekly"] and r["down"],"crypto weekly down")
run(lambda r:r["end"]>=1780272000 and eq(r),"eq late")
run(lambda r:r["end"]>=1780272000 and eq(r) and r["weekly"],"eq weekly late")
run(lambda r:r["end"]>=1788000000,"all since ~Aug26")
run(lambda r:r["end"]>=1788000000 and eq(r),"eq since ~Aug26")
run(lambda r:r["f"]>=0.55 and eq(r) and r["weekly"],"eq weekly late-in-week")
# leave-one-week-out max influence
T=[r for r in R if .5<=r["p"]<.9]
cl=collections.defaultdict(list)
for r in T: cl[int(r["end"]//(7*86400))].append(ret(r))
tot=sum(sum(v) for v in cl.values()); n=sum(len(v) for v in cl.values())
top=sorted(((k,len(v),sum(v)/len(v)) for k,v in cl.items()),key=lambda x:-x[1])[:8]
print("biggest weeks (wk,n,mean):",[(k,n_,round(m,2)) for k,n_,m in top])
print("fraction of weeks with positive mean:",sum(1 for v in cl.values() if sum(v)>0)/len(cl))
