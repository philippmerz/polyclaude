import requests, json, time, os
U="https://blue-api.morpho.org/graphql"
S=requests.Session()
def q(query):
    for k in range(6):
        try:
            j=S.post(U,json={"query":query},timeout=120).json()
            if "errors" in j: print("GQLERR",str(j["errors"])[:300],flush=True)
            return j
        except Exception as e:
            print("EXC",e,flush=True); time.sleep(5)
vs=[];skip=0
while True:
    j=q('{ vaults(first:500, skip:%d, where:{assetSymbol_in:["USDC"]}) { pageInfo{countTotal} items { address name listed creationTimestamp chain{id network} state{ totalAssetsUsd curator fee } } } }'%skip)
    it=j["data"]["vaults"]["items"]; vs+=it
    if len(it)<500: break
    skip+=500
print("vaults",len(vs),flush=True)
os.makedirs("data/morpho_vaults",exist_ok=True)
json.dump(vs,open("data/morpho_vaults/list.json","w"))
T0=1704067200; T1=int(time.time())
for v in vs:
    fn="data/morpho_vaults/%d_%s.json"%(v["chain"]["id"],v["address"])
    if os.path.exists(fn): continue
    if v.get("creationTimestamp") and v["creationTimestamp"]>T1-20*86400: continue
    j=q('{ vaultByAddress(address:"%s", chainId:%d){ historicalState{ sharePriceNumber(options:{startTimestamp:%d, endTimestamp:%d, interval:DAY}){x y} totalAssetsUsd(options:{startTimestamp:%d, endTimestamp:%d, interval:DAY}){x y} } } }'%(v["address"],v["chain"]["id"],T0,T1,T0,T1))
    json.dump(j,open(fn,"w")); time.sleep(0.25)
print("DONE",flush=True)
