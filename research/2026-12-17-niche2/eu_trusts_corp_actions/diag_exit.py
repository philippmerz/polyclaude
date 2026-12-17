import pandas as pd, numpy as np
exec(open("bt_discount2.py").read().split("def boot")[0])
# names that disappear (last month < final month), with last discount & category
last=p.groupby("isin").ym.max(); first=p.groupby("isin").ym.min()
gone=last[last<months[-1]].index
info=p.sort_values("ym").groupby("isin").tail(1).set_index("isin").loc[gone,["name","cat","disc","ta","ym"]]
print("disappeared:",len(gone),"of",P.shape[1]," median last disc",info.disc.median().round(3))
print(info.cat.value_counts().head(12).to_string())
# how many disappearances while in absdisc top-decile portfolio (lag0,h1)
S=-D; hits=[]
for t in range(T-1):
    s=S.iloc[t].dropna(); n=max(5,int(len(s)*0.1)); top=s.nlargest(n).index
    g=[i for i in top if np.isfinite(P.iloc[t][i]) and not np.isfinite(P.iloc[t+1][i])]
    for i in g: hits.append((str(months[t]),p[p["isin"]==i]["name"].iloc[-1],round(D.iloc[t][i],3)))
print("top-decile exits:",len(hits)); 
for h in hits: print(h)
# contribution: NAV-mode minus lastprice-mode excess
df1=run(-D,1,0.1,0,"nav"); df2=run(-D,1,0.1,0,"lastprice")
print("ann port nav-mode",df1.port.mean()*12,"lastprice-mode",df2.port.mean()*12)
