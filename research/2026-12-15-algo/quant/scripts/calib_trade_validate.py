
"""Validate WS2 snapshot P&L against actual taker prints (data-api v2 /trades, paginated, filtered locally).
For each sampled signal we use prints in [t, t+6h] (AFTER the decision time) on the side we would take."""
import json, urllib.request, numpy as np, pandas as pd, sys, time, concurrent.futures as cf, os
H={"User-Agent":"Mozilla/5.0"}
T=pd.read_pickle('data_local/calib_oos.pkl')
HS=0.015
fee=T.rate*(T.p*(1-T.p))**T.expo
cy=T.p+HS+fee; cn=1-T.p+HS+fee
T['side']=np.where(T.q2-cy>0.04,1,np.where((1-T.q2)-cn>0.04,-1,0))
S=T[T.side!=0].copy()
S['snap_ret']=np.where(S.side==1,(S.y-cy[S.index])/cy[S.index],((1-S.y)-cn[S.index])/cn[S.index])
rows=json.load(open('data_local/calib_rows.json'))
cid={(r['id'],r['hz']):r['cid'] for r in rows}
S['cid']=[cid.get((i,h)) for i,h in zip(S.id,S.hz)]
S=S.sample(n=min(700,len(S)),random_state=7)
cache='data_local/trades_cache/'; os.makedirs(cache,exist_ok=True)
def trades(c):
    fn=cache+c[:20]+'.json'
    if os.path.exists(fn): return json.load(open(fn))
    out=[]; cur=None
    for _ in range(30):
        u=f"https://data-api.polymarket.com/v2/trades?condition={c}&limit=500"+(f"&cursor={cur}" if cur else "")
        for k in range(4):
            try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40)); break
            except Exception: time.sleep(2*(k+1)); d=None
        if d is None: break
        out+= [[z['timestamp'],z['side'],z['outcome_index'],z['price'],z['size']] for z in d['data']]
        cur=d['pagination'].get('next_cursor')
        if not cur: break
    json.dump(out,open(fn,'w')); return out
res=[]
with cf.ThreadPoolExecutor(8) as ex:
    for (ix,r),tr in zip(S.iterrows(), ex.map(trades,S.cid)):
        a=np.array([[z[0],(1 if (z[1]=='BUY')==(z[2]==0) else -1), z[3] if z[2]==0 else 1-z[3], z[4]] for z in tr]) if tr else np.zeros((0,4))
        # a: ts, direction (+1 = taker acquired YES exposure), YES-equivalent price, size
        if len(a)==0: continue
        w=a[(a[:,0]>=r.t)&(a[:,0]<=r.t+6*3600)]
        want=w[w[:,1]==r.side]
        if len(want)==0: res.append(dict(id=r.id,ev=r.ev,side=r.side,y=r.y,p=r.p,snap=r.snap_ret,exec=np.nan,n=0)); continue
        py=np.median(want[:,2])
        f=r.rate*(py*(1-py))**r.expo
        c=py+f if r.side==1 else (1-py)+f
        ret=((r.y if r.side==1 else 1-r.y)-c)/c
        res.append(dict(id=r.id,ev=r.ev,side=r.side,y=r.y,p=r.p,py=py,snap=r.snap_ret,exec=ret,n=len(want)))
R=pd.DataFrame(res); R.to_pickle('data_local/calib_exec.pkl')
print('sampled',len(S),'with trades',len(R),'with a print on our side within 6h',R.exec.notna().sum())
E=R[R.exec.notna()]
rng=np.random.default_rng(0)
def boot(x,ev):
    u,inv=np.unique(ev,return_inverse=True); s=np.bincount(inv,weights=x); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(2000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return x.mean(),np.quantile(b,.05),np.quantile(b,.95)
print('snapshot ret (same rows) %.3f [%.3f,%.3f]'%boot(E.snap.values,E.ev.values))
print('print-executed ret       %.3f [%.3f,%.3f]'%boot(E.exec.values,E.ev.values))
print('mean |print-snapshot| price gap (yes units): %.3f ; signed (print - snap) for our side %.3f'%(np.mean(np.abs(E.py-E.p)), np.mean((E.py-E.p)*E.side)))
print('rows w/o prints: snapshot ret %.3f (n %d)'%(R[R.exec.isna()].snap.mean(), R.exec.isna().sum()))
