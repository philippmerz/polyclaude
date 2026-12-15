
import json, re, collections, datetime as dt
R='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
d=json.load(open(R+'closed_5k.json'))
print('n',len(d))
ends=sorted(x['endDate'] for x in d if x.get('endDate'))
print('end range',ends[0],ends[-1])
pat=collections.Counter()
ex={}
for x in d:
    q=x['question']
    k=None
    if re.search(r'(Bitcoin|Ethereum|Solana|XRP) above',q): k='crypto_above'
    elif re.search(r'(Bitcoin|Ethereum|Solana|XRP) price (on|at)',q) or re.search(r'price of (Bitcoin|Ethereum|Solana|XRP) be between',q): k='crypto_range'
    elif re.search(r'(Bitcoin|Ethereum|Solana|XRP) Up or Down',q): k='crypto_updown'
    elif re.search(r'(reach|dip to|hit)',q) and re.search(r'(Bitcoin|Ethereum|Solana|XRP|BTC|ETH)',q): k='crypto_touch'
    elif re.search(r'close (above|at)|finish week|Up or Down',q): k='stock_like'
    if k:
        pat[k]+=1; ex.setdefault(k,[]).append(q)
print(pat)
for k,v in ex.items(): print(k, v[:3], v[-2:])
ids=set()
n=0
for line in open(R+'hist_all.jsonl'):
    o=json.loads(line); ids.add(o['id']); n+=len(o['h'])
print('hist ids',len(ids),'points',n)
dm={x['id']:x for x in d}
c=collections.Counter()
for i in ids:
    x=dm.get(i)
    if not x: c['missing']+=1; continue
    q=x['question']
    for k in pat:
        if q in ex[k][:0]: pass
    c['have']+=1
print(c)
fe=collections.Counter((x.get('feesEnabled'),json.dumps(x.get('feeSchedule'))[:80]) for x in d[-20000:])
print(fe.most_common(8))
