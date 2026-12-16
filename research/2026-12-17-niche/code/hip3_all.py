
import json,time,requests,sys,collections
U="https://api.hyperliquid.xyz/info"
def post(b):
  for t in range(5):
    try:
      r=requests.post(U,json=b,timeout=30)
      if r.status_code==200: return r.json()
      time.sleep(1+t)
    except Exception: time.sleep(2)
dexs=[d["name"] for d in post({"type":"perpDexs"}) if d]
allx=[]
for dx in dexs:
  m=post({"type":"metaAndAssetCtxs","dex":dx})
  if not m: continue
  for a,c in zip(m[0]["universe"],m[1]):
    if a.get("isDelisted"): continue
    allx.append({"dex":dx,"name":a["name"],"vol":float(c.get("dayNtlVlm") or 0),"oi":float(c.get("openInterest") or 0)*float(c.get("markPx") or 0),"f":float(c.get("funding") or 0),"mark":float(c.get("markPx") or 0),"oracle":float(c.get("oraclePx") or 0)})
json.dump(allx,open("data/hip3_all.json","w"))
print("dexs",dexs)
g=collections.defaultdict(list)
for x in allx: g[x["name"].split(":")[1]].append(x)
multi={k:v for k,v in g.items() if len(v)>1}
print(len(allx),"live assets;",len(multi),"underlyings on >1 dex")
rows=[]
for k,v in multi.items():
  fs=[x["f"] for x in v]; rows.append((max(fs)-min(fs),k,v))
rows.sort(key=lambda r:-r[0])
for d,k,v in rows[:30]:
  print(k, "diff %.1f%%APR"%(d*8760*100), " | ".join("%s f=%.1f%% vol=%.1fM oi=%.1fM px=%.4g/%.4g"%(x["dex"],x["f"]*876000,x["vol"]/1e6,x["oi"]/1e6,x["mark"],x["oracle"]) for x in v))
print("--- top single funding")
for x in sorted(allx,key=lambda x:-abs(x["f"]))[:25]: print(x["dex"],x["name"],"%.0f%%APR"%(x["f"]*876000),"vol %.1fM oi %.1fM"%(x["vol"]/1e6,x["oi"]/1e6))
