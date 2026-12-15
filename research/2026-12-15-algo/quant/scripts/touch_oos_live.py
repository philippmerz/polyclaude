
"""(1) True out-of-sample: crypto weekly touch events that ended AFTER the research dump (weeks ending 7 Dec and 14 Dec 2026),
same print-level rule. (2) Paper (log-only, NO orders): current open crypto touch markets -> candidate NO entries."""
import json, urllib.request, numpy as np, time, datetime as dt, sys, os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pricers.empirical_touch import EmpiricalTouch
H={"User-Agent":"Mozilla/5.0"}
def get(u,tries=4):
    for k in range(tries):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40))
        except Exception: time.sleep(2*(k+1))
    return None
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
SER={'BTCUSDT':'bitcoin','ETHUSDT':'ethereum','SOLUSDT':'solana','XRPUSDT':'xrp'}
def klines(sym,start):
    T=[];C=[];Hh=[];L=[]; s=int(start*1000)
    while True:
        k=get(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1m&startTime={s}&limit=1000")
        if not k: break
        T+= [x[0]//1000 for x in k]; C+=[float(x[4]) for x in k]; Hh+=[float(x[2]) for x in k]; L+=[float(x[3]) for x in k]
        s=k[-1][0]+60000
        if len(k)<1000: break
    return np.array(T),np.array(C),np.array(Hh),np.array(L)
def strike(m):
    g=(m.get('groupItemTitle') or '').replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    K=float(g.rstrip("k"))*(1000 if g.endswith("k") else 1)
    q=m['question'].lower(); down=("dip" in q) or ("↓" in (m.get('groupItemTitle') or ''))
    return K,down
def trades(cid):
    out=[];cur=None
    for _ in range(20):
        d=get(f"https://data-api.polymarket.com/v2/trades?condition={cid}&limit=500"+(f"&cursor={cur}" if cur else ""))
        if not d: break
        out+=[(z['timestamp'], z['price'] if z['outcome_index']==0 else 1-z['price']) for z in d['data']]
        cur=d['pagination'].get('next_cursor')
        if not cur: break
    return out
oos=[]; live=[]
for sym,name in SER.items():
    hist=dict(np.load(f'data_local/spot_{sym}.npz'))
    for closed in ['true','false']:
        evs=get(f"https://gamma-api.polymarket.com/events?series_slug={name}-hit-price-weekly&closed={closed}&limit=3&order=endDate&ascending=false") or []
        for e in evs:
            end=ts(e['endDate'])
            if closed=='true' and end<ts('2026-12-02T00:00:00Z'): continue
            wstart=end-7*86400
            kt,kc,kh,kl=klines(sym,wstart)
            for m in e.get('markets',[]):
                try: K,down=strike(m)
                except Exception: continue
                ms=max(wstart,ts(m.get('startDate') or m.get('createdAt') or e['endDate'])-0)  # 'from <date>' siblings count touches only after creation
                sel=kt>=ms
                if sel.sum()==0: continue
                mkt,mkc,mkh,mkl=kt[sel],kc[sel],kh[sel],kl[sel]
                if closed=='true':
                    try: yes=1 if float(json.loads(m['outcomePrices'])[0])>0.5 else 0
                    except Exception: continue
                    hit=np.where(mkl<=K)[0] if down else np.where(mkh>=K)[0]
                    touch=mkt[hit[0]] if len(hit) else end
                    pr=[y for t_,y in trades(m['conditionId']) if ms<=t_<min(touch,end) and 0.5<=y<0.9]
                    if len(pr)<3: continue
                    cost=np.array([(1-y)+0.05*y*(1-y)+0.01 for y in pr])
                    oos.append(dict(wk=e['slug'][-22:],sym=sym,K=K,down=down,yes=yes,n=len(pr),ybar=float(np.mean(pr)),ret=float(np.mean(((1-yes)-cost)/cost))))
                else:
                    touched=(mkl.min()<=K) if down else (mkh.max()>=K)
                    if touched or not m.get('acceptingOrders',True): continue
                    toks=json.loads(m['clobTokenIds'])
                    b=get(f"https://clob.polymarket.com/book?token_id={toks[0]}")
                    if not b or not b.get('bids') or not b.get('asks'): continue
                    yb=max(float(o['price']) for o in b['bids']); ya=min(float(o['price']) for o in b['asks'])
                    p=(yb+ya)/2; no_ask=1-yb
                    if not (0.5<=p<0.9): continue
                    S=kc[-1]; now=kt[-1]
                    allt=np.concatenate([hist['t'],kt[kt>hist['t'][-1]]]); allc=np.concatenate([hist['c'],kc[kt>hist['t'][-1]]])
                    emp=EmpiricalTouch(allt[-400*1440:],allc[-400*1440:]).prob(now,S,K,(end-now)/3600)
                    # population calibration map from the print-level study (realised/price by band), 50% haircut toward market
                    band=[(0.6,0.70),(0.7,0.77),(0.8,0.845),(0.9,0.925)]
                    ratio=next(r for hi,r in band if p<hi)
                    pop=p*ratio; fair=0.5*p+0.5*pop   # population map with 50% haircut toward the market
                    edge=(1-fair)-(no_ask+0.05*p*(1-p))
                    live.append(dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),event=e['slug'],q=m['question'],sym=sym,K=K,down=down,spot=S,yes_bid=yb,yes_ask=ya,no_ask=round(no_ask,3),emp=round(emp,3),fair_yes=round(fair,3),edge=round(edge,3),signal=bool(edge>=0.05 and emp==emp and emp<=p)))   # the empirical path pricer must also sit below the market
print('OOS weeks ending 7/14 Dec: markets',len(oos))
if oos:
    r=np.array([o['ret'] for o in oos]); print('  taker NO ret/$ mean %+.3f; by week:'%r.mean(), {w:round(float(np.mean([o['ret'] for o in oos if o['wk']==w])),3) for w in sorted({o['wk'] for o in oos})})
    print('  YES rate %.2f vs avg price %.2f'%(np.mean([o['yes'] for o in oos]),np.mean([o['ybar'] for o in oos])))
os.makedirs('results',exist_ok=True)
with open('results/paper_touch_log.jsonl','a') as f:
    for x in live: f.write(json.dumps(x)+'\n')
print('live untouched in-band markets',len(live),'signals',sum(x['signal'] for x in live))
for x in sorted(live,key=lambda x:-x['edge'])[:10]: print({k:x[k] for k in ['q','spot','yes_bid','yes_ask','no_ask','emp','fair_yes','edge']})
