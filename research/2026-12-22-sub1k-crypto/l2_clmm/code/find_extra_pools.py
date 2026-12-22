import requests, json, time

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
S = requests.Session()
S.headers.update({"Accept": "application/json", "User-Agent": "polyclaude-research/1.0"})

# Search GeckoTerminal for a few key missing pairs (spaced 3s to avoid 429)
queries = [
    ("arbitrum", "wstETH WETH"),
    ("base", "wstETH WETH"),
    ("base", "cbETH WETH"),
    ("base", "AERO USDC"),
    ("base", "BRETT WETH"),
]
found = {}
for net, q in queries:
    time.sleep(3.0)
    r = S.get(f"https://api.geckoterminal.com/api/v2/search/pools?query={q}&network={net}", timeout=15)
    if r.status_code != 200:
        print(f"WARN search {net} {q}: {r.status_code}")
        continue
    rows = []
    for p in r.json().get("data", [])[:6]:
        a = p["attributes"]
        dex = p["relationships"]["dex"]["data"]["id"]
        if any(k in dex for k in ["uniswap", "aerodrome", "camelot"]):
            rows.append({
                "network": net, "dex": dex, "address": a["address"], "name": a["name"],
                "reserve_usd": float(a.get("reserve_in_usd") or 0),
                "vol_24h": float((a.get("volume_usd") or {}).get("h24") or 0),
                "created_at": a.get("pool_created_at"),
            })
    found[f"{net}:{q}"] = rows
    print(f"=== {net} / {q} ===")
    for row in rows[:4]:
        print(f"  {row['dex']:22s} {row['name']:24s} tvl={row['reserve_usd']:10,.0f} vol24h={row['vol_24h']:10,.0f} created={str(row['created_at'])[:10]} addr={row['address']}")

# Also check aerodrome-slipstream-2 top pools on Base
time.sleep(3.0)
r = S.get("https://api.geckoterminal.com/api/v2/networks/base/dexes/aerodrome-slipstream-2/pools?page=1", timeout=15)
if r.status_code == 200:
    print("\n=== base / aerodrome-slipstream-2 ===")
    for p in r.json().get("data", [])[:10]:
        a = p["attributes"]
        print(f"  {a['name']:28s} tvl={float(a.get('reserve_in_usd') or 0):10,.0f} vol24h={float((a.get('volume_usd') or {}).get('h24') or 0):10,.0f} created={str(a.get('pool_created_at'))[:10]} addr={a['address']}")
else:
    print("slipstream-2 status:", r.status_code)

with open(f"{BASE_DIR}/data/extra_pools.json", "w") as f:
    json.dump(found, f, indent=2)
