import json,re,sys
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
out=[]
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line)
    ms=[m for m in ev['markets'] if m.get('acceptingOrders') and f(m.get('bestAsk')) is not None]
    if len(ms)<2: continue
    neg=bool(ev.get('negRisk'))
    titles=[m.get('groupItemTitle') or '' for m in ms]
    rangey=sum(bool(re.search(r'\d\s*[-–]\s*\$?\d|^<|^>|or (more|less|fewer)|\+$|^under|^over|between',t,re.I)) for t in titles)
    if neg or rangey<len(ms)*0.8: continue
    bids=[f(m.get('bestBid')) or 0 for m in ms]; asks=[f(m.get('bestAsk')) for m in ms]
    sb=sum(bids); fees=sum(fee_per_share(m,1-b) for m,b in zip(ms,bids))
    sa=sum(asks)+sum(fee_per_share(m,a) for m,a in zip(ms,asks))
    if sb-1-fees>0.005 or sa<0.995: out.append((round(max(sb-1-fees,1-sa),3),ev['slug'],len(ms),round(sb,3),round(sa,3),titles[:12]))
out.sort(reverse=True)
print(len(out))
for o in out[:40]: print(o)
