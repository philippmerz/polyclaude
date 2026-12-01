import json,re,sys,datetime
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
fam=[]  # (asset, kind, window(start,end dates), dir, K, market, slug)
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line); s=ev['slug']
    m1=re.match(r'^(bitcoin|ethereum|solana|xrp)-above-on-december-(\d+)-2026$',s)
    m2=re.match(r'^what-price-will-(bitcoin|ethereum|solana|xrp)-hit-(?:on-)?(.*)-2026$',s)
    if not (m1 or m2): continue
    for m in ev['markets']:
        if not m.get('acceptingOrders') or f(m.get('bestAsk')) is None: continue
        K=f(re.sub(r'[^\d.]','',m['groupItemTitle'] or ''))
        if not K: continue
        if m1:
            d=datetime.date(2026,12,int(m1.group(2))); fam.append((m1.group(1),'above',(d,d),'up',K,m,s))
        else:
            w=m2.group(2)
            if w=='in-december': win=(datetime.date(2026,12,1),datetime.date(2026,12,31))
            elif re.match(r'november-30-december-6',w): win=(datetime.date(2026,11,30),datetime.date(2026,12,6))
            elif re.match(r'december-(\d+)$',w): d=int(re.match(r'december-(\d+)$',w).group(1)); win=(datetime.date(2026,12,d),datetime.date(2026,12,d))
            else: continue
            dirn='up' if '↑' in m['groupItemTitle'] or 'reach' in m['question'].lower() else 'dn'
            fam.append((m2.group(1),'touch',win,dirn,K,m,s))
out=[]
def chk(sub,sup,label):
    # sub ⇒ sup : buy sup YES at ask, buy sub NO at 1-bid
    ms,mp=sub[5],sup[5]
    b=f(ms.get('bestBid')) or 0; a=f(mp.get('bestAsk'))
    if not a: return
    cost=a+(1-b)+fee_per_share(mp,a)+fee_per_share(ms,1-b)
    if cost<1.0: out.append((round(1-cost,3),label,ms['question'],b,mp['question'],a))
for x in fam:
    for y in fam:
        if x is y or x[0]!=y[0]: continue
        # touch nesting: same dir, window x ⊂ window y, strike relation
        if x[1]=='touch' and y[1]=='touch' and x[3]==y[3] and y[2][0]<=x[2][0] and x[2][1]<=y[2][1]:
            if (x[3]=='up' and y[4]<=x[4]) or (x[3]=='dn' and y[4]>=x[4]): chk(x,y,'touch⊂touch')
        if x[1]=='above' and y[1]=='touch' and y[2][0]<=x[2][0]<=y[2][1]:
            if y[3]=='up' and y[4]<=x[4]: chk(x,y,'above⇒reach')
        if x[1]=='above' and y[1]=='above' and x[2]==y[2] and y[4]<x[4]: chk(x,y,'above-ladder')
# not-above(d,K) ⇒ dip(K') for K'>=K : sub = NO above. buy dip YES at ask + buy above YES at ask (covers): if above YES then pays 1, else dip YES pays
for x in fam:
    for y in fam:
        if x[0]!=y[0] or x[1]!='above' or y[1]!='touch' or y[3]!='dn': continue
        if y[2][0]<=x[2][0]<=y[2][1] and y[4]>=x[4]:
            a1=f(x[5].get('bestAsk')); a2=f(y[5].get('bestAsk'))
            if a1 and a2:
                cost=a1+a2+fee_per_share(x[5],a1)+fee_per_share(y[5],a2)
                if cost<1.0: out.append((round(1-cost,3),'notabove⇒dip',x[5]['question'],a1,y[5]['question'],a2))
out.sort(reverse=True)
print(len(fam),'markets;',len(out),'flags')
for o in out[:30]: print(o)
