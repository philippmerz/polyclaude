import json, numpy as np, collections
r=json.load(open('bt_hist.json'))
r=[x for x in r if x['p24'] is not None]
y=np.array([x['y'] for x in r]); p=np.array([x['p24'] for x in r])
print('n',len(r),'beat rate',y.mean().round(3),'mean p24',p.mean().round(3))
for lo,hi in [(0,.3),(.3,.5),(.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,1.01)]:
    k=(p>=lo)&(p<hi)
    if k.sum(): print(f'p24 {lo:.1f}-{hi:.1f} n={k.sum():4d} meanp={p[k].mean():.3f} beat={y[k].mean():.3f} edge={y[k].mean()-p[k].mean():+.3f}')
# by time half
ends=[x['slug'] for x in r]
# company prior beat rate (leave-one-out, only past quarters) strategy
by=collections.defaultdict(list)
import re
rows=sorted(r,key=lambda x:x['slug'][-20:])
ms={m['slug']:m['end'] for m in json.load(open('/tmp/pm_earn_closed.json'))}
for x in r: x['tk']=x['slug'].split('-')[0]; x['end']=ms[x['slug']]
r.sort(key=lambda x:x['end'])
hist=collections.defaultdict(list); rows=[]
for x in r:
    h=hist[x['tk']]; rows.append((len(h), sum(h), x['p24'], x['y'])); h.append(x['y'])
rows=np.array(rows)
print('\nprior-history conditioning (n_prior>=3):')
for cond,name in [(lambda a: (a[:,0]>=3)&(a[:,1]==a[:,0]),'all prior beat'),(lambda a:(a[:,0]>=3)&(a[:,1]<=a[:,0]-2),'>=2 prior misses')]:
    k=cond(rows)
    for lo,hi in [(0,.6),(.6,.8),(.8,1.01)]:
        kk=k&(rows[:,2]>=lo)&(rows[:,2]<hi)
        if kk.sum(): print(f' {name:16s} p24 {lo}-{hi} n={kk.sum():3d} meanp={rows[kk,2].mean():.3f} beat={rows[kk,3].mean():.3f} edge={rows[kk,3].mean()-rows[kk,2].mean():+.3f}')
k=(rows[:,0]>=3)&(rows[:,1]==rows[:,0])&(rows[:,2]<.8)
pnl=rows[k,3]-rows[k,2]-0.03
print(' strategy all-prior-beat & p24<.8, buy at p24+3c: n',k.sum(),'mean pnl/share',pnl.mean().round(3),'se',(pnl.std()/np.sqrt(max(k.sum(),1))).round(3))
