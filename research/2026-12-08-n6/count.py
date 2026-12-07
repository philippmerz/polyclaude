import re,glob
terms={'Inflation 20+':r"\binflation(?:'s|s)?\b",'Job 5+':r"\bjobs?(?:'s)?\b",'AI':r"\bAI\b|\bartificial intelligence\b",'Geopolitical':r"\bgeopolitical\b",'President':r"\bpresidents?(?:'s)?\b",'Family Fight/Feud':r"\bfamily (?:fight|feud)s?\b",'Volatility':r"\bvolatility\b",'Gas':r"\bgas(?:oline)?\b",'Dollar':r"\bdollars?(?:'s)?\b",'Japan/Yen':r"\bjapan(?:ese)?\b|\byen\b"}
for f in sorted(glob.glob('tx/*.txt')):
    t=open(f).read()
    t=re.sub(r'\n\s*\d+\s*\n',' \n',t)  # page numbers
    # split into speaker segments
    segs=re.split(r'\n?([A-Z][A-Z\.\'\- ]{2,40})\.\s',t)
    chair=[]
    for i in range(1,len(segs)-1,2):
        if 'WARSH' in segs[i] or 'POWELL' in segs[i]: chair.append(segs[i+1])
    c=' '.join(chair)
    words=len(c.split())
    out=[]
    for k,p in terms.items():
        flags=0 if k=='AI' else re.I
        out.append(f"{k}={len(re.findall(p,c,flags))}")
    print(f[3:12],words,' '.join(out))
