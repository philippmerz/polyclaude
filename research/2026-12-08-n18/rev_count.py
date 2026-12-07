# Lutnick-only term counts from Rev transcripts (public pages), speaker-label split.
import re,html,requests
pages=['commerce-department-budget-hearing','howard-lutnick-confirmation-hearing','lutnick-testifies-on-budget-request','lutnick-congressional-testimony']
terms={'Trump':r'\btrump','Chip':r'\bchips?\b','Megaspeed':'megaspeed','Xi':r'\bxi\b|jinping','Taiwan':'taiwan','Smuggl':r'\bsmuggl(e|es|ed|ing)?\b','Biden':r'\bbiden','Tariff':r'\btariffs?\b','Rubio/Bessent':r'rubio|bessent',"I don't recall":r"i don't recall|i do not recall",'Spy/Affair':r'\bspy\b|\bspies\b|\baffairs?\b'}
for p in pages:
    t=requests.get('https://www.rev.com/transcripts/'+p,headers={'User-Agent':'Mozilla/5.0'},timeout=30).text
    d=re.search(r'"datePublished"\s*:\s*"([^"]+)"',t)
    s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
    parts=re.split(r'((?:Secretary|Senator|Sen\.?|Rep\.?|Representative|Chairman|Chair|Mr\.|Ms\.)?\s?[A-Z][\w\.\-]+(?: [A-Z][\w\.\-]+){0,3} \( ?\d{1,2}:\d{2}(?::\d{2})? ?\))',s)
    lut=' '.join(parts[i+1] for i in range(1,len(parts)-1,2) if 'Lutnick' in parts[i]).lower()
    print(p,d and d.group(1)[:10],'lutnick words',len(lut.split()),{k:len(re.findall(v,lut)) for k,v in terms.items()})
