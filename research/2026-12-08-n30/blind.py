# O30 blind fair, written before any PM book read. Sources: Northern Vibe tracker (6 Dec), The Writ (Grenier, 7 Dec), CBC/Global.
import numpy as np
rng=np.random.default_rng(0)
p={'LSM':.98,'SN':.98,'BBS':.62,'RPP':.52,'SHBA':.25,'YM':.005}
N=400000
# common Liberal-night shock: probit-type correlation rho=0.3
from scipy.stats import norm
z=rng.standard_normal(N)
cnt=np.zeros(N,int)
for k,v in p.items():
    e=np.sqrt(.3)*z+np.sqrt(.7)*rng.standard_normal(N)
    cnt+= (e< norm.ppf(v))
for k in range(7): print(k, round((cnt==k).mean(),3))
