#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np, pandas as pd

S = requests.Session()
# Check Lighter historical candles depth & HL vs Lighter funding/basis
end_ms = int(time.time()*1000)
start_ms = end_ms - 90*86400*1000
for sym, mid in [("BTC", 1), ("ETH", 0), ("SOL", 2)]:
    r = S.get("https://mainnet.zklighter.elliot.ai/api/v1/candles", params={"market_id": mid, "resolution": "1h", "start_timestamp": start_ms, "end_timestamp": end_ms, "count_back": 500}, timeout=15)
    print(f"Lighter {sym} 1h candles: status={r.status_code} len={len(r.json().get('c',[]))}")
    cs = r.json().get("c", [])
    if cs:
        t0 = dt.datetime.fromtimestamp(cs[0]["t"]/1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
        t1 = dt.datetime.fromtimestamp(cs[-1]["t"]/1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
        print(f"   range: {t0} .. {t1}")

# Also test Lighter funding-rates full schema + rate limit info
fr = S.get("https://mainnet.zklighter.elliot.ai/api/v1/funding-rates", timeout=15).json()["funding_rates"]
lt_fr = [x for x in fr if x.get("exchange") == "lighter"]
print(f"\nLighter funding-rates total={len(fr)}, exchange=='lighter'={len(lt_fr)}, exchanges={set(x.get('exchange') for x in fr)}")
print("Sample:", lt_fr[:5])
