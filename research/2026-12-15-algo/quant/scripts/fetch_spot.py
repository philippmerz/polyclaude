
"""Binance 1m klines (close) from data.binance.vision monthly dumps -> data_local/spot_<SYM>.npz (minute ts, close).
Binance BTCUSDT 1m close is the exact resolution source of the PM daily crypto markets."""
import urllib.request, zipfile, io, numpy as np, datetime as dt, sys, json
H={"User-Agent":"Mozilla/5.0"}
months=[]
y,m=2025,5
while (y,m)<=(2026,11):
    months.append(f"{y}-{m:02d}"); m+=1
    if m==13: y,m=y+1,1
for sym in ['BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT']:
    T=[];C=[]
    for mo in months:
        url=f"https://data.binance.vision/data/spot/monthly/klines/{sym}/1m/{sym}-1m-{mo}.zip"
        try:
            z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=120).read()))
        except Exception as e: print(sym,mo,e); continue
        a=np.loadtxt(z.open(z.namelist()[0]),delimiter=',',usecols=(0,4))
        t=a[:,0].astype(np.int64)
        if t[0]>1e14: t=t//1000  # microseconds (2025+ dumps)
        T.append(t//1000); C.append(a[:,1])
    # December 2026 so far via REST
    start=int(dt.datetime(2026,12,1,tzinfo=dt.timezone.utc).timestamp()*1000)
    while True:
        u=f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1m&startTime={start}&limit=1000"
        k=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60))
        if not k: break
        T.append(np.array([x[0]//1000 for x in k],dtype=np.int64)); C.append(np.array([float(x[4]) for x in k]))
        start=k[-1][0]+60000
        if len(k)<1000: break
    t=np.concatenate(T); c=np.concatenate(C); o=np.argsort(t)
    np.savez_compressed(f"data_local/spot_{sym}.npz",t=t[o],c=c[o])
    print(sym,len(t),dt.datetime.utcfromtimestamp(t[o][0]),dt.datetime.utcfromtimestamp(t[o][-1]),flush=True)
