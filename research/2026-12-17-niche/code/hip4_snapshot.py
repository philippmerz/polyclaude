
import requests,json,time,math,numpy as np
U="https://api.hyperliquid.xyz/info"
P=lambda b: requests.post(U,json=b,timeout=30).json()
d=json.load(open("data/outcome_meta.json"))
now=time.time()
rows=[]
vols={}
def sig(perp):
  if perp in vols: return vols[perp]
  c=P({"type":"candleSnapshot","req":{"coin":perp,"interval":"1h","startTime":int(now*1000)-7*86400000,"endTime":int(now*1000)}})
  px=np.array([float(x["c"]) for x in c]); r=np.diff(np.log(px)); s=r.std()*math.sqrt(8760); vols[perp]=(s,px[-1]); return vols[perp]
from statistics import NormalDist
N=NormalDist().cdf
for o in d["outcomes"]:
  if o["name"]!="template:binaryPrice": continue
  kv=dict(x.split(":",1) for x in o["description"].split("|"))
  T=time.mktime(time.strptime(kv["time"],"%Y%m%d-%H%M"))-time.timezone if False else __import__("calendar").timegm(time.strptime(kv["time"],"%Y%m%d-%H%M"))
  tau=(T-now)/3.15576e7
  if tau<=0 or tau>3/365: continue
  try:
    s,S=sig(kv["perp"])
    b=P({"type":"l2Book","coin":"#%d"%(10*o["outcome"])})
    bids,asks=b["levels"]
    if not bids or not asks: continue
    bid,ask=float(bids[0]["px"]),float(asks[0]["px"])
    dep=sum(float(l["px"])*float(l["sz"]) for l in asks[:5])
    K=float(kv["threshold"]); d2=(math.log(S/K)-0.5*s*s*tau)/(s*math.sqrt(tau)); fair=N(d2)
    rows.append((kv["perp"],K,round(tau*365*24,1),round(fair,3),bid,ask,round(dep,1)))
  except Exception as e: pass
  time.sleep(0.05)
json.dump(rows,open("results/hip4_snapshot.json","w"))
print(len(rows),"binaries <72h with two-sided book")
gaps=[]
for r in rows:
  perp,K,h,fair,bid,ask,dep=r
  g=max(fair-ask, bid-fair)  # positive = tradable edge vs model
  gaps.append(g)
  print(perp,K,"h=%s fair %.3f bid %.3f ask %.3f ask-depth5 $%.0f edge %+.3f"%(h,fair,bid,ask,dep,g))
g=np.array(gaps); print("median spread",np.median([r[5]-r[4] for r in rows]),"frac edge>3c",(g>0.03).mean(),"median ask depth $",np.median([r[6] for r in rows]))
