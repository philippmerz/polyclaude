
import json, re, collections
R='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
d=json.load(open(R+'closed_5k.json'))
c=collections.Counter(); ex={}
for x in d:
    t=x.get('ev_title') or ''
    if re.search(r'bitcoin|ethereum|solana|xrp|btc|eth ',t,re.I):
        k=re.sub(r'\d+','#',t)
        k=re.sub(r'(January|February|March|April|May|June|July|August|September|October|November|December)','MON',k)
        c[k]+=1; ex.setdefault(k,(t,x['question'],x.get('groupItemTitle'),x.get('series')and str(x['series'])[:80], x.get('feeSchedule')))
for k,n in c.most_common(30): print(n,k,'|',ex[k][1],'|',ex[k][2],'|',ex[k][4])
