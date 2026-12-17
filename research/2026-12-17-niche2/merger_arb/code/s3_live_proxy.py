# Live pending cash mergers (long-form, proxy route): PREM14A/DEFM14A filed 2026-04-01..today whose company has not filed 25-NSE/15-12*.
import sys,json,os,re,datetime as dt
sys.path.insert(0,os.path.dirname(__file__)); from common import *
idx=json.load(open(os.path.join(BASE,"data","idx.json")))
c={}
for r in idx:
    if r["form"] in("PREM14A","DEFM14A") and r["date"]>="2026-04-01":
        c.setdefault(r["cik"],[]).append(r)
out=[]
for cik,rs in c.items():
    rs.sort(key=lambda r:r["date"]); r=rs[-1]
    sj=get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json",cache=False)
    try: sj=json.loads(sj)
    except Exception: continue
    rec=sj["filings"]["recent"]
    gone=[d for f,d in zip(rec["form"],rec["filingDate"]) if f in("25-NSE","15-12B","15-12G","15-15D","25") and d>=rs[0]["date"]]
    e={"cik":cik,"name":sj.get("name"),"tickers":sj.get("tickers"),"exch":sj.get("exchanges"),"form":r["form"],"date":r["date"],"gone":gone[:1]}
    if gone: out.append(e); continue
    a=r["file"].split("/")[-1].replace(".txt","")
    h=get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a.replace('-','')}/{a}-index.htm")
    docs=re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:htm|html))"',h,re.I)
    docs=[d for d in docs if not d.endswith("-index.htm")]
    T=text(get("https://www.sec.gov"+docs[0]))[:400000] if docs else ""
    m=re.search(r"right to receive\s*(?:an amount in cash equal to\s*)?\$\s?([\d,]+\.\d+)(?:\s*per share)?\s*in cash",T,re.I) or re.search(r"\$\s?([\d,]+\.\d+)\s*(?:per share\s*)?in cash,? without interest",T,re.I)
    e["cash"]=float(m.group(1).replace(",","")) if m else None
    e["stock"]=bool(re.search(r"exchange ratio",T[:60000],re.I))
    e["cvr"]=bool(re.search(r"contingent value right",T[:60000],re.I))
    m=re.search(r"expect(?:ed|s)? (?:the merger )?to (?:close|be completed|complete)[^.]{0,80}?(first|second|third|fourth|1st|2nd|3rd|4th|end of|early|mid|late)?[^.]{0,30}?(20\d\d)",T,re.I)
    e["close_txt"]=m.group(0)[:160] if m else None
    m=re.search(r"(?:approximately|total of)\s*\$\s?([\d.,]+)\s*(million|billion)",T[:60000],re.I)
    e["eqv"]=(float(m.group(1).replace(",",""))*(1e3 if m.group(2).lower()=="billion" else 1)) if m else None
    e["go_private_affiliate"]=bool(re.search(r"SC 13E-?3|Rule 13e-3",T[:80000]))
    out.append(e)
json.dump(out,open(os.path.join(BASE,"data","live_proxy.json"),"w"))
print(len(out),"companies;",sum(1 for e in out if not e["gone"]),"pending")
