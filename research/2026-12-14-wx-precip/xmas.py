import json,subprocess,numpy as np
C={'New York City':('NYC',40.7789,-73.9692,'America/New_York'),'Chicago':('ORD',41.96,-87.93,'America/Chicago'),'Minneapolis':('MSP',44.88,-93.23,'America/Chicago'),'Milwaukee':('MKE',42.95,-87.9,'America/Chicago'),'Buffalo':('BUF',42.94,-78.74,'America/New_York'),'Syracuse':('SYR',43.11,-76.1,'America/New_York'),'Cleveland':('CLE',41.41,-81.85,'America/New_York'),'Burlington, VT':('BTV',44.47,-73.15,'America/New_York'),'Salt Lake City':('SLC',40.79,-111.97,'America/Denver'),'Philadelphia':('PHL',39.87,-75.23,'America/New_York')}
def sh(*a): return subprocess.run(a,capture_output=True,text=True).stdout
res={}
for name,(sid,la,lo,tz) in C.items():
    d=json.loads(sh('curl','-s','-X','POST','https://data.rcc-acis.org/StnData','-H','Content-Type: application/json','-d',json.dumps({'sid':sid,'sdate':'1991-12-25','edate':'2025-12-25','elems':[{'name':'snow','interval':[1,0,0]}]})))['data']
    v=[x[1] for x in d if x[1] not in ('M',)]
    clim=np.mean([0 if x=='T' else float(x)>=0.1 for x in v])
    ps=[]
    for m in ['ecmwf_ifs025','gfs05']:
        e=json.loads(sh('curl','-s',f'https://ensemble-api.open-meteo.com/v1/ensemble?latitude={la}&longitude={lo}&daily=snowfall_sum&timezone={tz}&forecast_days=16&models={m}&precipitation_unit=inch'))['daily']
        i=e['time'].index('2026-12-25'); ks=[k for k in e if k.startswith('snowfall_sum')]
        vals=[e[k][i] for k in ks if e[k][i] is not None]
        # open-meteo snowfall in inch already (snow depth); use >=0.15 to offset grid/obs
        if vals: ps.append(np.mean([x>=0.15 for x in vals]))
    ens=np.mean(ps) if ps else np.nan
    fair=0.5*ens+0.5*clim
    res[name]=dict(clim=round(clim,3),n=len(v),ens=round(ens,3),fair=round(fair,3))
    print(f'{name:16s} clim {clim:.2f} (n{len(v)}) ens {ens:.2f} -> BLIND {fair:.2f}')
json.dump(res,open('xmas_blind.json','w'),indent=1)
