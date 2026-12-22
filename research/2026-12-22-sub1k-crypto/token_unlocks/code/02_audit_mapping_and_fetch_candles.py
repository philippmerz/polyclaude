#!/usr/bin/env python3
"""
Step 2:
1. Audit and clean DefiLlama <-> Hyperliquid mapping (fix any false matches like velodrome->AERO).
2. Aggregate same-day cliff events per coin (avoiding double-counting multi-bucket same-day unlocks)
   and inspect size/category distributions.
3. Fetch Hyperliquid daily OHLCV candles (1d) and live l2Book spreads for all matched coins + BTC/ETH/SOL.
"""
import json
import os
import random
import time
from datetime import datetime, timezone
import requests
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
CANDLE_DIR = os.path.join(DATA_DIR, "hl_candles")
os.makedirs(CANDLE_DIR, exist_ok=True)

HL_URL = "https://api.hyperliquid.xyz/info"

def hl_post(payload, retries=12):
    for i in range(retries):
        try:
            r = requests.post(HL_URL, json=payload, timeout=25, headers={"Content-Type": "application/json"})
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(25.0, 1.0 * (1.55 ** i)) + random.uniform(0.2, 0.9)
                if i >= 2:
                    print(f"HL HTTP {r.status_code}, retry {i+1} in {wait:.1f}s", flush=True)
                time.sleep(wait)
                continue
            print(f"HL HTTP {r.status_code}: {r.text[:150]}", flush=True)
            return None
        except Exception as e:
            time.sleep(1.0 * (i + 1))
    return None

def main():
    match_df = pd.read_csv(os.path.join(DATA_DIR, "dl_hl_mapping.csv"))
    # Print full mapping for audit
    print("=== Auditing DL -> HL mapping ===")
    # Fix known bad auto-matches:
    # velodrome-v3 -> AERO is wrong (Velodrome is VELO; Aerodrome is AERO)
    # Check if any slug name clearly mismatches hl_coin
    bad_slugs = {"velodrome-v3"}
    # Also check suspicious pairs
    for _, r in match_df.iterrows():
        s = str(r["slug"]).lower()
        c = str(r["hl_coin"]).upper()
        n = str(r["name"]).lower()
        if s in bad_slugs:
            print(f"  DROPPING bad match: {s} ({n}) -> {c}")
    # Inspect all mappings where coin not in slug/name/gecko
    suspicious = []
    for _, r in match_df.iterrows():
        s = str(r["slug"]).lower()
        c = str(r["hl_coin"]).lower()
        n = str(r["name"]).lower()
        g = str(r.get("gecko_id", "")).lower()
        if c not in s and c not in n and c not in g:
            suspicious.append((r["slug"], r["name"], r["gecko_id"], r["hl_coin"], r["n_events"]))
    print(f"Suspicious/indirect mappings ({len(suspicious)}) to verify:")
    for x in suspicious:
        print(" ", x)

    # Remove verified bad matches (velodrome-v3; plus check if aerodrome-slipstream exists in dl_raw)
    match_df = match_df[~match_df["slug"].isin(bad_slugs)].copy()
    # Add aerodrome-slipstream -> AERO if present
    aero_path = os.path.join(DATA_DIR, "dl_raw", "aerodrome-slipstream.json")
    if os.path.exists(aero_path) and "AERO" not in set(match_df["hl_coin"]):
        match_df = pd.concat([match_df, pd.DataFrame([{
            "slug": "aerodrome-slipstream", "name": "Aerodrome Slipstream",
            "gecko_id": "aerodrome-finance", "hl_coin": "AERO",
            "is_delisted": False, "n_events": 2, "n_buckets": 3
        }])], ignore_index=True)

    match_df.to_csv(os.path.join(DATA_DIR, "dl_hl_mapping_clean.csv"), index=False)

    # Fetch HL daily candles for all matched coins + BTC, ETH, SOL
    coins = sorted(set(match_df["hl_coin"].tolist()) | {"BTC", "ETH", "SOL"})
    now_ms = int(time.time() * 1000)
    start_ms = 1672531200000  # 2023-01-01 UTC

    print(f"\nFetching HL 1d candles for {len(coins)} coins...")
    candle_summary = []
    for idx, coin in enumerate(coins):
        cpath = os.path.join(CANDLE_DIR, f"{coin}_1d.csv")
        if os.path.exists(cpath) and os.path.getsize(cpath) > 50:
            cdf = pd.read_csv(cpath)
        else:
            res = hl_post({
                "type": "candleSnapshot",
                "req": {"coin": coin, "interval": "1d", "startTime": start_ms, "endTime": now_ms}
            })
            time.sleep(0.22)
            if not res:
                candle_summary.append({"coin": coin, "n_days": 0, "first_date": None, "last_date": None})
                continue
            rows = []
            for x in res:
                dt = datetime.fromtimestamp(int(x["t"]) / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
                rows.append({
                    "date": dt,
                    "t_ms": int(x["t"]),
                    "open": float(x["o"]),
                    "high": float(x["h"]),
                    "low": float(x["l"]),
                    "close": float(x["c"]),
                    "vol_coin": float(x["v"]),
                    "vol_usd": float(x["v"]) * float(x["c"]),
                    "n_trades": int(x["n"]),
                })
            cdf = pd.DataFrame(rows).drop_duplicates("date").sort_values("date")
            cdf.to_csv(cpath, index=False)
        candle_summary.append({
            "coin": coin,
            "n_days": len(cdf),
            "first_date": cdf["date"].iloc[0] if len(cdf) else None,
            "last_date": cdf["date"].iloc[-1] if len(cdf) else None,
            "med_vol_usd": float(cdf["vol_usd"].median()) if len(cdf) else 0.0,
        })
        if (idx + 1) % 25 == 0 or idx + 1 == len(coins):
            print(f"  Fetched candles {idx+1}/{len(coins)}", flush=True)

    cs_df = pd.DataFrame(candle_summary)
    cs_df.to_csv(os.path.join(DATA_DIR, "hl_candle_summary.csv"), index=False)
    print(f"Candles loaded: {(cs_df['n_days'] > 0).sum()}/{len(coins)} coins have history")
    print("Coins with 0 candles:", cs_df[cs_df["n_days"] == 0]["coin"].tolist())

    # Fetch live l2Book spreads for active matched coins (sample 40 across liquidity tiers)
    hl_univ = pd.read_csv(os.path.join(DATA_DIR, "hl_universe.csv"))
    active_matched = hl_univ[(~hl_univ["is_delisted"]) & (hl_univ["coin"].isin(match_df["hl_coin"]))].sort_values("day_ntl_vlm")
    print(f"\nMeasuring live HL l2Book spreads for {len(active_matched)} active matched perps...")
    spread_rows = []
    for _, r in active_matched.iterrows():
        coin = r["coin"]
        book = hl_post({"type": "l2Book", "coin": coin})
        time.sleep(0.18)
        if not book or not book.get("levels") or len(book["levels"][0]) == 0 or len(book["levels"][1]) == 0:
            continue
        bids = book["levels"][0]
        asks = book["levels"][1]
        best_bid = float(bids[0]["px"])
        best_ask = float(asks[0]["px"])
        mid = 0.5 * (best_bid + best_ask)
        spread_bps = (best_ask - best_bid) / mid * 10000.0 if mid > 0 else np.nan
        # Depth within 10 bps and 25 bps of mid, and effective spread for $50 and $500 market orders
        def exec_slip_bps(levels, side_mult, notional_usd):
            rem = notional_usd
            cost = 0.0
            qty = 0.0
            for lv in levels:
                px = float(lv["px"])
                sz_usd = px * float(lv["sz"])
                take = min(rem, sz_usd)
                cost += take
                qty += take / px
                rem -= take
                if rem <= 1e-9:
                    break
            if rem > 1e-6 or qty <= 0:
                return np.nan
            vwap = cost / qty
            return side_mult * (vwap - mid) / mid * 10000.0

        slip_50_buy = exec_slip_bps(asks, +1, 50.0)
        slip_50_sell = exec_slip_bps(bids, -1, 50.0)
        slip_500_buy = exec_slip_bps(asks, +1, 500.0)
        slip_500_sell = exec_slip_bps(bids, -1, 500.0)
        spread_rows.append({
            "coin": coin,
            "day_ntl_vlm": r["day_ntl_vlm"],
            "open_interest_usd": r["open_interest"] * mid,
            "mid": mid,
            "spread_bps": spread_bps,
            "half_spread_bps": spread_bps / 2.0,
            "rt_slip_50_bps": slip_50_buy + slip_50_sell,
            "rt_slip_500_bps": slip_500_buy + slip_500_sell,
        })
    sp_df = pd.DataFrame(spread_rows)
    sp_df.to_csv(os.path.join(DATA_DIR, "hl_l2_spreads.csv"), index=False)
    print(f"L2 spreads measured for {len(sp_df)} active matched perps:")
    print(sp_df[["spread_bps", "rt_slip_50_bps", "rt_slip_500_bps", "day_ntl_vlm"]].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9]).to_string())

if __name__ == "__main__":
    main()
