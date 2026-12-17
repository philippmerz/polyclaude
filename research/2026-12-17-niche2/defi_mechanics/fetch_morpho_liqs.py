import requests, json, time, sys, os
U="https://blue-api.morpho.org/graphql"
S=requests.Session()
def q(query):
    for k in range(6):
        try:
            r=S.post(U,json={"query":query},timeout=90)
            j=r.json()
            if "errors" in j: print("GQLERR",j["errors"][:1],flush=True); 
            return j
        except Exception as e:
            print("EXC",e,flush=True); time.sleep(5)
T0=int(sys.argv[1]) if len(sys.argv)>1 else 1781000000
out={}
for ch in [8453,42161,1,137,130,999,10]:
    items=[]; skip=0
    while True:
        j=q('{ marketTransactions(first:1000, skip:%d, orderBy:Timestamp, orderDirection:Desc, where:{type_in:[Liquidation], chainId_in:[%d], timestamp_gte:%d}){ pageInfo{countTotal} items{ txHash timestamp blockNumber user{address} market{ marketId lltv loanAsset{symbol decimals price{usd}} collateralAsset{symbol decimals price{usd}} } data{ ... on MarketTransactionLiquidationData { liquidator repaidAssets seizedAssets badDebtAssets } } } } }'%(skip,ch,T0))
        d=(j or {}).get("data") or {}
        mt=d.get("marketTransactions")
        if not mt: break
        items+=mt["items"]
        print(ch,skip,mt["pageInfo"]["countTotal"],flush=True)
        if len(mt["items"])<1000: break
        skip+=1000
    out[ch]=items
json.dump(out,open("data/morpho_liqs.json","w"))
print("DONE",{k:len(v) for k,v in out.items()},flush=True)
