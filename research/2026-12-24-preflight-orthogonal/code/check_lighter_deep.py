#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np

S = requests.Session()
end_ms = int(time.time()*1000)
# Test how far back Lighter candles go by requesting chunks
for days_ago in [30, 90, 180, 300]:
    t1 = end_ms - (days_ago - 20)*86400*1000
    t0 = end_ms - days_ago*86400*1000
    r = S.get("https://mainnet.zklighter.elliot.ai/api/v1/candles", params={"market_id": 1, "resolution": "1h", "start_timestamp": t0, "end_timestamp": t1, "count_back": 500}, timeout=15)
    cs = r.json().get("c", []) if r.ok else []
    rng = f"{dt.datetime.fromtimestamp(cs[0]['t']/1000,dt.timezone.utc).strftime('%Y-%m-%d')}..{dt.datetime.fromtimestamp(cs[-1]['t']/1000,dt.timezone.utc).strftime('%Y-%m-%d')}" if cs else "empty"
    print(f"BTC 1h -{days_ago}d: status={r.status_code} n={len(cs)} range={rng}")

# Test Lighter fundings history endpoint
for url in [
    f"https://mainnet.zklighter.elliot.ai/api/v1/fundings?market_id=1&resolution=1h&start_timestamp={end_ms-7*86400*1000}&end_timestamp={end_ms}&count_back=168",
    f"https://mainnet.zklighter.elliot.ai/api/v1/recentTrades?market_id=1&limit=20",
]:
    r = S.get(url, timeout=15)
    print(url.split('?')[0].split('/')[-1], r.status_code, r.text[:250])

# Test Lighter rate limit & deposit/withdrawal info (check info/system endpoints)
for path in ["info", "exchangeStats", "withdrawalDelay"]:
    r = S.get(f"https://mainnet.zklighter.elliot.ai/api/v1/{path}", timeout=10)
    print(path, r.status_code, r.text[:220])
