#!/usr/bin/env python3
"""Mechanism 4 — Stage 1: Pull daily protocol buyback/burn/holder-revenue time series from DefiLlama matched to HL perps."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
hl_uni = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data/hl_universe.csv")
hl_coins = set(hl_uni["coin"].astype(str).str.upper())

# Clean, unambiguous, ex-ante mapping of top DefiLlama holdersRevenue protocols -> HL perp symbols
# (All protocols with real on-chain buybacks, burns, or direct token-holder fee distribution)
PROTOCOLS = [
    ("hyperliquid-perps", "HYPE"),
    ("pump.fun", "PUMP"),
    ("sky-lending", "SKY"),
    ("jupiter-aggregator", "JUP"),
    ("raydium-amm", "RAY"),
    ("pendle-v2", "PENDLE"),
    ("gmx-v1-evm", "GMX"),
    ("gmx-v2-perps", "GMX"),
    ("dydx-v4", "DYDX"),
    ("curve-dex", "CRV"),
    ("pancakeswap-amm", "CAKE"),
    ("uniswap-v3", "UNI"),
    ("aave-v3", "AAVE"),
    ("lido", "LDO"),
    ("ethena-usde", "ENA"),
    ("aerodrome-slipstream", "AERO"),
    ("chainlink-staking", "LINK"),
    ("tron", "TRX"),
    ("ethereum", "ETH"),
    ("solana", "SOL"),
    ("avalanche", "AVAX"),
    ("polygon", "POL"),
    ("convex-finance", "CVX"),
    ("sushiswap", "SUSHI"),
    ("synthetix-v1+v2", "SNX"),
]
# Filter to HL-listed coins
PROTOCOLS = [(slug, coin) for slug, coin in PROTOCOLS if coin in hl_coins]
print(f"Pulling DefiLlama dailyHoldersRevenue for {len(PROTOCOLS)} HL-matched protocols...", flush=True)

def fetch_llama(slug, coin):
    url = f"https://api.llama.fi/summary/fees/{slug}?dataType=dailyHoldersRevenue"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                j = json.loads(r.read().decode())
            chart = j.get("totalDataChart", [])
            return slug, coin, chart
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return slug, coin, []

rows = []
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(fetch_llama, s, c) for s, c in PROTOCOLS]
    for fut in as_completed(futs):
        slug, coin, chart = fut.result()
        print(f"  {coin:8s} ({slug:22s}): {len(chart):4d} days", flush=True)
        for ts, val in chart:
            rows.append({"date": pd.to_datetime(ts, unit="s", utc=True).strftime("%Y-%m-%d"), "ts": int(ts), "coin": coin, "slug": slug, "holders_rev_usd": float(val)})

df = pd.DataFrame(rows)
# Aggregate multiple slugs per coin (e.g. GMX v1+v2) by (date, coin)
df_agg = df.groupby(["date", "coin"], as_index=False)["holders_rev_usd"].sum()
df_agg.to_csv(f"{OUT}/llama_buybacks_daily.csv", index=False)
print(f"Saved llama_buybacks_daily.csv: {len(df_agg)} coin-days across {df_agg['coin'].nunique()} coins", flush=True)
