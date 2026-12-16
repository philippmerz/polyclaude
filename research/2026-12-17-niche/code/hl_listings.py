
import json,time,requests,sys
U="https://api.hyperliquid.xyz/info"
def post(b):
  for t in range(6):
    try:
      r=requests.post(U,json=b,timeout=30)
      if r.status_code==200: return r.json()
      time.sleep(1+2*t)
    except Exception: time.sleep(2)
m=post({"type":"meta"})
uni=m["universe"]
out={}
for a in uni:
  c=a["name"]
  d=post({"type":"candleSnapshot","req":{"coin":c,"interval":"1d","startTime":1672531200000,"endTime":int(time.time()*1000)}})
  if not d: out[c]={"delisted":a.get("isDelisted",False),"c":[]}; continue
  cs=[[x["t"],float(x["o"]),float(x["c"]),float(x["v"])*float(x["c"])] for x in d]
  st=d[0]["t"]
  f=post({"type":"fundingHistory","coin":c,"startTime":st,"endTime":st+40*86400000}) or []
  f2=[]
  if len(f)==500: f2=post({"type":"fundingHistory","coin":c,"startTime":f[-1]["time"]+1,"endTime":st+40*86400000}) or []
  out[c]={"delisted":a.get("isDelisted",False),"c":cs,"f":[[x["time"],float(x["fundingRate"])] for x in f+f2]}
  time.sleep(0.15)
json.dump(out,open("data/hl_listings.json","w"))
print(len(out),"coins;",sum(v["delisted"] for v in out.values()),"delisted;",sum(1 for v in out.values() if v["c"]),"with candles")
