
import json,re,collections,datetime as dt
R=json.load(open("data/oddlot_docs2.json"))
MON="(January|February|March|April|May|June|July|August|September|October|November|December)"
num=r"\$\s?([0-9]{1,4}(?:,[0-9]{3})*(?:\.[0-9]{1,4})?)"
def f(x): return float(x.replace(",",""))
out=[]
for r in R:
  h=r["offer_head"]; H=h[:40000]
  e=dict(adsh=r["adsh"],date=r["date"],name=r["name"].split("(CIK")[0].strip(),cik=r["cik"],tickers=r.get("tickers"),exch=(r.get("exchanges") or [None])[0],sics=r.get("sics"))
  m=re.search(r"not (?:greater|more) than "+num+r"\s*(?:per share)?,?\s*(?:nor|or|and not) (?:less|lower) than "+num,H,re.I)
  m2=re.search(r"not (?:less|lower) than "+num+r"\s*(?:per share)?,?\s*(?:nor|or|and not) (?:greater|more|higher) than "+num,H,re.I)
  m3=re.search(r"(?:at|for) a (?:cash )?(?:purchase )?price (?:of )?"+num+r"\s*(?:net )?per share",H,re.I)
  if m: e.update(type="dutch",hi=f(m.group(1)),lo=f(m.group(2)))
  elif m2: e.update(type="dutch",lo=f(m2.group(1)),hi=f(m2.group(2)))
  elif m3: e.update(type="fixed",lo=f(m3.group(1)),hi=f(m3.group(1)))
  else: e.update(type="unknown")
  mx=re.search(r"expire[sd]? at ([^.]{0,90}?)"+MON+r"\s+(\d{1,2}),\s+(\d{4})",H,re.I)
  if mx:
    try: e["expire"]=str(dt.datetime.strptime(f"{mx.group(2)} {mx.group(3)} {mx.group(4)}","%B %d %Y").date())
    except Exception: pass
  e["oddlot"]=bool(re.search(r"odd[ -]lot",h,re.I))
  a=r["am_txt"]
  e["n_am"]=len(r["amendments"]); e["last_am"]=r["amendments"][-1] if r["amendments"] else None
  fp=None
  for pat in [r"final (?:purchase )?price (?:of |was |is )?"+num, r"(?:accepted|accept) for (?:purchase|payment)[^.]{0,250}?(?:at|for) (?:a|the) (?:final )?(?:purchase )?price of "+num, r"purchase price (?:of|was|is) "+num+r"\s*per share[^.]{0,200}?(?:accepted|validly tendered)"]:
    ms=list(re.finditer(pat,a,re.I))
    if ms: fp=f(ms[-1].group(1)); break
  e["final"]=fp
  e["terminated"]=bool(re.search(r"(has|have) (been )?terminated the (tender )?offer|termination of the (tender )?offer|withdr[ae]w(n)? the (tender )?offer|offer (was|has been) terminated",a,re.I))
  e["final_flag"]=bool(re.search(r"final amendment reporting the results[^:]{0,5}:\s*(x|ý|☒|þ|⌧)",a,re.I))
  out.append(e)
json.dump(out,open("data/oddlot_parsed2.json","w"),indent=0)
c=collections.Counter(e["type"] for e in out); print(c)
print("expire parsed",sum(1 for e in out if e.get("expire")),"final parsed",sum(1 for e in out if e["final"]),"terminated",sum(e["terminated"] for e in out),"no amendments",sum(1 for e in out if e["n_am"]==0))
# sanity: final within [lo,hi]
bad=[e for e in out if e["final"] and e.get("lo") and not (e["lo"]*0.98<=e["final"]<=e["hi"]*1.02)]
print("final outside range",len(bad)); 
for e in bad[:8]: print(" ",e["name"][:30],e["date"],e["type"],e.get("lo"),e.get("hi"),e["final"])
for e in [x for x in out if x["type"]=="unknown"][:6]: print("UNK",e["name"][:40],e["date"])
