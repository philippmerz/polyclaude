#!/usr/bin/env python3
"""Focused 2-year (2025-01-01..2026-12-22) survivorship-free fundingHistory downloader:
Top 28 active + 4 micro-alts + 14 delisted coins active in 2025-2026 + all liquid Spot-Perp overlaps."""
import os, sys, time, json
from datetime import datetime, timezone
import requests
import pandas as pd

URL = "https://api.hyperliquid.xyz/info"
DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
COIN_DIR = f"{DATA_DIR}/funding_coins"
os.makedirs(COIN_DIR, exist_ok=True)

session = requests.Session()
START_2025_MS = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)

last_req = 0.0
min_gap = 1.05

def post_info(payload, retries=10):
    global last_req, min_gap
    for i in range(retries):
        now = time.time()
        wait = last_req + min_gap - now
        if wait > 0:
            time.sleep(wait)
        last_req = time.time()
        try:
            r = session.post(URL, json=payload, timeout=20)
            if r.status_code == 429:
                min_gap = min(1.5, min_gap * 1.12)
                time.sleep(3.0 + i * 2.0)
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(2.0 + i)

def fetch_coin(coin, start_ms, end_ms):
    out_path = f"{COIN_DIR}/{coin}.pkl"
    if os.path.exists(out_path):
        df = pd.read_pickle(out_path)
        return f"cached({len(df)})", 0
    rows = []
    cur = int(start_ms)
    calls = 0
    while cur < end_ms:
        data = post_info({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": int(end_ms)})
        calls += 1
        if not isinstance(data, list) or len(data) == 0:
            break
        for x in data:
            rows.append((int(x["time"]), float(x["fundingRate"]), float(x["premium"])))
        last_t = int(data[-1]["time"])
        if last_t <= cur or len(data) < 500:
            break
        cur = last_t + 1
    df = pd.DataFrame(rows, columns=["time", "fundingRate", "premium"])
    if len(df) > 0:
        df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    df.to_pickle(out_path)
    return f"ok({len(df)})", calls

def main():
    c4h = pd.read_pickle(f"{DATA_DIR}/candles_4h.pkl")
    meta = pd.read_csv(f"{DATA_DIR}/universe_meta.csv")
    active = meta[~meta["is_delisted"]].sort_values("day_ntl_vlm", ascending=False)
    delisted = meta[meta["is_delisted"]]

    active_c = [c for c in active["coin"].tolist() if c in c4h]
    top28 = active_c[:28]
    micro4 = [active_c[i] for i in [55, 80, 110, 140] if i < len(active_c)]
    # Pick 14 delisted coins active in 2025-2026 (preferring medium length so we get wide delisting coverage fast)
    del_2025 = []
    for c in delisted["coin"].tolist():
        if c in c4h:
            df = c4h[c]
            n25 = int((df["t"] >= START_2025_MS).sum())
            if 60 <= n25 <= 2500:
                del_2025.append((c, n25))
    del_2025.sort(key=lambda x: x[1])
    # Take 14 delisted coins spanning short to medium lifespans in 2025-2026
    step = max(1, len(del_2025) // 14)
    del14 = [x[0] for x in del_2025[::step][:14]]

    spot_overlap = ['HYPE', 'PUMP', 'PURR', 'TRUMP', 'BERA', 'MON', 'AVAX', 'BTC', 'ENA', 'ETH', 'SOL', 'WLD', 'ZEC']

    target = []
    seen = set()
    for c in top28 + micro4 + del14 + spot_overlap:
        if c in c4h and c not in seen:
            target.append(c)
            seen.add(c)
    for fn in sorted(os.listdir(COIN_DIR)):
        if fn.endswith(".pkl"):
            c = fn[:-4]
            if c in c4h and c not in seen:
                target.append(c)
                seen.add(c)

    est_calls = 0
    for c in target:
        if not os.path.exists(f"{COIN_DIR}/{c}.pkl"):
            df = c4h[c]
            st = max(START_2025_MS, int(df["t"].min()))
            hrs = max(0, (int(df["t"].max()) - st) // 3600_000)
            est_calls += max(1, int((hrs + 499) // 500))
    print(f"Focused 2-yr universe: {len(target)} coins (top28, micro4, delisted={len(del14)}, spot_overlaps), est remaining calls: {est_calls}", flush=True)

    t0 = time.time()
    total_calls = 0
    for i, c in enumerate(target, 1):
        df_c = c4h[c]
        st = max(START_2025_MS, int(df_c["t"].min())) - 3600 * 1000
        et = int(df_c["t"].max()) + 3600 * 1000
        status, calls = fetch_coin(c, st, et)
        total_calls += calls
        if calls > 0 or i == len(target):
            dt = time.time() - t0
            print(f"[{i:2d}/{len(target)}] {c:10s} {status:14s} | calls={total_calls:4d} elapsed={dt:5.1f}s ({total_calls/max(dt,0.1):.2f}/s gap={min_gap:.2f}s)", flush=True)

    combined = {}
    for c in target:
        p = f"{COIN_DIR}/{c}.pkl"
        if os.path.exists(p):
            combined[c] = pd.read_pickle(p)
    pd.to_pickle(combined, f"{DATA_DIR}/funding_1h.pkl")
    print(f"DONE: Saved funding_1h.pkl ({len(combined)} coins) in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
