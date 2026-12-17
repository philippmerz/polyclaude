# Outcomes for every parsed SC TO-T: completion (target 25/15 filing), close date, bumps (SC TO-T/A), shares outstanding (XBRL dei), failure exit price.
import sys,json,os,re,datetime as dt
sys.path.insert(0,os.path.dirname(__file__)); from common import *
IN=os.path.join(BASE,"data",os.environ.get("S5IN","tender_parsed.jsonl"))
OUT=os.path.join(BASE,"data",os.environ.get("S5OUT","tender_outcomes.json"))
idx=json.load(open(os.path.join(BASE,"data","idx.json")))
am={}
for r in idx:
    if r["form"] in("SC TO-T/A","SC 14D9/A","SC 14D9"):
        am.setdefault(r["cik"].lstrip("0"),[]).append(r)
def D(s): return dt.date.fromisoformat(s)
NEED=["0000"]
def allfilings(cik):
    j=get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    try: sj=json.loads(j)
    except Exception: return None,[]
    recs=[sj["filings"]["recent"]]
    rd=sj["filings"]["recent"]["filingDate"]
    if (not rd) or min(rd)>NEED[0]:
        for fl in sj["filings"].get("files",[]):
            if fl.get("filingTo","9999")<NEED[0]: continue
            try: recs.append(json.loads(get("https://data.sec.gov/submissions/"+fl["name"])))
            except Exception: pass
    F=[]
    for rec in recs:
        for f,d,a,pd in zip(rec["form"],rec["filingDate"],rec["accessionNumber"],rec["primaryDocument"]): F.append((d,f,a,pd))
    F.sort(); return sj,F
def shares_xbrl(cik,before):
    j=get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityCommonStockSharesOutstanding.json")
    try: u=json.loads(j)["units"]["shares"]
    except Exception: return None
    c=[x for x in u if x.get("end") and x["end"]<=before]
    if not c: return None
    c.sort(key=lambda x:(x["end"],x.get("filed","")))
    last=c[-1]["end"]; return sum(x["val"] for x in c if x["end"]==last and x.get("filed")==c[-1].get("filed")) if False else c[-1]["val"]
rows=[json.loads(l) for l in open(IN)]
SH=os.environ.get("S5SHARD")
if SH: rows=[r for i,r in enumerate(rows) if i%int(SH.split("/")[1])==int(SH.split("/")[0])]
res=[]
for k,e in enumerate(rows):
    sc=e.get("subj_cik")
    if not sc: res.append(e); continue
    F0=e["date"]
    NEED[0]=F0
    sj,F=allfilings(sc)
    e["subj_name2"]=sj.get("name") if sj else None
    e["tickers_now"]=sj.get("tickers") if sj else None
    e["exch_now"]=sj.get("exchanges") if sj else None
    e["sic"]=sj.get("sic") if sj else None
    win=[x for x in F if F0<=x[0]<=(D(F0)+dt.timedelta(days=540)).isoformat()]
    dl=[x for x in win if x[1] in("25-NSE","25","15-12B","15-12G","15-15D")]
    e["delist_date"]=dl[0][0] if dl else None
    e["delist_form"]=dl[0][1] if dl else None
    e["later_10q"]=[x[0] for x in F if x[1] in("10-Q","10-K") and x[0]>(D(F0)+dt.timedelta(days=200)).isoformat()][:1]
    # was it exchange listed before? any 25-NSE ever or 10-K mentions; approximate via 8-A12B or 25-NSE existence
    e["ever_8a12b"]=any(x[1].startswith("8-A12B") for x in F)
    e["n_filings"]=len(F)
    # amendments of this tender within 400d: bumps and termination
    ams=[r for r in am.get(sc.lstrip("0"),[]) if F0<=r["date"]<=(D(F0)+dt.timedelta(days=400)).isoformat() and r["form"]=="SC TO-T/A"]
    # SC TO-T/A are indexed under subject too
    bump=[];term=False;last_am=None
    for r in sorted(ams,key=lambda r:r["date"])[-3:]:
        a=r["file"].split("/")[-1].replace(".txt","")
        h=get(f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{a.replace('-','')}/{a}-index.htm")
        docs=[d for d in re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:htm|html|txt))"',h,re.I) if not d.endswith("-index.htm")]
        if not docs: continue
        docs=[d for d in docs if not d.lower().endswith(".txt")] or docs
        T=text(get("https://www.sec.gov"+docs[0]))[:60000]
        last_am=r["date"]
        for m in re.finditer(r"\$\s?([\d,]+(?:\.\d+)?)\s*per Share,?\s*net to the seller",T): bump.append(float(m.group(1).replace(",","")))
        for m in re.finditer(r"increas\w*\s+(?:the\s+)?(?:Offer Price|offer price|price to be paid|purchase price)[^$]{0,120}?to\s+\$\s?([\d,]+(?:\.\d+)?)",T):
            bump.append(float(m.group(1).replace(",","")))
        if re.search(r"(?:terminated|withdrawn|withdrew|termination of) the Offer|Offer (?:was|has been) (?:terminated|withdrawn)|terminate[ds]? the Offer",T): term=(r["date"])
    e["bumps"]=bump; e["terminated"]=term; e["last_am"]=last_am; e["n_am"]=len(ams)
    q=[x for x in e.get("quotes",[]) if x["d"]<=F0]
    e["sh_xbrl"]=shares_xbrl(sc,F0) if q else None
    res.append(e)
    if k%25==0: print(k,len(rows),file=sys.stderr)
json.dump(res,open(OUT,"w"))
print("done",len(res))
