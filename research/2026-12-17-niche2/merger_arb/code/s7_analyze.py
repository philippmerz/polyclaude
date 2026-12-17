# Survivorship-free event study of US third-party cash tender offers (SC TO-T) 2010-2026.
import sys,json,os,re,glob,math,datetime as dt,random,collections
sys.path.insert(0,os.path.dirname(__file__)); from common import *
import numpy as np, requests
R=[]
for f in sorted(glob.glob(os.path.join(BASE,"data","tender_out_s*.json"))): R+=json.load(open(f))
FL=json.load(open(os.path.join(BASE,"data","tender_flags.json")))
D=lambda s: dt.date.fromisoformat(s)
BH={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
PXC=os.path.join(BASE,"data","yahoo_break_px.json"); pxc=json.load(open(PXC)) if os.path.exists(PXC) else {}
def yclose(tk,day,after=3):
    key=f"{tk}|{day}"
    if key not in pxc:
        p1=int(dt.datetime.combine(D(day)-dt.timedelta(days=10),dt.time()).timestamp()); p2=int(dt.datetime.combine(D(day)+dt.timedelta(days=40),dt.time()).timestamp())
        try:
            j=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?period1={p1}&period2={p2}&interval=1d",headers=BH,timeout=20).json()["chart"]["result"][0]
            z=[(dt.datetime.utcfromtimestamp(t).date().isoformat(),c) for t,c in zip(j["timestamp"],j["indicators"]["quote"][0]["close"]) if c]
        except Exception: z=[]
        pxc[key]=z; time.sleep(0.3)
    z=[x for x in pxc[key] if x[0]>day]
    return (z[min(after,len(z)-1)] if z else None)
SIC_BIO={"2834","2835","2836","8731","3841","3845"}
OFFRX=re.compile(r"(?:U\.S\.\s?)?\$\s?\[?([\d,]*\d\.\d+|[\d,]*\d)\]?\s*(?:per|for each)\s+(?:outstanding\s+)?(Shares?|shares?|ADSs?|American Depositary Shares?|Common Shares?|Class A (?:Ordinary |Common )?Shares?|[Oo]rdinary [Ss]hares?|Unit)[^$]{0,160}?\bcash")
def cover_offer(e):
    if not e.get("docs"): return None,None
    T=text(get("https://www.sec.gov"+e["docs"][0]))[:12000]
    best=None
    m2=re.search(r"(?:price|Offer Price|purchase price)\s+per\s+(?:Share|share|ADS)\s+(?:of|equal to)\s+(?:U\.S\.\s?)?\$\s?([\d,]*\d(?:\.\d+)?)",T)
    m1=OFFRX.search(T)
    if m2 and (not m1 or m2.start()<m1.start()): return float(m2.group(1).replace(",","")),"Share"
    for m in OFFRX.finditer(T):
        pre=T[max(0,m.start()-25):m.start()]
        if "par value" in pre or "nominal value" in pre: continue
        v=float(m.group(1).replace(",",""))
        if v<=0: continue
        unit=m.group(2)
        if best is None: best=(v,unit)
        if "AD" in unit or "Depositary" in unit: best=(v,unit); break
    return best if best else (None,None)
PARTRX=re.compile(r"(?:offering to purchase|offer to purchase|to purchase)\s+up to (?:an aggregate of )?[\d,]+|partial tender offer|maximum of [\d,]+ (?:Shares|shares|Units)")
deals=[];drop=collections.Counter();SEEN={};DIS=[]
R.sort(key=lambda e:e["date"])
DROPDETAIL=collections.defaultdict(collections.Counter)
def ann_date(e):
    try: sj=json.loads(get(f"https://data.sec.gov/submissions/CIK{int(e['subj_cik']):010d}.json"))
    except Exception: return None
    recs=[sj["filings"]["recent"]]
    for fl in sj["filings"].get("files",[]):
        fn=os.path.join(RAW,re.sub(r"[^A-Za-z0-9]","_","https://data.sec.gov/submissions/"+fl["name"])[-200:])
        if os.path.exists(fn):
            try: recs.append(json.load(open(fn)))
            except Exception: pass
    lo=(D(e["date"])-dt.timedelta(days=75)).isoformat()
    c=[];k8=[]
    for rec in recs:
        for f_,d_ in zip(rec["form"],rec["filingDate"]):
            if lo<=d_<=e["date"]:
                if f_ in ("SC TO-C","SC14D9C","SC 14D9-C","425","DEFA14A"): c.append(d_)
                if f_=="8-K" and (D(e["date"])-D(d_)).days<=30: k8.append(d_)
    if c: return min(c)
    if k8: return min(k8)
    return None
def dstat(e):
    dl=e.get("delist_date")
    if dl and (D(dl)-D(e["date"])).days<=540: return "delisted"
    if e.get("later_10q"): return "still_filing"
    return "other"
for e in R:
    f=FL.get(e["adsh"],{})
    if not e.get("subj_cik"): drop["no_subject"]+=1; continue
    v,u=cover_offer(e)
    e["_unit"]=u
    if v is not None:
        if e.get("offer") is not None and abs(v/e["offer"]-1)>0.02: drop["_offer_disagree_cover_used"]+=0; DIS.append((e["adsh"],e["offer"],v))
        e["offer"]=v
    if e.get("offer") is None: drop["no_offer"]+=1; DROPDETAIL["no_offer"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    if e.get("stock"): drop["stock"]+=1; DROPDETAIL["stock"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    T0=text(get("https://www.sec.gov"+e["docs"][0]))[:40000] if e.get("docs") else ""
    if PARTRX.search(T0): drop["partial"]+=1; DROPDETAIL["partial"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    if f.get("units_lp") and not f.get("merger_agmt"): drop["units_lp_or_untraded"]+=1; DROPDETAIL["units_lp_or_untraded"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    if f.get("mini"): drop["mini"]+=1; continue
    PRE=re.compile(r"announc|speculation|rumou?r|execution of|entry into|prior to the date of the (?:Merger|Transaction|Acquisition)|unaffected|undisturbed|before (?:the )?(?:Parent|Purchaser|we) (?:and|made|delivered|first)|initial (?:proposal|offer)",re.I)
    preq=[x for x in e.get("quotes",[]) if PRE.search(x["ctx"])]
    last_pre=max([x["d"] for x in preq],default="0000")
    q=[x for x in e.get("quotes",[]) if x["d"]<=e["date"] and (D(e["date"])-D(x["d"])).days<=12 and not PRE.search(x["ctx"]) and x["d"]>last_pre]
    ad=ann_date(e)
    e["_ann"]=ad
    if ad: q=[x for x in q if x["d"]>ad]
    if not q: drop["no_entry_quote"]+=1; DROPDETAIL["no_entry_quote"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    ent=max(q,key=lambda x:x["d"])
    allq=sorted(e.get("quotes",[]),key=lambda x:x["d"])
    una=[x for x in allq if (D(ent["d"])-D(x["d"])).days>=3]
    unaffected=una[0]["p"] if una else None
    off=e["offer"]; ep=ent["p"]
    if not (0.6<=ep/off<=1.15): drop["entry/offer out of range"]+=1; DROPDETAIL["entry/offer out of range"][dstat(e)+("|MA" if f.get("merger_agmt") else "")]+=1; continue
    if e["date"]>"2026-06-30": drop["too_recent"]+=1; continue
    if e["subj_cik"] in SEEN and (D(e["date"])-D(SEEN[e["subj_cik"]])).days<150: drop["duplicate_subject"]+=1; continue
    SEEN[e["subj_cik"]]=e["date"]
    b=[x for x in e.get("bumps",[]) if off*0.95<=x<=off*1.6]
    final=max(b+[off])
    sh=e.get("sh_xbrl")
    eqv=None
    for s_ in (sh,e.get("shares_out")):
        if s_ and 1e6<=s_*off<=1e12: eqv=s_*off/1e6; break
    if eqv is None and e.get("funds") and e["funds"]>=1: eqv=e["funds"]
    dl=e.get("delist_date")
    status=None
    if dl and (D(dl)-D(e["date"])).days<=540: status="completed"
    elif e.get("later_10q"): status="failed"
    elif e.get("terminated"): status="failed"
    else: status="ambiguous"
    x=dict(ann=e.get("_ann"),adsh=e["adsh"],date=e["date"],name=e.get("subj_name2"),cik=e["subj_cik"],entry_d=ent["d"],entry=ep,offer=off,final=final,bumped=final>off,
           unaffected=unaffected,eqv=eqv,status=status,delist=dl,cvr=bool(e.get("cvr")),sic=str(e.get("sic") or ""),tick=(e.get("tickers_now") or [None])[0],
           term=e.get("terminated"),last_am=e.get("last_am"),**{k:f.get(k) for k in ("merger_agmt","unsolicited","no_fin_cond","cfius","e13","tax_gain_exempt","tax_dividend","tax_wh30_gross","tax_firpta","tax_has_seg")})
    x["fin_cond"]=bool(f.get("fin_cond") and not f.get("no_fin_cond"))
    if status=="completed":
        x["exit"]=final; x["exit_d"]=(D(dl)+dt.timedelta(days=2)).isoformat(); x["exit_src"]="offer"
    elif status=="failed":
        td=e.get("terminated") or e.get("last_am") or (D(e["date"])+dt.timedelta(days=60)).isoformat()
        y=yclose(x["tick"],td) if x["tick"] else None
        if y and 0.05*ep<y[1]<3*ep: x["exit"]=y[1]; x["exit_d"]=y[0]; x["exit_src"]="yahoo"
        else:
            x["exit"]=unaffected if unaffected else ep*0.75; x["exit_d"]=(D(td)+dt.timedelta(days=3)).isoformat(); x["exit_src"]="unaffected" if unaffected else "assumed-25%"
    else:
        pass
    deals.append(x)
json.dump(pxc,open(PXC,"w"))
print("DROPS",dict(drop)); print("offer disagreements s2 vs cover (cover used):",len(DIS))
for k,v in DROPDETAIL.items(): print("  ",k,dict(v))
print("status",collections.Counter(d["status"] for d in deals))
json.dump(deals,open(os.path.join(BASE,"data","tender_deals.json"),"w"),default=str)
