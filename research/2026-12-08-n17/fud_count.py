# Count mention terms in Obama's own segment of C-SPAN transcripts mirrored on fight.fudgie.org (segment starts at the intro line naming Obama).
import re,html,requests,sys
eps={'cleveland_10-24':'20261024_CSPAN_1415-1537_EDT_Campaign_2026_Fmr_President_Obama_Campaigns_with_Ohio_Democratic_Candidates_in_Cleveland',
'georgia_10-30':'20261030_CSPAN_1502-1547_EDT_Campaign_2026_Former_Pres_Barack_Obama_Campaigns_With_Georgia_Democrat_Candidates'}
terms={'Trump':[r'\btrump'],'Let me be clear':[r'let me be clear'],'Biden':[r'\bbiden'],'Socialist':[r'socialis'],'Artificial':[r'artificial'],'Billionaire':[r'billionaire'],'Obamacare/Medicare':[r'obamacare',r'medicare'],'Michelle':[r'michelle'],'Affordability':[r'affordability'],'Dignity':[r'dignity']}
for name,ep in eps.items():
    t=requests.get('https://fight.fudgie.org/search/show/cspan/episode/'+ep,headers={'User-Agent':'Mozilla/5.0'},timeout=40).text
    s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
    s=s[:s.find('Element(')] if 'Element(' in s else s
    # Obama segment: from last intro mentioning "Barack Obama" / "44th President" to end
    idx=[m.start() for m in re.finditer(r'44th President|President Barack Obama|President Obama\.',s)]
    print(name,'intro idx',idx[:8],'len',len(s))
    a=idx[-1] if idx else 0
    ob=re.sub(r'►? ?\d\d:\d\d:\d\d ►?',' ',s[a:])
    open(f'tx/obama_{name}.txt','w').write(ob)
    low=ob.lower(); print('  words',len(ob.split()),{k:sum(len(re.findall(p,low)) for p in v) for k,v in terms.items()})
    print('  start:',ob[:300])
