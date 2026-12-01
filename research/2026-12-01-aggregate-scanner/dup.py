import json,re,collections,sys
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
idx=collections.defaultdict(list)
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line)
    for m in ev['markets']:
        if not m.get('acceptingOrders') or f(m.get('bestAsk')) is None: continue
        q=(m['question'] or '').lower()
        q=re.sub(r'[^a-z0-9$%.<>+ ]','',q); q=re.sub(r'\s+',' ',q).strip()
        idx[q].append((ev['slug'],m))
out=[]
for q,lst in idx.items():
    evs={e for e,_ in lst}
    if len(evs)<2: continue
    for i in range(len(lst)):
        for j in range(len(lst)):
            if i==j or lst[i][0]==lst[j][0]: continue
            a=lst[i][1]; b=lst[j][1]
            ba=f(b.get('bestBid')) or 0; aa=f(a.get('bestAsk'))
            if not aa: continue
            cost=aa+(1-ba)+fee_per_share(a,aa)+fee_per_share(b,1-ba)
            if (a.get('endDate') or '')[:10]!=(b.get('endDate') or '')[:10]: continue
            if re.search(r'-20\d\d-\d\d-\d\d',lst[i][0]) and re.search(r'-20\d\d-\d\d-\d\d',lst[j][0]) and lst[i][0].split('-20')[0]!=lst[j][0].split('-20')[0]: continue
            if cost<0.99: out.append((round(1-cost,3),q,lst[i][0],aa,lst[j][0],ba))
out.sort(reverse=True)
print(len(idx),'unique questions; cross-event duplicate gaps:',len(out))
for o in out[:40]: print(o)
