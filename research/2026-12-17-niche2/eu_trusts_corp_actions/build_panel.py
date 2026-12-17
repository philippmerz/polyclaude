import pandas as pd, glob, numpy as np
rows=[]
for f in sorted(glob.glob("data/mir/*.csv")):
    d=pd.read_csv(f,header=[0,1],encoding="latin1",low_memory=False)
    d.columns=[f"{a}|{b}" for a,b in d.columns]
    d=d[d["Code|ISIN"]!="ISIN"]
    g=lambda c: d[c] if c in d.columns else np.nan
    x=pd.DataFrame({"cat":g("AIC|Category"),"name":g("Fund|Name"),"stype":g("Share|Type"),"date":g("MonthEnd|Date"),"isin":g("Code|ISIN"),
      "price":pd.to_numeric(g("MonthEnd Price|MonthEnd Price"),errors="coerce"),"shf":pd.to_numeric(g("SHF per share inc CYR|SHF per share inc CYR"),errors="coerce"),
      "shares":pd.to_numeric(g("Shares|Number"),errors="coerce"),"ta":pd.to_numeric(g("Total Assets incl CYR|Total Assets incl CYR"),errors="coerce"),"ccy":g("Reported Currency|Reported Currency"),"file":f[-8:-4]})
    rows.append(x)
p=pd.concat(rows); p["date"]=pd.to_datetime(p["date"],dayfirst=True,errors="coerce")
print(p.ccy.value_counts().head(10)); print(p.stype.value_counts().head(8))
p["navps"]=p.shf/p.shares
for fac,lab in [(100,"x100"),(1,"x1")]:
    p["disc_"+lab]=p.price/(p.navps*fac)-1
print(p[["disc_x100","disc_x1"]].describe().T)
p.to_pickle("data/mir_panel_raw.pkl")
last=p[p.file=="2611"]
for n in ["Scottish Mortgage","Polar Capital Technology","Pershing Square","Caledonia","Pantheon International","HgCapital"]:
    print(last[last.name.str.contains(n,na=False)][["name","isin","price","navps","ccy","disc_x100","disc_x1"]].to_string(header=False))
