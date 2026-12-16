
import json,requests,time,collections
U="https://api.hyperliquid.xyz/info"
P=lambda b: requests.post(U,json=b,timeout=30).json()
pd_=P({"type":"perpDexs"})
for d in pd_[1:]:
  print(d["name"], {k:(v if not isinstance(v,list) else len(v)) for k,v in d.items() if k not in("assetToStreamingOiCap",)})
m=P({"type":"meta","dex":"io"}); print(m["universe"][0], [k for k in m.keys()])
allx=json.load(open("data/hip3_all.json"))
g=collections.defaultdict(list)
for x in allx: g[x["name"].split(":")[1]].append(x["name"])
coins=sorted({c for v in g.values() if len(v)>1 for c in v})
bk={}
for c in coins:
  b=P({"type":"l2Book","coin":c}); 
  try:
    bid=float(b["levels"][0][0]["px"]); ask=float(b["levels"][1][0]["px"])
    mid=(bid+ask)/2
    def depth(side,lim):
      s=0
      for l in b["levels"][side]:
        px=float(l["px"]); 
        if abs(px/mid-1)<=lim: s+=px*float(l["sz"])
      return s
    bk[c]=dict(spread_bp=(ask-bid)/mid*1e4,d10bid=depth(0,0.001),d10ask=depth(1,0.001),d50=depth(0,0.005)+depth(1,0.005))
  except Exception as e: bk[c]=None
  time.sleep(0.1)
json.dump(bk,open("results/books_multi_snapshot.json","w"),indent=0)
for c,v in bk.items(): print(c, v and "spread %.1fbp depth10bp %.0f/%.0f depth50bp %.0f"%(v["spread_bp"],v["d10bid"],v["d10ask"],v["d50"]))
