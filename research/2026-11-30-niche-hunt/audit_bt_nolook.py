import json,re,math,datetime as dt,bisect,collections,sys
S={m["id"]:m for m in json.load(open("touch_markets.json"))}
H={}
for l in open("touch_hist.jsonl"):
    r=json.loads(l)
    if r["h"]: H[r["id"]]=r["h"]
YD={};YH={}
for t in set(m["tick"] for m in S.values()):
    d=json.load(open(f"yh/{t}_1d.json")); YD[t]=[(a,c) for a,c in zip(d["t"],d["c"]) if c]
    h=json.load(open(f"yh/{t}_1h.json")); YH[t]=[(a,hi,lo) for a,hi,lo in zip(h["t"],h["h"],h["l"]) if hi and lo]
YT={t:[x[0] for x in v] for t,v in YH.items()}
YDT={t:[x[0] for x in v] for t,v in YD.items()}
HT={}
def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
def Phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
CRYPTO=lambda t:t.endswith("-USD")
rows=[]
for mid,m in S.items():
    if mid not in H: continue
    g=(m["git"] or "").replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    mult=1000 if g.endswith("k") else 1
    try: K=float(g.rstrip("k"))*mult
    except: continue
    q=m["q"].lower()
    down = ("dip" in q) or ("(low)" in q) or ("↓" in (m["git"] or "")) or ("below" in q)
    end=ts(m["end"]); created=ts(m["created"]); close=ts(m["closed"]) if m["closed"] else end
    weekly="weekly" in m["series"] or "week of" in q or "before" in q
    T=7*86400 if weekly else 30.5*86400
    wstart=max(created,end-T)
    t=m["tick"]; yd=YD[t]; yh=YH[t]
    for f in (0.15,0.35,0.55,0.75):
        te=wstart+f*(end-wstart)
        if te>=close-3600: continue
        h=H[mid]; i=bisect.bisect_right(HT.setdefault(mid,[x[0] for x in h]),te)-1
        if i<0 or te-h[i][0]>12*3600: continue
        p=h[i][1]; te=h[i][0]
        if te<wstart: continue
        # spot: last hourly bar <= te; running extreme since wstart
        yt=YT[t]; a=bisect.bisect_left(yt,wstart); b=bisect.bisect_right(yt,te-3600)
        hs=yh[a:b]
        if not hs: continue
        S0=yh[b-1]
        spot=(S0[1]+S0[2])/2
        if down and min(x[2] for x in hs)<=K: continue
        if (not down) and max(x[1] for x in hs)>=K: continue
        # vol: trailing 20 daily closes before te
        j=bisect.bisect_left(YDT[t],te); cl=[c for a,c in yd[max(0,j-21):j]]
        if len(cl)<15: continue
        rets=[math.log(cl[j+1]/cl[j]) for j in range(len(cl)-1)]
        sd=math.sqrt(sum(r*r for r in rets)/len(rets))
        days=(end-te)/86400
        tau=days if CRYPTO(t) else days*5/7
        if tau<=0 or sd<=0 or K<=0 or spot<=0: continue
        x=abs(math.log(K/spot))/(sd*math.sqrt(tau))
        pm_model=min(1.0,2*(1-Phi(x)))
        rows.append(dict(id=mid,f=f,p=p,mod=pm_model,yes=m["yes"],tick=t,down=down,weekly=weekly,end=end,dist=math.log(K/spot)/(sd*math.sqrt(tau)),vol=m["vol"] or 0,crypto=CRYPTO(t),ev=m["series"]+str(int(end))))
json.dump(rows,open("audit_rows_nolook.json","w")); print(len(rows))
