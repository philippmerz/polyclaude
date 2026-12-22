#!/usr/bin/env python3
"""Backfill missing coins in buyback_hl_panel.pkl with gentle rate limiting (no 429s!) and re-run Mechanism 4."""
import json, os, time
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_bb = pd.read_csv(f"{OUT}/llama_buybacks_daily.csv")
all_coins = sorted(set(df_bb["coin"].unique().tolist() + ["BTC"]))
panel = pd.read_pickle(f"{OUT}/buyback_hl_panel.pkl")
have = set(panel["coin"].unique())
missing = [c for c in all_coins if c not in have]
print(f"Have {len(have)} coins: {sorted(have)}", flush=True)
print(f"Missing {len(missing)} coins: {missing}", flush=True)

HL_URL = "https://api.hyperliquid.xyz/info"
def hl_post(payload, retries=5):
    data = json.dumps(payload).encode()
    for i in range(retries):
        try:
            req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(0.8 * (i + 1))
    return None

start_ms = int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)
end_ms = int(pd.Timestamp("2026-12-23", tz="UTC").timestamp() * 1000)

new_rows = []
for c in missing:
    time.sleep(0.25)
    c1d = hl_post({"type": "candleSnapshot", "req": {"coin": c, "interval": "1d", "startTime": start_ms, "endTime": end_ms}}) or []
    if not c1d:
        print(f"  {c}: no 1d candles on HL", flush=True)
        continue
    # Funding from coin's first candle time (saves tons of empty requests!)
    first_t = int(c1d[0]["t"])
    fund = []
    cur = first_t
    while cur < end_ms:
        time.sleep(0.15)
        res = hl_post({"type": "fundingHistory", "coin": c, "startTime": cur, "endTime": end_ms})
        if not res:
            break
        fund.extend(res)
        if len(res) < 500:
            break
        nxt = int(res[-1]["time"]) + 1
        if nxt <= cur:
            break
        cur = nxt
    f_by_d = {}
    for x in fund:
        d = pd.to_datetime(int(x["time"]), unit="ms", utc=True).strftime("%Y-%m-%d")
        f_by_d[d] = f_by_d.get(d, 0.0) + float(x["fundingRate"])
    for bar in c1d:
        d = pd.to_datetime(int(bar["t"]), unit="ms", utc=True).strftime("%Y-%m-%d")
        new_rows.append({"date": d, "coin": c, "open": float(bar["o"]), "close": float(bar["c"]), "day_fund": f_by_d.get(d, 0.0)})
    print(f"  {c:8s}: {len(c1d):4d} 1d bars, {len(fund):5d} 1h funding", flush=True)

if new_rows:
    panel = pd.concat([panel, pd.DataFrame(new_rows)], ignore_index=True).drop_duplicates(["coin", "date"]).sort_values(["coin", "date"]).reset_index(drop=True)
    panel.to_pickle(f"{OUT}/buyback_hl_panel.pkl")
print(f"Updated panel: {len(panel)} rows across {panel['coin'].nunique()} coins", flush=True)
