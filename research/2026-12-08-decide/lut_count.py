import re,html,glob,collections
for f in sorted(glob.glob('*.html')):
    t=open(f).read()
    title=re.search(r'<title>(.*?)</title>',t,re.S).group(1).strip()
    d=re.search(r'"datePublished"\s*:\s*"([^"]+)"',t)
    s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
    # speaker labels: "Name (hh:mm):"
    labs=list(re.finditer(r'([A-Z][A-Za-z\.\'\-]+(?: [A-Z][A-Za-z\.\'\-]+){0,3}) \( ?(\d{1,2}:\d{2}(?::\d{2})?) ?\):?',s))
    spk=collections.Counter(); tr=collections.Counter(); words=collections.Counter()
    for i,m in enumerate(labs):
        end=labs[i+1].start() if i+1<len(labs) else len(s)
        seg=s[m.end():end]
        n=m.group(1); spk[n]+=1
        tr[n]+=len(re.findall(r'\btrump',seg,re.I)); words[n]+=len(seg.split())
    print('==',f,d and d.group(1)[:10],title[:80],'| total trump in page',len(re.findall(r'\btrump',s,re.I)))
    for n,_ in spk.most_common(8): print('   ',n,'turns',spk[n],'words',words[n],'trump',tr[n])
