# Fair for Trump Truth Social count markets: observed count so far + empirical distribution of the remaining-window count,
# taken from all past windows with the same start weekday/hour and length (2026 history, last 20 weeks weighted equally).
import requests,json,datetime as dt,numpy as np,sys
K=int(sys.argv[1]) if len(sys.argv)>1 else 20
U='https://xtracker.polymarket.com/api/users/realDonaldTrump/posts'
d=requests.get(U,params={'limit':10000},timeout=60).json()['data']
ts=np.array(sorted(dt.datetime.fromisoformat(p['createdAt'].replace('Z','+00:00')).timestamp() for p in d))
now=dt.datetime.now(dt.timezone.utc).timestamp()
last=ts.max(); print('posts',len(ts),'last post',dt.datetime.fromtimestamp(last,dt.timezone.utc),'now',dt.datetime.fromtimestamp(now,dt.timezone.utc))
def cnt(a,b): return int(((ts>=a)&(ts<b)).sum())
W=7*86400
mk={'dec1-8':('2026-12-01T17:00:00+00:00','2026-12-08T16:59:59+00:00'),'dec4-11':('2026-12-04T17:00:00+00:00','2026-12-11T16:59:59+00:00'),'dec8-15':('2026-12-08T17:00:00+00:00','2026-12-15T16:59:59+00:00')}
edges=[0,20,40,60,80,100,120,140,160,180,200,10**6]
labels=['<20','20-39','40-59','60-79','80-99','100-119','120-139','140-159','160-179','180-199','200+']
out={}
weekly=[cnt(now-W*(k+1),now-W*k) for k in range(20)]
print('trailing 7d counts (most recent first):',weekly)
for name,(a,b) in mk.items():
    A=dt.datetime.fromisoformat(a).timestamp(); B=dt.datetime.fromisoformat(b).timestamp()+1
    obs=cnt(A,min(now,B)); rem=max(0,B-max(now,A))
    # remaining windows: same clock alignment, shifted by whole weeks back (k=1..20)
    sims=[]
    for k in range(1,K+1):
        s=max(now,A)-k*W; sims.append(cnt(s,s+rem))
    sims=np.array(sims)
    tot=obs+sims
    # smooth: add Poisson-ish jitter via kernel (±sqrt) by resampling
    rng=np.random.default_rng(0); samp=rng.choice(tot,20000)+np.round(rng.normal(0,np.sqrt(np.maximum(sims.mean(),1))*0.5,20000)).astype(int)
    probs={labels[i]:round(float(((samp>=edges[i])&(samp<edges[i+1])).mean()),3) for i in range(len(labels))}
    out[name]={'observed':obs,'remaining_h':round(rem/3600,1),'rem_sims':sims.tolist(),'fair':probs}
    print(name,'obs',obs,'rem h',round(rem/3600,1),'rem mean',sims.mean().round(1),'sd',sims.std().round(1),probs)
json.dump(out,open(f"xt_fair_K{K}.json","w"),indent=1)
