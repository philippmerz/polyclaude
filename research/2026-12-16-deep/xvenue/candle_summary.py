import json, numpy as np, collections
DD='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
O=[json.loads(l) for l in open(DD+'candle_opps.jsonl')]
W={(w['slug'],w['side']):w for w in map(json.loads,open(DD+'candle_windows.jsonl'))}
print('opps',len(O),'windows',len(W)//2)
for w in list(W.values())[::2]: print('basis check',w['slug'][-10:],'S0',round(w['S0'],1),'ptb',w.get('ptb') and round(w['ptb'],1),'bp',w.get('ptb') and round(1e4*(w['S0']/w['ptb']-1),1))
life=collections.Counter(); res=[]
for o in O:
    L=o.get('life'); L= 9 if L=='>2' else L
    for th in (0.2,0.5,1.0,2.0):
        if L is not None and L>th: life[th]+=1
    w=W.get((o['slug'],o['side']))
    ok=lambda d: o['snaps'].get(d,{}).get('dep',0)>=19
    res.append(dict(win=w and w['win'],ask=o['ask0'],fair=o['fair0'],tau=o['tau0'],mv10=o.get('move10'),alive02=ok('0.2'),alive05=ok('0.5'),alive1=ok('1.0'),ask05=o['snaps'].get('0.5',{}).get('ask')))
n=len(O); print('lifetime > 0.2/0.5/1/2 s:',[f'{life[t]/n:.0%}' for t in (0.2,0.5,1.0,2.0)])
print('still >=$19 at edge after 0.2/0.5/1 s:',[f"{np.mean([r[k] for r in res]):.0%}" for k in ('alive02','alive05','alive1')])
R=[r for r in res if r['win'] is not None]
if R:
    for k in ('all','alive05'):
        S=[r for r in R if k=='all' or r[k]]
        if S:
            pnl=[r['win']-(r['ask05'] if k=='alive05' and r['ask05'] else r['ask'])-0.05*r['ask']*(1-r['ask']) for r in S]
            print(k,'resolved',len(S),'hit',np.mean([r['win'] for r in S]).round(3),'avg ask',np.mean([r['ask'] for r in S]).round(3),'avg fair',np.mean([r['fair'] for r in S]).round(3),'pnl/sh',np.mean(pnl).round(3))
big=[r for r in R if r['mv10'] and abs(r['mv10'])>=0.0005]
print('opps after >=5bp/10s move:',len([o for o in O if o.get('move10') and abs(o['move10'])>=0.0005]),'resolved',len(big))
