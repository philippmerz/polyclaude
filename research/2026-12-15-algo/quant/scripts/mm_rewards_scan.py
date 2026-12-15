
"""WS3(b): live liquidity-rewards opportunity scan (read-only).
Polymarket scores resting orders within max_spread v (cents) of the adjusted midpoint with S(v,s) = ((v - s)/v)^2 * size,
two-sided requirement: Q = min(Q_bid_side, Q_ask_side) for 0.10 <= mid <= 0.90 (else single-sided at 1/3 weight).
Our hypothetical quote: rewards_min_size shares each side at mid -/+ off cents. Share = Q_us / (Q_us + Q_others)."""
import json, urllib.request, concurrent.futures as cf, numpy as np, sys
H={"User-Agent":"Mozilla/5.0","Content-Type":"application/json"}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40))
rew=[];cur=""
while True:
    d=get(f"https://clob.polymarket.com/rewards/markets/current?next_cursor={cur}")
    rew+=d['data']; cur=d.get('next_cursor')
    if not cur or cur=="LTE=" or not d['data']: break
rew=[x for x in rew if x['total_daily_rate']>0]
print('reward markets',len(rew),'total $/day',round(sum(x['total_daily_rate'] for x in rew)))
def mk(c):
    try: return get(f"https://clob.polymarket.com/markets/{c}")
    except Exception: return None
with cf.ThreadPoolExecutor(12) as ex: M=list(ex.map(mk,[x['condition_id'] for x in rew]))
pairs=[(x,m) for x,m in zip(rew,M) if m and m.get('accepting_orders') and len(m.get('tokens',[]))==2]
toks=[m['tokens'][0]['token_id'] for _,m in pairs]
books={}
for i in range(0,len(toks),200):
    body=json.dumps([{"token_id":t} for t in toks[i:i+200]]).encode()
    for b in json.load(urllib.request.urlopen(urllib.request.Request("https://clob.polymarket.com/books",data=body,headers=H),timeout=60)): books[b['asset_id']]=b
def S(v,s,size): return np.where(s<v,((v-s)/v)**2,0)*size
res=[]
for x,m in pairs:
    b=books.get(m['tokens'][0]['token_id'])
    if not b or not b['bids'] or not b['asks']: continue
    bids=np.array([[float(o['price']),float(o['size'])] for o in b['bids']]); asks=np.array([[float(o['price']),float(o['size'])] for o in b['asks']])
    bb,ba=bids[:,0].max(),asks[:,0].min(); mid=(bb+ba)/2; spr=ba-bb
    v=x['rewards_max_spread']/100; ms=x['rewards_min_size']
    if spr>v*2: continue
    qb=S(v,np.abs(mid-bids[:,0]),bids[:,1]*(bids[:,1]>=ms)).sum(); qa=S(v,np.abs(asks[:,0]-mid),asks[:,1]*(asks[:,1]>=ms)).sum()
    off=max(0.01,np.ceil((spr/2)*100)/100)      # we must sit at or behind the touch to stay post-only
    qus=float(S(v,off,ms))
    if qus<=0: continue
    if 0.10<=mid<=0.90: share=min((qus)/(qus+qb),(qus)/(qus+qa))
    else: continue
    cap=ms*(mid-off)+ms*(1-mid-off)
    day=x['total_daily_rate']*share
    res.append(dict(cid=x['condition_id'],off=float(off),q=m['question'][:60],rate=x['total_daily_rate'],mid=float(round(mid,3)),spr=float(round(spr,3)),v=v,ms=ms,share=float(round(share,3)),usd_day=float(round(day,3)),cap=float(round(cap,2)),roc_day=float(round(day/cap,4)),end=(m.get('end_date_iso') or '')[:10]))
res.sort(key=lambda r:-r['roc_day'])
json.dump(res,open('data_local/rewards_scan.json','w'))
print('scorable two-sided markets',len(res))
r=np.array([z['roc_day'] for z in res]); print('return on capital per day quantiles 50/90/99%:',np.quantile(r,[.5,.9,.99]).round(4))
for z in res[:15]: print(z)
cap_small=[z for z in res if z['cap']<=30]
print('top with capital <= $30:'); [print(z) for z in cap_small[:8]]
