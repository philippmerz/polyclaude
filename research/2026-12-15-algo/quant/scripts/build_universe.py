
"""Extract daily crypto 'above K' and 'price on' bucket markets from the cached Gamma dump."""
import json, re, collections, sys
R='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
OUT='/workspace/polyclaude-live/research/2026-12-15-algo/quant/data_local/'
d=json.load(open(R+'closed_5k.json'))
AS={'Bitcoin':'BTC','Ethereum':'ETH','Solana':'SOL','XRP':'XRP'}
def num(s):
    s=s.replace(',','').replace('$','').strip().lower()
    m=1
    if s.endswith('k'): m=1000; s=s[:-1]
    return float(s)*m
rows=[]; samp={}
for x in d:
    t=x.get('ev_title') or ''
    m=re.match(r'^(Bitcoin|Ethereum|Solana|XRP) (above ___ on|price on) (\w+ \d+)\?$',t)
    if not m: continue
    a=AS[m.group(1)]; kind='above' if 'above' in m.group(2) else 'bucket'
    g=(x.get('groupItemTitle') or '').strip()
    if kind=='above':
        mm=re.search(r'above \$([\d,\.]+[kK]?)',x['question'])
        if not mm: continue
        g='>'+mm.group(1)
    try:
        if g.startswith('>'): lo,hi=num(g[1:]),None
        elif g.startswith('<'): lo,hi=None,num(g[1:])
        elif '-' in g: p=g.split('-'); lo,hi=num(p[0]),num(p[1])
        else: continue
    except Exception: continue
    try:
        op=json.loads(x['outcomePrices']); toks=json.loads(x['clobTokenIds'])
    except Exception: continue
    y=1 if float(op[0])>0.5 else 0
    if float(op[0]) not in (0.0,1.0): continue
    rows.append(dict(id=x['id'],asset=a,kind=kind,lo=lo,hi=hi,end=x['endDate'],closed=x.get('closedTime'),y=y,tok=toks[0],vol=x.get('volumeNum'),
        fee=x.get('feeSchedule'),fe=x.get('feesEnabled'),ev=x['ev_slug'],neg=x.get('negRisk')))
    samp.setdefault((a,kind),x['desc'][:700])
print(len(rows), collections.Counter((r['asset'],r['kind']) for r in rows))
print(collections.Counter(r['end'][11:16] for r in rows).most_common(5))
print(collections.Counter(json.dumps(r['fee']) for r in rows).most_common(5))
print(collections.Counter(r['end'][:7] for r in rows))
print(samp[('BTC','above')]); print(samp[('BTC','bucket')][:400])
json.dump(rows,open(OUT+'universe.json','w'))
