# Long-form cash mergers: outcomes + returns from the "latest practicable date" close in the definitive proxy.
import sys,json,os,re,glob,datetime as dt,collections,time
sys.path.insert(0,os.path.dirname(__file__)); from common import *
import requests
SH=os.environ.get("SH","0/1"); a_,b_=map(int,SH.split("/"))
P={}
for f in glob.glob(os.path.join(BASE,"data","proxy_parsed_s*.jsonl")):
    for l in open(f):
        e=json.loads(l); P[e["adsh"]]=e
P=sorted(P.values(),key=lambda e:e["date"])
P=[e for i,e in enumerate(P) if i%b_==a_]
D=lambda s: dt.date.fromisoformat(s)
def filings(cik,need):
    try: sj=json.loads(get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"))
    except Exception: return None,[]
    recs=[sj["filings"]["recent"]]; rd=recs[0]["filingDate"]
    if (not rd) or min(rd)>need:
        for fl in sj["filings"].get("files",[]):
            if fl.get("filingTo","9999")<need: continue
            try: recs.append(json.loads(get("https://data.sec.gov/submissions/"+fl["name"])))
            except Exception: pass
    F=[]
    for rec in recs:
        for f_,d_ in zip(rec["form"],rec["filingDate"]): F.append((d_,f_))
    return sj,sorted(F)
def shares_xbrl(cik,before):
    j=get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityCommonStockSharesOutstanding.json")
    try: u=json.loads(j)["units"]["shares"]
    except Exception: return None
    c=sorted([x for x in u if x.get("end") and x["end"]<=before],key=lambda x:(x["end"],x.get("filed","")))
    return c[-1]["val"] if c else None
OUT=os.path.join(BASE,"data",f"proxy_out_s{a_}.json")
res=[]
for k,e in enumerate(P):
    if not e.get("cash") or e.get("stock") or e.get("spac"): e["skip"]="noncash"; res.append(e); continue
    F0=e["date"]
    sj,F=filings(e["cik"],(D(F0)-dt.timedelta(days=400)).isoformat())
    if not sj: e["skip"]="nosubs"; res.append(e); continue
    e["tickers_now"]=sj.get("tickers"); e["sic"]=sj.get("sic"); e["name2"]=sj.get("name")
    pre=[d_ for d_,f_ in F if f_ in ("PREM14A","DEFA14A","8-K","SC 13E3","SC TO-C","425") and (D(F0)-dt.timedelta(days=365)).isoformat()<=d_<=F0]
    # announcement = first DEFA14A/8-K cluster before PREM14A
    prem=[d_ for d_,f_ in F if f_=="PREM14A" and (D(F0)-dt.timedelta(days=365)).isoformat()<=d_<=F0]
    lo=(D(prem[0] if prem else F0)-dt.timedelta(days=120)).isoformat()
    da=[d_ for d_,f_ in F if f_ in ("DEFA14A","8-K") and lo<=d_<=(prem[0] if prem else F0)]
    e["ann"]=min(da) if da else None
    dl=[d_ for d_,f_ in F if f_ in ("25-NSE","25","15-12B","15-12G","15-15D","15F-12B","15F-12G") and F0<=d_<=(D(F0)+dt.timedelta(days=720)).isoformat()]
    e["delist"]=dl[0] if dl else None
    e["later_periodic"]=[d_ for d_,f_ in F if f_ in ("10-Q","10-K") and d_>(D(F0)+dt.timedelta(days=270)).isoformat()][:1]
    e["sh_xbrl"]=shares_xbrl(e["cik"],F0)
    res.append(e)
    if k%50==0: print(k,len(P),file=sys.stderr)
json.dump(res,open(OUT,"w")); print("done",len(res))
