"""Pre-June-2025 touch ladders (crypto): events via gamma public-search, markets, then taker tapes (data-api v2)."""
import sys, json, time, re
sys.path.insert(0,'/workspace/polyclaude-live/research/2026-12-15-algo/copytrade')
from common import GAMMA, DAPI, get_json, RateLimiter
lim=RateLimiter(5); tl=RateLimiter(20)
OUT='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
evs={}
for coin in ['Bitcoin','Ethereum','Solana','XRP']:
    for q in [f'What price will {coin} hit',f'{coin} hit price',f'Will {coin} reach',f'Will {coin} dip']:
        for page in range(1,6):
            try: j=get_json(f'{GAMMA}/public-search',dict(q=q,events_status='closed',limit_per_type=50,page=page),lim)
            except Exception as e: print('err',q,page,e,file=sys.stderr); break
            ev=j.get('events') or []
            for e in ev:
                if e['endDate']<'2025-06-15' and re.search(r'(price will|hit|reach)',e.get('title','').lower()) and coin.lower() in e.get('title','').lower():
                    evs[e['slug']]=e
            if len(ev)<50: break
print('candidate events',len(evs),file=sys.stderr)
mk=[]
for s,e in evs.items():
    full=get_json(f'{GAMMA}/events',dict(slug=s),lim)
    if not full: continue
    e=full[0]
    for m in e.get('markets') or []:
        try: pr=[float(x) for x in json.loads(m.get('outcomePrices') or '[]')]; toks=json.loads(m['clobTokenIds'])
        except Exception: continue
        if len(pr)!=2 or max(pr)<0.99: continue
        mk.append(dict(cid=m['conditionId'],q=m['question'],git=m.get('groupItemTitle'),ev=s,ev_title=e['title'],start=e.get('startDate'),created=m.get('createdAt'),end=m.get('endDate'),closed=m.get('closedTime'),yes=int(pr[0]>pr[1]),vol=m.get('volumeNum'),desc=(m.get('description') or '')[:600]))
print('markets',len(mk),file=sys.stderr)
for m in mk:
    rows=[];cur=None
    for _ in range(100):
        p=dict(condition=m['cid'],taker_only='true')
        if cur: p['cursor']=cur
        else: p['limit']=1000
        j=get_json(f'{DAPI}/trades',p,tl)
        rows+=[(int(r['timestamp']),float(r['price']),int(r.get('outcome_index',9)),float(r['size'])) for r in j.get('data') or []]
        cur=(j.get('pagination') or {}).get('next_cursor')
        if not cur: break
    m['t']=rows
json.dump(mk,open(OUT+'old_ladders.json','w'))
print('done',len(mk),'with trades',sum(1 for m in mk if m['t']),file=sys.stderr)
