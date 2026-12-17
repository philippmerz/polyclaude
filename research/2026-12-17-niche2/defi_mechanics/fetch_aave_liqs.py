import requests, json, time, sys, os
S=requests.Session()
RPC={"base":"https://base-rpc.publicnode.com","arbitrum":"https://arb1.arbitrum.io/rpc"}
RPC2={"base":"https://mainnet.base.org","arbitrum":"https://arb1.arbitrum.io/rpc"}
POOL={"base":"0xA238Dd80C259a72e81d7e4664a9801593F98d1c5","arbitrum":"0x794a61358D6845594F94dc1DB02A252b5b4814aD"}
RANGE={"base":49000,"arbitrum":1000000}
BPD={"base":43200,"arbitrum":345600}
LIQ="0xe413a321e8681d831f4dbccbca790d2952b56f977908e45be37335533e005286"
def rpc(ch,method,params,alt=False):
    u=(RPC2 if alt else RPC)[ch]
    for k in range(6):
        try:
            r=S.post(u,json={"jsonrpc":"2.0","id":1,"method":method,"params":params},timeout=60).json()
            if "result" in r: return r["result"]
            print("RPCERR",ch,method,str(r)[:200],flush=True); time.sleep(3+k*3)
            if k>=2: u=(RPC if alt else RPC2)[ch]
        except Exception as e:
            print("EXC",e,flush=True); time.sleep(5)
    return None
DAYS=int(sys.argv[1]) if len(sys.argv)>1 else 45
out={}
for ch in ["base","arbitrum"]:
    head=int(rpc(ch,"eth_blockNumber",[]),16)
    start=head-DAYS*BPD[ch]
    logs=[]
    b=start
    while b<head:
        e=min(head,b+RANGE[ch])
        r=rpc(ch,"eth_getLogs",[{"address":POOL[ch],"topics":[LIQ],"fromBlock":hex(b),"toBlock":hex(e)}])
        if r is None: print("FAILRANGE",ch,b,flush=True)
        else: logs+=r
        b=e+1; time.sleep(0.2)
    print(ch,"aave logs",len(logs),flush=True)
    out[ch]={"head":head,"start":start,"logs":logs}
json.dump(out,open("data/aave_liq_logs.json","w"))
print("DONE",flush=True)
