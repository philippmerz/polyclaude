import json,re,sys
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
out=[];nev=0
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line)
    ms=[m for m in ev['markets'] if m.get('acceptingOrders') and f(m.get('bestAsk')) is not None]
    L=[]
    for m in ms:
        g=(m.get('groupItemTitle') or '').strip()
        mm=re.match(r'^[↑>≥]?\s*\$?([\d,]*\.?\d+)\s*([kKmMbB%]?)\s*(\+|or more|or higher)?$',g)
        if mm and (mm.group(3) or g[:1] in '↑>≥'):
            L.append((float(mm.group(1).replace(',',''))*{'k':1e3,'m':1e6,'b':1e9}.get(mm.group(2).lower(),1),m,'up'))
        mm=re.match(r'^[↓<≤]\s*\$?([\d,]*\.?\d+)\s*([kKmMbB%]?)$|^\$?([\d,]*\.?\d+)\s*(or less|or fewer|or lower|-)$',g)
        if mm:
            v=mm.group(1) or mm.group(3); L.append((float(v.replace(',','')),m,'dn'))
    for dirn in ('up','dn'):
        T=sorted([x for x in L if x[2]==dirn],key=lambda x:x[0])
        if len(T)<2: continue
        nev+=1
        for i in range(len(T)):
            for j in range(i+1,len(T)):
                lo,hi=T[i],T[j]
                if lo[0]==hi[0]: continue
                easy,hard=(lo[1],hi[1]) if dirn=='up' else (hi[1],lo[1])
                bh=f(hard.get('bestBid')) or 0; ae=f(easy.get('bestAsk'))
                cost=ae+(1-bh)+fee_per_share(easy,ae)+fee_per_share(hard,1-bh)
                if cost<0.995: out.append((round(1-cost,3),ev['slug'],dirn,hard['groupItemTitle'],bh,easy['groupItemTitle'],ae))
out.sort(reverse=True)
print('ladders',nev,'flags',len(out))
for o in out[:40]: print(o)
