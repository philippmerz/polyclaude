
"""WS1: daily crypto 'above K' / range-bucket markets vs. mathematical pricers. Walk-forward, no look-ahead.

Rows: every PM price point at time t with end-t >= bucket length (the last bucket can contain the settlement value).
Spot S_t = Binance 1m close at the minute <= t (exact resolution source). Implied vol: Deribit DVOL (30d) <= t.
Models (prob that S_T > K, buckets by differences):
  A  BS with sigma=DVOL, calendar time
  B  BS with sigma=DVOL, seasonal variance clock (profile fitted on trailing 120d)
  C  BS with EWMA realised variance on the variance clock (all 4 assets)
  D  Student-t on the clock with walk-forward MLE (vol multiplier k, tail nu, drift m) fitted on outcomes of prior months
Blend E: logistic on [logit p_PM, logit q_D] fitted on prior months -> does math add info beyond the market?"""
import json, numpy as np, pandas as pd, datetime as dt, sys, os
from scipy.special import ndtr, logit, expit
from scipy.stats import t as tdist
from scipy.optimize import minimize
from scipy.signal import lfilter
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pricers.volclock import fit_profile, MOW, YEAR_MIN
D='data_local/'
HS=float(sys.argv[1]) if len(sys.argv)>1 else 0.01
U={u['id']:u for u in json.load(open(D+'universe.json'))}
def ts(s): return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
SYM={'BTC':'BTCUSDT','ETH':'ETHUSDT','SOL':'SOLUSDT','XRP':'XRPUSDT'}
spot={a:dict(np.load(D+f'spot_{s}.npz')) for a,s in SYM.items()}  # materialise (NpzFile re-decompresses on every access)
dvol={a:dict(np.load(D+f'dvol_{a}.npz')) for a in ['BTC','ETH']}
# ---- seasonal profile per (asset, month) from trailing 120 days; EWMA deseasonalised variance level ----
prof={}; level={}; cum={}
for a,z in spot.items():
    t,c=z['t'],z['c']
    r=np.diff(np.log(c),prepend=np.log(c[0])); r[0]=0
    mow=((t//60)+3*1440)%MOW
    months=pd.period_range('2025-09','2026-12',freq='M')
    w_all=np.ones(len(t))
    for m in months:
        s=int(m.to_timestamp().tz_localize('UTC').timestamp()); e=int((m+1).to_timestamp().tz_localize('UTC').timestamp())
        sel=(t>=s-120*86400)&(t<s)
        if sel.sum()<50000: continue
        p=fit_profile(t[sel],c[sel]); prof[(a,str(m))]=p
        msk=(t>=s)&(t<e); w_all[msk]=p[mow[msk]]
    x=np.minimum(r*r,np.quantile(r*r,0.9995))/w_all
    hl=1440.0; lam=0.5**(1/hl)
    L=lfilter([1-lam],[1,-lam],x)          # EWMA per-minute variance at average seasonality, uses r up to t
    level[a]=L
    # cumulative seasonal weight for fast clock integrals within the month's profile
def spot_at(a,t):
    z=spot[a]; i=np.searchsorted(z['t'],t,side='right')-1; return z['c'][i], i
CUM={k:np.concatenate([[0.0],np.cumsum(np.concatenate([v,v]))]) for k,v in prof.items()}
def clock_min(a,t0,t1):
    """Seasonally weighted minutes in (t0,t1] using the profile of t0's month (fitted on trailing data only)."""
    m=str(pd.Timestamp(t0,unit='s').to_period('M'))
    cs=CUM.get((a,m)); n=int((t1-t0)//60)
    if cs is None: return float(n)
    m0=int(((t0//60)+3*1440)%MOW); full,rem=divmod(n,MOW)
    return float(full*cs[MOW]+cs[m0+rem]-cs[m0])
rows=[]
for line in open(D+'pm_hist.jsonl'):
    o=json.loads(line); u=U.get(o['id'])
    if not u or not o['h']: continue
    e=ts(u['end']); h=np.array(o['h'],dtype=float)
    dts=np.diff(h[:,0]); bkt=np.median(dts) if len(dts) else 10800
    for t,p in h:
        t=int(t); hrs=(e-t)/3600
        if e-t<max(bkt,10800) or hrs>72: continue
        if t<1756684800: continue     # profiles start Sep-2025
        S,i=spot_at(u['asset'],t)
        if i<0: continue
        rows.append((o['id'],u['asset'],u['kind'],u['lo'] or 0.0,u['hi'] or 0.0,e,t,hrs,p,u['y'],S,level[u['asset']][i],
                     (u['fee'] or {}).get('rate',0.0),(u['fee'] or {}).get('exponent',1.0),u['ev'],bkt))
df=pd.DataFrame(rows,columns='id asset kind lo hi end t hrs p y S L rate expo ev bkt'.split())
print('rows',len(df),flush=True)
df['clk']=[clock_min(a,t,e) for a,t,e in zip(df.asset,df.t,df.end)]
df['Tcal']=(df.end-df.t)/(365.25*86400)
def dv(a,t):
    if a not in dvol: return np.nan
    z=dvol[a]; i=np.searchsorted(z['t'],t,side='right')-1; return z['v'][i]/100
df['iv']=[dv(a,t) for a,t in zip(df.asset,df.t)]
def model_prob(df,sd,cdf=ndtr,m=0.0):
    # 'above': P(S_T>lo); bucket: P(S_T>lo)-P(S_T>hi) with lo=0 -> 1, hi=0 -> +inf
    pa=np.where(df.lo>0, cdf((np.log(df.S/np.where(df.lo>0,df.lo,1))+m)/sd), 1.0)
    pb=np.where(df.hi>0, cdf((np.log(df.S/np.where(df.hi>0,df.hi,1))+m)/sd), 0.0)
    q=np.where(df.kind=='above',pa,pa-pb)
    return np.clip(q,1e-4,1-1e-4)
# zero drift: -sigma^2/2 T is < 0.05% at these horizons
df['qA']=model_prob(df,df.iv*np.sqrt(df.Tcal))
df['qB']=model_prob(df,df.iv*np.sqrt(df.clk/YEAR_MIN))
df['qC']=model_prob(df,np.sqrt(df.L*df.clk))
df['m']=pd.to_datetime(df.t,unit='s').dt.to_period('M')
# ---- D: walk-forward MLE of (k, nu, drift) on outcomes of prior months, base vol = EWMA RV clock ----
def qD(par,g):
    """Student-t log-return with unit variance scaled by k * EWMA-RV-on-clock; par = (k, log(nu-2.05))."""
    k,lnu=par; nu=2.05+np.exp(lnu)
    sd=k*np.sqrt(g.L*g.clk)*np.sqrt((nu-2)/nu)
    return model_prob(g,sd,lambda x: tdist.cdf(x,nu))
def nll(par,g):
    q=qD(par,g); return -np.mean(g.y*np.log(q)+(1-g.y)*np.log(1-q))
months=sorted(df.m.unique()); res=[]
for m in months[2:]:
    s=m.to_timestamp().tz_localize('UTC').timestamp()
    tr=df[df.end<s]; te=df[df.m==m].copy()
    if len(tr)<5000 or len(te)==0: continue
    trs=tr.sample(n=min(15000,len(tr)),random_state=0)
    fit=minimize(nll,[1.0,np.log(3.0)],args=(trs,),method='Nelder-Mead',options=dict(maxiter=120,xatol=1e-3,fatol=1e-6))
    te['qD']=qD(fit.x,te); tr=tr.copy(); tr['qD']=qD(fit.x,tr)
    # blend E on training months
    X=np.c_[logit(np.clip(tr.p,0.005,0.995)),logit(tr.qD)]
    from sklearn.linear_model import LogisticRegression
    lr=LogisticRegression(C=1.0).fit(X,tr.y)
    te['qE']=lr.predict_proba(np.c_[logit(np.clip(te.p,0.005,0.995)),logit(te.qD)])[:,1]
    te['k'],te['nu']=fit.x[0],2.05+np.exp(fit.x[1]); te['bE']=str(np.round(lr.coef_[0],2))
    res.append(te); print('month',m,'k %.3f nu %.2f'%(fit.x[0],2.05+np.exp(fit.x[1])),flush=True)
T=pd.concat(res); T.to_pickle(D+'crypto_oos.pkl')
def ll(q,y): q=np.clip(q,1e-4,1-1e-4); return -np.mean(y*np.log(q)+(1-y)*np.log(1-q))
print(f"OOS rows {len(T)} markets {T.id.nunique()} days {T.ev.nunique()} months {T.m.min()}..{T.m.max()}")
print('fitted k/nu by month:',T.groupby('m')[['k','nu']].first().round(2).to_dict('list'))
print('blend coefs (logit p, logit qD) by month:',T.groupby('m').bE.first().to_dict())
pm=np.clip(T.p,1e-4,1-1e-4)
for nm,q in [('PM',pm),('A DVOL cal',T.qA),('B DVOL clock',T.qB),('C RV clock',T.qC),('D t-MLE',T.qD),('E blend',T.qE)]:
    ok=q.notna()
    print(f"{nm:14s} logloss {ll(q[ok],T.y[ok]):.4f}  brier {np.mean((q[ok]-T.y[ok])**2):.4f}  n {ok.sum()}")
print('BTC/ETH only:')
be=T.asset.isin(['BTC','ETH'])
for nm,q in [('PM',pm[be]),('A',T.qA[be]),('B',T.qB[be]),('C',T.qC[be]),('D',T.qD[be]),('E',T.qE[be])]:
    print(f"  {nm:4s} logloss {ll(q,T.y[be]):.4f}")
for lo_,hi_ in [(3,6),(6,12),(12,24),(24,72)]:
    g=T[(T.hrs>=lo_)&(T.hrs<hi_)]
    print(f"  h[{lo_},{hi_}) n {len(g)}  PM {ll(np.clip(g.p,1e-4,1-1e-4),g.y):.4f}  D {ll(g.qD,g.y):.4f}  E {ll(g.qE,g.y):.4f}")
