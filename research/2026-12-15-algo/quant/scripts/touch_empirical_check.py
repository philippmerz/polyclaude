
"""Apply the empirical touch pricer to the crypto touch prints (from touch_pricer_check.py) and test calibration + trading."""
import sys, os, numpy as np, pandas as pd, json, datetime as dt
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pricers.empirical_touch import EmpiricalTouch
NH='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
D=pd.read_pickle('data_local/touch_prints_rv.pkl')
# re-attach print time / strike / end: recompute from source (kept minimal: we stored only model outputs) -> rebuild
S={m["id"]:m for m in json.load(open(NH+"touch_markets.json"))}
def ts(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
BIN={'BTC-USD':'BTCUSDT','ETH-USD':'ETHUSDT','SOL-USD':'SOLUSDT','XRP-USD':'XRPUSDT'}
ET={}
for k,v in BIN.items():
    z=np.load(f'data_local/spot_{v}.npz'); ET[k]=(EmpiricalTouch(z['t'],z['c']),z['t'],z['c'])
rows=[]; rng=np.random.default_rng(0)
for l in open(NH+"touch_trades.jsonl"):
    r=json.loads(l); m=S[r["id"]]; t=m["tick"]
    if t not in ET: continue
    g=(m["git"] or "").replace("↑","").replace("↓","").replace("$","").replace(",","").strip().lower()
    try: K=float(g.rstrip("k"))*(1000 if g.endswith("k") else 1)
    except: continue
    q=m["q"].lower(); down=("dip" in q) or ("(low)" in q) or ("↓" in (m["git"] or ""))
    end=ts(m["end"]); created=ts(m["created"]); close=ts(m["closed"]) if m["closed"] else end
    weekly="weekly" in m["series"] or "week of" in q or "before" in q
    wstart=max(created,end-(7 if weekly else 30.5)*86400)
    et,zt,zc=ET[t]; i0,i1=np.searchsorted(zt,[wstart,close]); c=zc[i0:i1]
    hit=np.where(c<=K)[0] if down else np.where(c>=K)[0]
    touch=zt[i0+hit[0]]+60 if len(hit) else close
    pr=[(tt,(p if oi==0 else 1-p)) for tt,p,oi,sz in r["t"] if wstart<=tt<min(touch,close-60)]
    pr=[x for x in pr if 0.5<=x[1]<0.9]
    if len(pr)<3: continue
    if len(pr)>15: pr=[pr[i] for i in rng.choice(len(pr),15,replace=False)]
    for tt,y in pr:
        j=np.searchsorted(zt,tt,side='right')-1; Sx=zc[j]
        if (down and Sx<=K) or ((not down) and Sx>=K): continue
        pe=et.prob(tt,Sx,K,(end-tt)/3600)
        rows.append(dict(id=r['id'],wk=str(pd.Timestamp(end,unit='s').to_period('W')),tick=t,y=m['yes'],p=y,emp=pe,H=(end-tt)/3600))
E=pd.DataFrame(rows).dropna(); E.to_pickle('data_local/touch_prints_emp.pkl')
print('prints',len(E),'markets',E.id.nunique())
E['pb']=pd.cut(E.p,[.5,.6,.7,.8,.9])
print(E.groupby('pb',observed=True).agg(n=('y','size'),price=('p','mean'),empirical=('emp','mean'),realised=('y','mean')).round(3).to_string())
E['eb']=pd.cut(E.emp,[0,.3,.45,.6,.75,1])
print(E.groupby('eb',observed=True).agg(n=('y','size'),price=('p','mean'),empirical=('emp','mean'),realised=('y','mean')).round(3).to_string())
def ll(q,y): q=np.clip(q,1e-3,1-1e-3); return -np.mean(y*np.log(q)+(1-y)*np.log(1-q))
print('logloss PM %.4f  empirical %.4f  50/50 blend %.4f'%(ll(E.p,E.y),ll(E.emp,E.y),ll(0.5*E.p+0.5*E.emp,E.y)))
E['cost']=(1-E.p)+0.05*E.p*(1-E.p)+0.01; E['ret']=((1-E.y)-E.cost)/E.cost
rng=np.random.default_rng(1)
def boot(g):
    m=g.groupby(['wk','id']).ret.mean().reset_index()
    u,inv=np.unique(m.wk.values,return_inverse=True); s=np.bincount(inv,weights=m.ret.values); c=np.bincount(inv)
    idx=rng.integers(0,len(u),(4000,len(u))); b=s[idx].sum(1)/c[idx].sum(1); return m.ret.mean(),np.quantile(b,.05),np.quantile(b,.95),len(m),len(u)
for thr in [-1,0.0,0.05,0.10,0.15]:
    g=E[(1-E.emp)-E.cost>thr]
    print(f"NO taker if empirical NO fair - cost > {thr}: ret/$ %+.3f CI90 [%+.3f,%+.3f] markets %d weeks %d"%boot(g))
g=E[(1-E.emp)-E.cost<=0]; print("NO taker where empirical says no edge: ret/$ %+.3f CI90 [%+.3f,%+.3f] markets %d weeks %d"%boot(g))
