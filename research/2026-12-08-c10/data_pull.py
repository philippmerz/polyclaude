import httpx, json, time, statistics, math
c=httpx.Client(timeout=60)
def j(u,**k):
    try: return c.get(u,**k).json()
    except Exception as e: return {'err':str(e)}
out={}
# stablecoins
s=j("https://stablecoins.llama.fi/stablecoins",params={"includePrices":"false"})
tot=0; pick={}
for p in s.get('peggedAssets',[]):
    v=sum((p.get('circulating') or {}).values()) if isinstance(p.get('circulating'),dict) else 0
    tot+=v
    if p['symbol'] in ('USDT','USDC','USD1','USDe','USDS','DAI','PYUSD','USDTB','USD0','GHO','U') or 'united' in p['name'].lower(): pick[p['name']+'|'+p['symbol']]=round(v/1e9,3)
out['stable_total_B']=round(tot/1e9,2); out['stable_pick_B']=pick
ch=j("https://stablecoins.llama.fi/stablecoincharts/all")
if isinstance(ch,list): out['stable_total_hist_B']=[(time.strftime('%Y-%m-%d',time.gmtime(int(x['date']))),round(x['totalCirculatingUSD']['peggedUSD']/1e9,1)) for x in ch[-120::15]]
# pumpswap monthly volume
for slug,dt,key in (("pumpswap","dailyVolume","pumpswap_month_vol_B"),):
    r=j(f"https://api.llama.fi/summary/dexs/{slug}",params={"excludeTotalDataChartBreakdown":"true"})
    from collections import defaultdict
    m=defaultdict(float)
    for t,v in r.get('totalDataChart',[]): m[time.strftime('%Y-%m',time.gmtime(t))]+=v
    out[key]={k:round(m[k]/1e9,2) for k in sorted(m)[-8:]}
    out['pumpswap_last10d_B']=[round(v/1e9,3) for t,v in r.get('totalDataChart',[])[-10:]]
# fomo fees
r=j("https://api.llama.fi/summary/fees/fomo",params={"dataType":"dailyFees"})
ch=r.get('totalDataChart',[])
out['fomo_cum_fees_M']=round(sum(v for t,v in ch)/1e6,2) if ch else r.get('err') or list(r.keys())[:5]
out['fomo_last14d_M']=[round(v/1e6,3) for t,v in ch[-14:]]
# deribit DVOL
for cur in ('BTC','ETH'):
    now=int(time.time()*1000)
    r=j("https://www.deribit.com/api/v2/public/get_volatility_index_data",params=dict(currency=cur,start_timestamp=now-400*86400*1000,end_timestamp=now,resolution="1D"))
    d=r.get('result',{}).get('data',[])
    out[f'dvol_{cur}_last']=d[-1][4] if d else None
    out[f'dvol_{cur}_daily_close_last30']=[round(x[4],1) for x in d[-30:]]
    out[f'dvol_{cur}_min_low_365']=min(x[3] for x in d[-365:]) if d else None
    json.dump(d,open(f'dvol_{cur}.json','w'))
# crypto total mcap
g=j("https://api.coingecko.com/api/v3/global")
out['cg_total_mcap_T']=round(g['data']['total_market_cap']['usd']/1e12,4) if 'data' in g else g
out['cg_btc_dom']=round(g['data']['market_cap_percentage']['btc'],2) if 'data' in g else None
# mempool fee share last 144 blocks and 1008
for n in (144,1008):
    r=j(f"https://mempool.space/api/v1/mining/reward-stats/{n}")
    if 'totalReward' in r: out[f'btc_feeshare_{n}']=round(int(r['totalFee'])/int(r['totalReward'])*100,3)
json.dump(out,open('data_now.json','w'),indent=1)
print(json.dumps(out,indent=1)[:6000])
