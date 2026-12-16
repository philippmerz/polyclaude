
import json,time,requests,re,sys,os,html
UA={"User-Agent":"polyclaude research philipp@merz.page"}
S=requests.Session(); S.headers.update(UA)
os.makedirs("data/raw",exist_ok=True)
def get(u):
  fn="data/raw/"+re.sub(r"[^A-Za-z0-9]","_",u)[-180:]
  if os.path.exists(fn): return open(fn,encoding="utf8",errors="ignore").read()
  for t in range(4):
    try:
      r=S.get(u,timeout=30); time.sleep(0.12)
      if r.status_code==200:
        open(fn,"w").write(r.text); return r.text
      if r.status_code==404: return ""
    except Exception: time.sleep(2)
  return ""
def text(h):
  h=re.sub(r"(?is)<(script|style).*?</\1>"," ",h); h=re.sub(r"<[^>]+>"," ",h); h=html.unescape(h)
  return re.sub(r"\s+"," ",h)
F=json.load(open("data/oddlot_filings.json"))
F=[e for e in F if re.search(r"\(([A-Z.\-]{1,6})(,|\))",e["name"].split("(CIK")[0])]
subs={}
rows=[]
for k,e in enumerate(F):
  cik=e["cik"].lstrip("0"); a=e["adsh"].replace("-","")
  # offer doc: prefer a1a/a1i
  docs=sorted(e["docs"],key=lambda d:(0 if re.search(r"a1a|a1i|a-1-a|a\(1\)\(a\)|a1\.htm|offer",d,re.I) else 1,d))
  off=text(get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{a}/{docs[0]}"))[:60000]
  e["offer_head"]=off[:40000]
  if cik not in subs:
    j=get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    try: subs[cik]=json.loads(j)
    except Exception: subs[cik]=None
  sj=subs[cik]; ams=[]
  if sj:
    recs=[sj["filings"]["recent"]]
    if sj["filings"]["recent"]["filingDate"] and min(sj["filings"]["recent"]["filingDate"])>e["date"]:
      for fl in sj["filings"].get("files",[]):
        if fl.get("filingTo","9999")>=e["date"] and fl.get("filingFrom","0000")<=str(int(e["date"][:4])+1)+e["date"][4:]:
          try: recs.append(json.loads(get("https://data.sec.gov/submissions/"+fl["name"])))
          except Exception: pass
    for rec in recs:
     for f,d,ad,pd in zip(rec["form"],rec["filingDate"],rec["accessionNumber"],rec["primaryDocument"]):
      if f=="SC TO-I/A" and e["date"]<=d<=str(int(e["date"][:4])+1)+e["date"][4:]: ams.append((d,ad,pd))
    e["tickers"]=sj.get("tickers"); e["exchanges"]=sj.get("exchanges")
  ams.sort()
  # keep amendments within 150 days
  import datetime as dt
  d0=dt.date.fromisoformat(e["date"])
  ams=[x for x in ams if (dt.date.fromisoformat(x[0])-d0).days<=150]
  e["amendments"]=[x[0] for x in ams]
  # read last two amendments' full index docs
  am_txt=""
  for d,ad,pd in ams[-4:]:
    idx=get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{ad.replace('-','')}/index.json")
    try: items=json.loads(idx)["directory"]["item"]
    except Exception: items=[]
    for it in items:
      nm=it["name"]
      if nm.lower().endswith((".htm",".html",".txt")) and "index" not in nm.lower():
        am_txt+=" ||| "+d+" "+nm+" :: "+text(get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{ad.replace('-','')}/{nm}"))[:30000]
  e["am_txt"]=am_txt[:160000]
  rows.append(e)
  if k%25==0: print(k,len(F),file=sys.stderr)
json.dump(rows,open("data/oddlot_docs2.json","w"))
print("done",len(rows))
