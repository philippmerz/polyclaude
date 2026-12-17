import pandas as pd, yfinance as yf, json, os, concurrent.futures as cf, warnings; warnings.filterwarnings("ignore")
p=pd.read_pickle("data/mir_panel_raw.pkl")
p=p[p.stype.astype(str).str.contains("Ordinary|Class A",na=False)&(p.price>0)&(p.navps>0)]
p=p[~p.cat.astype(str).str.contains("VCT",na=False)&~p.name.astype(str).str.contains("VCT",na=False)]
isins=sorted(p["isin"].dropna().unique()); print(len(isins))
fn="data/isin_map.json"; mp=json.load(open(fn)) if os.path.exists(fn) else {}
def look(i):
    try:
        q=yf.Search(i,max_results=5).quotes
        L=[x["symbol"] for x in q if x.get("symbol","").endswith(".L")]
        return i,(L[0] if L else (q[0]["symbol"] if q else None))
    except Exception as e: return i,None
todo=[i for i in isins if i not in mp]
with cf.ThreadPoolExecutor(6) as ex:
    for i,s in ex.map(look,todo): mp[i]=s
json.dump(mp,open(fn,"w"))
print("mapped",sum(1 for v in mp.values() if v),"of",len(mp))
syms=sorted(set(v for v in mp.values() if v))
d=yf.download(syms,start="2020-10-01",auto_adjust=True,progress=False,threads=8)["Close"]
d.to_pickle("data/yf_trusts_adj.pkl"); print(d.shape, d.notna().sum().gt(100).sum())
