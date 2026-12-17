import json, requests, time, os
sel=json.load(open("data/llama_usdc_sel.json"))
P={"aave-v3","compound-v3","fluid-lending","sparklend","spark-savings","aave-v4","euler-v2","fluid-lite"}
os.makedirs("data/llama_charts",exist_ok=True)
meta=[]
for p in sel:
    if p["project"] not in P: continue
    meta.append({k:p[k] for k in ["pool","project","chain","symbol","tvlUsd","poolMeta"]})
    fn="data/llama_charts/%s.json"%p["pool"]
    if os.path.exists(fn): continue
    r=requests.get("https://yields.llama.fi/chart/"+p["pool"],timeout=60)
    open(fn,"w").write(r.text); time.sleep(1)
json.dump(meta,open("data/llama_charts/meta.json","w"))
print("DONE",len(meta))
