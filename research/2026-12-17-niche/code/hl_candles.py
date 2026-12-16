
import json,time,requests,sys
U="https://api.hyperliquid.xyz/info"
def post(b):
  for t in range(6):
    try:
      r=requests.post(U,json=b,timeout=30)
      if r.status_code==200: return r.json()
      time.sleep(1+2*t)
    except Exception: time.sleep(2)
coins=sys.argv[1].split(","); iv=sys.argv[3] if len(sys.argv)>3 else "1h"
step={"1h":3600e3,"15m":900e3,"5m":300e3}[iv]
out={}
end=int(time.time()*1000)
for c in coins:
  st=int(time.mktime(time.strptime(sys.argv[4] if len(sys.argv)>4 else "2025-10-01","%Y-%m-%d")))*1000; res=[]
  while st<end:
    d=post({"type":"candleSnapshot","req":{"coin":c,"interval":iv,"startTime":st,"endTime":min(end,int(st+step*4999))}})
    if d: res+=d
    st=int(st+step*4999)+1; time.sleep(0.2)
  out[c]=[[x["t"],float(x["o"]),float(x["h"]),float(x["l"]),float(x["c"]),float(x["v"])] for x in res]
  print(c,len(out[c]),file=sys.stderr)
json.dump(out,open(sys.argv[2],"w"))
