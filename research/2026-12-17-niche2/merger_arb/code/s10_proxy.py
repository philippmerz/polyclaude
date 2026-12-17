# Long-form cash mergers: every DEFM14A 2010-2026 containing "in cash, without interest" (EDGAR full-text search),
# parse cash price, stock/CVR flags, "latest practicable date" closing price; outcome from company's own EDGAR history.
import sys,json,os,re,datetime as dt,time
sys.path.insert(0,os.path.dirname(__file__)); from common import *
LIST=os.path.join(BASE,"data","proxy_list.json")
if not os.path.exists(LIST):
    L={}
    for y in range(2010,2027):
        for half in (("01-01","06-30"),("07-01","12-31")):
            frm=0
            tries=0
            while True:
                try:
                    d=S.get("https://efts.sec.gov/LATEST/search-index",params={"q":'"in cash, without interest"',"forms":"DEFM14A","dateRange":"custom","startdt":f"{y}-{half[0]}","enddt":f"{y}-{half[1]}","from":frm},timeout=30).json()
                except Exception: d={}
                if "hits" not in d:
                    tries+=1; time.sleep(3*tries)
                    if tries>5: print("EFTS fail",y,half,frm,file=sys.stderr); break
                    continue
                hits=d["hits"]["hits"]
                for h in hits:
                    s=h["_source"]
                    if s.get("file_type")!="DEFM14A": continue
                    L.setdefault(s["adsh"],{"adsh":s["adsh"],"date":s["file_date"],"cik":s["ciks"][0],"name":s["display_names"][0],"doc":h["_id"].split(":",1)[1],"sics":s.get("sics")})
                frm+=len(hits); time.sleep(0.15)
                if not hits or frm>=d["hits"]["total"]["value"]: break
    json.dump(list(L.values()),open(LIST,"w")); print("list",len(L),file=sys.stderr)
L=json.load(open(LIST))
SH=os.environ.get("SH","0/1"); a_,b_=map(int,SH.split("/"))
L=[e for i,e in enumerate(sorted(L,key=lambda e:e["date"])) if i%b_==a_]
OUT=os.path.join(BASE,"data",f"proxy_parsed_s{a_}.jsonl")
done=set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)["adsh"])
MON="(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE=MON+r"\s+\d{1,2},\s+\d{4}"
def pdate(s):
    try: return dt.datetime.strptime(re.sub(r"\s+"," ",s),"%B %d, %Y").date().isoformat()
    except Exception: return None
f=open(OUT,"a")
for k,e in enumerate(L):
    if e["adsh"] in done: continue
    cik=int(e["cik"]); a=e["adsh"].replace("-","")
    h=get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{a}/{e['doc']}",cache=False)
    T=text(h); n=len(T)
    head=T[:150000]
    vals=[float(m.group(1).replace(",","")) for m in re.finditer(r"right to receive\s+(?:an amount in cash equal to\s+)?\$\s?([\d,]*\d\.\d+|[\d,]*\d)\s*(?:per share\s*)?(?:in cash)?,?\s*(?:in cash,?\s*)?without interest",head)]
    if not vals: vals=[float(m.group(1).replace(",","")) for m in re.finditer(r"\$\s?([\d,]*\d\.\d+)\s*per share,?\s*in cash,?\s*without interest",head)]
    import collections
    e["cash"]=collections.Counter(vals).most_common(1)[0][0] if vals else None
    e["cash_alts"]=sorted(set(vals))[:5]
    e["stock"]=bool(re.search(r"exchange ratio|fraction of a share of|shares? of (?:Parent|Acquirer|Buyer)[’' ]*s? (?:common|ordinary) stock for each",head[:60000],re.I))
    e["cvr"]=bool(re.search(r"contingent value right|\bCVR\b",head[:60000]))
    e["e13"]=bool(re.search(r"Rule 13e-3|Schedule 13E-3",head[:80000]))
    e["spac"]=bool(re.search(r"trust account|business combination",head[:30000],re.I))
    e["reit_or_fund"]=bool(re.search(r"\bREIT\b|real estate investment trust|closed-end fund",head[:20000]))
    qs=[]
    for m in re.finditer(r"(?:On|on|As of|as of)\s+(?P<d>"+DATE+r")\s*,?(?P<c>[^$]{0,260}?)(?:closing|reported sale|last sale|last reported)[^$]{0,160}?\$\s?(?P<p>[\d,]+(?:\.\d+)?)",T):
        d=pdate(m.group("d"))
        if d: qs.append({"d":d,"p":float(m.group("p").replace(",","")),"ctx":m.group("c")[:220]})
    e["quotes"]=qs[:20]
    m=re.search(r"(?:approximately|aggregate of approximately)\s*\$\s?([\d.,]+)\s*(million|billion)",head[:60000])
    e["eqv_txt"]=(float(m.group(1).replace(",",""))*(1e3 if m.group(2)=="billion" else 1)) if m else None
    m=re.search(r"expect\w*\s+(?:that\s+)?(?:the\s+)?(?:merger|Merger|transaction|Transaction)\s+(?:will|to)\s+(?:close|be completed|be consummated|complete)[^.]{0,120}",head)
    e["close_txt"]=m.group(0)[:200] if m else None
    e["len"]=n
    f.write(json.dumps(e)+"\n"); f.flush()
    if k%25==0: print(k,len(L),file=sys.stderr)
print("done")
