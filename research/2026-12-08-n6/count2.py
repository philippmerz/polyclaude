# Chair-only mention counts, speaker = last ALL-CAPS label before each match (fixes count.py segment bug).
import re,glob
terms={'Inflation':(r"\binflation(?:'s|s)?\b",re.I),'Job':(r"\bjobs?(?:'s)?\b",re.I),'AI':(r"\bAI\b|\bartificial intelligence\b",0),'Geopolitical':(r"\bgeopolitical\b",re.I),'President':(r"\bpresidents?(?:'s|’s)?\b",re.I),'FamilyFight':(r"\bfamily (?:fight|feud)s?\b",re.I),'Volatility':(r"\bvolatility\b",re.I),'Gas':(r"\bgas(?:oline)?\b|natural gas",re.I),'Dollar':(r"\bdollars?(?:'s)?\b",re.I),'JapanYen':(r"\bjapan(?:ese)?\b|\byen\b",re.I)}
lab=re.compile(r"([A-Z][A-Z\.'’\- ]{3,40})\. ")
for f in sorted(glob.glob('tx/*.txt')):
    t=re.sub(r'\s+',' ',open(f).read())
    labs=[(m.start(),m.group(1)) for m in lab.finditer(t)]
    def spk(pos):
        s='?'
        for p,l in labs:
            if p>pos: break
            s=l
        return s
    out=[]
    for k,(p,fl) in terms.items():
        n=sum(1 for m in re.finditer(p,t,fl) if ('WARSH' in spk(m.start()) or 'POWELL' in spk(m.start())))
        out.append(f"{k}={n}")
    print(f[3:12],' '.join(out))
