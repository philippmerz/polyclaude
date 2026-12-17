import json, glob, requests, time, re, os, datetime
S=requests.Session()
M=json.load(open("data/pendle/markets.json"))
mk_pts={m["pt"].split("-",1)[1].lower() for m in M}
chains=[1,42161,8453,56,999,9745,146,143,4663,80094,5000,196,10]
missing=[]
for c in chains:
    fn=f"data/pendle/assets_{c}.json"
    if not os.path.exists(fn):
        r=S.get(f"https://api-v2.pendle.finance/core/v1/{c}/assets/all",timeout=60); open(fn,"w").write(r.text); time.sleep(1)
    try: j=json.load(open(fn))
    except: continue
    L=j if isinstance(j,list) else j.get("assets") or j.get("results") or []
    for a in L:
        s=a.get("symbol","")
        if not s.startswith("PT-"): continue
        if a["address"].lower() in mk_pts: continue
        missing.append(dict(chain=c,address=a["address"],symbol=s,expiry=a.get("expiry")))
print("PT assets without a market in the API:",len(missing))
os.makedirs("data/pendle/missing",exist_ok=True)
out=[]
for m in missing:
    fn=f"data/pendle/missing/{m['chain']}_{m['address']}.json"
    if not os.path.exists(fn):
        r=S.get(f"https://api-v2.pendle.finance/core/v4/{m['chain']}/prices/{m['address']}/ohlcv?time_frame=day",timeout=60)
        open(fn,"w").write(r.text); time.sleep(0.4)
    try: j=json.load(open(fn))
    except: continue
    res=j.get("results")
    if not res or not isinstance(res,str): continue
    lines=[l.split(",") for l in res.strip().split("\n")[1:]]
    m["n"]=len(lines)
    exp=m["expiry"]
    if exp:
        et=datetime.datetime.fromisoformat(exp.replace("Z","+00:00")).timestamp()
        pre=[float(l[4]) for l in lines if et-5*86400<=float(l[0])<=et]
        post=[float(l[4]) for l in lines if float(l[0])>et]
        m["VT"]=sorted(pre)[len(pre)//2] if pre else None
        m["post_last"]=float(lines[-1][4])
        m["first"]=float(lines[0][4]); m["mn"]=min(float(l[4]) for l in lines)
    out.append(m)
json.dump(out,open("data/pendle_missing.json","w"))
usd=[m for m in out if "usd" in m["symbol"].lower()]
print("missing with price data",len(out),"USD-like",len(usd))
for m in sorted(usd,key=lambda m:(m.get("VT") or 9))[:25]: print(m["chain"],m["symbol"],"n",m.get("n"),"first",round(m.get("first",0),3),"VT",m.get("VT"),"min",round(m.get("mn",0),3),"last",m.get("post_last"))
