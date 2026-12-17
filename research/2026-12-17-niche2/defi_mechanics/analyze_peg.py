import json, numpy as np, pandas as pd
g=json.load(open("data/gt_pools.json")); nav=pd.DataFrame(json.load(open("data/lst_nav.json")))
nav["t"]=pd.to_datetime(nav.ts,unit="s"); nav=nav.set_index("t").sort_index()
mp={"wsteth":"wsteth","reth":"reth","weeth":"weeth"}
for k,v in g.items():
    o=v["ohlcv"]
    if not o: print(k,"no data"); continue
    df=pd.DataFrame(o,columns=["ts","o","h","l","c","vol"]).drop_duplicates("ts"); df["t"]=pd.to_datetime(df.ts,unit="s"); df=df.set_index("t").sort_index()
    tok="wsteth" if "wsteth" in k else ("reth" if "reth" in k else "weeth")
    n=nav[tok].reindex(df.index.union(nav.index)).interpolate("time").reindex(df.index)
    df=df[df.index>=nav.index.min()]
    n=n.reindex(df.index)
    dev=(df.c/n-1)*1e4
    dev=dev[(dev.abs()<500)]
    big=dev.abs()>15
    # persistence: run lengths of |dev|>15bp
    runs=[];c=0
    for b in big:
        if b: c+=1
        elif c: runs.append(c); c=0
    print(k,"hours",len(dev),"dev bp median %.1f p5 %.1f p95 %.1f | share |dev|>5bp %.1f%% >15bp %.1f%% >30bp %.1f%% | runs>15bp n=%d median %sh max %sh | vol$/h median %.0f"%(dev.median(),dev.quantile(.05),dev.quantile(.95),100*(dev.abs()>5).mean(),100*big.mean(),100*(dev.abs()>30).mean(),len(runs),np.median(runs) if runs else 0,max(runs) if runs else 0,df.vol.median()))
