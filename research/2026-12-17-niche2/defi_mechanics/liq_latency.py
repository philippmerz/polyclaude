import json, requests, random, time, collections, sys
import numpy as np
S=requests.Session()
RPC={"base":["https://base-rpc.publicnode.com","https://mainnet.base.org"],"arbitrum":["https://arb1.arbitrum.io/rpc"]}
AU="0x0559884fd3a460db3073b7fc896cc77986f16e378210ded43186175bf646fc5f"
def rpc(ch,method,params):
    for k in range(6):
        u=RPC[ch][k%len(RPC[ch])]
        try:
            r=S.post(u,json={"jsonrpc":"2.0","id":1,"method":method,"params":params},timeout=60).json()
            if "result" in r: return r["result"]
            print("RPCERR",ch,method,str(r)[:160],flush=True); time.sleep(2+2*k)
        except Exception as e: print("EXC",e,flush=True); time.sleep(4)
    return None
rows=json.load(open("data/aave_liq_rows.json"))
morpho=json.load(open("data/morpho_liqs.json"))
random.seed(7)
samples=[]
A=[r for r in rows if r["chain"]=="arbitrum" and r["debtUsd"]]
samples+= [("arbitrum","aave",r["block"],r["tx"],r["liquidator"],r["debtUsd"],r["collUsd"]-r["debtUsd"]) for r in random.sample(A,min(300,len(A)))]
samples+= [("base","aave",r["block"],r["tx"],r["liquidator"],r["debtUsd"],(r["collUsd"] or 0)-(r["debtUsd"] or 0)) for r in rows if r["chain"]=="base"]
MB=[m for m in morpho["8453"]]
samples+= [("base","morpho",m["blockNumber"],m["txHash"],(m["data"] or {}).get("liquidator"),None,None) for m in random.sample(MB,min(200,len(MB)))]
liqset={r["liquidator"].lower() for r in rows}
out=[]
for i,(ch,proto,b,tx,liq,du,bon) in enumerate(samples):
    rc=rpc(ch,"eth_getTransactionReceipt",[tx])
    if not rc: continue
    tb=rpc(ch,"eth_getTransactionByHash",[tx])
    if not tb: continue
    blk=rpc(ch,"eth_getBlockByNumber",[hex(b),False])
    if not blk: continue
    # oracle AnswerUpdated logs in [b-N, b]
    N=8 if ch=="base" else 40
    lg=(rpc(ch,"eth_getLogs",[{"topics":[AU],"fromBlock":hex(b-N),"toBlock":hex(b)}]) or []) if ch=="arbitrum" else None
    myli=min(int(l["logIndex"],16) for l in rc["logs"]) if rc["logs"] else 10**9
    same=None if lg is None else [l for l in lg if int(l["blockNumber"],16)==b and int(l["logIndex"],16)<myli]
    prev=[] if lg is None else [int(l["blockNumber"],16) for l in lg if int(l["blockNumber"],16)<b]
    gp=int(rc.get("effectiveGasPrice","0x0"),16); gu=int(rc["gasUsed"],16)
    bf=int(blk.get("baseFeePerGas","0x0"),16)
    l1=int(rc.get("l1Fee","0x0"),16) if rc.get("l1Fee") else 0
    out.append(dict(chain=ch,proto=proto,block=b,tx=tx,from_=tb["from"],to=tb["to"],idx=int(rc["transactionIndex"],16),
        ntx=len(blk["transactions"]),sameBlockOracle=(None if same is None else len(same)>0),prevBlocksWithOracle=sorted(set(b-x for x in prev))[:3],
        gasUsed=gu,effGas=gp,baseFee=bf,l1Fee=l1,prio=(gp-bf),debtUsd=du,bonusUsd=bon,status=rc["status"]))
    if i%50==0: print(i,len(samples),flush=True)
    time.sleep(0.1)
json.dump(out,open("data/liq_latency.json","w"))
# base rate: random blocks
base_rate={}
for ch in ["arbitrum"]:
    head=int(rpc(ch,"eth_blockNumber",[]),16)
    hits=0;n=0
    for k in range(120):
        b=head-random.randint(1000, 30*(43200 if ch=="base" else 345600))
        lg=rpc(ch,"eth_getLogs",[{"topics":[AU],"fromBlock":hex(b),"toBlock":hex(b)}])
        if lg is None: continue
        n+=1; hits+= (len(lg)>0)
    base_rate[ch]=(hits,n)
json.dump(base_rate,open("data/liq_oracle_baserate.json","w"))
print("DONE",base_rate,flush=True)
