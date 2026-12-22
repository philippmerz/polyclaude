#!/usr/bin/env python3
"""Mechanism 3 — Stage 2: Pull exact HL 5m/1h candles & hourly funding for all Binance delisting events and run full BTC-hedged event study."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_raw = pd.read_csv(f"{OUT}/binance_hl_delist_events_raw.csv")

# Load measured L2 spreads from prior HL study
l2_df = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data/l2_spreads.csv")
# Check columns of l2_df
spread_col = [c for c in l2_df.columns if "spread" in c.lower() or "half" in c.lower()]
coin_col = "coin" if "coin" in l2_df.columns else l2_df.columns[0]
print("L2 spread columns:", list(l2_df.columns))

# Refine categories: split futures into futures_usdt vs futures_secondary (BUSD / COIN-M)
def refine_cat(row):
    cat = row["category"]
    t = str(row["title"]).upper()
    if cat == "futures":
        if "COIN-M" in t or "BUSD" in t:
            return "futures_secondary"
        return "futures_usdt"
    return cat

df_raw["subcat"] = df_raw.apply(refine_cat, axis=1)
# Deduplicate same (coin, subcat) within 7 days (keep earliest announcement)
df_raw = df_raw.sort_values("announce_ts_ms").reset_index(drop=True)
keep_idx = []
last_seen = {}
for idx, r in df_raw.iterrows():
    key = (r["coin"], r["subcat"])
    if key in last_seen and (r["announce_ts_ms"] - last_seen[key]) < 7 * 86400 * 1000:
        continue
    last_seen[key] = r["announce_ts_ms"]
    keep_idx.append(idx)
df = df_raw.loc[keep_idx].reset_index(drop=True)
print("Deduplicated events by subcat:\n", df["subcat"].value_counts())

# Hyperliquid API helper
HL_URL = "https://api.hyperliquid.xyz/info"
def hl_post(payload, retries=4):
    data = json.dumps(payload).encode()
    for i in range(retries):
        try:
            req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            time.sleep(0.4 * (i + 1))
    return None

def fetch_candles(coin, interval, start_ms, end_ms):
    res = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": int(end_ms)}})
    if not res:
        return []
    return res

def fetch_funding(coin, start_ms, end_ms):
    out = []
    cur = int(start_ms)
    while cur < end_ms:
        res = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": int(end_ms)})
        if not res:
            break
        out.extend(res)
        if len(res) < 500:
            break
        nxt = int(res[-1]["time"]) + 1
        if nxt <= cur:
            break
        cur = nxt
    return out

# First check which coins have HL candles around announce_ts_ms (need coin live BEFORE announce_ts_ms)
# Pull 1h candles for [T_ann - 24h, T_ann + 10d], 5m candles for [T_ann - 30m, T_ann + 4h], and 1h funding for [T_ann, T_ann + 10d]
# Also pull BTC 1h and 5m for the same windows!
ev_cache_path = f"{OUT}/delist_hl_event_data.json"
if os.path.exists(ev_cache_path):
    with open(ev_cache_path) as f:
        ev_cache = json.load(f)
else:
    ev_cache = {}

# Focus on ALL spot_full_delist, futures_usdt, futures_secondary, margin, and a complete pull of spot_pair_removal too?
# 600 events * 3 calls = 1800 calls -> let's prioritize all non-spot_pair_removal first (240 events) + spot_pair_removal!
# Actually HL API handles 8 threads easily (~15-25 req/s), so 240 events takes ~25s, and spot_pair_removal can be sampled or pulled if needed. Let's pull ALL severe + margin + futures_secondary + 150 spot_pair_removal!
target_df = df.copy()
print(f"Total target events to fetch HL data for: {len(target_df)}")

def process_event(idx, row):
    key = f"{row['coin']}_{row['announce_ts_ms']}"
    if key in ev_cache:
        return key, ev_cache[key]
    coin = row["coin"]
    t0 = int(row["announce_ts_ms"])
    # Check 1h candles first: [t0 - 48h, t0 + 10d]
    c1h = fetch_candles(coin, "1h", t0 - 48*3600*1000, t0 + 10*86400*1000)
    if not c1h:
        return key, {"ok": False, "reason": "no_1h"}
    first_t = int(c1h[0]["t"])
    if first_t > t0 - 12*3600*1000:
        return key, {"ok": False, "reason": "not_listed_before_ann"}
    # Fetch 5m candles for [t0 - 30m, t0 + 4h]
    c5m = fetch_candles(coin, "5m", t0 - 30*60*1000, t0 + 4*3600*1000)
    # Fetch funding for [t0, t0 + 10d]
    fund = fetch_funding(coin, t0, t0 + 10*86400*1000)
    # Fetch BTC 1h & 5m & funding for same window
    btc1h = fetch_candles("BTC", "1h", t0 - 48*3600*1000, t0 + 10*86400*1000)
    btc5m = fetch_candles("BTC", "5m", t0 - 30*60*1000, t0 + 4*3600*1000)
    btcf = fetch_funding("BTC", t0, t0 + 10*86400*1000)
    return key, {
        "ok": True,
        "c1h": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in c1h],
        "c5m": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in c5m],
        "fund": [(int(x["time"]), float(x["fundingRate"])) for x in fund],
        "btc1h": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in btc1h],
        "btc5m": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in btc5m],
        "btcf": [(int(x["time"]), float(x["fundingRate"])) for x in btcf],
    }

# Pull all severe + margin + futures_secondary first, and all spot_pair_removal
to_run = [(i, r) for i, r in target_df.iterrows() if f"{r['coin']}_{r['announce_ts_ms']}" not in ev_cache]
print(f"Fetching HL candles+funding for {len(to_run)} events...")
t_start = time.time()
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(process_event, i, r) for i, r in to_run]
    for k, fut in enumerate(as_completed(futs), 1):
        key, val = fut.result()
        ev_cache[key] = val
        if k % 100 == 0 or k == len(futs):
            print(f"  {k}/{len(futs)} done ({time.time()-t_start:.1f}s)")

with open(ev_cache_path, "w") as f:
    json.dump(ev_cache, f)

# Count valid events
df["key"] = df["coin"] + "_" + df["announce_ts_ms"].astype(str)
df["ok"] = df["key"].map(lambda k: ev_cache.get(k, {}).get("ok", False))
print("\nValid HL-tradable events (live >=12h before announcement) by subcat:")
print(df[df["ok"]].groupby("subcat").agg(events=("coin", "count"), unique_coins=("coin", "nunique"), hl_delisted=("hl_is_delisted", "sum")))
