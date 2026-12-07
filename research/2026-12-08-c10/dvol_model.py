import json, time, math, random, urllib.request, urllib.parse
import numpy as np
class _C:
    def get(self,u,params=None):
        q=u+"?"+urllib.parse.urlencode(params or {})
        b=urllib.request.urlopen(urllib.request.Request(q,headers={"User-Agent":"x"}),timeout=60).read()
        class R: pass
        r=R(); r.json=lambda: json.loads(b); return r
c=_C()
def hist(cur):
    out=[]; end=int(time.time()*1000)
    for k in range(6):
        r=c.get("https://www.deribit.com/api/v2/public/get_volatility_index_data",params=dict(currency=cur,start_timestamp=end-1000*86400*1000,end_timestamp=end,resolution="1D")).json()
        d=r['result']['data']
        if not d: break
        out=d+out; end=d[0][0]-1
        if len(d)<900: break
    return sorted({x[0]:x for x in out}.values())
res={}
for cur,levels in (('BTC',[45,40,35,30]),('ETH',[60,55,50,45])):
    d=hist(cur); C=np.array([x[4] for x in d]); L=np.array([x[3] for x in d])
    x=np.log(C)
    # fit AR(1) on log close
    a,b=np.polyfit(x[:-1],x[1:],1); resid=x[1:]-(a*x[:-1]+b); s=resid.std()
    mu=b/(1-a); kappa=-math.log(a)
    lowgap=np.log(L[1:]/C[:-1]); lowgap_rel=np.log(L/C)   # intraday low relative to same-day close
    # empirical: low below close by
    lg=lowgap_rel
    # Monte Carlo: 24 days, AR(1) with bootstrap residuals (fat tails), daily low = close*exp(sampled lowgap)
    rng=np.random.default_rng(1); N=40000; T=24
    xs=np.full(N,math.log(C[-1])); mn=np.full(N,np.inf)
    for t in range(T):
        xs=a*xs+b+rng.choice(resid,N)
        low=xs+rng.choice(lg,N)
        mn=np.minimum(mn,low)
    out={'n_days':len(C),'start':time.strftime('%Y-%m-%d',time.gmtime(d[0][0]/1000)),'last':C[-1],'mu_level':round(math.exp(mu),1),'halflife_d':round(math.log(2)/kappa,1),'resid_sd':round(s,4)}
    for lv in levels: out[f'P_dip_{lv}']=round(float((mn<=math.log(lv)).mean()),4)
    # empirical analog: days where close in [0.9,1.1]*last and close/max(prev 7d) < 0.7 (post-spike decay)
    hits={lv:[] for lv in levels}
    for i in range(7,len(C)-T):
        if 0.85*C[-1]<=C[i]<=1.15*C[-1] and C[i]/C[i-7:i].max()<0.75:
            for lv in levels: hits[lv].append(L[i+1:i+1+T].min()<=lv*C[i]/C[-1])
    out['analog_n']=len(hits[levels[0]])
    for lv in levels: out[f'analog_P_{lv}']=round(sum(hits[lv])/max(1,len(hits[lv])),3)
    res[cur]=out
print(json.dumps(res,indent=1))
json.dump(res,open('dvol_model.json','w'),indent=1)
