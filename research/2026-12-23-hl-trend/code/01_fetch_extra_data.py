#!/usr/bin/env python3
"""
Fetch incremental Hyperliquid public data needed for 2026-12-23-hl-trend:
  1. Extended 1d OHLCV + hourly funding for majors (BTC, ETH, SOL, HYPE) back to 2023-05-01.
  2. Missing hourly funding (2024-09-01..2026-12-22) for Top-20-ever coins missing from panel_4h_unified.pkl.
Reuses cached panel_4h_unified.pkl strictly for everything else. No private keys, read-only public /info API.
"""
import os, pickle, time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(OUT_DIR, exist_ok=True)
UNIFIED_PATH = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data/panel_4h_unified.pkl"
HL_INFO = "https://api.hyperliquid.xyz/info"

SESS = requests.Session()
SESS.headers.update({"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"})

def hl_post(payload, retries=5, timeout=20):
    for i in range(retries):
        try:
            r = SESS.post(HL_INFO, json=payload, timeout=timeout)
            if r.status_code == 429:
                time.sleep(1.5 * (i + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(1.0 * (i + 1))
    return []

def fetch_candles_1d(coin, start_ms, end_ms):
    all_rows = []
    cur = start_ms
    while cur < end_ms:
        rows = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": cur, "endTime": end_ms}})
        if not rows:
            break
        all_rows.extend(rows)
        last_t = int(rows[-1]["t"])
        if last_t <= cur or len(rows) < 4000:
            break
        cur = last_t + 86400 * 1000
        time.sleep(0.15)
    if not all_rows:
        return pd.DataFrame()
    df = pd.DataFrame(all_rows)
    df["dt"] = pd.to_datetime(df["t"].astype(np.int64), unit="ms", utc=True)
    for col in ["o", "h", "l", "c", "v"]:
        df[col] = df[col].astype(float)
    df["vol_usd"] = df["v"] * df["c"]
    df = df.drop_duplicates("dt").sort_values("dt").set_index("dt")
    return df[["o", "h", "l", "c", "v", "vol_usd"]]

def fetch_funding_range(coin, start_ms, end_ms, sleep_s=0.14):
    out = []
    cur = start_ms
    last_seen = -1
    iters = 0
    while cur < end_ms and iters < 60:
        iters += 1
        rows = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms})
        if not rows:
            break
        new_rows = [r for r in rows if int(r["time"]) > last_seen]
        if not new_rows:
            break
        out.extend(new_rows)
        last_seen = int(new_rows[-1]["time"])
        if len(rows) < 450:
            break
        cur = last_seen + 1
        time.sleep(sleep_s)
    if not out:
        return pd.Series(dtype=float)
    times = pd.to_datetime([int(r["time"]) for r in out], unit="ms", utc=True)
    vals = np.array([float(r["fundingRate"]) for r in out], dtype=float)
    s = pd.Series(vals, index=times, name=coin)
    return s[~s.index.duplicated(keep="last")].sort_index()

def main():
    start_2023 = int(datetime(2023, 5, 1, tzinfo=timezone.utc).timestamp() * 1000)
    start_2024 = int(datetime(2024, 9, 1, tzinfo=timezone.utc).timestamp() * 1000)
    end_2026 = int(datetime(2026, 12, 22, 23, 59, 59, tzinfo=timezone.utc).timestamp() * 1000)
    sep10_2024 = int(datetime(2024, 9, 10, tzinfo=timezone.utc).timestamp() * 1000)
    print("=== 1. Fetching extended 1d OHLCV & early funding for majors ===", flush=True)
    majors_1d = {}
    majors_fund_early = {}
    for c in ["BTC", "ETH", "SOL", "HYPE"]:
        df = fetch_candles_1d(c, start_2023, end_2026)
        majors_1d[c] = df
        print(f"  {c} 1d candles: {len(df)} ({df.index[0].date() if len(df) else None} .. {df.index[-1].date() if len(df) else None})", flush=True)
        if c != "HYPE":
            sf = fetch_funding_range(c, start_2023, sep10_2024)
            majors_fund_early[c] = sf
            print(f"  {c} early 1h funding: {len(sf)} ({sf.index[0] if len(sf) else None} .. {sf.index[-1] if len(sf) else None})", flush=True)
        time.sleep(0.2)
    with open(os.path.join(OUT_DIR, "majors_1d_extended.pkl"), "wb") as f:
        pickle.dump({"candles": majors_1d, "fund_early_1h": majors_fund_early}, f)

    print("=== 2. Identifying Top-20-ever coins missing funding in panel_4h_unified.pkl ===", flush=True)
    with open(UNIFIED_PATH, "rb") as f:
        pan = pickle.load(f)
    vu, fn = pan["vol_usd"], pan["fund_4h"]
    roll_v = vu.rolling(180, min_periods=30).mean() * 6
    top20_ever = set()
    sub = roll_v.loc["2024-10-01":]
    for idx in sub.index[::6]:
        row = sub.loc[idx].dropna()
        top20_ever.update(row.nlargest(20).index.tolist())
    missing = sorted([c for c in top20_ever if fn[c].notna().sum() < 100])
    print(f"  Top-20-ever (2024-10..2026-12): {len(top20_ever)}; missing fund (<100 bars): {len(missing)} -> {missing}", flush=True)
    extra_fund_4h = {}
    for c in missing:
        try:
            s_px = pan["close"][c].dropna()
            if len(s_px) == 0:
                continue
            s_ms = max(start_2024, int(s_px.index[0].timestamp() * 1000) - 86400 * 1000)
            e_ms = min(end_2026, int(s_px.index[-1].timestamp() * 1000) + 86400 * 1000)
            s1h = fetch_funding_range(c, s_ms, e_ms, sleep_s=0.14)
            if len(s1h) > 0:
                s4h = s1h.resample("4h", label="left", closed="left").sum(min_count=1)
                extra_fund_4h[c] = s4h
                print(f"  {c:10s}: {len(s1h):5d} 1h prints -> {s4h.notna().sum():4d} 4h bars (ann_mean={s4h.mean()*2190*100:+.1f}%)", flush=True)
            else:
                print(f"  {c:10s}: 0 1h prints", flush=True)
        except Exception as e:
            print(f"  {c:10s}: ERROR {e}", flush=True)
        time.sleep(0.15)
    with open(os.path.join(OUT_DIR, "extra_top20_fund_4h.pkl"), "wb") as f:
        pickle.dump(extra_fund_4h, f)
    print(f"Saved extra funding for {len(extra_fund_4h)}/{len(missing)} coins.", flush=True)

if __name__ == "__main__":
    main()
