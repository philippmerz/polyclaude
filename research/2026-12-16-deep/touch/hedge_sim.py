"""Touch-ladder NO legs (crypto, exact Binance cut) with and without a dynamic perp delta hedge.
Entry: every in-band print (YES 0.50-0.90, untouched) as in quant/touch_prints.py, but at the CURRENT fee (crypto 0.01) + 1c slippage;
one NO share per print, aggregated per market. Hedge: perp delta of the driftless-GBM one-touch with trailing-7d 1m RV,
rebalanced hourly, notional capped at 4 USD per NO share, unwound at touch/expiry; perp taker fee 4.5 bp per traded notional,
funding 0.001%/h on |notional|. Capital per share = NO cost + margin (|notional|/5 max over life, conservative)."""
import json, datetime as dt, numpy as np, pandas as pd, math
from scipy.stats import norm
NH='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'; Q='/workspace/polyclaude-live/research/2026-12-15-algo/quant/data_local/'
S={m["id"]:m for m in json.load(open(NH+"touch_markets.json"))}
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
BIN={'BTC-USD':'BTCUSDT','ETH-USD':'ETHUSDT','SOL-USD':'SOLUSDT','XRP-USD':'XRPUSDT'}
SP={k:dict(np.load(Q+f'spot_{v}.npz')) for k,v in BIN.items()}
LR={k:np.diff(np.log(v['c'])) for k,v in SP.items()}
FEE_PERP=4.5e-4; FUND=1e-5; CAP=4.0
rows=[]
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
    z=SP[t]; i0,i1=np.searchsorted(z['t'],[wstart,close]); c=z['c'][i0:i1]; tt=z['t'][i0:i1]
    hit=np.where(c<=K)[0] if down else np.where(c>=K)[0]
    touch=tt[hit[0]]+60 if len(hit) else close
    cut=min(touch,close-60)
    pr=sorted([(a,(p if oi==0 else 1-p)) for a,p,oi,sz in r["t"] if wstart<=a<cut])
    pr=[(a,y) for a,y in pr if 0.5<=y<0.9]
    if len(pr)<3: continue
    th=[];last=-1e18
    for a,y in pr:
        if a-last>=6*3600: th.append((a,y)); last=a
    pr=th
    yes=m["yes"]; lr=LR[t]
    res_u=[];res_h=[];caps=[]
    for a,y in pr:
        cost=(1-y)+0.01*y*(1-y)+0.01
        pay=1-yes
        # hedge path, hourly
        j0=np.searchsorted(z['t'],a); jT=np.searchsorted(z['t'],min(touch,close))
        w=lr[max(0,j0-7*1440):j0]; sig=np.std(w) if len(w)>100 else np.nan   # per-minute sd
        pos=0.0; pnl=0.0; mx=0.0
        for j in range(j0,jT,60):
            S0=z['c'][j]; tau=max((end-z['t'][j])/60,1.0)
            b=abs(math.log(K/S0)); zz=b/(sig*math.sqrt(tau))
            dP=2*norm.pdf(zz)/(sig*math.sqrt(tau)*S0)          # |dP_touch/dS|
            tgt=(1 if not down else -1)*min(dP*S0,CAP)/S0        # coin units per NO share (long perp for UP strike)
            pnl-=abs(tgt-pos)*S0*FEE_PERP; pos=tgt; mx=max(mx,abs(pos)*S0)
            jn=min(j+60,jT); pnl+=pos*(z['c'][jn]-S0)-abs(pos)*S0*FUND
        Sx=z['c'][min(jT,len(z['c'])-1)]; pnl-=abs(pos)*Sx*FEE_PERP
        res_u.append((pay-cost,cost)); res_h.append((pay-cost+pnl,cost+mx/5)); caps.append(mx)
    u=np.array(res_u); h=np.array(res_h)
    rows.append(dict(id=r['id'],tick=t,down=down,weekly=weekly,wk=str(pd.Timestamp(end,unit='s').to_period('W')),yes=yes,n=len(pr),
        ru=u[:,0].sum()/u[:,1].sum(),rh=h[:,0].sum()/h[:,1].sum(),pu=u[:,0].mean(),ph=h[:,0].mean(),cu=u[:,1].mean(),ch=h[:,1].mean(),capmax=np.mean(caps)))
D=pd.DataFrame(rows); D.to_pickle('/workspace/polyclaude-live/research/2026-12-16-deep/data/touch_hedge.pkl')
rng=np.random.default_rng(0)
def wk_stats(col_p,col_c):
    W=D.groupby('wk').apply(lambda g:g[col_p].sum()/g[col_c].sum())
    u=W.values; b=[rng.choice(u,len(u)).mean() for _ in range(4000)]
    return dict(markets=len(D),weeks=len(u),mean=u.mean(),ci90=(np.quantile(b,.05),np.quantile(b,.95)),sd=u.std(),worst=u.min(),p5=np.quantile(u,.05),pos=(u>0).mean())
print('UNHEDGED',{k:np.round(v,3) for k,v in wk_stats('pu','cu').items()})
print('HEDGED  ',{k:np.round(v,3) for k,v in wk_stats('ph','ch').items()})
for nm,g in [('up',D[~D.down]),('down',D[D.down])]:
    print(nm,len(g),'unh/$',round(g.pu.sum()/g.cu.sum(),3),'hed/$',round(g.ph.sum()/g.ch.sum(),3))
print('mean max hedge notional per share',D.capmax.mean().round(2))
