
"""Does a pure math touch pricer (reflection principle + BGK, sigma = Deribit DVOL for BTC/ETH, 30d realised for SOL/XRP)
recover the touch-ladder bias without using the PM price? Evaluated on actual prints (not snapshots), exact Binance cut."""
import json, datetime as dt, numpy as np, pandas as pd, sys, os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pricers.digital import touch_prob
NH='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
S={m["id"]:m for m in json.load(open(NH+"touch_markets.json"))}
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
BIN={'BTC-USD':'BTCUSDT','ETH-USD':'ETHUSDT','SOL-USD':'SOLUSDT','XRP-USD':'XRPUSDT'}
SP={k:dict(np.load(f'data_local/spot_{v}.npz')) for k,v in BIN.items()}
DV={'BTC-USD':dict(np.load('data_local/dvol_BTC.npz')),'ETH-USD':dict(np.load('data_local/dvol_ETH.npz'))}
def rv30(z,t):
    i=np.searchsorted(z['t'],t); c=z['c'][max(0,i-30*1440):i:60]
    r=np.diff(np.log(c)); return np.std(r)*np.sqrt(24*365.25)
VOL=sys.argv[1] if len(sys.argv)>1 else 'iv'   # 'iv' (DVOL for BTC/ETH) or 'rv' (trailing 30d realised, all)
rows=[]; rng=np.random.default_rng(0)
for l in open(NH+"touch_trades.jsonl"):
    r=json.loads(l); m=S[r["id"]]; t=m["tick"]
    if t not in SP: continue
    g=(m["git"] or "").replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    try: K=float(g.rstrip("k"))*(1000 if g.endswith("k") else 1)
    except: continue
    q=m["q"].lower(); down=("dip" in q) or ("(low)" in q) or ("↓" in (m["git"] or ""))
    end=ts(m["end"]); created=ts(m["created"]); close=ts(m["closed"]) if m["closed"] else end
    weekly="weekly" in m["series"] or "week of" in q or "before" in q
    wstart=max(created,end-(7 if weekly else 30.5)*86400)
    z=SP[t]; i0,i1=np.searchsorted(z['t'],[wstart,close]); c=z['c'][i0:i1]
    hit=np.where(c<=K)[0] if down else np.where(c>=K)[0]
    touch=z['t'][i0+hit[0]]+60 if len(hit) else close
    pr=[(tt,(p if oi==0 else 1-p)) for tt,p,oi,sz in r["t"] if wstart<=tt<min(touch,close-60)]
    pr=[x for x in pr if 0.5<=x[1]<0.9]
    if len(pr)<3: continue
    if len(pr)>15: pr=[pr[i] for i in rng.choice(len(pr),15,replace=False)]
    for tt,y in pr:
        j=np.searchsorted(z['t'],tt,side='right')-1; Sx=z['c'][j]
        if t in DV and VOL=='iv':
            d=DV[t]; k=np.searchsorted(d['t'],tt,side='right')-1; sig=d['v'][k]/100
        else: sig=rv30(z,tt)
        T=(end-tt)/(365.25*86400)
        mod=touch_prob(Sx,K,T,sig,mu=0.5*sig*sig,monitor_dt=60/(365.25*86400))  # driftless log-price, 1m monitoring
        rows.append(dict(id=r['id'],wk=str(pd.Timestamp(end,unit='s').to_period('W')),tick=t,y=m['yes'],p=y,mod=mod,sig=sig))
D=pd.DataFrame(rows)
print('vol',VOL,'prints',len(D),'markets',D.id.nunique())
D.to_pickle(f'data_local/touch_prints_{VOL}.pkl')
be=D.tick.isin(['BTC-USD','ETH-USD']); print('BTC/ETH: price %.3f model %.3f realised %.3f | SOL/XRP: price %.3f model %.3f realised %.3f'%(D.p[be].mean(),D['mod'][be].mean(),D.y[be].mean(),D.p[~be].mean(),D['mod'][~be].mean(),D.y[~be].mean()))
D['pb']=pd.cut(D.p,[.5,.6,.7,.8,.9])
print(D.groupby('pb',observed=True).agg(n=('y','size'),price=('p','mean'),model=('mod','mean'),realised=('y','mean')).round(3).to_string())
D['mb']=pd.cut(D['mod'],[0,.3,.45,.6,.75,1])
print(D.groupby('mb',observed=True).agg(n=('y','size'),price=('p','mean'),model=('mod','mean'),realised=('y','mean')).round(3).to_string())
# per market average, rule: buy NO when price - model > 0.10
D['cost']=(1-D.p)+0.05*D.p*(1-D.p)+0.01; D['ret']=((1-D.y)-D.cost)/D.cost
rng=np.random.default_rng(1)
def boot(g):
    m=g.groupby(['wk','id']).ret.mean().reset_index()
    u,inv=np.unique(m.wk.values,return_inverse=True); s=np.bincount(inv,weights=m.ret.values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(4000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return m.ret.mean(),np.quantile(b,.05),np.quantile(b,.95),len(m)
for thr in [None,0.0,0.1,0.2]:
    g=D if thr is None else D[D.p-D['mod']>thr]
    print(f"NO taker, gap>{thr}: ret/$ %+.3f CI90 [%+.3f,%+.3f] markets %d"%boot(g))
g=D[D.p-D['mod']<=0.0]; print("NO taker where model >= price: ret/$ %+.3f CI90 [%+.3f,%+.3f] markets %d"%boot(g))
