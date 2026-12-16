
import json,time,requests,sys,os
U="https://api.hyperliquid.xyz/info"
def post(b):
  for t in range(5):
    try:
      r=requests.post(U,json=b,timeout=30)
      if r.status_code==200: return r.json()
      time.sleep(1+t)
    except Exception: time.sleep(2)
  return None
m=post({"type":"metaAndAssetCtxs","dex":"xyz"})
uni=m[0]["universe"]; ctx=m[1]
info=[]
for a,c in zip(uni,ctx):
  info.append({"name":a["name"],"maxLev":a.get("maxLeverage"),"delisted":a.get("isDelisted",False),"dayNtlVlm":float(c.get("dayNtlVlm",0)),"oi":float(c.get("openInterest",0))*float(c.get("markPx") or 0),"funding":c.get("funding"),"mark":c.get("markPx"),"oracle":c.get("oraclePx")})
json.dump(info,open("data/xyz_meta.json","w"))
info.sort(key=lambda x:-x["dayNtlVlm"])
for x in info[:60]: print(x["name"],x["delisted"],round(x["dayNtlVlm"]/1e6,2),"M vol",round(x["oi"]/1e6,2),"M oi",x["funding"])
print(len(info),"assets;",sum(x["delisted"] for x in info),"delisted")
