#!/usr/bin/env python3
"""Expand survivorship-free Hyperliquid hourly fundingHistory across 100-125+ eligible perps
covering 2024-09-09..2026-12-22 (reusing cached alt_perps and hl_microstructure funding data)."""
import os, sys, time, json
from datetime import datetime, timezone
import requests
import pandas as pd
import numpy as np

OLD_ALT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
OLD_MIC = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"
OUT_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"
COIN_DIR = f"{OUT_DIR}/funding_coins"
os.makedirs(COIN_DIR, exist_ok=True)

URL = "https://api.hyperliquid.xyz/info"
NON_CRYPTO = {"PAXG", "NFTI"}
START_MS = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
END_MS = int(datetime(2026, 12, 22, 6, 0, tzinfo=timezone.utc).timestamp() * 1000)

sess = requests.Session()
last_req = 0.0
min_gap = 0.65

def post_info(payload, retries=12):
    global last_req, min_gap
    for i in range(retries):
        now = time.time()
        wait = last_req + min_gap - now
        if wait > 0:
            time.sleep(wait)
        last_req = time.time()
        try:
            r = sess.post(URL, json=payload, timeout=20)
            if r.status_code == 429:
                min_gap = min(2.0, max(0.95, min_gap * 1.18))
                time.sleep(4.0 + i * 2.5)
                continue
            r.raise_for_status()
            # gently recover gap on clean streaks
            return r.json()
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(2.0 + i * 1.5)

def fetch_range(coin, s_ms, e_ms):
    rows = []
    cur = int(s_ms)
    calls = 0
    while cur < e_ms:
        data = post_info({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": int(e_ms)})
        calls += 1
        if not isinstance(data, list) or len(data) == 0:
            break
        for x in data:
            rows.append((int(x["time"]), float(x["fundingRate"]), float(x["premium"])))
        last_t = int(data[-1]["time"])
        if last_t <= cur or len(data) < 500:
            break
        cur = last_t + 1
    return rows, calls

def main():
    c4 = pd.read_pickle(f"{OLD_ALT}/candles_4h.pkl")
    um = pd.read_csv(f"{OLD_ALT}/universe_meta.csv")
    l2 = pd.read_csv(f"{OLD_ALT}/l2_spreads.csv")
    f1 = pd.read_pickle(f"{OLD_ALT}/funding_1h.pkl")
    f2 = pd.read_pickle(f"{OLD_MIC}/hl_funding_1h.pkl")

    existing = {}
    for src in (f1, f2):
        for k, df in src.items():
            if len(df) == 0:
                continue
            if k not in existing:
                existing[k] = df.copy()
            else:
                existing[k] = pd.concat([existing[k], df], ignore_index=True).drop_duplicates("time").sort_values("time").reset_index(drop=True)

    dl_set = set(um[um["is_delisted"] == True]["coin"])
    l2_map = dict(zip(l2["coin"], l2["spread_bps"]))

    cands = []
    for k, df in c4.items():
        if k in NON_CRYPTO or len(df) < 1000:
            continue
        is_dl = k in dl_set
        spr = l2_map.get(k, np.nan)
        med_daily_usd = float((df["c"] * df["v"]).median() * 6.0)
        c_start = int(df["t"].min())
        c_end = int(df["t"].max()) + 4 * 3600 * 1000
        if (not is_dl and pd.notna(spr) and spr <= 15.0 and med_daily_usd >= 200_000) or (is_dl and med_daily_usd >= 200_000):
            cands.append((k, is_dl, spr, med_daily_usd, max(START_MS, c_start), min(END_MS, c_end)))
    cdf = pd.DataFrame(cands, columns=["coin", "is_dl", "spr", "med_daily_usd", "req_start", "req_end"])
    # Prioritize: delisted first (survivorship!), then highest median daily volume
    cdf = cdf.sort_values(["is_dl", "med_daily_usd"], ascending=[False, False]).reset_index(drop=True)
    # Limit to top 110 total (should cover all 16 delisted + top 94 liquid active)
    # Actually 123 total — let's fetch all!
    print(f"Total target coins: {len(cdf)} (delisted={cdf['is_dl'].sum()})", flush=True)

    # Save target list
    cdf.to_csv(f"{OUT_DIR}/target_funding_universe.csv", index=False)

    # First copy already-complete coins directly to COIN_DIR
    merged = {}
    t_start = time.time()
    total_calls = 0
    for i, row in cdf.iterrows():
        coin = row["coin"]
        out_p = f"{COIN_DIR}/{coin}.pkl"
        if os.path.exists(out_p):
            df = pd.read_pickle(out_p)
            merged[coin] = df
            continue
        s_req, e_req = int(row["req_start"]), int(row["req_end"])
        base_df = existing.get(coin, pd.DataFrame(columns=["time", "fundingRate", "premium"]))
        new_rows = []
        calls = 0
        if len(base_df) == 0:
            r, c = fetch_range(coin, s_req, e_req)
            new_rows.extend(r); calls += c
        else:
            b_min = int(base_df["time"].min())
            b_max = int(base_df["time"].max())
            # Fill before b_min if needed (allow 2-day slack)
            if b_min > s_req + 48 * 3600 * 1000:
                r, c = fetch_range(coin, s_req, b_min - 1)
                new_rows.extend(r); calls += c
            # Fill after b_max if needed
            if b_max < e_req - 24 * 3600 * 1000:
                r, c = fetch_range(coin, b_max + 1, e_req)
                new_rows.extend(r); calls += c
        if new_rows:
            ndf = pd.DataFrame(new_rows, columns=["time", "fundingRate", "premium"])
            df = pd.concat([base_df, ndf], ignore_index=True).drop_duplicates("time").sort_values("time").reset_index(drop=True)
        else:
            df = base_df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
        df.to_pickle(out_p)
        merged[coin] = df
        total_calls += calls
        if calls > 0 and ((i + 1) % 5 == 0 or i < 10):
            print(f"[{i+1}/{len(cdf)}] {coin} (dl={row['is_dl']}): {len(df)} rows (+{len(new_rows)}, {calls} calls, gap={min_gap:.2f}s, elapsed={time.time()-t_start:.0f}s)", flush=True)
        # Periodically flush combined pickle
        if total_calls > 0 and (i + 1) % 15 == 0:
            pd.to_pickle(merged, f"{OUT_DIR}/funding_1h_expanded.pkl")

    # Also keep any other coins from existing not in target
    for k, df in existing.items():
        if k not in merged and k not in NON_CRYPTO:
            merged[k] = df
    pd.to_pickle(merged, f"{OUT_DIR}/funding_1h_expanded.pkl")
    print(f"DONE: {len(merged)} coins saved to funding_1h_expanded.pkl, total_calls={total_calls}, elapsed={time.time()-t_start:.1f}s", flush=True)

if __name__ == "__main__":
    main()
