import json,httpx,subprocess,sys,math
EXEC="--execute" in sys.argv
D="research/2026-11-30-niche-hunt/"
LEG=json.load(open(D+"audit_legs.json")); MOD=json.load(open(D+"audit_blind_mods_ah.json"))["mod"]
c=httpx.Client(timeout=30); plan=[]
for k,mod in MOD.items():
    if k=="AAPL352L": continue
    b=c.get("https://clob.polymarket.com/book",params={"token_id":LEG[k]["no_tok"]}).json()
    bb=max(float(x['price']) for x in b['bids']); ba=min(float(x['price']) for x in b['asks'])
    p=1-(bb+ba)/2; fy=-0.027+0.682*p+0.174*mod; fyh=p-0.5*(p-fy); fno=1-fyh
    px=round(bb+0.01,2)
    if px>=ba: px=round(ba-0.01,2)
    edge=fno-px; sh=max(5,math.floor(4.0/px)); usd=round(sh*px,2)
    ok=edge>=0.05
    plan.append(dict(leg=k,slug=LEG[k]["slug"],bb=bb,ba=ba,p=round(p,3),fairYES=round(fy,3),fairNO_h=round(fno,3),px=px,edge=round(edge,3),shares=sh,usd=usd,ok=ok))
    print(plan[-1])
    if ok and EXEC:
        cmd=[".venv/bin/python","scripts/polyclaude_enter.py","--slug",LEG[k]["slug"],"--side","NO","--my-p",f"{fno:.3f}","--resolve-date","2026-12-04","--maker","--maker-price",f"{px:.2f}","--usd",f"{usd}","--skip-catalyst-check","--edge-haircut","0.04","--execute"]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
        out=(r.stdout+r.stderr)
        print("\n".join(l for l in out.splitlines()[-25:]))
        open(D+f"audit_place_{k}.log","w").write(out)
json.dump(plan,open(D+("audit_plan_exec.json" if EXEC else "audit_plan_dry.json"),"w"),indent=1)
