import json, datetime as dt, numpy as np
MTD={'nyc':1.39,'sea':1.18}
BR={'nyc':[0,2,3,3.75,4.75,6,99],'sea':[0,3.5,4.75,5.25,6,6.75,7.75,99]}
def f(x):
    return 0.0 if x in ('T',None) else (np.nan if x=='M' or x=='S' else float(str(x).rstrip('AS')))
out={}
for c in ['nyc','sea']:
    cl=json.load(open(f'clim_{c}.json'))['data']
    byyr={}
    for d,p in cl:
        y,m,dd=map(int,d.split('-'))
        if m==12: byyr.setdefault(y,{})[dd]=f(p)
    yrs=[y for y in byyr if len(byyr[y])==31 and not any(np.isnan(v) for v in byyr[y].values())]
    clim_rest=np.array([sum(byyr[y][d] for d in range(14,32)) for y in yrs])
    res={}
    allm=[]
    for mod in ['ecmwf_ifs025','gfs025']:
        e=json.load(open(f'ens_{c}_{mod}.json'))['daily']
        times=e['time']; keys=[k for k in e if k.startswith('precipitation_sum')]
        tots=[]
        for k in keys:
            v=e[k]; days=[int(t[-2:]) for t,x in zip(times,v) if x is not None and t.startswith('2026-12') and int(t[-2:])>=14]
            s=sum(x for t,x in zip(times,v) if x is not None and t.startswith('2026-12') and int(t[-2:])>=14)
            last=max(days)
            for y in yrs:
                tots.append(MTD[c]+s+sum(byyr[y][d] for d in range(last+1,32)))
        tots=np.array(tots); res[mod]=tots; allm.append(tots)
        print(c,mod,'members',len(keys),'last day',last,'median',np.median(tots).round(2))
    ens=np.concatenate(allm); clim=MTD[c]+clim_rest
    print(c,'clim-only median',np.median(clim).round(2),'n',len(clim))
    b=BR[c]; rows=[]
    for lo,hi in zip(b[:-1],b[1:]):
        pe=np.mean((ens>=lo)&(ens<hi)); pc=np.mean((clim>=lo)&(clim<hi)); pb=.75*pe+.25*pc
        rows.append((f'{lo}-{hi}',round(pe,3),round(pc,3),round(pb,3)))
        print(f'  {lo:>5}-{hi:<5} ens {pe:.3f} clim {pc:.3f} BLEND {pb:.3f}')
    out[c]=rows
json.dump(out,open('blind_fair.json','w'),indent=1)
