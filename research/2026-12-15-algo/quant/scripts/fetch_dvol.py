
import urllib.request, json, numpy as np
H={"User-Agent":"Mozilla/5.0"}
for cur in ['BTC','ETH']:
    rows=[]; end=1797400000000; start=1746000000000
    while True:
        u=f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={cur}&start_timestamp={start}&end_timestamp={end}&resolution=3600"
        r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60))['result']
        rows+=r['data']
        if not r.get('continuation'): break
        end=r['continuation']
    a=np.array(sorted({x[0]:x for x in rows}.values()))
    np.savez_compressed(f"data_local/dvol_{cur}.npz",t=(a[:,0]//1000).astype(np.int64),v=a[:,4])
    print(cur,len(a),a[0,0],a[-1,0],a[-1,4])
