# Long-form cash mergers (DEFM14A): return from the proxy's "latest practicable date" close to the cash-out.
import json,glob,os,re,datetime as dt,collections,numpy as np
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P={}
for f in glob.glob(os.path.join(BASE,"data","proxy_out_s*.json")):
    for e in json.load(open(f)): P.setdefault(e["cik"]+e["date"][:7],e)
D=lambda s: dt.date.fromisoformat(s)
PRE=re.compile(r"announc|speculation|rumou?r|execution of|entry into|prior to the date of the (?:Merger|Transaction)|unaffected|undisturbed|initial (?:proposal|offer)",re.I)
PRAC=re.compile(r"practicable|date of this proxy|prior to (?:the )?(?:date of |printing|mailing|filing)",re.I)
rows=[];drop=collections.Counter()
for e in P.values():
    if e.get("skip"): drop[e["skip"]]+=1; continue
    if e["date"]>"2025-12-31": drop["too_recent"]+=1; continue
    if e.get("cvr"): drop["cvr"]+=1; continue
    q=[x for x in e["quotes"] if PRAC.search(x["ctx"]) and not PRE.search(x["ctx"]) and x["d"]<=e["date"] and (D(e["date"])-D(x["d"])).days<=20 and (not e.get("ann") or x["d"]>e["ann"])]
    if not q: drop["no_entry"]+=1; continue
    ent=max(q,key=lambda x:x["d"]); c=e["cash"]
    if not 0.7<=ent["p"]/c<=1.15: drop["entry/cash range"]+=1; continue
    una=[x for x in e["quotes"] if PRE.search(x["ctx"])]
    unaff=min(una,key=lambda x:x["d"])["p"] if una else None
    if e.get("delist"): st="completed"; ex=c; xd=(D(e["delist"])+dt.timedelta(days=3))
    elif e.get("later_periodic"): st="failed"; ex=(unaff if unaff and unaff<ent["p"] else ent["p"]*0.75); xd=D(ent["d"])+dt.timedelta(days=150)
    else: drop["ambiguous"]+=1; continue
    days=max(5,(xd-D(ent["d"])).days)
    eqv=(e.get("sh_xbrl") or 0)*c/1e6 or None
    rows.append(dict(name=e.get("name2"),date=e["date"],entry=ent["p"],cash=c,spr=c/ent["p"]-1,st=st,exit=ex,days=days,eqv=eqv,e13=e.get("e13"),q=ent["d"][:4]+str((int(ent["d"][5:7])-1)//3)))
rng=np.random.default_rng(3)
def stat(z,cost):
    r=np.array([d["exit"]/(d["entry"]*(1+cost))-1 for d in z]); dd=np.array([d["days"] for d in z]); ex=r-0.04*dd/365
    a=ex.sum()/dd.sum()*365
    cl=collections.defaultdict(list)
    for d,x,t in zip(z,ex,dd): cl[d["q"]].append((x,t))
    ks=list(cl); B=[]
    for _ in range(3000):
        s=[v for i in rng.integers(0,len(ks),len(ks)) for v in cl[ks[i]]]
        B.append(sum(v[0] for v in s)/sum(v[1] for v in s)*365)
    return f"n={len(z)} fail={np.mean([d['st']=='failed' for d in z])*100:.1f}% mean_r={r.mean()*100:+.2f}% med_days={np.median(dd):.0f} ann_excess={a*100:+.2f}% CI90[{np.percentile(B,5)*100:+.2f},{np.percentile(B,95)*100:+.2f}]"
L=["DROPS "+str(dict(drop)),"status "+str(collections.Counter(d['st'] for d in rows))]
for cost in (0.0,0.005,0.01):
    L.append(f"--- cost {cost}")
    L.append("ALL cash mergers: "+stat(rows,cost))
    for nm,fn in [("eqv<300M",lambda d:d["eqv"] and d["eqv"]<300),("eqv>=1B",lambda d:d["eqv"] and d["eqv"]>=1000),("spread>=2%",lambda d:d["spr"]>=0.02),("spread>=5%",lambda d:d["spr"]>=0.05),("spread<2%",lambda d:d["spr"]<0.02),("eqv<300M & spread>=2%",lambda d:d["eqv"] and d["eqv"]<300 and d["spr"]>=0.02),("going-private 13e-3",lambda d:d["e13"])]:
        z=[d for d in rows if fn(d)]
        if len(z)>=5: L.append(f"  {nm}: "+stat(z,cost))
L.append("breaks: "+"; ".join(f"{d['date']} {str(d['name'])[:22]} spr={d['spr']*100:.1f}% r={(d['exit']/d['entry']-1)*100:+.0f}%" for d in rows if d['st']=='failed'))
L.append(f"deals/yr: {len(rows)/16:.1f}; spread>=2%: {sum(d['spr']>=0.02 for d in rows)/16:.1f}/yr; median spread {np.median([d['spr'] for d in rows])*100:.2f}%")
out="\n".join(L); print(out); open(os.path.join(BASE,"results","proxy_stats.txt"),"w").write(out)
