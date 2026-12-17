# Statistics: returns, break rates, size buckets, filters (Holm), cluster bootstrap by quarter, break-even math, Kelly/ruin.
import sys,json,os,math,datetime as dt,collections,random
import numpy as np
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X=json.load(open(os.path.join(BASE,"data","tender_deals.json")))
D=lambda s: dt.date.fromisoformat(s)
RF=0.04
COST=float(os.environ.get("COST","0.005"))   # round-trip friction on entry (half-spread+commission); exit is the cash-out, no commission
rng=np.random.default_rng(7)
def prep(x,cost=COST,ambig=None):
    if x["status"]=="ambiguous":
        if ambig is None: return None
        x=dict(x); x["exit"]=x["final"] if ambig=="completed" else (x["unaffected"] or x["entry"]*0.75)
        x["exit_d"]=(D(x["date"])+dt.timedelta(days=90)).isoformat()
    days=max(5,(D(x["exit_d"])-D(x["entry_d"])).days)
    r=x["exit"]/(x["entry"]*(1+cost))-1
    return dict(x,days=days,r=r,ex=r-RF*days/365,q=f'{x["entry_d"][:4]}Q{(int(x["entry_d"][5:7])-1)//3+1}',y=x["entry_d"][:4])
def stats(ds):
    if not ds: return None
    r=np.array([d["r"] for d in ds]); days=np.array([d["days"] for d in ds]); ex=np.array([d["ex"] for d in ds])
    return dict(n=len(ds),mean_r=r.mean(),med_r=float(np.median(r)),mean_ex=ex.mean(),med_days=float(np.median(days)),
                ann_capday=r.sum()/days.sum()*365, ann_ex_capday=ex.sum()/days.sum()*365,
                p_loss=float((r<0).mean()),fail=float(np.mean([d["status"]=="failed" for d in ds])),worst=float(r.min()))
def boot(ds,fn,B=4000,key="q"):
    cl=collections.defaultdict(list)
    for d in ds: cl[d[key]].append(d)
    ks=list(cl); out=[]
    for _ in range(B):
        s=[]
        for k in rng.choice(len(ks),len(ks)): s+=cl[ks[k]]
        out.append(fn(s))
    out=np.array(out); return float(np.percentile(out,5)),float(np.percentile(out,95)),float((out<=0).mean())
ann_ex=lambda s: sum(d["ex"] for d in s)/sum(d["days"] for d in s)*365
mean_ex=lambda s: float(np.mean([d["ex"] for d in s]))
def report(name,ds,lines):
    s=stats(ds)
    if not s or s["n"]<5: lines.append(f"{name}: n={len(ds)} (too few)"); return None
    lo,hi,p=boot(ds,ann_ex)
    lines.append(f"{name}: n={s['n']} fail={s['fail']*100:.1f}% p(loss)={s['p_loss']*100:.1f}% mean_r={s['mean_r']*100:+.2f}% med_r={s['med_r']*100:+.2f}% med_days={s['med_days']:.0f} worst={s['worst']*100:+.1f}% | ann(cap-day)={s['ann_capday']*100:+.2f}% | ann EXCESS over 4% = {s['ann_ex_capday']*100:+.2f}% CI90[{lo*100:+.2f},{hi*100:+.2f}] p(<=0)={p:.3f}")
    return p
L=[]
base=[prep(x) for x in X]; base=[d for d in base if d]
neg_all=[d for d in base if d["merger_agmt"] and not d["unsolicited"]]
neg=[d for d in neg_all if not d["cvr"]]
L.append(f"COST={COST} RF={RF}")
L.append("ALL statuses: "+str(collections.Counter(x["status"] for x in X)))
report("ALL resolved (completed+failed)",base,L)
report("Negotiated incl. CVR deals (CVR valued at 0)",neg_all,L)
report("MAIN: Negotiated, cash-only (no CVR)",neg,L)
report("Unsolicited/hostile",[d for d in base if d["unsolicited"]],L)
# ambiguous sensitivity
for a in ("completed","failed"):
    z=[prep(x,ambig=a) for x in X if x["merger_agmt"] and not x["unsolicited"]]; report(f"Negotiated incl. ambiguous as {a}",[d for d in z if d],L)
# size buckets
L.append("\nSIZE BUCKETS (negotiated, equity value at offer, $M):")
B=[(0,100),(100,300),(300,1000),(1000,5000),(5000,1e9)]
for lo,hi in B: report(f"  eqv {lo}-{hi}",[d for d in neg if d["eqv"] and lo<=d["eqv"]<hi],L)
report("  eqv unknown",[d for d in neg if not d["eqv"]],L)
sm=[d for d in neg if d["eqv"] and d["eqv"]<300]; lg=[d for d in neg if d["eqv"] and d["eqv"]>=1000]
# spread at entry by bucket
L.append("\nENTRY GROSS SPREAD (final? no: ORIGINAL offer/entry-1) by bucket, median & mean; and per-deal annualized spread to actual close:")
for lo,hi in B:
    z=[d for d in neg if d["eqv"] and lo<=d["eqv"]<hi]
    if z:
        sp=np.array([d["offer"]/d["entry"]-1 for d in z]); an=np.array([(d["offer"]/d["entry"]-1)*365/d["days"] for d in z])
        L.append(f"  {lo}-{hi}: n={len(z)} spread med={np.median(sp)*100:.2f}% mean={sp.mean()*100:.2f}% | annualized med={np.median(an)*100:.1f}%")
# small minus large difference
def diff(s):
    a=[d for d in s if d["eqv"] and d["eqv"]<300]; b=[d for d in s if d["eqv"] and d["eqv"]>=1000]
    if not a or not b: return 0.0
    return ann_ex(a)-ann_ex(b)
lo,hi,p=boot(neg,diff); L.append(f"\nSMALL(<300M) minus LARGE(>=1B) annualized excess: {diff(neg)*100:+.2f}pp CI90[{lo*100:+.2f},{hi*100:+.2f}] p(<=0)={p:.3f}")
# break statistics
L.append("\nBREAKS (negotiated):")
fl=[d for d in neg if d["status"]=="failed"]
for d in sorted(fl,key=lambda d:d["date"]):
    L.append(f"  {d['date']} {str(d['name'])[:34]:34s} eqv={d['eqv'] and round(d['eqv'])} entry={d['entry']} offer={d['offer']} exit={d['exit']:.3f} ({d['exit_src']}) r={d['r']*100:+.1f}% days={d['days']}")
loss=np.array([d["r"] for d in fl]) if fl else np.array([0.0])
# break-even
pc=np.mean([d["status"]=="completed" for d in neg]); Lb=-loss.mean()
med_days=np.median([d["days"] for d in neg if d["status"]=="completed"])
L.append(f"\nBREAK-EVEN: completion p={pc:.3f}, mean loss on break L={Lb*100:.1f}% of entry, median days to close={med_days:.0f}")
for days in (30,60,90,180):
    # need p*s - (1-p)*L >= rf*days/365 + cost  ->  s >= (rf*days/365 + (1-p)L)/p
    s=(RF*days/365+(1-pc)*Lb)/pc
    L.append(f"  hold {days}d: required gross spread s* = {s*100:.2f}%  (annualized {s*365/days*100:.1f}%) to beat 4% cash (before costs); +cost {COST*100:.1f}% -> {(s+COST)*100:.2f}%")
# filters with Holm
L.append("\nFILTERS (negotiated; H0: annualized excess<=0; cluster bootstrap by quarter; Holm across family):")
F={"size<300M":lambda d:d["eqv"] and d["eqv"]<300,"size<500M":lambda d:d["eqv"] and d["eqv"]<500,"size>=1B":lambda d:d["eqv"] and d["eqv"]>=1000,
   "no CVR":lambda d:not d["cvr"],"CVR only":lambda d:d["cvr"],"no financing condition":lambda d:not d["fin_cond"],
   "non-bio SIC":lambda d:d["sic"] not in ("2834","2835","2836","8731","3841","3845"),"bio SIC":lambda d:d["sic"] in ("2834","2835","2836","8731","3841","3845"),
   "spread>=2%":lambda d:d["offer"]/d["entry"]-1>=0.02,"spread>=5%":lambda d:d["offer"]/d["entry"]-1>=0.05,"spread<2%":lambda d:d["offer"]/d["entry"]-1<0.02,
   "no CFIUS":lambda d:not d["cfius"],"small & spread>=2% & no CVR":lambda d:d["eqv"] and d["eqv"]<300 and d["offer"]/d["entry"]-1>=0.02 and not d["cvr"]}
ps=[]
for k,fn in F.items():
    p=report("  "+k,[d for d in neg if fn(d)],L); ps.append((k,p if p is not None else 1.0))
ps.sort(key=lambda t:t[1]); m=len(ps)
L.append("  Holm-adjusted p:")
prev=0
for i,(k,p) in enumerate(ps):
    adj=max(prev,min(1,(m-i)*p)); prev=adj; L.append(f"    {k:32s} raw={p:.3f} holm={adj:.3f}")
# robustness of spread>=2%
L.append("\nROBUSTNESS spread>=2% (negotiated, no CVR):")
W=[d for d in neg if d["offer"]/d["entry"]-1>=0.02]
report("  2010-2017",[d for d in W if d["y"]<="2017"],L); report("  2018-2026",[d for d in W if d["y"]>="2018"],L)
report("  eqv<300M",[d for d in W if d["eqv"] and d["eqv"]<300],L); report("  eqv>=300M",[d for d in W if d["eqv"] and d["eqv"]>=300],L)
top=sorted(W,key=lambda d:-d["r"])[:3]; L.append("  top3 r: "+", ".join(f"{d['name'][:20]} {d['r']*100:+.1f}%" for d in top))
report("  excluding top-3 winners",[d for d in W if d not in top],L)
report("  2%<=spread<5%",[d for d in W if d["offer"]/d["entry"]-1<0.05],L)
report("  1%<=spread<2%",[d for d in neg if 0.01<=d["offer"]/d["entry"]-1<0.02],L)
report("  0.5%<=spread<1%",[d for d in neg if 0.005<=d["offer"]/d["entry"]-1<0.01],L)
report("  spread<0.5%",[d for d in neg if d["offer"]/d["entry"]-1<0.005],L)
L.append("  deals/yr with spread>=2%: "+str(round(len(W)/16.5,2))+" ; of which eqv<300M: "+str(round(len([d for d in W if d['eqv'] and d['eqv']<300])/16.5,2)))
# per-year
L.append("\nBY YEAR (negotiated):")
for y in sorted(set(d["y"] for d in neg)):
    s=stats([d for d in neg if d["y"]==y]); L.append(f"  {y}: n={s['n']} fail={s['fail']*100:.0f}% mean_r={s['mean_r']*100:+.2f}% ann_ex={s['ann_ex_capday']*100:+.2f}%")
# deals per year by size
L.append("\nDEAL FLOW (negotiated, resolved) per year by size:")
for y in sorted(set(d["y"] for d in neg)):
    z=[d for d in neg if d["y"]==y]; L.append(f"  {y}: total={len(z)} <100M={sum(1 for d in z if d['eqv'] and d['eqv']<100)} <300M={sum(1 for d in z if d['eqv'] and d['eqv']<300)} <500M={sum(1 for d in z if d['eqv'] and d['eqv']<500)}")
# Kelly on per-deal excess returns (single isolated bet)
def kelly(rs):
    best=(0,-1)
    for f in np.linspace(0,1,201):
        v=np.mean(np.log1p(f*np.array(rs)))
        if v>best[1]: best=(f,v)
    return best
for nm,s_ in (("negotiated",neg),("small<300M",sm),("large>=1B",lg)):
    rs=[d["r"]-RF*d["days"]/365 for d in s_]
    if rs:
        f,v=kelly(rs); L.append(f"\nKELLY {nm}: f*={f:.2f} of bankroll per deal (single-bet, excess returns), E[log growth]/deal={v*100:.3f}%")
json.dump([dict(d) for d in neg],open(os.path.join(BASE,"data","tender_neg_prepped.json"),"w"),default=str)
out="\n".join(L); print(out)
open(os.path.join(BASE,"results",f"tender_stats_cost{COST}.txt"),"w").write(out)
