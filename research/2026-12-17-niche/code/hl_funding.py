
import json,time,requests,sys
U="https://api.hyperliquid.xyz/info"
def post(b):
  for t in range(6):
    try:
      r=requests.post(U,json=b,timeout=30)
      if r.status_code==200: return r.json()
      time.sleep(1+2*t)
    except Exception: time.sleep(2)
coins=sys.argv[1].split(",")
out={}
for c in coins:
  st=int(time.mktime(time.strptime("2025-09-01","%Y-%m-%d")))*1000; res=[]
  while True:
    d=post({"type":"fundingHistory","coin":c,"startTime":st})
    if not d: break
    res+=d
    if len(d)<500: break
    st=d[-1]["time"]+1; time.sleep(0.25)
  out[c]=res
  print(c,len(res),res[0]["time"] if res else None,file=sys.stderr)
json.dump(out,open(sys.argv[2],"w"))
