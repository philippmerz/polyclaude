
"""Touch-ladder print-level re-test with the touch-time look-ahead removed.
The Nov-30 trade-level test cut prints at the START of the Yahoo hourly bar in which the touch happened. That silently
drops prints in the minutes before the touch (YES high, NO about to lose) -> biased toward NO.
Here: crypto (BTC/ETH/SOL/XRP) touch times come from Binance 1m high/low (the resolution source) -> exact cut;
equities: cut at the END of the touching hour (conservative: keeps every pre-touch print; post-touch prints are ~0.99 and
fall outside the band). Taker cost per share = (1-y) + 0.05*y*(1-y) + 0.01. Clustered by end-week."""
import json, datetime as dt, numpy as np, pandas as pd, collections
NH='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
S={m["id"]:m for m in json.load(open(NH+"touch_markets.json"))}
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
BIN={'BTC-USD':'BTCUSDT','ETH-USD':'ETHUSDT','SOL-USD':'SOLUSDT','XRP-USD':'XRPUSDT'}
SP={k:dict(np.load(f'data_local/spot_{v}.npz')) for k,v in BIN.items()}
YH={}
res=[]
for l in open(NH+"touch_trades.jsonl"):
    r=json.loads(l); m=S[r["id"]]; t=m["tick"]
    g=(m["git"] or "").replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    try: K=float(g.rstrip("k"))*(1000 if g.endswith("k") else 1)
    except: continue
    q=m["q"].lower(); down=("dip" in q) or ("(low)" in q) or ("↓" in (m["git"] or ""))
    end=ts(m["end"]); created=ts(m["created"]); close=ts(m["closed"]) if m["closed"] else end
    weekly="weekly" in m["series"] or "week of" in q or "before" in q
    wstart=max(created,end-(7 if weekly else 30.5)*86400)
    touch=close; mode=None
    if t in SP:
        z=SP[t]; i0,i1=np.searchsorted(z['t'],[wstart,close])
        c=z['c'][i0:i1]   # 1m CLOSE is a lower bound on the 1m high: touch time can only be LATE by <1 bar; we add 60s below
        hit=np.where(c<=K)[0] if down else np.where(c>=K)[0]
        if len(hit): touch=z['t'][i0+hit[0]]+60
        mode='binance'
    else:
        if t not in YH:
            try: h=json.load(open(NH+f"yh/{t}_1h.json")); YH[t]=[(a,hi,lo) for a,hi,lo in zip(h["t"],h["h"],h["l"]) if hi and lo]
            except Exception: YH[t]=None
        if YH[t] is None: continue
        for a,hi,lo in YH[t]:
            if a<wstart: continue
            if (down and lo<=K) or ((not down) and hi>=K): touch=min(touch,a+3600); break
        mode='yahoo_end'
    cut=min(touch,close-60)
    tr=[(p if oi==0 else 1-p) for tt,p,oi,sz in r["t"] if wstart<=tt<cut]
    tr=[y for y in tr if 0.5<=y<0.9]
    if len(tr)<3: continue
    yes=m["yes"]
    cost=np.array([(1-y)+0.05*y*(1-y)+0.01 for y in tr])
    res.append(dict(down=down,weekly=weekly,id=r["id"],wk=str(pd.Timestamp(end,unit='s').to_period('W')),tick=t,mode=mode,yes=yes,ybar=np.mean(tr),n=len(tr),tk=np.mean(((1-yes)-cost)/cost)))
D=pd.DataFrame(res); rng=np.random.default_rng(0)
def boot(g):
    u,inv=np.unique(g.wk.values,return_inverse=True); s=np.bincount(inv,weights=g.tk.values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(4000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return g.tk.mean(),np.quantile(b,.05),np.quantile(b,.95),len(u)
for nm,g in [('all',D),('crypto-binance (exact cut)',D[D['mode']=='binance']),('BTC/ETH',D[D.tick.isin(['BTC-USD','ETH-USD'])]),('SOL/XRP',D[D.tick.isin(['SOL-USD','XRP-USD'])]),('equities etc (hour-end cut)',D[D['mode']=='yahoo_end'])]:
    if len(g)>10: print(f"{nm:28s} markets {len(g):4d} avgYES {g.ybar.mean():.3f} YESrate {g.yes.mean():.3f} taker NO ret/$ %+.3f CI90 [%+.3f,%+.3f] weeks %d"%boot(g))
D['half']=np.where(D.wk<sorted(D.wk.unique())[len(D.wk.unique())//2],'H1','H2')
print(D.groupby('half').tk.agg(['mean','count']).round(3).to_dict())

D.to_pickle('data_local/touch_prints_market.pkl')
for nm,g in [('UP strikes',D[~D.down]),('DOWN strikes',D[D.down]),('weekly',D[D.weekly]),('monthly',D[~D.weekly]),('crypto DOWN',D[D.down&(D['mode']=='binance')]),('equity DOWN',D[D.down&(D['mode']!='binance')])]:
    if len(g)>10: print(f"{nm:14s} markets {len(g):4d} taker NO ret/$ %+.3f CI90 [%+.3f,%+.3f] weeks %d"%boot(g))
# week-level basket statistics -> Kelly for an equal-weight weekly basket
W=D.groupby('wk').tk.mean()
mu,sd=W.mean(),W.std()
print('weekly basket: weeks %d mean %+.3f sd %.3f share>0 %.2f worst %+.3f p5 %+.3f'%(len(W),mu,sd,(W>0).mean(),W.min(),W.quantile(.05)))
print('Kelly fraction of bankroll per weekly basket (mu/sd^2) %.2f ; quarter-Kelly %.2f'%(mu/sd**2,0.25*mu/sd**2))
# simulate fractional-Kelly growth by bootstrapping weeks
rng=np.random.default_rng(5)
for f in [0.05,0.10,0.20]:
    paths=np.prod(1+f*rng.choice(W.values,(20000,26)),axis=1)
    print('f=%.2f over 26 weeks: median x%.2f, p5 x%.2f, P(loss) %.2f'%(f,np.median(paths),np.quantile(paths,.05),(paths<1).mean()))
