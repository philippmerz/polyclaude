import numpy as np
from scipy.stats import norm
rng=np.random.default_rng(1);N=300000
def dist(p,rho=.3):
    z=rng.standard_normal(N);cnt=np.zeros(N,int)
    for v in p: cnt+=(np.sqrt(rho)*z+np.sqrt(1-rho)*rng.standard_normal(N)<norm.ppf(v))
    return [round((cnt==k).mean(),3) for k in range(7)]
for name,p in {'revised':[.98,.98,.72,.50,.25,.005],'libhigh':[.99,.99,.85,.65,.30,.005],'market-ish':[.99,.99,.88,.72,.12,.005],'rho.6 revised':None}.items():
    if p is None: print(name,dist([.98,.98,.72,.50,.25,.005],.6)); continue
    print(name,dist(p))
