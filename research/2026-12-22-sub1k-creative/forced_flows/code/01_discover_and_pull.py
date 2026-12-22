#!/usr/bin/env python3
"""Stage 1: Inspect HL universe & pull Binance/OKX delistings, DefiLlama buybacks, Solana Trillium epochs, and probe ETH L1 unbonding contracts."""
import json, os, time, re
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
os.makedirs(OUT, exist_ok=True)

# 1. Load HL universe from existing research
hl_uni = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data/hl_universe.csv")
print(f"HL universe: {len(hl_uni)} coins, delisted={hl_uni['is_delisted'].sum() if 'is_delisted' in hl_uni.columns else 'N/A'}")
print("Columns:", list(hl_uni.columns))
hl_coins = set(hl_uni["coin"].astype(str).str.upper())

def fetch_json(url, headers=None, data=None, timeout=25):
    hdrs = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

# 2. Pull ALL Binance Delisting announcements (catalogId=161)
binance_articles = []
page = 1
while True:
    url = f"https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=161&pageNo={page}&pageSize=50"
    try:
        j = fetch_json(url)
        cats = j.get("data", {}).get("catalogs", [])
        if not cats:
            break
        arts = cats[0].get("articles", [])
        if not arts:
            break
        binance_articles.extend(arts)
        total = cats[0].get("total", 0)
        if len(binance_articles) >= total or page >= 15:
            break
        page += 1
        time.sleep(0.25)
    except Exception as e:
        print(f"Binance page {page} error: {e}")
        break

with open(f"{OUT}/binance_delistings_raw.json", "w") as f:
    json.dump(binance_articles, f)
print(f"Binance delisting articles pulled: {len(binance_articles)}")
if binance_articles:
    ts = [a["releaseDate"] for a in binance_articles]
    print(f"  Range: {pd.to_datetime(min(ts), unit='ms', utc=True)} to {pd.to_datetime(max(ts), unit='ms', utc=True)}")

# 3. Pull OKX Delisting announcements
okx_articles = []
for page in range(1, 15):
    url = f"https://www.okx.com/api/v5/support/announcements?annType=announcements-delistings&page={page}"
    try:
        j = fetch_json(url)
        data = j.get("data", [])
        if not data or not data[0].get("details"):
            break
        dets = data[0]["details"]
        okx_articles.extend(dets)
        if len(dets) < 10:
            break
        time.sleep(0.25)
    except Exception as e:
        print(f"OKX page {page} error: {e}")
        break

with open(f"{OUT}/okx_delistings_raw.json", "w") as f:
    json.dump(okx_articles, f)
print(f"OKX delisting articles pulled: {len(okx_articles)}")
if okx_articles:
    ts = [int(a["pTime"]) for a in okx_articles if a.get("pTime")]
    print(f"  Range: {pd.to_datetime(min(ts), unit='ms', utc=True)} to {pd.to_datetime(max(ts), unit='ms', utc=True)}")

# 4. Pull Solana Trillium epoch_data
try:
    tril = fetch_json("https://api.trillium.so/epoch_data/", timeout=45)
    with open(f"{OUT}/solana_trillium_epochs.json", "w") as f:
        json.dump(tril, f)
    print(f"Solana Trillium epochs pulled: {len(tril)} (epoch {tril[-1]['epoch']} to {tril[0]['epoch']})")
except Exception as e:
    print(f"Trillium error: {e}")

# 5. Pull DefiLlama dailyHoldersRevenue overview and match to HL coins
try:
    llama = fetch_json("https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType=dailyHoldersRevenue", timeout=45)
    prots = llama.get("protocols", [])
    matched = []
    for p in prots:
        name = str(p.get("name", ""))
        slug = str(p.get("slug", ""))
        sym = str(p.get("symbol", "") or "").upper()
        t30 = p.get("total30d") or 0
        tall = p.get("totalAllTime") or 0
        if (t30 > 50000 or tall > 5000000):
            matched.append({"name": name, "slug": slug, "symbol": sym, "total30d": t30, "totalAllTime": tall})
    df_ll = pd.DataFrame(matched).sort_values("totalAllTime", ascending=False)
    df_ll.to_csv(f"{OUT}/llama_holders_rev_candidates.csv", index=False)
    print(f"DefiLlama holdersRev candidates (>$50k/30d or >$5M all-time): {len(df_ll)}")
    print(df_ll.head(25).to_string(index=False))
except Exception as e:
    print(f"DefiLlama error: {e}")

# 6. Probe Ethereum archive RPC for eth_getLogs block range limits
rpc_url = "https://ethereum-rpc.publicnode.com"
def eth_rpc(method, params):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    return fetch_json(rpc_url, headers={"Content-Type": "application/json"}, data=payload, timeout=25)

bn = int(eth_rpc("eth_blockNumber", [])["result"], 16)
print(f"Ethereum head block: {bn}")
# Test eth_getLogs on Lido WithdrawalQueueERC721 for a 50,000-block window (~7 days)
# WithdrawalRequested(uint256,address,address,uint256,uint256)
# keccak256("WithdrawalRequested(uint256,address,address,uint256,uint256)") = 0xf0cb471f23fb74ea44b8252eb1881a2dca546288d9f6e50d157d13654450164a
lido_wq = "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1"
try:
    logs = eth_rpc("eth_getLogs", [{"address": lido_wq, "fromBlock": hex(bn - 40000), "toBlock": hex(bn)}])
    print(f"Lido WQ 40k-block logs: {len(logs.get('result', []))} (err={logs.get('error')})")
    if logs.get("result"):
        topics = {}
        for lg in logs["result"]:
            t0 = lg["topics"][0]
            topics[t0] = topics.get(t0, 0) + 1
        print("  Lido topic0 counts:", topics)
except Exception as e:
    print(f"Lido RPC error: {e}")

# Test EigenLayer DelegationManager
eigen_dm = "0x39053D51B77DC0d36036Fc1fCc8Cb819df8Ef37A"
try:
    logs2 = eth_rpc("eth_getLogs", [{"address": eigen_dm, "fromBlock": hex(bn - 40000), "toBlock": hex(bn)}])
    print(f"EigenLayer DM 40k-block logs: {len(logs2.get('result', []))} (err={logs2.get('error')})")
    if logs2.get("result"):
        topics = {}
        for lg in logs2["result"]:
            t0 = lg["topics"][0]
            topics[t0] = topics.get(t0, 0) + 1
        print("  EigenLayer topic0 counts:", topics)
except Exception as e:
    print(f"EigenLayer RPC error: {e}")
