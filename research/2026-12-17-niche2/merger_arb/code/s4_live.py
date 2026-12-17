# Live pending US cash deals: tender offers (SC TO-T since 2026-07) + long-form cash mergers (PREM/DEFM14A since 2026-04), with live quotes from yfinance.
import sys,json,os,re,datetime as dt,collections
sys.path.insert(0,os.path.dirname(__file__)); from common import *

idx=json.load(open(os.path.join(BASE,"data","idx.json")))
today=dt.date.today().isoformat()
BH={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36","Accept":"application/json"}
def money(x):
    try: return float(str(x).replace("$","").replace(",",""))
    except Exception: return None
def quote(tk):
    o={}
    r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?range=3mo&interval=1d",headers=BH,timeout=20).json()["chart"]["result"][0]
    cl=r["indicators"]["quote"][0]["close"]; vo=r["indicators"]["quote"][0]["volume"]; ts=r["timestamp"]
    z=[(t,c_,v) for t,c_,v in zip(ts,cl,vo) if c_ is not None]
    o["px"]=z[-1][1]; o["last_date"]=dt.datetime.utcfromtimestamp(z[-1][0]).date().isoformat()
    o["vol20"]=sum(v or 0 for _,_,v in z[-20:])/min(20,len(z)); o["adv_usd"]=sum((v or 0)*c_ for _,c_,v in z[-20:])/min(20,len(z))
    o["hist"]=[(dt.datetime.utcfromtimestamp(t).date().isoformat(),round(c_,4)) for t,c_,_ in z]
    try:
        n=requests.get(f"https://api.nasdaq.com/api/quote/{tk}/info?assetclass=stocks",headers=BH,timeout=20).json()["data"]
        pdx=n["primaryData"]; o["bid"]=money(pdx.get("bidPrice")); o["ask"]=money(pdx.get("askPrice")); o["nq_last"]=money(pdx.get("lastSalePrice")); o["nq_ts"]=pdx.get("lastTradeTimestamp"); o["nq_exch"]=n.get("exchange")
    except Exception as ex: o["nq_err"]=str(ex)[:80]
    time.sleep(0.3)
    return o
def subs(cik):
    try: return json.loads(get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json",cache=False))
    except Exception: return None
def doctext(cik,a,maxc=400000):
    h=get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a.replace('-','')}/{a}-index.htm")
    docs=[d for d in re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:htm|html))"',h,re.I) if not d.endswith("-index.htm")]
    return text(get("https://www.sec.gov"+docs[0]))[:maxc] if docs else ""
def cash_of(T):
    vals=[float(m.group(1).replace(",","")) for m in re.finditer(r"\$\s?([\d,]+(?:\.\d+)?)\s*(?:per share|per Share|for each share)?[,]?\s*(?:in cash|net to the seller in cash),?\s*without interest",T)]
    if not vals: return None
    return collections.Counter(vals).most_common(1)[0][0]
C=[]
# tenders
for l in open(os.path.join(BASE,"data","tender_live.jsonl")):
    e=json.loads(l)
    if not e["subj_cik"]: continue
    C.append({"kind":"tender","cik":e["subj_cik"],"filed":e["date"],"adsh":e["adsh"]})
seen=set(c["cik"] for c in C)
pp={}
for r in idx:
    if r["form"] in("PREM14A","DEFM14A") and r["date"]>="2026-04-01": pp.setdefault(r["cik"].lstrip("0"),[]).append(r)
for cik,rs in pp.items():
    if cik in seen: continue
    rs.sort(key=lambda r:r["date"]); r=rs[-1]
    C.append({"kind":"merger","cik":cik,"filed":r["date"],"first":rs[0]["date"],"adsh":r["file"].split("/")[-1].replace(".txt","")})
out=[]
for c in C:
    sj=subs(c["cik"])
    if not sj: continue
    rec=sj["filings"]["recent"]
    c["name"]=sj.get("name"); c["tickers"]=sj.get("tickers"); c["exch"]=sj.get("exchanges"); c["sic"]=sj.get("sicDescription")
    gone=[d for f,d in zip(rec["form"],rec["filingDate"]) if f in("25-NSE","25","15-12B","15-12G","15-15D") and d>=c["filed"]]
    c["gone"]=min(gone) if gone else None
    if c["gone"] or not c["tickers"]: out.append(c); continue
    T=doctext(c["cik"] if c["kind"]=="merger" else [r for r in idx if c["adsh"] in r["file"]][0]["cik"],c["adsh"])
    c["cash"]=cash_of(T)
    head=T[:80000]
    c["stock"]=bool(re.search(r"exchange ratio|fraction of a share of|shares of (?:Parent|[A-Z][A-Za-z]+) common stock for each",head))
    c["cvr"]=bool(re.search(r"contingent value right|\bCVR\b",head))
    c["spac"]=bool(re.search(r"business combination|trust account",head[:30000],re.I))
    c["asset_sale"]=bool(re.search(r"asset (?:sale|purchase) agreement|sale of substantially all",head[:30000],re.I))
    c["partial"]=bool(re.search(r"up to [\d,]+ (?:of the )?(?:outstanding )?Shares|partial tender",head[:20000],re.I))
    c["merger_agmt"]=bool(re.search(r"Agreement and Plan of Merger|Merger Agreement",head))
    c["e13"]=bool(re.search(r"Rule 13e-3|Schedule 13E-3",head))
    m=re.search(r"expect\w*\s+(?:that\s+)?(?:the\s+)?(?:Merger|merger|Offer|transaction|Transaction|Mergers)?\s*(?:will|to)\s+(?:close|be completed|be consummated|complete)[^.]{0,120}",T)
    c["close_txt"]=m.group(0)[:200] if m else None
    m=re.search(r"one minute (?:after|following) 11:59 p\.m\.,? (?:New York City|Eastern) time,? on\s+(\w+ \d{1,2}, \d{4})|(?:12:00 midnight|midnight|5:00 p\.m\.),? (?:New York City|Eastern) time,? (?:at the end of the day )?on\s+(\w+ \d{1,2}, \d{4})",T)
    c["exp_txt"]=(m.group(1) or m.group(2)) if m else None
    tk=c["tickers"][0]
    try:
        q=quote(tk); c.update(q)
    except Exception as ex:
        c["q_err"]=str(ex)[:100]
    out.append(c)
    print(c.get("name"),c.get("tickers"),c.get("cash"),c.get("px"),file=sys.stderr)
json.dump(out,open(os.path.join(BASE,"data","live_deals.json"),"w"),default=str)
print("n",len(out))
