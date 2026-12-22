#!/usr/bin/env python3
"""Parse Binance/OKX delistings, match to HL 235-coin universe, and probe ETH archive RPCs + HL staking + Trillium range."""
import json, os, re, time
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
hl_uni = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data/hl_universe.csv")
hl_coins = set(hl_uni["coin"].astype(str).str.upper())
# Also map k-prefixed HL coins like kPEPE -> PEPE, kBONK -> BONK, kSHIB -> SHIB, kFLOKI -> FLOKI, kLUNC -> LUNC, kNEIRO -> NEIRO, kDOGS -> DOGS
k_map = {}
for c in hl_coins:
    if c.startswith("K") and len(c) > 2 and c[1:] not in hl_coins:
        k_map[c[1:]] = c
print("HL k-prefix map:", k_map)

def fetch_json(url, headers=None, data=None, timeout=20):
    hdrs = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

# --- PART 1: Inspect Binance Delisting Titles & Categories ---
with open(f"{OUT}/binance_delistings_raw.json") as f:
    bin_arts = json.load(f)

# Filter to articles >= 2023-05-01 (Hyperliquid launch era)
min_ts = int(pd.Timestamp("2023-05-01", tz="UTC").timestamp() * 1000)
bin_recent = [a for a in bin_arts if a["releaseDate"] >= min_ts]
print(f"\nBinance delisting articles since May 2023: {len(bin_recent)}")

def classify_binance(title):
    t = title.lower()
    if "alpha" in t:
        return "alpha"
    if "futures" in t or "perpetual" in t or "usdⓢ-m" in t or "coin-m" in t:
        return "futures"
    if "margin" in t or "loans" in t:
        return "margin"
    if "spot trading pairs" in t or "removal of spot" in t:
        return "spot_pair_removal"
    if "will delist" in t and ("margin" not in t) and ("futures" not in t) and ("leverage" not in t) and ("nft" not in t) and ("pool" not in t):
        return "spot_full_delist"
    return "other"

cat_counts = {}
for a in bin_recent:
    c = classify_binance(a["title"])
    cat_counts[c] = cat_counts.get(c, 0) + 1
print("Binance categories since May 2023:", cat_counts)

# Extract tickers directly from title first, and see how many need body fetch
# Tickers in titles are uppercase words 2-10 chars
STOP = {"USD", "USDT", "USDC", "BUSD", "FDUSD", "BTC", "ETH", "BNB", "EUR", "TRY", "BRL", "AUD", "GBP", "WILL", "DELIST", "BINANCE", "MARGIN", "FUTURES", "LOANS", "AND", "ON", "OF", "THE", "FOR", "SPOT", "TRADING", "PAIRS", "NOTICE", "REMOVAL", "MULTIPLE", "CONTRACTS", "PERPETUAL", "ALPHA", "REMOVE", "POSTPONED", "TO", "FROM", "VIP", "CROSS", "ISOLATED", "LEVERAGED", "TOKENS", "SWAP", "LIQUID", "EARN", "SIMPLE", "AUTO", "INVEST", "DUAL", "CONVERT", "NFT", "POOL", "COPY", "BOTS", "PAY", "GIFT", "CARD", "LAUNCHPOOL", "UP", "DOWN", "OLD", "NEW", "V2", "V1", "USDⓈ-M", "COIN-M"}

# Test Binance article detail endpoint on 1 multi-coin futures article
fut_sample = [a for a in bin_recent if classify_binance(a["title"]) == "futures"][:2]
for a in fut_sample:
    code = a.get("code")
    url = f"https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode={code}"
    try:
        j = fetch_json(url)
        body = j.get("data", {}).get("body", "")
        print(f"Detail test ({code}): {a['title']} -> body_len={len(body)}")
    except Exception as e:
        print(f"Detail test ({code}) error: {e}")

# --- PART 2: Probe Ethereum Archive RPCs for eth_getLogs ---
print("\n=== Probing Ethereum Archive RPCs ===")
lido_wq = "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1"
rpcs = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://1rpc.io/eth",
    "https://eth.merkle.io",
    "https://eth.llamarpc.com",
    "https://rpc.flashbots.net",
]
for rpc in rpcs:
    try:
        bn_j = fetch_json(rpc, headers={"Content-Type": "application/json"}, data=json.dumps({"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}).encode(), timeout=10)
        bn = int(bn_j["result"], 16)
        lg_j = fetch_json(rpc, headers={"Content-Type": "application/json"}, data=json.dumps({"jsonrpc":"2.0","id":2,"method":"eth_getLogs","params":[{"address": lido_wq, "fromBlock": hex(bn - 5000), "toBlock": hex(bn)}]}).encode(), timeout=15)
        n_logs = len(lg_j.get("result", [])) if "result" in lg_j else -1
        err = lg_j.get("error")
        # Also test historical archive block (1 year ago ~ 2.6M blocks ago)
        hist_j = fetch_json(rpc, headers={"Content-Type": "application/json"}, data=json.dumps({"jsonrpc":"2.0","id":3,"method":"eth_getLogs","params":[{"address": lido_wq, "fromBlock": hex(bn - 2600000), "toBlock": hex(bn - 2595000)}]}).encode(), timeout=15)
        n_hist = len(hist_j.get("result", [])) if "result" in hist_j else -1
        print(f"  {rpc}: bn={bn}, recent_5k={n_logs}, hist_1yr_5k={n_hist}, err={err}")
    except Exception as e:
        print(f"  {rpc}: ERR {str(e)[:120]}")

# --- PART 3: Probe Hyperliquid Staking & Trillium Solana earliest epoch ---
print("\n=== Probing Hyperliquid Staking & Solana Trillium ===")
try:
    hl_val = fetch_json("https://api.hyperliquid.xyz/info", headers={"Content-Type": "application/json"}, data=json.dumps({"type": "validatorSummaries"}).encode(), timeout=15)
    print(f"HL validatorSummaries: {len(hl_val)} validators, sample keys={list(hl_val[0].keys()) if hl_val else 'empty'}")
except Exception as e:
    print(f"HL validatorSummaries err: {e}")

for ep in [500, 600, 700, 800, 900]:
    try:
        j = fetch_json(f"https://api.trillium.so/epoch_data/{ep}", timeout=10)
        print(f"  Trillium epoch {ep}: {j.get('min_block_time_calendar')} | active_stake={j.get('total_active_stake')}")
    except Exception as e:
        print(f"  Trillium epoch {ep}: ERR {str(e)[:80]}")
