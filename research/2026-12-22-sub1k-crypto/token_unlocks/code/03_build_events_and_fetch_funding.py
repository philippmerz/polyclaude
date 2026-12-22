#!/usr/bin/env python3
"""
Step 3:
1. Aggregate same-day cliff unlocks per HL coin, classify recipient type
   (insider/VC/team vs ecosystem/staking/airdrop/other), filter to events
   where the token was actively trading on Hyperliquid prior to the entry window.
2. Similarly prepare HL-tradable linear emission step-down/step-up events.
3. Merge [T-21d, T+16d] date intervals per coin and fetch EXACT hourly funding
   rates from Hyperliquid fundingHistory API for all event windows + BTC/ETH.
"""
import json
import os
import random
import re
import time
from datetime import datetime, timedelta, timezone
import requests
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
CANDLE_DIR = os.path.join(DATA_DIR, "hl_candles")
FUND_DIR = os.path.join(DATA_DIR, "hl_funding")
os.makedirs(FUND_DIR, exist_ok=True)

HL_URL = "https://api.hyperliquid.xyz/info"

INSIDER_CATS = {"insiders", "privatesale"}
INSIDER_RE = re.compile(
    r"(investor|seed|series|backer|team|founder|contributor|advisor|core|insider|private|early|vc|partner|employee|staff|equity|angel|strategic)",
    re.I,
)
ECOSYSTEM_RE = re.compile(
    r"(ecosystem|community|treasury|foundation|staking|reward|airdrop|incentive|mining|farming|liquidity|grant|dao|public|inflation|validator|emission)",
    re.I,
)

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
        except Exception:
            time.sleep(1.0 * (i + 1))
    return None

def classify_row(cat, desc):
    c = str(cat or "").lower()
    d = str(desc or "")
    if c in INSIDER_CATS:
        return "insider"
    if INSIDER_RE.search(d):
        return "insider"
    if c in {"ecosystem", "staking", "farming", "airdrop", "liquidity", "publicsale"} or ECOSYSTEM_RE.search(d):
        return "ecosystem"
    return "other"

def load_candles(coin):
    p = os.path.join(CANDLE_DIR, f"{coin}_1d.csv")
    if not os.path.exists(p):
        return None
    df = pd.read_csv(p)
    df["date_dt"] = pd.to_datetime(df["date"], utc=True)
    return df.sort_values("date_dt").reset_index(drop=True)

def merge_intervals(intervals):
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [list(intervals[0])]
    for s, e in intervals[1:]:
        if s <= merged[-1][1] + 86400_000 * 3:  # merge if within 3 days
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
        time.sleep(0.18)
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
    clean_map = pd.read_csv(os.path.join(DATA_DIR, "dl_hl_mapping_clean.csv"))
    valid_slugs = set(clean_map["slug"])
    slug_to_coin = dict(zip(clean_map["slug"], clean_map["hl_coin"]))

    # Load raw cliff events and filter to clean mapping
    cliff_raw = pd.read_csv(os.path.join(DATA_DIR, "dl_cliff_events_raw.csv"))
    cliff_raw = cliff_raw[cliff_raw["slug"].isin(valid_slugs)].copy()
    cliff_raw["hl_coin"] = cliff_raw["slug"].map(slug_to_coin)
    cliff_raw["bucket_class"] = [classify_row(c, d) for c, d in zip(cliff_raw["category"], cliff_raw["description"])]

    # Filter to 2023-05-01 through 2026-12-15 (so we have at least T+7d or T0 before today Dec 22, 2026)
    cliff_raw = cliff_raw[(cliff_raw["event_date"] >= "2023-05-01") & (cliff_raw["event_date"] <= "2026-12-15")].copy()

    # Aggregate same-day cliff unlocks per (hl_coin, event_date)
    agg_rows = []
    for (coin, dt_str), grp in cliff_raw.groupby(["hl_coin", "event_date"]):
        pre_u = float(grp["pre_unlocked"].max())
        max_s = float(grp["max_supply"].max())
        tot_tok = float(grp["tokens"].sum())
        ins_tok = float(grp.loc[grp["bucket_class"] == "insider", "tokens"].sum())
        eco_tok = float(grp.loc[grp["bucket_class"] == "ecosystem", "tokens"].sum())
        pct_u = (tot_tok / pre_u * 100.0) if pre_u > 0 else np.nan
        ins_pct_u = (ins_tok / pre_u * 100.0) if pre_u > 0 else np.nan
        pct_max = (tot_tok / max_s * 100.0) if max_s > 0 else np.nan
        # Dominant class by token count
        if ins_tok >= eco_tok and ins_tok > 0:
            dom_cls = "insider"
        elif eco_tok > 0:
            dom_cls = "ecosystem"
        else:
            dom_cls = "other"
        agg_rows.append({
            "hl_coin": coin,
            "slug": grp["slug"].iloc[0],
            "is_delisted": bool(grp["is_delisted"].iloc[0]),
            "event_date": dt_str,
            "event_ts": int(grp["event_ts"].min()),
            "n_sub_events": len(grp),
            "tokens": tot_tok,
            "insider_tokens": ins_tok,
            "ecosystem_tokens": eco_tok,
            "pre_unlocked": pre_u,
            "max_supply": max_s,
            "pct_unlocked": pct_u,
            "insider_pct_unlocked": ins_pct_u,
            "pct_max_supply": pct_max,
            "dom_class": dom_cls,
            "insider_share": ins_tok / tot_tok if tot_tok > 0 else 0.0,
        })
    cliffs = pd.DataFrame(agg_rows).sort_values(["event_date", "hl_coin"]).reset_index(drop=True)

    # Match against HL candle listing dates & compute ex-ante liquidity/ADV
    candle_cache = {}
    tradable_rows = []
    for _, r in cliffs.iterrows():
        coin = r["hl_coin"]
        if coin not in candle_cache:
            candle_cache[coin] = load_candles(coin)
        cdf = candle_cache[coin]
        if cdf is None or len(cdf) < 20:
            continue
        ev_dt = pd.Timestamp(r["event_date"], tz="UTC")
        first_dt = cdf["date_dt"].iloc[0]
        last_dt = cdf["date_dt"].iloc[-1]
        # Must be listed on HL at least 15 days BEFORE event_date (so T-14d entry is tradable without listing-day artifact)
        if first_dt > ev_dt - pd.Timedelta(days=15):
            continue
        # Must still be trading at least through T-7d (if delisted right around T0, keep it for honest audit!)
        if last_dt < ev_dt - pd.Timedelta(days=7):
            continue
        # Check ex-ante price at T-15 and 30d ADV ending T-15
        pre_df = cdf[cdf["date_dt"] <= ev_dt - pd.Timedelta(days=15)]
        if len(pre_df) == 0:
            continue
        px_pre = float(pre_df["close"].iloc[-1])
        adv30 = float(pre_df.tail(30)["vol_usd"].mean())
        unlock_usd = r["tokens"] * px_pre
        unlock_to_adv = unlock_usd / adv30 if adv30 > 0 else np.nan
        # Exclude TGE / initial day-0 launches where pre_unlocked == 0
        if pd.isna(r["pct_unlocked"]) or r["pre_unlocked"] <= 0:
            continue
        row_d = r.to_dict()
        row_d["hl_first_date"] = first_dt.strftime("%Y-%m-%d")
        row_d["hl_last_date"] = last_dt.strftime("%Y-%m-%d")
        row_d["days_listed_pre"] = int((ev_dt - first_dt).days)
        row_d["px_t_minus_15"] = px_pre
        row_d["adv30_pre_usd"] = adv30
        row_d["unlock_usd_est"] = unlock_usd
        row_d["unlock_to_adv30"] = unlock_to_adv
        tradable_rows.append(row_d)

    t_cliffs = pd.DataFrame(tradable_rows)
    t_cliffs["year"] = t_cliffs["event_date"].str[:4].astype(int)
    t_cliffs.to_csv(os.path.join(DATA_DIR, "hl_tradable_cliffs.csv"), index=False)

    print(f"=== HL-Tradable Same-Day Cliff Unlocks (pre_unlocked > 0, listed >=15d pre-event) ===")
    print(f"Total events: {len(t_cliffs)} across {t_cliffs['hl_coin'].nunique()} coins (delisted coins: {t_cliffs[t_cliffs['is_delisted']]['hl_coin'].nunique()})")
    for thresh in [0.5, 1.0, 2.0, 3.0, 5.0, 10.0]:
        sub = t_cliffs[t_cliffs["pct_unlocked"] >= thresh]
        by_yr = sub["year"].value_counts().sort_index().to_dict()
        ins_n = (sub["dom_class"] == "insider").sum()
        print(f"  pct_unlocked >= {thresh:4.1f}%: N={len(sub):4d} ({sub['hl_coin'].nunique():2d} coins, insider={ins_n:3d}) | by year: {by_yr}")

    # Also check linear rate-change events on HL
    lin_raw = pd.read_csv(os.path.join(DATA_DIR, "dl_linear_events_raw.csv"))
    lin_raw = lin_raw[lin_raw["slug"].isin(valid_slugs)].copy()
    lin_raw["hl_coin"] = lin_raw["slug"].map(slug_to_coin)
    lin_raw = lin_raw[(lin_raw["event_date"] >= "2023-05-01") & (lin_raw["event_date"] <= "2026-12-15")].copy()
    lin_rows = []
    for _, r in lin_raw.iterrows():
        coin = r["hl_coin"]
        cdf = candle_cache.get(coin)
        if cdf is None:
            cdf = load_candles(coin)
            candle_cache[coin] = cdf
        if cdf is None or len(cdf) < 20:
            continue
        ev_dt = pd.Timestamp(r["event_date"], tz="UTC")
        if cdf["date_dt"].iloc[0] > ev_dt - pd.Timedelta(days=15):
            continue
        if cdf["date_dt"].iloc[-1] < ev_dt - pd.Timedelta(days=7):
            continue
        if pd.isna(r["pre_unlocked"]) or r["pre_unlocked"] <= 0:
            continue
        lin_rows.append(r.to_dict())
    t_lin = pd.DataFrame(lin_rows)
    if len(t_lin) > 0:
        t_lin["year"] = t_lin["event_date"].str[:4].astype(int)
        t_lin.to_csv(os.path.join(DATA_DIR, "hl_tradable_linear.csv"), index=False)
        sd = t_lin[t_lin["delta_rate_wk"] < 0]
        su = t_lin[t_lin["delta_rate_wk"] > 0]
        print(f"\n=== HL-Tradable Linear Emission Rate-Change Events ===")
        print(f"Total: {len(t_lin)} ({t_lin['hl_coin'].nunique()} coins) | step-downs: {len(sd)}, step-ups: {len(su)}")
        print(f"  Step-downs >= 25% cut: {(sd['pct_rate_change'] <= -25).sum()}, complete stops (new_rate==0): {(sd['new_rate_wk'] == 0).sum()}")

    # Determine funding fetch intervals: all cliff events with pct_unlocked >= 0.5% + all linear events + BTC & ETH full span
    cand_cliffs = t_cliffs[t_cliffs["pct_unlocked"] >= 0.5]
    coin_intervals = {}
    for _, r in cand_cliffs.iterrows():
        c = r["hl_coin"]
        ev_ms = int(pd.Timestamp(r["event_date"], tz="UTC").timestamp() * 1000)
        coin_intervals.setdefault(c, []).append((ev_ms - 21 * 86400_000, ev_ms + 16 * 86400_000))
    if len(t_lin) > 0:
        for _, r in t_lin.iterrows():
            c = r["hl_coin"]
            ev_ms = int(pd.Timestamp(r["event_date"], tz="UTC").timestamp() * 1000)
            coin_intervals.setdefault(c, []).append((ev_ms - 15 * 86400_000, ev_ms + 16 * 86400_000))

    # Also fetch full BTC funding over the entire span covered by events (for exact hedge funding!)
    all_min = min(iv[0] for ivs in coin_intervals.values() for iv in ivs)
    all_max = min(int(time.time() * 1000), max(iv[1] for ivs in coin_intervals.values() for iv in ivs))
    coin_intervals["BTC"] = [(all_min, all_max)]
    coin_intervals["ETH"] = [(all_min, all_max)]

    merged_plan = {c: merge_intervals(ivs) for c, ivs in coin_intervals.items()}
    total_days = sum((e - s) / 86400_000 for ivs in merged_plan.values() for s, e in ivs)
    est_calls = sum(int(np.ceil((e - s) / (500 * 3600_000))) for ivs in merged_plan.values() for s, e in ivs)
    print(f"\n=== Fetching EXACT HL Hourly Funding History ===")
    print(f"Coins: {len(merged_plan)}, total merged days: {total_days:.0f}, estimated API calls: ~{est_calls}")

    now_ms = int(time.time() * 1000)
    done_coins = 0
    for coin in sorted(merged_plan.keys()):
        fpath = os.path.join(FUND_DIR, f"{coin}_funding.csv")
        if os.path.exists(fpath) and os.path.getsize(fpath) > 50:
            done_coins += 1
            continue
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
        if rows:
            fdf = pd.DataFrame(rows).drop_duplicates("time_ms").sort_values("time_ms")
            fdf.to_csv(fpath, index=False)
        done_coins += 1
        if done_coins % 10 == 0 or done_coins == len(merged_plan):
            print(f"  Funding fetched for {done_coins}/{len(merged_plan)} coins (last: {coin}, rows={len(rows)})", flush=True)

    print("Step 3 complete!")

if __name__ == "__main__":
    main()
