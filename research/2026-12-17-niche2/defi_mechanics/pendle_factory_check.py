import json, requests, collections
from eth_utils import keccak
S=requests.Session()
topic="0x"+keccak(text="CreateNewMarket(address,address,int256,int256,uint256)").hex()
print("topic",topic)
M=json.load(open("data/pendle/markets.json"))
eth=[m for m in M if m["chainId"]==1]
E=["https://ethereum-rpc.publicnode.com","https://cloudflare-eth.com","https://eth.drpc.org"]
def call(u,method,params):
    try: return S.post(u,json={"jsonrpc":"2.0","id":1,"method":method,"params":params},timeout=60).json()
    except Exception as e: return {"error":str(e)}
fac=collections.Counter()
for m in eth[::8]:
    r=call(E[0],"eth_call",[{"to":m["address"],"data":"0xc45a0155"},"latest"])
    if "result" in r and len(r["result"])>=66: fac["0x"+r["result"][-40:]]+=1
print(fac)
json.dump({"topic":topic,"factories":list(fac)},open("data/pendle_factories.json","w"))
for f in fac:
    for u in E:
        r=call(u,"eth_getLogs",[{"address":f,"topics":[topic],"fromBlock":"0x1000000","toBlock":"latest"}])
        print(f,u,len(r["result"]) if "result" in r else str(r)[:150])
