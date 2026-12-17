# Re-quote live pending cash deals during US regular session (Nasdaq quote API: real-time bid/ask; Yahoo chart: last + 20d volume)
import sys,json,os,re,time,datetime as dt,requests
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BH={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36","Accept":"application/json"}
L=json.load(open(os.path.join(BASE,"data","live_deals.json")))
C=[]
for c in L:
    if c.get("gone") or not c.get("tickers"): continue
    if c["kind"]=="merger" and (not c.get("cash") or c.get("stock") or c.get("spac") or c.get("asset_sale")): continue
    C.append({"tk":c["tickers"][0],"name":c.get("name"),"kind":c["kind"],"cash":c.get("cash"),"cvr":c.get("cvr"),"e13":c.get("e13"),"filed":c["filed"],"close_txt":c.get("close_txt")})
# tender offers verified by hand from the Offer to Purchase cover pages
MAN={"ULBI":16.00,"AYTU":2.70,"DDI":16.25,"YTRA":1.10}
for c in C:
    if c["tk"] in MAN: c["cash"]=MAN[c["tk"]]
def money(x):
    try: return float(str(x).replace("$","").replace(",",""))
    except Exception: return None
out=[]
for c in C:
    tk=c["tk"]
    try:
        n=requests.get(f"https://api.nasdaq.com/api/quote/{tk}/info?assetclass=stocks",headers=BH,timeout=20).json()["data"]["primaryData"]
        c["bid"]=money(n.get("bidPrice")); c["ask"]=money(n.get("askPrice")); c["last"]=money(n.get("lastSalePrice")); c["ts"]=n.get("lastTradeTimestamp")
    except Exception as ex: c["err"]=str(ex)[:60]
    try:
        r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?range=1mo&interval=1d",headers=BH,timeout=20).json()["chart"]["result"][0]
        q=r["indicators"]["quote"][0]; z=[(c_,v) for c_,v in zip(q["close"],q["volume"]) if c_]
        c["adv_usd"]=sum(c_*(v or 0) for c_,v in z[-20:])/max(1,len(z[-20:]))
        c["shares_mcap"]=r["meta"].get("regularMarketPrice")
    except Exception: pass
    time.sleep(0.4); out.append(c)
for c in out:
    if c.get("bid") and c.get("ask") and c.get("cash"):
        mid=(c["bid"]+c["ask"])/2; c["ba_pct"]=(c["ask"]-c["bid"])/mid; c["spr_ask"]=c["cash"]/c["ask"]-1; c["spr_last"]=c["cash"]/c["last"]-1 if c.get("last") else None
json.dump(out,open(os.path.join(BASE,"data",f"live_quotes_{dt.datetime.now().strftime('%H%M')}.json"),"w"))
print("quoted",len(out))
