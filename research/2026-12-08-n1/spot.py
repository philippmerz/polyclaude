import json,requests,math
H="https://api.hyperliquid.xyz/info"
def ctx(dex=None):
    b={"type":"metaAndAssetCtxs"}
    if dex: b["dex"]=dex
    m,c=requests.post(H,json=b,timeout=20).json()
    return {u["name"]:float(x["markPx"]) for u,x in zip(m["universe"],c)}
p=ctx(); x=ctx("xyz")
out={k:p[k] for k in ["BTC","ETH","HYPE","SOL"]}
out.update({k:x[k] for k in ["xyz:CL","xyz:ANT","xyz:XYZ100"] if k in x})
print(json.dumps(out))
