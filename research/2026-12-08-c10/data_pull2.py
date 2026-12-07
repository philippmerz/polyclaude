import httpx, json, time
c=httpx.Client(timeout=60); out={}
# Aave v3 USDC Ethereum pool
pools=c.get("https://yields.llama.fi/pools").json()['data']
cand=[p for p in pools if p['project']=='aave-v3' and p['chain']=='Ethereum' and p['symbol']=='USDC']
for p in cand: print('pool',p['pool'],p['tvlUsd'],p['apy'],p.get('poolMeta'))
if cand:
    pid=max(cand,key=lambda p:p['tvlUsd'])['pool']
    h=c.get(f"https://yields.llama.fi/chart/{pid}").json()['data']
    out['aave_usdc_apy_last20']=[(x['timestamp'][:10],round(x['apy'] or 0,2)) for x in h[-20:]]
    out['aave_usdc_apy_max_2026']=max((x['apy'] or 0,x['timestamp'][:10]) for x in h if x['timestamp']>='2026')
# HIP-3 OI: sum over perpDexs
dexs=c.post("https://api.hyperliquid.xyz/info",json={"type":"perpDexs"}).json()
tot=0; per={}
for d in dexs:
    if not d: continue
    name=d['name']
    r=c.post("https://api.hyperliquid.xyz/info",json={"type":"metaAndAssetCtxs","dex":name}).json()
    s=sum(float(ctx['openInterest'])*float(ctx['markPx']) for ctx in r[1] if ctx.get('markPx'))
    per[name]=round(s/1e6,1); tot+=s; time.sleep(0.3)
out['hip3_oi_M_oneside']=per; out['hip3_oi_total_B_oneside']=round(tot/1e9,3)
# BTC fee share daily, last ~8 days from mempool blocks (use /api/v1/mining/blocks/fees/1w)
r=c.get("https://mempool.space/api/v1/mining/blocks/fees/1w").json()
from collections import defaultdict
d=defaultdict(lambda:[0,0])
for x in r:
    day=time.strftime('%Y-%m-%d',time.gmtime(x['timestamp'])); d[day][0]+=x['avgFees']; d[day][1]+=1
out['btc_fees_per_block_BTC_by_day']={k:round(v[0]/v[1]/1e8,4) for k,v in sorted(d.items())}
out['btc_feeshare_by_day_pct']={k:round(v[0]/v[1]/1e8/(3.125+v[0]/v[1]/1e8)*100,2) for k,v in sorted(d.items())}
json.dump(out,open('data_now2.json','w'),indent=1); print(json.dumps(out,indent=1))
