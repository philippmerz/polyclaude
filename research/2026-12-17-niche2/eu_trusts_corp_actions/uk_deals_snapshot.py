import requests, pandas as pd, time, json
deals=[ # ticker, cash consideration (p), expected completion (mid estimate), AIM?, note
 ("TON.L",115.0,"2027-02-15",True,"Volution, scheme, Q1-27"),
 ("1SN.L",16.5,"2027-02-15",False,"Metals X, offer, Q1-27"),
 ("BOY.L",932.8,"2027-02-15",False,"Veritas, scheme, Q1-27 (+7.2p interim retained, assumed already paid/ex)"),
 ("ROR.L",503.0,"2027-04-30",False,"ABB, 506p incl 3p interim, H1-27"),
 ("AMS.L",285.0,"2027-03-31",True,"HB Fuller, scheme"),
 ("GAMA.L",1120.0,"2027-01-25",False,"Epiris, final, effective ~18 Jan 2027"),
]
rows=[]
for tk,cash,comp,aim,note in deals:
    r=requests.get(f"https://query2.finance.yahoo.com/v8/finance/chart/{tk}?range=5d&interval=1d",headers={"User-Agent":"Mozilla/5.0"},timeout=30)
    try:
        j=r.json()["chart"]["result"][0]; px=[x for x in j["indicators"]["quote"][0]["close"] if x][-1]; ccy=j["meta"].get("currency")
    except Exception as e: px=None; ccy=None
    if px and ccy=="GBP": px*=100
    days=(pd.Timestamp(comp)-pd.Timestamp("2026-12-17")).days+14  # +14d settlement after effective date
    if px:
        gross=cash/px-1
        sdrt=0 if aim else 0.005
        net=gross-sdrt-0.0005-0.003  # sdrt + commission + half-spread entry (exit via scheme = no sale)
        rows.append(dict(tk=tk,px=round(px,2),cash=cash,gross_pct=round(gross*100,2),net_pct=round(net*100,2),days=days,ann_net=round(((1+net)**(365/days)-1)*100,1),note=note))
    time.sleep(1)
df=pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv("results_uk_deal_spreads_20261217.csv",index=False)
