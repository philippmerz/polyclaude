import requests, os, itertools, concurrent.futures as cf
H={"User-Agent":"Mozilla/5.0 research (philipp)"}
out="data/mir"
def tryget(y,m):
    tag=f"MIR{y%100:02d}{m:02d}"
    fn=f"{out}/{tag}.csv"
    if os.path.exists(fn): return tag,"have"
    for k in range(0,4):
        yy,mm=y,m+k
        while mm>12: yy+=1; mm-=12
        for ext in ["csv","CSV","xlsx","xls"]:
            u=f"https://www.theaic.co.uk/sites/default/files/{yy}-{mm:02d}/{tag}.{ext}"
            try:
                r=requests.get(u,headers=H,timeout=30)
            except Exception as e: continue
            if r.status_code==200 and len(r.content)>5000 and b"<html" not in r.content[:500].lower():
                open(fn if ext.lower()=="csv" else fn.replace(".csv","."+ext),"wb").write(r.content); return tag,u
    return tag,None
jobs=[(y,m) for y in range(2015,2027) for m in range(1,13) if (y,m)<=(2026,11)]
with cf.ThreadPoolExecutor(8) as ex:
    res=list(ex.map(lambda a: tryget(*a), jobs))
ok=[r for r in res if r[1]]; print("found",len(ok),"of",len(res)); print("missing:",[r[0] for r in res if not r[1]])
