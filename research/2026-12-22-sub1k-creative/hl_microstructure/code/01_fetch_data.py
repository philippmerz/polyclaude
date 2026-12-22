#!/usr/bin/env python3
"""
01_fetch_data.py
Fetches multi-resolution aligned Hyperliquid + Binance Perp + Binance Spot data
and exact HL hourly funding/premium history for the microstructure research study.
Reuses existing local metadata, L2 spreads, and funding_1h where available.
"""
import os, sys, time, json
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd
import requests

OLD_DATA = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
OUT_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"
os.makedirs(OUT_DIR, exist_ok=True)

HL_URL = "https://api.hyperliquid.xyz/info"
BN_PERP_URL = "https://fapi.binance.com/fapi/v1/klines"
BN_SPOT_URL = "https://api.binance.com/api/v3/klines"

sess = requests.Session()
adapter = requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=2)
sess.mount("https://", adapter)

def hl_post(payload, retries=4):
    for attempt in range(retries):
        try:
            r = sess.post(HL_URL, json=payload, timeout=20)
            if r.status_code == 429:
                time.sleep(1.5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(1.0 * (attempt + 1))
    return []

def bn_get(url, params, retries=4):
    for attempt in range(retries):
        try:
            r = sess.get(url, params=params, timeout=20)
            if r.status_code in (429, 418):
                time.sleep(2.0 * (attempt + 1))
                continue
            if r.status_code == 400:
                return []
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == retries - 1:
                return []
            time.sleep(1.0 * (attempt + 1))
    return []

def fetch_hl_candles(coin, interval, start_ms, end_ms):
    d = hl_post({
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": interval, "startTime": start_ms, "endTime": end_ms}
    })
    if not isinstance(d, list) or not d:
        return pd.DataFrame()
    df = pd.DataFrame(d)
    df = df[["t", "o", "h", "l", "c", "v", "n"]].copy()
    for col in ["o", "h", "l", "c", "v"]:
        df[col] = df[col].astype(float)
    df["t"] = df["t"].astype(np.int64)
    df["n"] = df["n"].astype(np.int64)
    df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return df

def fetch_bn_klines(url, symbol, interval, start_ms, end_ms, limit=1000):
    rows = []
    cur = start_ms
    while cur < end_ms:
        d = bn_get(url, {"symbol": symbol, "interval": interval, "startTime": cur, "endTime": end_ms, "limit": limit})
        if not isinstance(d, list) or not d:
            break
        rows.extend(d)
        last_t = int(d[-1][0])
        if last_t <= cur or len(d) < limit:
            break
        cur = last_t + 1
        time.sleep(0.05)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=[
        "t", "o", "h", "l", "c", "v", "close_t", "q_vlm", "n", "tb_vlm", "tb_q_vlm", "ignore"
    ])
    df = df[["t", "o", "h", "l", "c", "v", "q_vlm", "n"]].copy()
    for col in ["o", "h", "l", "c", "v", "q_vlm"]:
        df[col] = df[col].astype(float)
    df["t"] = df["t"].astype(np.int64)
    df["n"] = df["n"].astype(np.int64)
    df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return df

def fetch_hl_funding(coin, start_ms, end_ms):
    rows = []
    cur = start_ms
    while cur < end_ms:
        d = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms})
        if not isinstance(d, list) or not d:
            break
        rows.extend(d)
        last_t = int(d[-1]["time"])
        if last_t <= cur or len(d) < 500:
            break
        cur = last_t + 1
        time.sleep(0.08)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)[["time", "fundingRate", "premium"]].copy()
    df["time"] = df["time"].astype(np.int64)
    df["fundingRate"] = df["fundingRate"].astype(float)
    df["premium"] = df["premium"].astype(float)
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    return df

def main():
    t0 = time.time()
    meta = pd.read_csv(f"{OLD_DATA}/universe_meta.csv")
    spreads = pd.read_csv(f"{OLD_DATA}/l2_spreads.csv")
    old_f1h = pd.read_pickle(f"{OLD_DATA}/funding_1h.pkl")

    # Map HL -> Binance Perp & Spot
    bp_info = sess.get("https://fapi.binance.com/fapi/v1/exchangeInfo", timeout=15).json()
    bp_syms = {s["symbol"] for s in bp_info["symbols"] if s["quoteAsset"] == "USDT" and s["contractType"] == "PERPETUAL"}
    bs_info = sess.get("https://api.binance.com/api/v3/exchangeInfo", timeout=15).json()
    bs_syms = {s["symbol"] for s in bs_info["symbols"] if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"}

    def map_sym(coin, sym_set):
        if f"{coin}USDT" in sym_set:
            return f"{coin}USDT"
        if coin.startswith("k") and f"1000{coin[1:]}USDT" in sym_set:
            return f"1000{coin[1:]}USDT"
        return None

    meta["bn_perp"] = meta["coin"].apply(lambda c: map_sym(c, bp_syms))
    meta["bn_spot"] = meta["coin"].apply(lambda c: map_sym(c, bs_syms))
    meta = meta.merge(spreads[["coin", "spread_bps", "buy50_slip_bps", "sell50_slip_bps", "bid_top_usd", "ask_top_usd"]], on="coin", how="left")

    # Deterministic stratified universe selection (zero lookahead on returns):
    # 1. Majors: BTC, ETH, SOL, XRP, HYPE (if matched)
    # 2. All 9 active $10M-$100M coins with Binance Perp
    # 3. All 39 active $1M-$10M coins with Binance Perp
    # 4. Deterministic 25 active $100k-$1M coins (every 2nd by volume) + 15 active <$100k coins (every 3rd by volume)
    # 5. All 5 delisted coins active after May 28, 2026: ARK, TON, PNUT, VINE, IP
    act = meta[(~meta["is_delisted"]) & (meta["bn_perp"].notna())].sort_values("day_ntl_vlm", ascending=False).reset_index(drop=True)
    tier_majors = act[act["day_ntl_vlm"] >= 1e8]["coin"].tolist()
    tier_10m = act[(act["day_ntl_vlm"] >= 1e7) & (act["day_ntl_vlm"] < 1e8)]["coin"].tolist()
    tier_1m = act[(act["day_ntl_vlm"] >= 1e6) & (act["day_ntl_vlm"] < 1e7)]["coin"].tolist()
    t100k_all = act[(act["day_ntl_vlm"] >= 1e5) & (act["day_ntl_vlm"] < 1e6)]["coin"].tolist()
    tier_100k = t100k_all[::2][:25]
    tlow_all = act[act["day_ntl_vlm"] < 1e5]["coin"].tolist()
    tier_low = tlow_all[::3][:15]
    delisted_5 = ["ARK", "TON", "PNUT", "VINE", "IP"]

    universe_1h = list(dict.fromkeys(tier_majors + tier_10m + tier_1m + tier_100k + tier_low + delisted_5))
    universe_15m = list(dict.fromkeys(["BTC", "ETH", "SOL"] + tier_10m + tier_1m[:25] + tier_100k[:18] + tier_low[:5]))
    universe_5m = list(dict.fromkeys(["BTC", "ETH", "SOL"] + tier_10m[:5] + tier_1m[:10] + tier_100k[:9]))

    uni_df = meta[meta["coin"].isin(universe_1h)].copy()
    uni_df["in_15m"] = uni_df["coin"].isin(universe_15m)
    uni_df["in_5m"] = uni_df["coin"].isin(universe_5m)
    uni_df.to_csv(f"{OUT_DIR}/universe.csv", index=False)
    print(f"Selected universe: 1h={len(universe_1h)}, 15m={len(universe_15m)}, 5m={len(universe_5m)}, delisted={len(delisted_5)}")

    now_ms = int(time.time() * 1000)
    start_1h = now_ms - 215 * 86400 * 1000
    start_15m = now_ms - 55 * 86400 * 1000
    start_5m = now_ms - 19 * 86400 * 1000

    sym_map_perp = dict(zip(meta["coin"], meta["bn_perp"]))
    sym_map_spot = dict(zip(meta["coin"], meta["bn_spot"]))

    # 1. Fetch HL 1h candles (5000 bars each)
    print("Fetching HL 1h candles...")
    hl_1h = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_hl_candles, c, "1h", start_1h, now_ms): c for c in universe_1h}
        for f in as_completed(futs):
            c = futs[f]
            try:
                df = f.result()
                if len(df) > 0:
                    hl_1h[c] = df
            except Exception as e:
                print(f"  HL 1h err {c}: {e}")
    pd.to_pickle(hl_1h, f"{OUT_DIR}/hl_1h.pkl")
    print(f"  HL 1h done: {len(hl_1h)} coins in {time.time()-t0:.1f}s")

    # 2. Fetch Binance Perp 1h & Spot 1h candles
    print("Fetching Binance Perp 1h candles...")
    bn_perp_1h = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for c in universe_1h:
            sym = sym_map_perp.get(c)
            if pd.notna(sym) and c in hl_1h:
                s_ms = int(hl_1h[c]["t"].min())
                e_ms = int(hl_1h[c]["t"].max()) + 3600_000
                futs[ex.submit(fetch_bn_klines, BN_PERP_URL, sym, "1h", s_ms, e_ms, 1000)] = c
        for f in as_completed(futs):
            c = futs[f]
            df = f.result()
            if len(df) > 0:
                bn_perp_1h[c] = df
    pd.to_pickle(bn_perp_1h, f"{OUT_DIR}/bn_perp_1h.pkl")
    print(f"  Binance Perp 1h done: {len(bn_perp_1h)} coins in {time.time()-t0:.1f}s")

    print("Fetching Binance Spot 1h candles...")
    bn_spot_1h = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for c in universe_1h:
            sym = sym_map_spot.get(c)
            if pd.notna(sym) and c in hl_1h:
                s_ms = int(hl_1h[c]["t"].min())
                e_ms = int(hl_1h[c]["t"].max()) + 3600_000
                futs[ex.submit(fetch_bn_klines, BN_SPOT_URL, sym, "1h", s_ms, e_ms, 1000)] = c
        for f in as_completed(futs):
            c = futs[f]
            df = f.result()
            if len(df) > 0:
                bn_spot_1h[c] = df
    pd.to_pickle(bn_spot_1h, f"{OUT_DIR}/bn_spot_1h.pkl")
    print(f"  Binance Spot 1h done: {len(bn_spot_1h)} coins in {time.time()-t0:.1f}s")

    # 3. Fetch HL hourly funding & premium for all universe_1h coins (reuse old_f1h if present & recent)
    print("Fetching HL hourly funding & premium...")
    hl_funding_1h = {}
    to_fetch_f = []
    for c in universe_1h:
        if c in old_f1h and len(old_f1h[c]) > 100:
            hl_funding_1h[c] = old_f1h[c]
        else:
            to_fetch_f.append(c)
    print(f"  Reused {len(hl_funding_1h)} coins from old funding_1h, fetching {len(to_fetch_f)} missing...")
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(fetch_hl_funding, c, start_1h, now_ms): c for c in to_fetch_f}
        for f in as_completed(futs):
            c = futs[f]
            try:
                df = f.result()
                if len(df) > 0:
                    hl_funding_1h[c] = df
            except Exception as e:
                print(f"  HL funding err {c}: {e}")
    pd.to_pickle(hl_funding_1h, f"{OUT_DIR}/hl_funding_1h.pkl")
    print(f"  HL funding done: {len(hl_funding_1h)} coins in {time.time()-t0:.1f}s")

    # 4. Fetch HL 15m & Binance Perp 15m
    print("Fetching HL 15m & Binance Perp 15m candles...")
    hl_15m = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_hl_candles, c, "15m", start_15m, now_ms): c for c in universe_15m}
        for f in as_completed(futs):
            c = futs[f]
            try:
                df = f.result()
                if len(df) > 0:
                    hl_15m[c] = df
            except Exception as e:
                print(f"  HL 15m err {c}: {e}")
    pd.to_pickle(hl_15m, f"{OUT_DIR}/hl_15m.pkl")

    bn_perp_15m = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for c in universe_15m:
            sym = sym_map_perp.get(c)
            if pd.notna(sym) and c in hl_15m:
                s_ms = int(hl_15m[c]["t"].min())
                e_ms = int(hl_15m[c]["t"].max()) + 900_000
                futs[ex.submit(fetch_bn_klines, BN_PERP_URL, sym, "15m", s_ms, e_ms, 1000)] = c
        for f in as_completed(futs):
            c = futs[f]
            df = f.result()
            if len(df) > 0:
                bn_perp_15m[c] = df
    pd.to_pickle(bn_perp_15m, f"{OUT_DIR}/bn_perp_15m.pkl")
    print(f"  15m done: HL={len(hl_15m)}, BN={len(bn_perp_15m)} in {time.time()-t0:.1f}s")

    # 5. Fetch HL 5m & Binance Perp 5m
    print("Fetching HL 5m & Binance Perp 5m candles...")
    hl_5m = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_hl_candles, c, "5m", start_5m, now_ms): c for c in universe_5m}
        for f in as_completed(futs):
            c = futs[f]
            try:
                df = f.result()
                if len(df) > 0:
                    hl_5m[c] = df
            except Exception as e:
                print(f"  HL 5m err {c}: {e}")
    pd.to_pickle(hl_5m, f"{OUT_DIR}/hl_5m.pkl")

    bn_perp_5m = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for c in universe_5m:
            sym = sym_map_perp.get(c)
            if pd.notna(sym) and c in hl_5m:
                s_ms = int(hl_5m[c]["t"].min())
                e_ms = int(hl_5m[c]["t"].max()) + 300_000
                futs[ex.submit(fetch_bn_klines, BN_PERP_URL, sym, "5m", s_ms, e_ms, 1000)] = c
        for f in as_completed(futs):
            c = futs[f]
            df = f.result()
            if len(df) > 0:
                bn_perp_5m[c] = df
    pd.to_pickle(bn_perp_5m, f"{OUT_DIR}/bn_perp_5m.pkl")
    print(f"ALL DATA FETCHED in {time.time()-t0:.1f}s! 5m: HL={len(hl_5m)}, BN={len(bn_perp_5m)}")

if __name__ == "__main__":
    main()
