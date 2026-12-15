
"""WS1 execution check: are the model 'edges' executable or stale snapshot prices?
For sampled signals, use actual taker prints on our side in [t, t+W] (after the decision) as the fill price."""
import json, numpy as np, pandas as pd, urllib.request, time, os, concurrent.futures as cf, sys
H={"User-Agent":"Mozilla/5.0"}
W=int(sys.argv[1]) if len(sys.argv)>1 else 3600
T=pd.read_pickle('data_local/crypto_oos.pkl'); T['day']=pd.to_datetime(T.end,unit='s').dt.date.astype(str)
cidf='data_local/crypto_cid.json'
if not os.path.exists(cidf):
    ids=set(T.id)
    M=json.load(open('/workspace/polyclaude-live/research/2026-11-30-niche-hunt/closed_5k.json'))
    json.dump({x['id']:x['conditionId'] for x in M if x['id'] in ids},open(cidf,'w')); del M
CID=json.load(open(cidf))
def sig(q,mg,HS=0.01):
    fee=T.rate*(T.p*(1-T.p))**T.expo; cy=T.p+HS+fee; cn=1-T.p+HS+fee
    side=np.where(T[q]-cy>mg,1,np.where((1-T[q])-cn>mg,-1,0)); k=side!=0
    g=T[k].copy(); g['side']=side[k]; g['snap']=np.where(g.side==1,(g.y-cy[k])/cy[k],((1-g.y)-cn[k])/cn[k]); g['rule']=f'{q}@{mg}'; return g
S=pd.concat([sig('qB',0.04).sample(400,random_state=1),sig('qE',0.08).sample(400,random_state=2)])
cache='data_local/trades_cache_crypto/'; os.makedirs(cache,exist_ok=True)
def trades(c):
    fn=cache+c[:20]+'.json'
    if os.path.exists(fn): return json.load(open(fn))
    out=[]; cur=None
    for _ in range(40):
        u=f"https://data-api.polymarket.com/v2/trades?condition={c}&limit=500"+(f"&cursor={cur}" if cur else "")
        d=None
        for k in range(4):
            try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40)); break
            except Exception: time.sleep(2*(k+1))
        if d is None: break
        out+=[[z['timestamp'],(1 if (z['side']=='BUY')==(z['outcome_index']==0) else -1), z['price'] if z['outcome_index']==0 else 1-z['price'], z['size']] for z in d['data']]
        cur=d['pagination'].get('next_cursor')
        if not cur: break
    json.dump(out,open(fn,'w')); return out
cids=[CID.get(i) for i in S.id]
with cf.ThreadPoolExecutor(8) as ex: TR=list(ex.map(lambda c: trades(c) if c else [], cids))
res=[]
for (ix,r),tr in zip(S.iterrows(),TR):
    a=np.array(tr,dtype=float).reshape(-1,4)
    w=a[(a[:,0]>=r.t)&(a[:,0]<=r.t+W)&(a[:,1]==r.side)]
    before=a[(a[:,0]<r.t)&(a[:,0]>=r.t-3*3600)]
    stale=(r.t-a[a[:,0]<=r.t,0].max())/60 if (a[:,0]<=r.t).any() else np.nan
    if len(w)==0: res.append(dict(rule=r.rule,day=r.day,snap=r.snap,exe=np.nan,stale_min=stale)); continue
    py=np.average(w[:,2],weights=w[:,3]); f=r.rate*(py*(1-py))**r.expo
    c=py+f if r.side==1 else 1-py+f
    res.append(dict(rule=r.rule,day=r.day,snap=r.snap,exe=((r.y if r.side==1 else 1-r.y)-c)/c,gap=(py-r.p)*r.side,stale_min=stale))
R=pd.DataFrame(res); R.to_pickle('data_local/crypto_exec.pkl')
rng=np.random.default_rng(0)
def boot(x,d):
    u,inv=np.unique(d,return_inverse=True); s=np.bincount(inv,weights=x); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(2000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return x.mean(),np.quantile(b,.05),np.quantile(b,.95)
for rule,g in R.groupby('rule'):
    e=g[g.exe.notna()]
    print(f"{rule}: sampled {len(g)}, with our-side print within {W//60}min {len(e)}; median minutes since last print at t {g.stale_min.median():.0f}")
    print("   snapshot ret (same rows) %+.3f [%+.3f,%+.3f]"%boot(e.snap.values,e.day.values))
    print("   print-executed ret       %+.3f [%+.3f,%+.3f]"%boot(e.exe.values,e.day.values))
    print("   mean adverse price gap print-vs-snapshot (prob units, + = worse for us) %+.3f"%e.gap.mean())
