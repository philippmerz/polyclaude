import requests, json, time
S=requests.Session()
pools={"arb_wsteth_eth":"arbitrum/pools/0x0b1a513ee24972daef112bc777a5610d4325c9e7","arb_wsteth_weth_uni1bp":"arbitrum/pools/0x35218a1cbac5bbc3e57fd9bd38219d37571b3537",
"base_wsteth_eth":"base/pools/0x667701e51b4d1ca244f17c78f7ab8744b4c99f9b","base_wsteth_weth_1bp":"base/pools/0x20e068d76f9e90b90604500b84c7e19dcb923e7e",
"arb_reth_weth_5bp":"arbitrum/pools/0x09ba302a3f5ad2bf8853266e271b005a5b3716fe","base_weeth_eth":"base/pools/0x3c0441b42195f4ad6aa9a0978e06096ea616cda7","arb_weeth_eth":"arbitrum/pools/0x667701e51b4d1ca244f17c78f7ab8744b4c99f9b"}
out={}
for k,p in pools.items():
    info=S.get("https://api.geckoterminal.com/api/v2/networks/"+p,timeout=30).json()
    time.sleep(2.5)
    rows=[]; before=None
    for page in range(3):
        u="https://api.geckoterminal.com/api/v2/networks/%s/ohlcv/hour?aggregate=1&limit=1000&currency=token"%p + (f"&before_timestamp={before}" if before else "")
        j=S.get(u,timeout=30).json(); time.sleep(2.5)
        l=j.get("data",{}).get("attributes",{}).get("ohlcv_list",[])
        if not l: print(k,"empty",str(j)[:200]); break
        rows+=l; before=min(r[0] for r in l)
        meta=j.get("meta")
    out[k]={"name":info.get("data",{}).get("attributes",{}).get("name"),"meta":meta,"ohlcv":rows}
    print(k,len(rows),out[k]["name"],meta,flush=True)
json.dump(out,open("data/gt_pools.json","w"))
# NAVs
E="https://cloudflare-eth.com"
def call(to,data,blk):
    for k in range(5):
        try:
            r=S.post(E,json={"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":to,"data":data},hex(blk)]},timeout=30).json()
            if "result" in r: return int(r["result"],16)/1e18
        except Exception as e: pass
        time.sleep(2)
    return None
head=S.post(E,json={"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":["latest",False]},timeout=30).json()["result"]
hb=int(head["number"],16); ht=int(head["timestamp"],16)
nav=[]
for d in range(0,130):
    blk=hb-d*7200; ts=ht-d*86400
    nav.append(dict(ts=ts,blk=blk,wsteth=call("0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0","0x035faf82",blk),
        reth=call("0xae78736Cd615f374D3085123A210448E74Fc6393","0xe6aa216c",blk),
        weeth=call("0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee","0x679aefce",blk)))
    time.sleep(0.2)
json.dump(nav,open("data/lst_nav.json","w"))
print("DONE",nav[0],nav[-1])
