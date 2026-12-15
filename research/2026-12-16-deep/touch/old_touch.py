"""Pre-sample test (Sep 2024 - Jun 2025 crypto ladders): same rule as quant/touch_prints.py (NO on untouched strikes,
YES print in [0.50,0.90), exact Binance-1m cut), cost = (1-y) + rate*y*(1-y) + 1c, rate in {0.01 (current), 0.05 (quant's)};
plus the hourly perp delta hedge from hedge_sim.py. One position per market per 6h. Clustered by calendar month."""
import json, math, datetime as dt, numpy as np, pandas as pd, re
from scipy.stats import norm
DD='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
M=json.load(open(DD+'old_ladders.json'))
COIN={'bitcoin':'BTCUSDT','ethereum':'ETHUSDT','solana':'SOLUSDT','xrp':'XRPUSDT'}
SP={v:dict(np.load(DD+f'spot_old_{v}.npz')) for v in COIN.values()}
LR={k:np.diff(np.log(v['c'])) for k,v in SP.items()}
def ts(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00').replace(' ','T').replace('+00:00:00','+00:00')[:25]).timestamp() if s else None
def tsx(s):
    if not s: return None
    s=s.replace('Z','').replace(' ','T')[:19]; return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()
rows=[];skipped=0
for m in M:
    title=m['ev_title'].lower(); coin=next((v for k,v in COIN.items() if k in title),None)
    if not coin or not m['t']: skipped+=1; continue
    g=(m['git'] or m['q']).replace('↑','').replace('↓','').replace('$','').replace(',','').strip().lower()
    mm=re.search(r'(\d+(\.\d+)?)\s*(k)?',g)
    if not mm: skipped+=1; continue
    K=float(mm.group(1))*(1000 if mm.group(3) else 1)
    q=m['q'].lower(); down=('dip' in q) or ('↓' in (m['git'] or '')) or ('(low)' in q) or ('fall' in q)
    end=tsx(m['end']); created=tsx(m['created']) or tsx(m['start']); close=tsx(m['closed']) or end
    if end is None or created is None: skipped+=1; continue
    weekly=(end-created)<12*86400
    wstart=max(created,end-(7 if weekly else 31)*86400)
    z=SP[coin]; i0,i1=np.searchsorted(z['t'],[wstart,close]); c=z['c'][i0:i1]; tt=z['t'][i0:i1]
    if len(c)<100: skipped+=1; continue
    # strike must be untouched at window start and on the right side
    hit=np.where(c<=K)[0] if down else np.where(c>=K)[0]
    touch=tt[hit[0]]+60 if len(hit) else close
    cut=min(touch,close-60)
    pr=sorted([(a,(p if oi==0 else 1-p)) for a,p,oi,sz in m['t'] if wstart<=a<cut])
    pr=[(a,y) for a,y in pr if 0.5<=y<0.9]
    th=[];last=-1e18
    for a,y in pr:
        if a-last>=6*3600: th.append((a,y)); last=a
    if len(pr)<3: continue
    yes=m['yes']; pay=1-yes
    U1=[];U5=[];H=[]
    for a,y in th:
        c1=(1-y)+0.01*y*(1-y)+0.01; c5=(1-y)+0.05*y*(1-y)+0.01
        U1.append((pay-c1,c1)); U5.append((pay-c5,c5))
        j0=np.searchsorted(z['t'],a); jT=np.searchsorted(z['t'],min(touch,close))
        w=LR[coin][max(0,j0-7*1440):j0]; sig=np.std(w) if len(w)>100 else np.nan
        pos=0.0;pnl=0.0;mx=0.0
        for j in range(j0,jT,60):
            S0=z['c'][j]; tau=max((end-z['t'][j])/60,1.0); b=abs(math.log(K/S0)); zz=b/(sig*math.sqrt(tau))
            dP=2*norm.pdf(zz)/(sig*math.sqrt(tau)*S0); tgt=(1 if not down else -1)*min(dP*S0,4.0)/S0
            pnl-=abs(tgt-pos)*S0*4.5e-4; pos=tgt; mx=max(mx,abs(pos)*S0)
            jn=min(j+60,jT); pnl+=pos*(z['c'][jn]-S0)-abs(pos)*S0*1e-5
        pnl-=abs(pos)*z['c'][min(jT,len(z['c'])-1)]*4.5e-4
        H.append((pay-c1+pnl,c1+mx/5))
    U1=np.array(U1);U5=np.array(U5);H=np.array(H)
    rows.append(dict(cid=m['cid'],coin=coin,down=down,weekly=weekly,mon=pd.Timestamp(end,unit='s').strftime('%Y-%m'),yes=yes,ybar=np.mean([y for _,y in pr]),n=len(th),
        p1=U1[:,0].mean(),c1=U1[:,1].mean(),p5=U5[:,0].mean(),c5=U5[:,1].mean(),ph=H[:,0].mean(),ch=H[:,1].mean()))
D=pd.DataFrame(rows); D.to_pickle(DD+'old_touch.pkl')
print('markets used',len(D),'skipped',skipped,'coins',D.coin.value_counts().to_dict(),'weekly',D.weekly.sum())
print('avg YES price',D.ybar.mean().round(3),'realised touch rate',D.yes.mean().round(3))
rng=np.random.default_rng(0)
def cs(g,p,c):
    W=g.groupby('mon').apply(lambda x:x[p].sum()/x[c].sum()); u=W.values
    b=[np.average(rng.choice(u,len(u))) for _ in range(3000)]
    return f"months {len(u)} mean/month-cluster {u.mean():+.3f} CI90 [{np.quantile(b,.05):+.3f},{np.quantile(b,.95):+.3f}] pooled {g[p].sum()/g[c].sum():+.3f} worst {u.min():+.3f}"
for nm,g in [('all',D),('UP',D[~D.down]),('DOWN',D[D.down]),('BTC',D[D.coin=='BTCUSDT'])]:
    if len(g)<5: continue
    print(nm,len(g),'unh fee.01',cs(g,'p1','c1')); print(nm,len(g),'unh fee.05',cs(g,'p5','c5')); print(nm,len(g),'hedged  ',cs(g,'ph','ch'))
print(D.groupby('mon').apply(lambda x:pd.Series(dict(n=len(x),touch=x.yes.mean(),ybar=x.ybar.mean(),unh=x.p1.sum()/x.c1.sum(),hed=x.ph.sum()/x.ch.sum()))).round(3).to_string())
