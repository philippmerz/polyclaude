#!/usr/bin/env python3
"""Diagnose why 1h candles missed older events (HL 5000-bar rolling limit!) and backfill 4h + 1d candles + funding for full 2023-2026 sample."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_raw = pd.read_csv(f"{OUT}/binance_hl_delist_events_raw.csv")
with open(f"{OUT}/delist_hl_event_data.json") as f:
    ev_cache = json.load(f)

# Diagnose reasons by year
reasons = {}
for k, v in ev_cache.items():
    ts = int(k.split("_")[-1])
    yr = pd.to_datetime(ts, unit="ms", utc=True).year
    r = "ok" if v.get("ok") else v.get("reason", "unknown")
    reasons[(yr, r)] = reasons.get((yr, r), 0) + 1
print("Previous 1h fetch status by (year, reason):")
for k in sorted(reasons):
    print(f"  {k}: {reasons[k]}")

# Backfill with 4h candles (5000 bars = 833 days -> back to Sep 2024) + 1d candles (back to 2023!) for all failed events
HL_URL = "https://api.hyperliquid.xyz/info"
def hl_post(payload, retries=4):
    data = json.dumps(payload).encode()
    for i in range(retries):
        try:
            req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(0.5 * (i + 1))
    return None

def fetch_candles(coin, interval, start_ms, end_ms):
    res = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": int(end_ms)}})
    return res if res else []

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

# Also load cached 4h candles from hl_alt_perps if helpful, or query HL directly with 4h + 1d
# Deduplicate df_raw same way
def refine_cat(row):
    cat = row["category"]
    t = str(row["title"]).upper()
    if cat == "futures":
        return "futures_secondary" if ("COIN-M" in t or "BUSD" in t) else "futures_usdt"
    return cat
df_raw["subcat"] = df_raw.apply(refine_cat, axis=1)
df_raw = df_raw.sort_values("announce_ts_ms").reset_index(drop=True)
keep_idx, last_seen = [], {}
for idx, r in df_raw.iterrows():
    key = (r["coin"], r["subcat"])
    if key in last_seen and (r["announce_ts_ms"] - last_seen[key]) < 7 * 86400 * 1000:
        continue
    last_seen[key] = r["announce_ts_ms"]
    keep_idx.append(idx)
df = df_raw.loc[keep_idx].reset_index(drop=True)
df["key"] = df["coin"] + "_" + df["announce_ts_ms"].astype(str)

# Also fetch BTC 4h and 1d ONCE for 2023-2026!
btc4h_all = fetch_candles("BTC", "4h", int(pd.Timestamp("2024-01-01", tz="UTC").timestamp()*1000), int(pd.Timestamp("2026-12-23", tz="UTC").timestamp()*1000))
btc1d_all = fetch_candles("BTC", "1d", int(pd.Timestamp("2023-05-01", tz="UTC").timestamp()*1000), int(pd.Timestamp("2026-12-23", tz="UTC").timestamp()*1000))
print(f"BTC 4h bars: {len(btc4h_all)} (from {pd.to_datetime(btc4h_all[0]['t'], unit='ms', utc=True) if btc4h_all else None})")
print(f"BTC 1d bars: {len(btc1d_all)} (from {pd.to_datetime(btc1d_all[0]['t'], unit='ms', utc=True) if btc1d_all else None})")

# Backfill failed events using 4h (and 1d fallback)
failed_rows = [r for _, r in df.iterrows() if not ev_cache.get(r["key"], {}).get("ok", False)]
print(f"Backfilling {len(failed_rows)} events with 4h/1d candles + exact hourly funding...")

def backfill_one(r):
    key = r["key"]
    coin = r["coin"]
    t0 = int(r["announce_ts_ms"])
    # Try 4h first
    c4h = fetch_candles(coin, "4h", t0 - 48*3600*1000, t0 + 10*86400*1000)
    c1d = fetch_candles(coin, "1d", t0 - 5*86400*1000, t0 + 12*86400*1000)
    # Check if listed BEFORE t0
    listed_4h = bool(c4h) and int(c4h[0]["t"]) <= t0 - 8*3600*1000
    listed_1d = bool(c1d) and int(c1d[0]["t"]) <= t0 - 24*3600*1000
    if not listed_4h and not listed_1d:
        return key, {"ok": False, "reason": "not_listed_before_ann_4h_1d"}
    fund = fetch_funding(coin, t0, t0 + 10*86400*1000)
    btcf = fetch_funding("BTC", t0, t0 + 10*86400*1000)
    return key, {
        "ok": True,
        "granularity": "4h" if listed_4h else "1d",
        "c4h": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in c4h],
        "c1d": [(int(x["t"]), float(x["o"]), float(x["c"])) for x in c1d],
        "fund": [(int(x["time"]), float(x["fundingRate"])) for x in fund],
        "btcf": [(int(x["time"]), float(x["fundingRate"])) for x in btcf],
    }

t_s = time.time()
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(backfill_one, r) for r in failed_rows]
    for k, fut in enumerate(as_completed(futs), 1):
        key, val = fut.result()
        ev_cache[key] = val
        if k % 100 == 0 or k == len(futs):
            print(f"  backfill {k}/{len(futs)} ({time.time()-t_s:.1f}s)")

# Save BTC 4h and 1d too
ev_cache["__BTC_4H__"] = [(int(x["t"]), float(x["o"]), float(x["c"])) for x in btc4h_all]
ev_cache["__BTC_1D__"] = [(int(x["t"]), float(x["o"]), float(x["c"])) for x in btc1d_all]

with open(f"{OUT}/delist_hl_event_data.json", "w") as f:
    json.dump(ev_cache, f)

df["ok"] = df["key"].map(lambda k: ev_cache.get(k, {}).get("ok", False))
df["year"] = pd.to_datetime(df["announce_ts_ms"], unit="ms", utc=True).dt.year
print("\nFULL valid HL-tradable Binance delisting events (2023-2026) by subcat:")
print(df[df["ok"]].groupby("subcat").agg(events=("coin", "count"), unique_coins=("coin", "nunique"), hl_delisted=("hl_is_delisted", "sum")))
print("\nBy (subcat, year):")
print(df[df["ok"]].groupby(["subcat", "year"]).size().unstack(fill_value=0))
