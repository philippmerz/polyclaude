import requests,json,time,pandas as pd
H={"User-Agent":"Mozilla/5.0","Content-Type":"application/json;charset=UTF-8"}
cos=requests.post("https://ibindex.se/ibi/companies/getCompanies.req",data="{}",headers=H,timeout=30).json()
out={}
for c in cos:
    pr=c["product"]
    r=requests.post("https://ibindex.se/ibi/company/getChartDataPrice.req",data=json.dumps({"product":pr,"interval":"ALL"}),headers=H,timeout=60)
    d=pd.DataFrame(r.json()); d["date"]=pd.to_datetime(d["date"],unit="ms")
    out[pr]=d; print(pr,len(d),d.date.min().date(),d.date.max().date(), d.netAssetValuePrice.nunique(), d.netAssetValueCalculatedPrice.nunique())
    time.sleep(1.5)
pd.to_pickle(out,"data/ibindex.pkl")
# yahoo adj close via chart api (no crumb)
ymap={"BURE":"BURE.ST","CRED A":"CRED-A.ST","INDU C":"INDU-C.ST","INVE B":"INVE-B.ST","KINV B":"KINV-B.ST","LATO B":"LATO-B.ST","LINC":"LINC.ST","LUND B":"LUND-B.ST","SVOL B":"SVOL-B.ST","TRAC B":"TRAC-B.ST","VEFAB":"VEFAB.ST","VNV":"VNV.ST","ORES":"ORES.ST"}
adj={}
for k,s in ymap.items():
    try:
        r=requests.get(f"https://query2.finance.yahoo.com/v8/finance/chart/{s}?period1=1388534400&period2=1797600000&interval=1d&events=div",headers={"User-Agent":"Mozilla/5.0"},timeout=30)
        j=r.json()["chart"]["result"][0]
        adj[k]=pd.Series(j["indicators"]["adjclose"][0]["adjclose"],index=pd.to_datetime(j["timestamp"],unit="s").normalize())
        print("yf",k,len(adj[k]))
    except Exception as e: print("yf fail",k,r.status_code)
    time.sleep(1)
pd.to_pickle(adj,"data/se_adj.pkl")
