
import json, urllib.request, time
H={"User-Agent":"Mozilla/5.0"}
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30); b=r.read(); return r.status,b
    except Exception as e: return str(e)[:120],b''
tests={
 'gamma_events_btc_above':"https://gamma-api.polymarket.com/events?slug=bitcoin-above-on-december-14",
 'binance_vision':"https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-2026-12-13.zip",
 'binance_api':"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1m&limit=2",
 'deribit_dvol':"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1765000000000&end_timestamp=1765100000000&resolution=3600",
 'deribit_hist_trades':"https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency=BTC&kind=option&start_timestamp=1790000000000&end_timestamp=1790003600000&count=5",
 'coinbase':"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60",
 'hl':"https://api.hyperliquid.xyz/info",
}
for k,u in tests.items():
    if k=='hl':
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,data=json.dumps({"type":"meta"}).encode(),headers={**H,"Content-Type":"application/json"}),timeout=30); print(k,r.status,len(r.read()))
        except Exception as e: print(k,e)
        continue
    s,b=get(u); print(k,s,len(b),b[:300] if k!='binance_vision' else '')
