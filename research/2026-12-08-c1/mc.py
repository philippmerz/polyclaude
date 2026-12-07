import numpy as np
rng=np.random.default_rng(1)
N=200000
el=926746; rem=568
for mu in [640,646,652]:
  f=rng.normal(1,0.035,N)          # hashrate level uncertainty over remaining ~4 days
  T=rng.gamma(rem,1,N)*mu*f
  ch=(1209600/(el+T)-1)*100
  b=[(ch<-7).mean(),((ch>=-7)&(ch<-3)).mean(),((ch>=-3)&(ch<0)).mean(),(ch>=0).mean()]
  print(mu,np.round(b,3),round(ch.mean(),2),round(ch.std(),2))
