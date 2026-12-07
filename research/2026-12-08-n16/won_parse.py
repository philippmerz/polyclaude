# Parse What's on Netflix daily pages (public): global top-50 points and US daily top-10 ranks, Dec 1-7 2026.
import re,html,json
def norm(t):
    s=html.unescape(re.sub(r'<[^>]+>','|',t)); return re.sub(r'\|[\s|]*\|','|',s)
out={}
for d in ['01','02','03','04','05','06','07']:
    s=norm(open(f'/tmp/won_{d}.html').read())
    g=s[s.find('Global charts'):s.find('Most popular by country')]
    toks=g.split('|')
    p1=toks.index('Prior day',toks.index('Points')); i=toks.index('Prior day',p1+1)+1
    # rows: rank, movie, pts, prior, tv, pts, prior
    gm,gt={},{}
    while i+6<len(toks) and toks[i].isdigit():
        r,m,mp,_,tv,tp,_=toks[i:i+7]; gm[m]=int(mp); gt[tv]=int(tp); i+=7
    u=s[s.find('United States top 10'):s.find('United Kingdom top 10')].split('|')
    def ranks(sec):
        a=u.index(sec); a=u.index('Prior day',a)+1; res=[]
        while a+2<len(u) and u[a].isdigit(): res.append(u[a+1]); a+=3
        return res
    out[d]={'gm':gm,'gt':gt,'us_tv':ranks('TV series'),'us_mov':ranks('Movies')}
json.dump(out,open('won_daily.json','w'),indent=0,ensure_ascii=False)
for d,v in out.items(): print(d,'US mov',v['us_mov'][:5]); 
for d,v in out.items(): print(d,'US tv',v['us_tv'][:5])
