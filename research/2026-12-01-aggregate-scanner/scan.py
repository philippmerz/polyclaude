import json,re,sys,collections,datetime
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
MON={m:i for i,m in enumerate(['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'],1)}
def pdate(s,default_year):
    if not s: return None
    m=re.search(r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(\d{4})?',s,re.I)
    if m:
        mo=MON[m.group(1).lower()[:3]]; dd=int(m.group(2))
        try:
            if m.group(3): return datetime.date(int(m.group(3)),mo,dd)
            d=datetime.date(2026,mo,dd)
            return d if d>=datetime.date(2026,11,1) else datetime.date(2027,mo,dd)
        except: return None
    m=re.search(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+(\d{4})\b',s,re.I)
    if m: # month-year => end of month
        y=int(m.group(2)); mo=MON[m.group(1).lower()[:3]]
        return (datetime.date(y+(mo==12),(mo%12)+1,1)-datetime.timedelta(days=1))
    m=re.search(r'\b(20\d\d)\b',s)
    if m and re.search(r'\b(in|by|before|end of)\s+20\d\d',s,re.I): return datetime.date(int(m.group(1)),12,31)
    return None
def num(s):
    if not s: return None
    m=re.search(r'([<>≥≤↑↓]?)\s*\$?\s*(-?[\d,]*\.?\d+)\s*([kKmMbBtT%]?)',s)
    if not m: return None
    v=float(m.group(2).replace(',','')); mult={'k':1e3,'m':1e6,'b':1e9,'t':1e12}.get(m.group(3).lower(),1)
    return v*mult
out=[]
def add(kind,gap,ev,detail): out.append(dict(kind=kind,gap=round(gap,4),event=ev['slug'],title=ev['title'],vol=ev.get('volume'),detail=detail))
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line)
    ms=[m for m in ev['markets'] if m.get('acceptingOrders') and f(m.get('bestAsk')) is not None]
    if len(ms)<2: continue
    yr=int((ev.get('endDate') or '2026')[:4])
    # A. by-date ladders
    dated=[]
    for m in ms:
        q=m['question'] or ''
        if not re.search(r'\b(by|before|prior to)\b',q,re.I): continue
        d=pdate(re.split(r'\b(?:by|before)\b',q,flags=re.I)[-1],yr) or pdate(m.get('groupItemTitle') or '',yr)
        if d: dated.append((d,m))
    if len(dated)>=2:
        # same proposition: strip dates from question
        def stem(q): return re.sub(r'(by|before|prior to)\b.*$','',q,flags=re.I).strip().lower()
        groups=collections.defaultdict(list)
        for d,m in dated: groups[stem(m['question'])].append((d,m))
        for st,g in groups.items():
            g.sort(key=lambda x:x[0])
            for i in range(len(g)):
                for j in range(i+1,len(g)):
                    de,me=g[i]; dl,ml=g[j]
                    if de==dl: continue
                    be=f(me.get('bestBid')) or 0; al=f(ml.get('bestAsk'))
                    if not al or al>=1: continue
                    # buy later YES at al, buy earlier NO at 1-be
                    cost=al+(1-be)+fee_per_share(ml,al)+fee_per_share(me,1-be)
                    if cost<0.99: add('date-ladder',1-cost,ev,f"{de} bid {be} > {dl} ask {al}: buy YES '{ml['question']}' + NO '{me['question']}'")
    # B. threshold ladders (strict template match: question identical after replacing numbers)
    tg=collections.defaultdict(list)
    for m in ms:
        q=m['question'] or ''
        if re.search(r'\bbetween\b|\d\s*-\s*\$?\d|\bexactly\b|\brange\b',q,re.I): continue
        nums=re.findall(r'-?[\d,]*\.?\d+',q.replace(str(yr),''))
        if not nums: continue
        tmpl=re.sub(r'-?[\d,]*\.?\d+','#',q.replace(str(yr),'YR'))
        if tmpl.count('#')!=1: continue
        mm=re.search(r'([\d,]*\.?\d+)\s*([kKmMbBtT%]?)',q.replace(str(yr),'YR'))
        v=float(mm.group(1).replace(',',''))
        up=re.search(r'(above|over |more than|at least|or more|or higher|greater than|exceed|≥|>|↑|\(HIGH\)|\breach|\bhit\b|O/U)',q,re.I)
        dn=re.search(r'(below|under |less than|or fewer|or lower|≤|<|↓|\(LOW\)|\bdip)',q,re.I)
        if '(LOW)' in q or re.search(r'\bdip',q,re.I): up=None
        if bool(up)==bool(dn): continue
        tg[(tmpl,'up' if up else 'dn')].append((v,m))
    for (tmpl,dirn),t in tg.items():
        t.sort(key=lambda x:x[0])
        for i in range(len(t)):
            for j in range(i+1,len(t)):
                vlo,mlo=t[i]; vhi,mhi=t[j]
                if vlo==vhi: continue
                easy,hard=(mlo,mhi) if dirn=='up' else (mhi,mlo)
                bh=f(hard.get('bestBid')) or 0; ae=f(easy.get('bestAsk'))
                if not ae or ae>=1: continue
                cost=ae+(1-bh)+fee_per_share(easy,ae)+fee_per_share(hard,1-bh)
                if cost<0.99: add('threshold-ladder',1-cost,ev,f"{dirn}: hard '{hard['question']}' bid {bh} > easy '{easy['question']}' ask {ae}")
    # C. negRisk sum
    if ev.get('negRisk'):
        bids=[f(m.get('bestBid')) or 0 for m in ms]; asks=[f(m.get('bestAsk')) for m in ms]
        allm=ev['markets']
        sb=sum(bids); fees=sum(fee_per_share(m,1-b) for m,b in zip(ms,bids))
        if sb-1-fees>0.01: add('negrisk-NO-basket',sb-1-fees,ev,f"sum bids {sb:.3f} over {len(ms)} mkts; fees {fees:.3f}")
        if len(ms)==len(allm) and all(a and a<1 for a in asks):
            sa=sum(asks)+sum(fee_per_share(m,a) for m,a in zip(ms,asks))
            if sa<0.99: add('negrisk-YES-basket(needs exhaustive)',1-sa,ev,f"sum asks+fees {sa:.3f} over {len(ms)}")
out.sort(key=lambda x:-x['gap'])
json.dump(out,open('flags_gamma.json','w'),indent=1)
c=collections.Counter(o['kind'] for o in out); print(c)
for o in out[:60]: print(round(o['gap'],3),o['kind'],o['event'],'|',o['detail'][:230])
