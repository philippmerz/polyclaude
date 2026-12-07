# Block bootstrap: "days" = 24h blocks aligned to 17:00Z (the market boundary). Remaining = (now -> next 17:00Z) segment sampled from the same
# clock segment of the last N days, plus k whole blocks sampled from the last N days. Mixture with a 15% 'hot regime' drawing from days 29-60 ago.
import requests,json,datetime as dt,numpy as np,sys
N=int(sys.argv[1]) if len(sys.argv)>1 else 28
U='https://xtracker.polymarket.com/api/users/realDonaldTrump/posts'
d=requests.get(U,params={'limit':10000},timeout=60).json()['data']
ts=np.array(sorted(dt.datetime.fromisoformat(p['createdAt'].replace('Z','+00:00')).timestamp() for p in d))
now=dt.datetime.now(dt.timezone.utc).timestamp()
D=86400
b0=dt.datetime(2026,12,8,17,tzinfo=dt.timezone.utc).timestamp()   # next boundary
seg=b0-now
def cnt(a,b): return int(((ts>=a)&(ts<b)).sum())
partials=np.array([cnt(now-k*D,b0-k*D) for k in range(1,N+1)])
blocks=np.array([cnt(b0-(k+1)*D,b0-k*D) for k in range(1,N+1)])
hot_p=np.array([cnt(now-k*D,b0-k*D) for k in range(N+1,61)]); hot_b=np.array([cnt(b0-(k+1)*D,b0-k*D) for k in range(N+1,61)])
print('partial seg h',round(seg/3600,1),'recent partial mean',partials.mean().round(1),'blocks mean',blocks.mean().round(1),'sd',blocks.std().round(1),'| hot blocks mean',hot_b.mean().round(1))
rng=np.random.default_rng(1)
def sim(obs,nblocks,n=50000):
    hot=rng.random(n)<0.15
    p=np.where(hot,rng.choice(hot_p,n),rng.choice(partials,n))
    b=np.zeros(n)
    for _ in range(nblocks): b+=np.where(hot,rng.choice(hot_b,n),rng.choice(blocks,n))
    return obs+p+b
edges=[0,20,40,60,80,100,120,140,160,180,200,10**6]
labels=['<20','20-39','40-59','60-79','80-99','100-119','120-139','140-159','160-179','180-199','200+']
mk={'dec1-8':(dt.datetime(2026,12,1,17,tzinfo=dt.timezone.utc).timestamp(),0),'dec4-11':(dt.datetime(2026,12,4,17,tzinfo=dt.timezone.utc).timestamp(),3),'dec8-15':(None,7)}
out={}
for name,(A,nb) in mk.items():
    if A is None: obs=0; s=np.zeros(50000); 
    if A is None:
        hot=rng.random(50000)<0.15; s=np.zeros(50000)
        for _ in range(7): s+=np.where(hot,rng.choice(hot_b,50000),rng.choice(blocks,50000))
        tot=s
    else:
        obs=cnt(A,now); tot=sim(obs,nb)
    pr={labels[i]:round(float(((tot>=edges[i])&(tot<edges[i+1])).mean()),3) for i in range(len(labels))}
    out[name]={'obs':obs,'fair':pr,'mean':float(tot.mean())}
    print(name,'obs',obs,'mean',round(tot.mean(),1),pr)
json.dump(out,open(f'xt_fair2_N{N}.json','w'),indent=1)
