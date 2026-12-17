# Deal-type and tax flags from the cached Offer to Purchase text (no network if cached).
import sys,json,os,re
sys.path.insert(0,os.path.dirname(__file__)); from common import *
rows=[json.loads(l) for l in open(os.path.join(BASE,"data","tender_all.jsonl"))]
out={}
for e in rows:
    T=""
    for d in e.get("docs",[])[:3]:
        T+=" "+text(get("https://www.sec.gov"+d))
    head=T[:40000]
    f={}
    f["merger_agmt"]=bool(re.search(r"Agreement and Plan of Merger|Merger Agreement|Transaction Agreement|Tender Offer Agreement|Acquisition Agreement",head))
    f["partial"]=bool(re.search(r"up to (?:an aggregate of )?[\d,]+ (?:of the (?:outstanding |issued and outstanding )?)?(?:Shares|shares|Units|units)|partial tender|maximum of [\d,]+ (?:Shares|Units)",head))
    f["unsolicited"]=bool(re.search(r"unsolicited|has not been approved by the (?:Company|board)|Board (?:has )?recommend\w* (?:that you )?(?:reject|not tender)|hostile",head,re.I)) and not f["merger_agmt"]
    f["mini"]=bool(re.search(r"mini-tender|below (?:the )?(?:current )?market price|less than the current market price",head,re.I))
    f["units_lp"]=bool(re.search(r"\bUnits\b|limited partnership interests|non-traded|no established public trading market|no public market",head,re.I))
    f["min_cond"]=bool(re.search(r"Minimum (?:Tender|Condition)",head))
    f["fin_cond"]=bool(re.search(r"Financing Condition|conditioned upon (?:Parent|Purchaser|Buyer)(?:'s)? (?:obtaining|receiving) financing",T,re.I))
    f["no_fin_cond"]=bool(re.search(r"(?:offer is )?not (?:subject to|conditioned (?:up)?on) (?:any )?financing",T,re.I))
    f["regulatory_hsr"]=bool(re.search(r"HSR Act|Hart-Scott-Rodino",head))
    f["cfius"]=bool(re.search(r"CFIUS",T))
    f["e13"]=bool(re.search(r"Rule 13e-3|Schedule 13E-3|13E-3",T[:200000]))
    # tax for non-US holders
    i=T.find("Non-U.S. Holder"); i2=T.find("Non-U.S. Holders",i+100) if i>=0 else -1
    seg=""
    for m in re.finditer(r"(?:Consequences|Considerations)[^.]{0,40}to Non-U\.S\. Holders|Non-U\.S\. Holders\.? (?:A |Any )?(?:gain|Payments)",T):
        seg=T[m.start():m.start()+5000]; break
    if not seg and i>=0: seg=T[i:i+6000]
    f["tax_has_seg"]=bool(seg)
    f["tax_gain_exempt"]=bool(re.search(r"(?:generally )?will not be subject to (?:U\.S\.|United States) federal income tax|not be subject to (?:U\.S\.|United States) federal income (?:or withholding )?tax on (?:any )?gain",seg))
    f["tax_dividend"]=bool(re.search(r"treated as (?:a )?dividend|Section 302|Section 304|dividend equivalent",seg))
    f["tax_wh30_gross"]=bool(re.search(r"(?:withhold|withholding)[^.]{0,120}30%[^.]{0,120}gross (?:proceeds|amount)|30%[^.]{0,80}of the gross proceeds",seg))
    f["tax_firpta"]=bool(re.search(r"United States real property holding corporation|USRPHC|FIRPTA",seg))
    f["tax_backup"]=bool(re.search(r"backup withholding",T))
    f["sample_tax"]=seg[:600]
    out[e["adsh"]]=f
json.dump(out,open(os.path.join(BASE,"data","tender_flags.json"),"w"))
import collections
c=collections.Counter()
for f in out.values():
    for k,v in f.items():
        if v is True: c[k]+=1
print(len(out),dict(c))
