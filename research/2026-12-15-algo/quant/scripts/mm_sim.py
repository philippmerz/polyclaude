
"""WS3(c): rewards-vs-adverse-selection simulation on currently rewarded markets.
For each sampled market (mid 0.15-0.85, live, end >= 4 days out): pull recent taker prints (data-api v2),
reference price = median of the previous 5 prints, rest a two-sided quote of min_size at ref -/+ off,
fill when a taker print trades at or through our level (pessimistic for queue position = we always get filled when
price reaches us, which is exactly the adverse-selection worst case), carry inventory, mark 24h later (or last print).
Rewards/day = rate * snapshot share (mm_rewards_scan). Output: fills/day, fill P&L $/day, rewards $/day."""
import json, urllib.request, numpy as np, time, concurrent.futures as cf, datetime as dt
H={"User-Agent":"Mozilla/5.0"}
res=json.load(open('data_local/rewards_scan.json'))
cand=[z for z in res if 0.15<=z['mid']<=0.85 and z['end']>='2026-12-19' and z['cap']<=60]
cand=sorted(cand,key=lambda z:-z['roc_day'])[:250]
print('candidates',len(cand))
def trades(c,pages=6):
    out=[]; cur=None
    for _ in range(pages):
        u=f"https://data-api.polymarket.com/v2/trades?condition={c}&limit=500"+(f"&cursor={cur}" if cur else "")
        d=None
        for k in range(3):
            try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40)); break
            except Exception: time.sleep(2*(k+1))
        if d is None: break
        out+=[[z['timestamp'],(1 if (z['side']=='BUY')==(z['outcome_index']==0) else -1), z['price'] if z['outcome_index']==0 else 1-z['price'], z['size']] for z in d['data']]
        cur=d['pagination'].get('next_cursor')
        if not cur: break
    return out
NOW=time.time()
def sim(z):
    tr=trades(z['cid'])
    if len(tr)<20: return None
    a=np.array(tr,dtype=float); a=a[np.argsort(a[:,0])]
    a=a[a[:,0]>=NOW-14*86400]
    if len(a)<20: return None
    days=max((a[-1,0]-a[0,0])/86400,0.5)
    ms=z['ms']; off=z['off']; inv=[]; pnl=0.0; fills=0
    for i in range(5,len(a)):
        ref=np.median(a[i-5:i,2]); t,d,p,s=a[i]
        bid,ask=ref-off,ref+off
        if d<0 and p<=bid+1e-9:   # taker sold YES into our bid -> we buy YES at bid
            q=min(s,ms); j=np.searchsorted(a[:,0],t+86400); mark=a[min(j,len(a)-1),2]; pnl+=q*(mark-bid); fills+=1
        elif d>0 and p>=ask-1e-9: # taker bought YES from our ask -> we are short YES at ask (= long NO at 1-ask)
            q=min(s,ms); j=np.searchsorted(a[:,0],t+86400); mark=a[min(j,len(a)-1),2]; pnl+=q*(ask-mark); fills+=1
    return dict(q=z['q'],rate=z['rate'],rew_day=z['usd_day'],cap=z['cap'],fills_day=fills/days,fill_pnl_day=pnl/days,days=round(days,1),n=len(a))
with cf.ThreadPoolExecutor(8) as ex: R=[r for r in ex.map(sim,cand) if r]
json.dump(R,open('data_local/mm_sim.json','w'))
rew=np.array([r['rew_day'] for r in R]); fp=np.array([r['fill_pnl_day'] for r in R]); cap=np.array([r['cap'] for r in R])
net=rew+fp
print('markets simulated',len(R))
print('per market per day: rewards mean %.2f median %.2f | fill P&L mean %.2f median %.2f | net mean %.2f median %.2f'%(rew.mean(),np.median(rew),fp.mean(),np.median(fp),net.mean(),np.median(net)))
print('share of markets with net>0: %.2f ; net ROC/day median %.4f'%((net>0).mean(),np.median(net/cap)))
# naive snapshot-share rewards are an upper bound: competition reacts. Haircut 50%
net50=0.5*rew+fp
print('with 50%% reward haircut: net mean %.2f median %.2f, share>0 %.2f'%(net50.mean(),np.median(net50),(net50>0).mean()))
for r in sorted(R,key=lambda r:-(r['rew_day']+r['fill_pnl_day']))[:8]: print({k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
