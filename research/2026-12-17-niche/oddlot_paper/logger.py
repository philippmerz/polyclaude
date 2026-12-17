#!/usr/bin/env python3
"""Odd-lot tender paper logger (log-only, no orders). Idempotent; safe to run at any time.
Scans EDGAR full-text search for SC TO-I filings with odd-lot language over the last N days,
parses the guaranteed price, records the first close after filing, and logs qualification.
Usage: python logger.py [days_back]   (default 10)."""
import json,re,sys,os,time,html,hashlib,datetime as dt
import requests
HERE=os.path.dirname(os.path.abspath(__file__)); LOG=os.path.join(HERE,"log"); os.makedirs(LOG,exist_ok=True)
spec=open(os.path.join(HERE,"SPEC.md"),"rb").read()
if hashlib.sha256(spec).hexdigest()!=open(os.path.join(HERE,"SPEC.sha256")).read().split()[0]: sys.exit("SPEC.md changed; refusing to run")
UA={"User-Agent":"polyclaude research philipp@merz.page"}
num=r"\$\s?([0-9]{1,4}(?:,[0-9]{3})*(?:\.[0-9]{1,4})?)"
def f(x): return float(x.replace(",",""))
def txt(h): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"(?is)<(script|style).*?</\1>"," ",h))))
days=int(sys.argv[1]) if len(sys.argv)>1 else 10
end=dt.date.today(); start=end-dt.timedelta(days)
seen_fn=os.path.join(LOG,"candidates.jsonl"); seen=set()
if os.path.exists(seen_fn): seen={json.loads(l)["adsh"] for l in open(seen_fn)}
hits={}
for q in ['"odd lot"','"odd lots"']:
  for form in ["SC TO-I","SC 13E3"]:
    r={}
    for k in range(4):  # EFTS sometimes returns an error body without "hits"; retry, then fail loudly
      try: r=requests.get("https://efts.sec.gov/LATEST/search-index",params={"q":q,"forms":form,"dateRange":"custom","startdt":str(start),"enddt":str(end)},headers=UA,timeout=30).json()
      except Exception as ex: r={"error":repr(ex)}
      if "hits" in r: break
      time.sleep(2*(k+1))
    if "hits" not in r: sys.exit(f"EFTS search failed for {q} {form}: {str(r)[:200]}")
    for h in r["hits"]["hits"]:
      s=h["_source"]
      if s["form"] not in ("SC TO-I","SC 13E3"): continue
      hits.setdefault(s["adsh"],{"adsh":s["adsh"],"date":s["file_date"],"name":s["display_names"][0],"cik":s["ciks"][0],"docs":[]})["docs"].append(h["_id"].split(":",1)[1])
    time.sleep(0.2)
for a,e in hits.items():
  if a in seen: continue
  cik=e["cik"].lstrip("0"); docs=sorted(e["docs"],key=lambda d:(0 if re.search(r"a1a|a1i|offer",d,re.I) else 1,d))
  t=txt(requests.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-','')}/{docs[0]}",headers=UA,timeout=30).text)[:40000]
  m=re.search(r"not (?:greater|more) than "+num+r"\s*(?:per share)?,?\s*(?:nor|or|and not) (?:less|lower) than "+num,t,re.I)
  m2=re.search(r"not (?:less|lower) than "+num+r"\s*(?:per share)?,?\s*(?:nor|or|and not) (?:greater|more|higher) than "+num,t,re.I)
  m3=re.search(r"(?:at|for) a (?:cash )?(?:purchase )?price (?:of )?"+num+r"\s*(?:net )?per share",t,re.I)
  G=f(m.group(2)) if m else f(m2.group(1)) if m2 else f(m3.group(1)) if m3 else None
  tick=re.search(r"\(([A-Z.\-]{1,6})(?:,|\))",e["name"].split("(CIK")[0]); tick=tick.group(1) if tick else None
  flags=[k for k,p in {"unlisted":r"no established (public )?trading market|not listed on (a|any) national securities exchange","nonUSD":r"C\$|Cdn\$|Canadian dollars","fund":r"\b(closed-end|interval fund|business development company)\b"}.items() if re.search(p,t,re.I)]
  row=dict(e,ticker=tick,G=G,flags=flags,logged_at=str(dt.datetime.now()))
  if tick and G and not flags:
    try:
      import yfinance as yf
      px=yf.Ticker(tick).history(start=e["date"],auto_adjust=False)
      px=px[px.index.date>dt.date.fromisoformat(e["date"])]
      if len(px): row.update(T0=str(px.index[0].date()),T0_close=float(px.Close.iloc[0]),fill=float(px.Close.iloc[0])*1.005,qualifies=bool(float(px.Close.iloc[0])*1.005<=G))
    except Exception as ex: row["px_error"]=str(ex)[:200]
  if "T0" in row or flags or not tick or not G:   # only freeze a row once T0 is known (or it is ineligible)
    open(seen_fn,"a").write(json.dumps(row)+"\n")
  time.sleep(0.2)
print(f"scanned {len(hits)} filings {start}..{end}; log {seen_fn}")
