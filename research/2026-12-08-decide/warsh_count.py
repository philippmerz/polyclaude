import re,glob
for f in sorted(glob.glob('../2026-12-08-n6/tx/p2026*.txt')):
    t=open(f).read()
    # split into speaker turns: lines starting with ALLCAPS name + period
    parts=re.split(r'\n(?=[A-Z][A-Z .’\'-]{3,}\. )',t)
    chair=[p for p in parts if p.startswith(('CHAIR POWELL','CHAIRMAN WARSH'))]
    ct=' '.join(chair)
    ai=re.findall(r'\bAIs?\b|\bA\.I\.|[Aa]rtificial [Ii]ntelligence',ct)
    aiall=re.findall(r'\bAIs?\b|[Aa]rtificial [Ii]ntelligence',t)
    # opening statement = first chair part
    op=chair[0] if chair else ''
    print(f[-13:-4],'chair_turns',len(chair),'chairAI',len(ai),'allAI',len(aiall),'openingAI',len(re.findall(r'\bAI\b|[Aa]rtificial [Ii]ntelligence',op)))
