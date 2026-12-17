import json, glob, os, collections, numpy as np, pandas as pd
L=json.load(open("data/morpho_vaults/list.json"))
meta={(v["chain"]["id"],v["address"].lower()):v for v in L}
sp={};tv={}
for fn in glob.glob("data/morpho_vaults/*_0x*.json"):
    ch,addr=os.path.basename(fn)[:-5].split("_"); ch=int(ch)
    j=json.load(open(fn)); hs=((j.get("data") or {}).get("vaultByAddress") or {}).get("historicalState")
    if not hs: continue
    s=pd.Series({pd.Timestamp(x["x"],unit="s").normalize():x["y"] for x in hs["sharePriceNumber"] if x["y"]})
    t=pd.Series({pd.Timestamp(x["x"],unit="s").normalize():x["y"] for x in hs["totalAssetsUsd"] if x["y"] is not None})
    if len(s)<10: continue
    sp[(ch,addr.lower())]=s.sort_index(); tv[(ch,addr.lower())]=t.sort_index()
SP=pd.DataFrame({k:v for k,v in sp.items()}).sort_index()
TV=pd.DataFrame({k:v for k,v in tv.items()}).reindex(SP.index)
R=SP.shift(-1)/SP-1   # forward 1d return from day t
print("vaults with history",SP.shape, SP.index.min(), SP.index.max())
# tail events
ev=[]
for k in SP.columns:
    r=(SP[k]/SP[k].shift(1)-1); t=TV[k].shift(1)
    for d,x in r[(r< -0.002)&(t>=1e5)].items():
        ev.append((k[0],meta.get(k,{}).get("name"),str(d.date()),round(x*100,2),round(t[d]/1e6,2), meta.get(k,{}).get("listed")))
ev.sort(key=lambda e:e[3])
print("share-price drops >0.2% in a day with TVL>=$100k:",len(ev))
for e in ev[:25]: print("  ",e)
json.dump(ev,open("data/morpho_tail_events.json","w"))
SP.to_pickle("data/morpho_sp.pkl"); TV.to_pickle("data/morpho_tv.pkl")