import requests, json, time, os, sys
B="https://api-v2.pendle.finance/core"
OUT="data/pendle"; os.makedirs(OUT+"/hist", exist_ok=True)
S=requests.Session()
def get(u, tries=6):
    for k in range(tries):
        try:
            r=S.get(u, timeout=60)
            if r.status_code==429: time.sleep(20); continue
            if r.status_code==200: return r.json()
            print("ERR",r.status_code,u,r.text[:200],flush=True); return None
        except Exception as e:
            print("EXC",e,flush=True); time.sleep(5)
    return None
chains=get(B+"/v1/chains")["chainIds"]
allm=[]
for c in chains:
    for kind in ["active","inactive"]:
        j=get(f"{B}/v1/{c}/markets/{kind}")
        if not j: continue
        for m in j.get("markets",[]):
            m["chainId"]=c; m["kind"]=kind; allm.append(m)
json.dump(allm, open(OUT+"/markets.json","w"))
print("markets",len(allm),flush=True)
F="timestamp,impliedApy,underlyingApy,ptPrice,ytPrice,syPrice,tvl,totalPt,totalSy,tradingVolume,swapFeeApy,underlyingInterestApy"
n=0
for m in allm:
    fn=f"{OUT}/hist/{m['chainId']}_{m['address']}.json"
    if os.path.exists(fn): continue
    j=get(f"{B}/v2/{m['chainId']}/markets/{m['address']}/historical-data?time_frame=day&fields={F}")
    if j is not None: json.dump(j, open(fn,"w"))
    n+=1; time.sleep(0.32)
    if n%100==0: print("hist",n,flush=True)
print("DONE",flush=True)
