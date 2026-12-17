# Parse every original SC TO-T (third-party tender) 2010-2026: subject, offer price, CVR/stock flags,
# quoted closing prices (unaffected + post-announcement), deal size, tax language; then outcome from subject's EDGAR history.
import sys,json,os,re,datetime as dt
sys.path.insert(0,os.path.dirname(__file__)); from common import *
idx=json.load(open(os.path.join(BASE,"data","idx.json")))
OUT=os.path.join(BASE,"data",os.environ.get("S2OUT","tender_parsed.jsonl"))
MIND=os.environ.get("S2MIN","0000")
done=set()
import glob as _g
for fn_ in _g.glob(os.path.join(BASE,"data","tender_parsed*.jsonl")):
    for l in open(fn_):
        try: done.add(json.loads(l)["adsh"])
        except Exception: pass
SH=os.environ.get("S2SHARD")
orig={}
for r in idx:
    if r["form"]=="SC TO-T" and r["date"]>=MIND:
        a=r["file"].split("/")[-1].replace(".txt","")
        orig.setdefault(a,r)
print("SC TO-T originals",len(orig),file=sys.stderr)
MON="(January|February|March|April|May|June|July|August|September|October|November|December)"
DATE=MON+r"\s+\d{1,2},\s+\d{4}"
def pdate(s):
    try: return dt.datetime.strptime(re.sub(r"\s+"," ",s.replace(" ,",",")),"%B %d, %Y").date().isoformat()
    except Exception: return None
def parse_header(cik,a):
    h=get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a.replace('-','')}/{a}-index.htm")
    t=text(h)
    subj=re.search(r"Subject\)?\s*.*?CIK:?\s*(\d+)",t)
    m=re.search(r"\(Subject\)",t)
    # index page lists blocks 'COMPANY NAME (Subject) (0000xxxx)' or 'Subject Company' style
    sc=None; sn=None
    for mm in re.finditer(r"([^()]{2,120}?)\s*\((Subject|Filed by|Filer)\)\s*\(?CIK\s*:?\s*0*(\d+)",t):
        if mm.group(2)=="Subject": sc=mm.group(3); sn=mm.group(1).strip()
    if not sc:
        mm=re.search(r"([A-Za-z0-9 .,&'\-]{2,120}?)\s*\(Subject\).{0,200}?CIK\s*:?\s*0*(\d+)",t)
        if mm: sc=mm.group(2); sn=mm.group(1).strip()
    docs=re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:htm|html|txt))"',h,re.I)
    return sc,sn,docs,t[:3000]
NUM=r"\$\s?([\d,]+(?:\.\d+)?)"
rows=open(OUT,"a")
for k,(a,r) in enumerate(sorted(orig.items(),key=lambda x:x[1]["date"])):
    if a in done: continue
    if SH and (k % int(SH.split("/")[1]))!=int(SH.split("/")[0]): continue
    try:
        sc,sn,docs,hdr=parse_header(r["cik"],a)
        docs=[d for d in docs if not d.endswith("-index.htm")]
        # rank docs: offer to purchase first
        def rk(d):
            dl=d.lower()
            if re.search(r"a1a|a1i|a\(1\)\(a\)|ex99a1|ex-99\.?a\.?1|ex99-a1|offer|d\d+dex99a1a|exa1a|ex-99a1a",dl): return 0
            return 2
        docs=sorted(set(docs),key=lambda d:(rk(d),d))
        if any(not d.lower().endswith(".txt") for d in docs): docs=[d for d in docs if not d.lower().endswith(".txt")]
        T=""
        for d in docs[:3]:
            T+=" "+text(get("https://www.sec.gov"+d))
            if re.search(r"net to the seller",T,re.I) and len(T)>50000: break
        T=T[:900000]
        e={"adsh":a,"date":r["date"],"idx_name":r["name"],"subj_cik":sc,"subj_name":sn,"len":len(T)}
        m=re.search(NUM+r"\s*(?:per Share|per share)[^.]{0,80}?net to the (?:seller|holder)",T,re.I) or re.search(r"(?:price of|offer price of)\s*"+NUM+r"\s*per (?:share|Share)",T)
        e["offer"]=float(m.group(1).replace(",","")) if m else None
        head=T[:20000]
        e["cvr"]=bool(re.search(r"contingent value right|\bCVR\b",head,re.I))
        e["stock"]=bool(re.search(r"(?:exchange ratio|fraction of a share|shares? of (?:common stock|ordinary shares) of (?:Parent|Purchaser))",head,re.I)) and not re.search(r"net to the seller in cash",head[:8000],re.I)
        e["financing_cond"]=bool(re.search(r"Financing (?:Condition|Proceeds Condition)",T))
        e["no_financing_cond"]=bool(re.search(r"(?:not|no)\s+(?:subject to|conditioned upon)\s+(?:any\s+)?financing",T,re.I))
        qs=[]
        for mm in re.finditer(r"On\s+(?P<d>"+DATE+r")\s*,(?P<c>[^.$]{0,260}?)(?:closing|reported sale|last sale|last reported)[^.$]{0,120}?\$\s?(?P<p>[\d,]+(?:\.\d+)?)",T):
            d=pdate(mm.group("d"))
            if d: qs.append({"d":d,"p":float(mm.group("p").replace(",","")),"ctx":(mm.group("c")[:200])})
        e["quotes"]=qs[:12]
        mm=re.search(r"(?:approximately|aggregate of approximately|total of approximately)\s*"+NUM+r"\s*(million|billion)",T,re.I)
        e["funds"]=(float(mm.group(1).replace(",",""))*(1e3 if mm.group(2).lower()=="billion" else 1)) if mm else None
        mm=re.search(r"([\d,]{5,})\s+(?:Shares|shares)[^.]{0,60}?(?:issued and outstanding|outstanding)",T)
        e["shares_out"]=float(mm.group(1).replace(",","")) if mm else None
        # tax treatment for non-US holders
        nu=[m_.start() for m_ in re.finditer(r"Non-U\.?S\.? Holder",T)]
        seg=" ".join(T[max(0,i-200):i+1500] for i in nu[:6])
        e["tax_wh30"]=bool(re.search(r"30%|thirty percent",seg)) and bool(re.search(r"dividend|withh",seg,re.I))
        e["tax_gain_exempt"]=bool(re.search(r"generally will not be subject to (?:U\.S\. federal income|United States federal income)",seg,re.I))
        e["tax_seg"]=seg[:1500]
        e["docs"]=docs[:3]
        rows.write(json.dumps(e)+"\n"); rows.flush()
    except Exception as ex:
        print("ERR",a,ex,file=sys.stderr)
    if k%25==0: print(k,len(orig),file=sys.stderr)
print("done")
