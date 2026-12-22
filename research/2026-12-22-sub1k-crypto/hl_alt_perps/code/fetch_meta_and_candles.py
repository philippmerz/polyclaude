#!/usr/bin/env python3
"""Fetch Hyperliquid universe metadata, live L2 spreads (perp + spot), and 4h candles for all active & delisted perps."""
import json, time, os, sys
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import pandas as pd

URL = "https://api.hyperliquid.xyz/info"
DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
os.makedirs(DATA_DIR, exist_ok=True)

session = requests.Session()

def post_info(payload, retries=6):
    for i in range(retries):
        try:
            r = session.post(URL, json=payload, timeout=20)
            if r.status_code == 429:
                time.sleep(1.0 * (2 ** i))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(0.5 * (2 ** i))

def main():
    print("1. Fetching metaAndAssetCtxs and spotMetaAndAssetCtxs...")
    meta_ctxs = post_info({"type": "metaAndAssetCtxs"})
    spot_ctxs = post_info({"type": "spotMetaAndAssetCtxs"})
    with open(f"{DATA_DIR}/meta_raw.json", "w") as f:
        json.dump(meta_ctxs, f)
    with open(f"{DATA_DIR}/spot_meta_raw.json", "w") as f:
        json.dump(spot_ctxs, f)

    universe = meta_ctxs[0]["universe"]
    ctxs = meta_ctxs[1]
    meta_rows = []
    for idx, (u, c) in enumerate(zip(universe, ctxs)):
        mark = float(c.get("markPx") or 0)
        oi = float(c.get("openInterest") or 0) * mark
        vlm = float(c.get("dayNtlVlm") or 0)
        meta_rows.append({
            "idx": idx,
            "coin": u["name"],
            "is_delisted": bool(u.get("isDelisted", False)),
            "max_leverage": u.get("maxLeverage"),
            "sz_decimals": u.get("szDecimals"),
            "only_isolated": bool(u.get("onlyIsolated", False)),
            "mark_px": mark,
            "day_ntl_vlm": vlm,
            "oi_usd": oi,
            "cur_funding": float(c.get("funding") or 0),
            "cur_premium": float(c.get("premium") or 0),
        })
    meta_df = pd.DataFrame(meta_rows)
    meta_df.to_csv(f"{DATA_DIR}/universe_meta.csv", index=False)
    active_coins = meta_df[~meta_df["is_delisted"]]["coin"].tolist()
    all_coins = meta_df["coin"].tolist()
    print(f"   Total perps: {len(all_coins)} (active: {len(active_coins)}, delisted: {len(all_coins)-len(active_coins)})")

    print("2. Fetching live L2 spreads for all active perps...")
    def fetch_l2(coin):
        b = post_info({"type": "l2Book", "coin": coin})
        bids, asks = b["levels"][0], b["levels"][1]
        if not bids or not asks:
            return {"coin": coin, "spread_bps": None}
        bb, ba = float(bids[0]["px"]), float(asks[0]["px"])
        mid = 0.5 * (bb + ba)
        spread_bps = (ba - bb) / mid * 10000.0
        # Compute VWAP fill for $50 buy and $50 sell
        def fill_slip_bps(levels, side_sign):
            rem = 50.0
            cost = 0.0
            qty = 0.0
            for lv in levels:
                px, sz = float(lv["px"]), float(lv["sz"])
                ntl = px * sz
                take = min(rem, ntl)
                cost += take
                qty += take / px
                rem -= take
                if rem <= 1e-9:
                    break
            if qty == 0 or rem > 1.0:
                return None
            vwap = cost / qty
            return side_sign * (vwap - mid) / mid * 10000.0
        buy_slip = fill_slip_bps(asks, +1)
        sell_slip = fill_slip_bps(bids, -1)
        bid_top = float(bids[0]["px"]) * float(bids[0]["sz"])
        ask_top = float(asks[0]["px"]) * float(asks[0]["sz"])
        bid_5lvl = sum(float(l["px"])*float(l["sz"]) for l in bids[:5])
        ask_5lvl = sum(float(l["px"])*float(l["sz"]) for l in asks[:5])
        return {
            "coin": coin, "mid": mid, "spread_bps": spread_bps,
            "buy50_slip_bps": buy_slip, "sell50_slip_bps": sell_slip,
            "bid_top_usd": bid_top, "ask_top_usd": ask_top,
            "bid_5lvl_usd": bid_5lvl, "ask_5lvl_usd": ask_5lvl,
        }

    l2_rows = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_l2, c): c for c in active_coins}
        for fut in as_completed(futs):
            try:
                l2_rows.append(fut.result())
            except Exception as e:
                print(f"   L2 err {futs[fut]}: {e}")
    l2_df = pd.DataFrame(l2_rows).merge(meta_df[["coin", "day_ntl_vlm", "oi_usd", "max_leverage"]], on="coin", how="left")
    l2_df.to_csv(f"{DATA_DIR}/l2_spreads.csv", index=False)
    print(f"   L2 spreads saved: {len(l2_df)} coins. Median spread: {l2_df['spread_bps'].median():.2f} bps")

    print("3. Fetching 4h candles for ALL 235 perps (active + delisted)...")
    now_ms = int(time.time() * 1000)
    start_ms = int(datetime(2024, 9, 1, tzinfo=timezone.utc).timestamp() * 1000)

    def fetch_4h(coin):
        data = post_info({"type": "candleSnapshot", "req": {"coin": coin, "interval": "4h", "startTime": start_ms, "endTime": now_ms}})
        if not isinstance(data, list) or not data:
            return coin, None
        df = pd.DataFrame([{
            "t": int(x["t"]),
            "o": float(x["o"]),
            "h": float(x["h"]),
            "l": float(x["l"]),
            "c": float(x["c"]),
            "v": float(x["v"]),
            "n": int(x["n"]),
        } for x in data])
        return coin, df

    candles_4h = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_4h, c): c for c in all_coins}
        done = 0
        for fut in as_completed(futs):
            done += 1
            try:
                coin, df = fut.result()
                if df is not None and len(df) > 0:
                    candles_4h[coin] = df
            except Exception as e:
                print(f"   4h err {futs[fut]}: {e}")
            if done % 50 == 0:
                print(f"   4h progress: {done}/{len(all_coins)} ({len(candles_4h)} non-empty)")

    pd.to_pickle(candles_4h, f"{DATA_DIR}/candles_4h.pkl")
    print(f"   Saved candles_4h.pkl with {len(candles_4h)} coins.")

    # Summary of delisted coins with data in 2024-09..2026-12
    delisted_set = set(meta_df[meta_df["is_delisted"]]["coin"])
    del_with_data = [c for c in candles_4h if c in delisted_set]
    print(f"   Delisted coins with 4h data since Sep 2024: {len(del_with_data)}")

if __name__ == "__main__":
    main()
