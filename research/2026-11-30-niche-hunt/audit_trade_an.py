import json,math,datetime as dt,bisect,collections,random
import sys
MINTR=int(sys.argv[1])
S={m["id"]:m for m in json.load(open("touch_markets.json"))}
YH={}
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
res=[]
for l in open("touch_trades.jsonl"):
    r=json.loads(l); m=S[r["id"]]
    t=m["tick"]
    if t not in YH:
        h=json.load(open(f"yh/{t}_1h.json")); YH[t]=[(a,hi,lo) for a,hi,lo in zip(h["t"],h["h"],h["l"]) if hi and lo]
    g=(m["git"] or "").replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    try: K=float(g.rstrip("k"))*(1000 if g.endswith("k") else 1)
    except: continue
    q=m["q"].lower(); down=("dip" in q) or ("(low)" in q) or ("↓" in (m["git"] or ""))
    end=ts(m["end"]); created=ts(m["created"]); close=ts(m["closed"]) if m["closed"] else end
    weekly="weekly" in m["series"] or "week of" in q or "before" in q
    wstart=max(created,end-(7 if weekly else 30.5)*86400)
    touch=close
    for a,hi,lo in YH[t]:
        if a<wstart: continue
        if (down and lo<=K) or ((not down) and hi>=K): touch=min(touch,a); break
    cut=min(touch,close-3600)
    tr=[]
    for tt,p,oi,sz in r["t"]:
        if not (wstart<=tt<cut): continue
        y=p if oi==0 else 1-p
        if 0.5<=y<0.9: tr.append((y,sz))
    if len(tr)<MINTR: continue
    yes=m["yes"]
    mk=sum(((1-yes)-(1-y))/(1-y) for y,_ in tr)/len(tr)
    tk=sum(((1-yes)-((1-y)+.1*min(y,1-y)+.005))/((1-y)+.1*min(y,1-y)+.005) for y,_ in tr)/len(tr)
    res.append(dict(weekly=weekly,down=down,id=r["id"],ev=m["series"]+str(int(end)),yes=yes,ybar=sum(y for y,_ in tr)/len(tr),n=len(tr),mk=mk,tk=tk,crypto=t.endswith("-USD"),late=end>=1780272000,tick=t))
def rep(L,lab):
    byev=collections.defaultdict(list)
    for x in L: byev[x["ev"]].append(x)
    evs=list(byev); random.seed(0)
    def st(s,key): 
        v=[x[key] for e in s for x in byev[e]]; return sum(v)/len(v)
    bm=sorted(st([random.choice(evs) for _ in evs],"tk") for _ in range(500))
    print(f"{lab:12} markets={len(L):4d} events={len(evs):4d} avgYESpx={sum(x['ybar'] for x in L)/len(L):.3f} YESrate={sum(x['yes'] for x in L)/len(L):.3f} NO maker ret/$={st(evs,'mk'):+.3f} taker ret/$={st(evs,'tk'):+.3f} takerCI90=[{bm[25]:+.3f},{bm[475]:+.3f}]")
rep(res,"all"); rep([x for x in res if x["crypto"]],"crypto"); rep([x for x in res if not x["crypto"]],"noncrypto")
rep([x for x in res if x["late"]],"late"); rep([x for x in res if not x["late"]],"early")
rep([x for x in res if x["tick"] not in ("BTC-USD","ETH-USD")],"ex-BTC/ETH")
COM=("GC=F","SI=F","CL=F","NG=F")
eq=lambda x: (not x["crypto"]) and x["tick"] not in COM
rep([x for x in res if eq(x)],"equities"); rep([x for x in res if eq(x) and x["weekly"]],"eq weekly"); rep([x for x in res if x["tick"]=="ETH-USD"],"ETH"); rep([x for x in res if x["crypto"] and x["weekly"] and x["down"]],"cr wk down")
