#!/usr/bin/env python3
"""
Step 3b: Fast, targeted Hyperliquid hourly fundingHistory fetcher.
Skips coins already saved in data/hl_funding/ (unless incomplete) and fetches
exact hourly funding for [T-15d, T+8d] around every HL-tradable cliff unlock
with pct_unlocked >= 1.0% (N=891 across 62 coins), plus BTC full span.
"""
import os
import random
import time
import requests
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
FUND_DIR = os.path.join(DATA_DIR, "hl_funding")
os.makedirs(FUND_DIR, exist_ok=True)
HL_URL = "https://api.hyperliquid.xyz/info"

def hl_post(payload, retries=12):
    for i in range(retries):
        try:
            r = requests.post(HL_URL, json=payload, timeout=25, headers={"Content-Type": "application/json"})
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(20.0, 0.9 * (1.5 ** i)) + random.uniform(0.1, 0.6)
                time.sleep(wait)
                continue
            return None
        except Exception:
            time.sleep(1.0 * (i + 1))
    return None

def merge_intervals(intervals):
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [list(intervals[0])]
    for s, e in intervals[1:]:
        if s <= merged[-1][1] + 86400_000 * 2:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [(int(s), int(e)) for s, e in merged]

def fetch_funding_range(coin, start_ms, end_ms):
    all_rows = []
    cur = start_ms
    while cur < end_ms:
        res = hl_post({
            "type": "fundingHistory",
            "coin": coin,
            "startTime": cur,
            "endTime": end_ms,
        })
        time.sleep(0.28)
        if not res:
            break
        all_rows.extend(res)
        if len(res) < 500:
            break
        last_t = int(res[-1]["time"])
        if last_t <= cur:
            break
        cur = last_t + 1
    return all_rows

def main():
    cliffs = pd.read_csv(os.path.join(DATA_DIR, "hl_tradable_cliffs.csv"))
    sub = cliffs[cliffs["pct_unlocked"] >= 1.0].copy()
    coin_intervals = {}
    for _, r in sub.iterrows():
        c = r["hl_coin"]
        ev_ms = int(pd.Timestamp(r["event_date"], tz="UTC").timestamp() * 1000)
        coin_intervals.setdefault(c, []).append((ev_ms - 15 * 86400_000, ev_ms + 8 * 86400_000))

    # Full BTC span
    all_min = min(iv[0] for ivs in coin_intervals.values() for iv in ivs)
    all_max = min(int(time.time() * 1000), max(iv[1] for ivs in coin_intervals.values() for iv in ivs))
    coin_intervals["BTC"] = [(all_min, all_max)]

    merged_plan = {c: merge_intervals(ivs) for c, ivs in coin_intervals.items()}
    todo = [c for c in sorted(merged_plan.keys()) if not (os.path.exists(os.path.join(FUND_DIR, f"{c}_funding.csv")) and os.path.getsize(os.path.join(FUND_DIR, f"{c}_funding.csv")) > 50)]
    est_calls = sum(int(np.ceil((e - s) / (500 * 3600_000))) for c in todo for s, e in merged_plan[c])
    print(f"Total coins needed: {len(merged_plan)}, already saved: {len(merged_plan)-len(todo)}, remaining: {len(todo)} (~{est_calls} calls)", flush=True)

    now_ms = int(time.time() * 1000)
    t0 = time.time()
    for idx, coin in enumerate(todo):
        rows = []
        for s_ms, e_ms in merged_plan[coin]:
            e_clamped = min(e_ms, now_ms)
            if s_ms >= e_clamped:
                continue
            chunk = fetch_funding_range(coin, s_ms, e_clamped)
            for x in chunk:
                rows.append({
                    "time_ms": int(x["time"]),
                    "funding_rate": float(x["fundingRate"]),
                    "premium": float(x["premium"]),
                })
        fpath = os.path.join(FUND_DIR, f"{coin}_funding.csv")
        if rows:
            fdf = pd.DataFrame(rows).drop_duplicates("time_ms").sort_values("time_ms")
            fdf.to_csv(fpath, index=False)
        if (idx + 1) % 8 == 0 or idx + 1 == len(todo):
            print(f"  Progress {idx+1}/{len(todo)} ({time.time()-t0:.0f}s) | last={coin} rows={len(rows)}", flush=True)
    print(f"Done fetching all {len(merged_plan)} coins in {time.time()-t0:.0f}s!", flush=True)

if __name__ == "__main__":
    main()
