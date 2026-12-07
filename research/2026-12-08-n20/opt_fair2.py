# Smoothed version: per-strike IV from OTM mids (calls K>=S, puts K<S), weighted quadratic smile fit in log-moneyness,
# digital P(S_T>K) = -dC/dK computed numerically on the fitted smile (includes skew term). T = 4 trading days (Dec 8-11 closes) / 252.
import requests, json, sys, math
import numpy as np
from math import log, sqrt, exp
from scipy.stats import norm
from scipy.optimize import brentq
H={'User-Agent':'Mozilla/5.0','Accept':'application/json'}
T=4/252; r=0.04
def bs_call(S,K,s): 
    d1=(log(S/K)+(r+s*s/2)*T)/(s*sqrt(T)); d2=d1-s*sqrt(T); return S*norm.cdf(d1)-K*exp(-r*T)*norm.cdf(d2)
def bs_put(S,K,s): return bs_call(S,K,s)-S+K*exp(-r*T)
def iv(price,S,K,call):
    f=(lambda s: bs_call(S,K,s)-price) if call else (lambda s: bs_put(S,K,s)-price)
    try: return brentq(f,0.02,5)
    except Exception: return None
def chain(tk):
    j=requests.get(f'https://api.nasdaq.com/api/quote/{tk}/option-chain',params={'assetclass':'stocks','limit':400,'fromdate':'2026-12-11','todate':'2026-12-11','excode':'oprac','callput':'callput','money':'all','type':'all'},headers=H,timeout=30).json()
    S=float(j['data']['lastTrade'].split('$')[1].split(' ')[0].replace(',',''))
    pts=[]
    for x in j['data']['table']['rows']:
        try: k=float(x['strike'])
        except Exception: continue
        call = k>=S
        b,a=(x['c_Bid'],x['c_Ask']) if call else (x['p_Bid'],x['p_Ask'])
        try: b=float(b); a=float(a)
        except Exception: continue
        if a<=0 or b<=0 or a<=b or (a-b)/((a+b)/2)>0.6: continue
        v=iv((a+b)/2,S,k,call)
        if v and abs(log(k/S))<0.25: pts.append((log(k/S),v,1/((a-b)+0.01)))
    return S,pts
out={}
for tk in (sys.argv[1:] or ['NVDA','TSLA','META','MU','AAPL','MSFT','AMZN','GOOGL']):
    S,pts=chain(tk)
    x=np.array([p[0] for p in pts]); y=np.array([p[1] for p in pts]); w=np.array([p[2] for p in pts])
    c=np.polyfit(x,y,2,w=np.sqrt(w))
    sig=lambda K: max(0.05,float(np.polyval(c,log(K/S))))
    ev=requests.get('https://gamma-api.polymarket.com/events',params={'slug':f'{tk.lower()}-above-on-december-11-2026'}).json()
    strikes=[float(m['groupItemTitle'].replace('$','').replace(',','')) for m in ev[0]['markets']]
    f={}
    for K in strikes:
        h=K*0.002
        dig=-(bs_call(S,K+h,sig(K+h))-bs_call(S,K-h,sig(K-h)))/(2*h)*exp(r*T)
        f[K]=round(min(max(dig,0),1),4)
    out[tk]={'S':S,'atm_iv':round(sig(S),3),'n_pts':len(pts),'fair':f}
    print(tk,S,'atmIV',round(sig(S),3),'pts',len(pts),f)
json.dump(out,open('opt_fairs2.json','w'),indent=1)
