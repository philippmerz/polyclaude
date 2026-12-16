
import json,time,requests,re,sys
UA={"User-Agent":"polyclaude research philipp@merz.page"}
out={}
for q in ['"odd lot"','"odd lots"','"odd-lot"']:
  for y in range(2008,2027):
    frm=0
    while True:
      u="https://efts.sec.gov/LATEST/search-index"
      p={"q":q,"forms":"SC TO-I","dateRange":"custom","startdt":f"{y}-01-01","enddt":f"{y}-12-31","from":frm}
      for t in range(4):
        try:
          r=requests.get(u,params=p,headers=UA,timeout=30); d=r.json(); break
        except Exception as e: time.sleep(2)
      else: break
      hits=d["hits"]["hits"]
      for h in hits:
        s=h["_source"]; adsh=s["adsh"]
        if s["form"]!="SC TO-I": continue
        e=out.setdefault(adsh,{"adsh":adsh,"date":s["file_date"],"name":s["display_names"][0],"cik":s["ciks"][0],"sics":s.get("sics"),"docs":[]})
        doc=h["_id"].split(":",1)[1]
        if doc not in e["docs"]: e["docs"].append(doc)
      frm+=len(hits)
      if len(hits)==0 or frm>=d["hits"]["total"]["value"] or frm>=1000: break
      time.sleep(0.15)
  print(q,len(out),file=sys.stderr)
json.dump(list(out.values()),open("data/oddlot_filings.json","w"))
tick=[e for e in out.values() if re.search(r"\(([A-Z.\-]{1,6})(,|\))",e["name"].split("(CIK")[0])]
print(len(out),"filings;",len(tick),"with ticker")
