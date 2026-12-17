# Survivorship-free universe: every SC TO-T / SC 14D9 / PREM14A / DEFM14A / 25-NSE / 15-12* filing from EDGAR full-index
import sys,gzip,json,os
sys.path.insert(0,os.path.dirname(__file__)); from common import *
FORMS={"SC TO-T","SC TO-T/A","SC 14D9","SC 14D9/A","PREM14A","DEFM14A","25-NSE","15-12B","15-12G","15-15D","SC 13E3","8-K"}
KEEP8K=False
rows=[]
for y in range(2010,2027):
    for q in (1,2,3,4):
        if y==2026 and q>4: break
        u=f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.gz"
        b=get(u,binary=True)
        if not b: print("miss",y,q,file=sys.stderr); continue
        try: t=gzip.decompress(b).decode("latin1")
        except Exception: t=b.decode("latin1")
        n=0
        for line in t.splitlines():
            f=line[:12].strip()
            # form.idx: Form Type(12) Company Name(62) CIK(12) Date(12) File
            parts=line.split()
            if len(parts)<5: continue
            # robust parse: last 3 tokens are cik date file
            fn=parts[-1]; d=parts[-2]; cik=parts[-3]
            if not fn.startswith("edgar/"): continue
            head=line[:line.rfind(cik)].rstrip()
            form=None
            for F_ in FORMS:
                if head.startswith(F_+" ") : form=F_ if (form is None or len(F_)>len(form)) else form
            if not form or form=="8-K": continue
            name=head[len(form):].strip()
            rows.append({"form":form,"name":name,"cik":cik,"date":d,"file":fn}); n+=1
        print(y,q,n,file=sys.stderr)
json.dump(rows,open(os.path.join(BASE,"data","idx.json"),"w"))
from collections import Counter
print(Counter(r["form"] for r in rows))
