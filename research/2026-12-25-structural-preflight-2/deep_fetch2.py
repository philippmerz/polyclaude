#!/usr/bin/env python3
import json, requests

OUT = "/tmp/preflight2"

print("=== 1. JUPITER PERPS POOL INFO + OPENJUP API ===")
r1 = requests.get("https://perps-api.jup.ag/v1/pool-info?mint=27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4", timeout=15)
print("jup pool-info:", r1.status_code, r1.text[:1800])
if r1.status_code == 200:
    with open(f"{OUT}/jup_pool_info.json", "w") as f: f.write(r1.text)

r2 = requests.get("https://openjup.com/api/apr", timeout=15)
print("\nopenjup apr:", r2.status_code)
if r2.status_code == 200:
    with open(f"{OUT}/openjup_apr.json", "w") as f: f.write(r2.text)
    print(r2.text[:1800])

# Also check Jupiter JLP APR 7d / pool weights endpoints
for u in ["https://openjup.com/api/apr?window=7d", "https://perps-api.jup.ag/v1/jlp-info"]:
    try:
        rx = requests.get(u, timeout=10)
        print(f"  {u}: {rx.status_code}, {rx.text[:400]}")
    except Exception as e:
        print(f"  {u}: err {e}")

print("\n=== 2. LIGHTER PUBLIC POOLS METADATA ===")
rl = requests.get("https://mainnet.zklighter.elliot.ai/api/v1/publicPoolsMetadata?index=281474976710654&limit=10", timeout=15)
if rl.status_code == 200:
    with open(f"{OUT}/lighter_pools.json", "w") as f: f.write(rl.text)
    ld = rl.json()
    for p in ld.get("public_pools", []):
        print(" ", p.get("account_index"), p.get("name"), "l1_addr=", p.get("l1_address"), "total_asset=", p.get("total_asset_value"), "share_px=", p.get("share_price"), "apy=", p.get("annual_percentage_yield"), "meta=", {k:v for k,v in p.items() if k not in ["daily_chart","total_asset_value"]})

# Check Lighter pool details endpoint for LLP
for u in ["https://mainnet.zklighter.elliot.ai/api/v1/publicPoolsMetadata?filter=protocol&limit=10&index=0", "https://mainnet.zklighter.elliot.ai/api/v1/account?by=index&value=281474976710654", "https://mainnet.zklighter.elliot.ai/api/v1/stakingPools", "https://mainnet.zklighter.elliot.ai/api/v1/publicPools?filter=all&limit=5&index=0"]:
    try:
        rx = requests.get(u, timeout=10)
        print(f"  LT {u[40:]}: {rx.status_code}, {rx.text[:350]}")
    except Exception as e:
        print(f"  LT err: {e}")

print("\n=== 3. MORPHO GRAPHQL FIXED ===")
q = """{
  markets(first: 150, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: [42161, 8453, 999] }) {
    items {
      lltv
      morphoBlue { chain { id network } }
      loanAsset { symbol address decimals price }
      collateralAsset { symbol address decimals price }
      state {
        supplyAssetsUsd
        borrowAssetsUsd
        utilization
        supplyApy
        borrowApy
        netSupplyApy
        netBorrowApy
        rewards { supplyApr borrowApr asset { symbol } }
      }
    }
  }
}"""
rm = requests.post("https://blue-api.morpho.org/graphql", json={"query": q}, timeout=25)
print("Morpho HTTP:", rm.status_code)
if rm.status_code == 200:
    md = rm.json()
    with open(f"{OUT}/morpho_markets.json", "w") as f: json.dump(md, f)
    if "errors" in md: print("  Errors:", str(md["errors"])[:300])
    items = ((md.get("data") or {}).get("markets") or {}).get("items") or []
    def is_stbl(s):
        su = (s or "").upper()
        return any(k in su for k in ["USD", "DAI", "GHO", "EURC", "EURE", "USR", "PYUSD", "LUSD"])
    sm = [m for m in items if m.get("collateralAsset") and is_stbl(m["loanAsset"]["symbol"]) and is_stbl(m["collateralAsset"]["symbol"]) and (m["state"].get("supplyAssetsUsd") or 0) >= 500_000]
    sm.sort(key=lambda m: -(m["state"].get("supplyAssetsUsd") or 0))
    print(f"  Stable-to-stable Morpho markets (>=$500k): {len(sm)} (of {len(items)} total)")
    for m in sm[:30]:
        st = m["state"]
        ch = m["morphoBlue"]["chain"]["network"]
        lltv = float(m["lltv"]) / 1e18 * 100
        rew_s = sum((r.get("supplyApr") or 0) for r in (st.get("rewards") or [])) * 100
        rew_b = sum((r.get("borrowApr") or 0) for r in (st.get("rewards") or [])) * 100
        sup = (st["supplyAssetsUsd"] or 0)/1e6
        bor_usd = (st["borrowAssetsUsd"] or 0)/1e6
        util = (st["utilization"] or 0)*100
        sa = (st["supplyApy"] or 0)*100
        ba = (st["borrowApy"] or 0)*100
        print(f"    {ch:9s} | {m['collateralAsset']['symbol']:13s}/{m['loanAsset']['symbol']:7s} | LLTV={lltv:4.1f}% | Sup=${sup:6.2f}M | Bor=${bor_usd:6.2f}M | U={util:5.1f}% | S={sa:5.2f}% (+{rew_s:4.2f}%) | B={ba:5.2f}% (-{rew_b:4.2f}%)")
else:
    print("  Body:", rm.text[:300])

print("\n=== 4. GMX GLV INFO ===")
with open(f"{OUT}/gmx_glvs_info.json") as f:
    glv = json.load(f)
print("GMX GLV keys:", list(glv.keys()) if isinstance(glv, dict) else len(glv))
glv_list = glv.get("glvs", glv) if isinstance(glv, dict) else glv
if isinstance(glv_list, list):
    for g in glv_list[:10]:
        print("  GLV:", g.get("name"), "addr=", g.get("glvTokenAddress"), "long=", g.get("longToken"), "short=", g.get("shortToken"), "keys=", list(g.keys())[:10])
elif isinstance(glv_list, dict):
    for k in list(glv_list.keys())[:10]:
        v = glv_list[k]
        print("  GLV:", k, str(v)[:180])

print("\n=== 5. EULER / FLUID / AAVE BORROW RATES FROM DEFILLAMA ===")
with open(f"{OUT}/llama_pools.json") as f:
    pools = json.load(f)
b_pools = [p for p in pools if p.get("chain") in {"Arbitrum","Base","Hyperliquid L1"} and (p.get("tvlUsd") or 0)>=500_000 and p.get("stablecoin") is True and p.get("apyBaseBorrow") is not None and any(x in p.get("project","").lower() for x in ["aave-v3","euler","fluid","morpho","hyperlend"])]
b_pools.sort(key=lambda x: -(x.get("tvlUsd") or 0))
for p in b_pools[:25]:
    print(f"  {p['project']:16s} | {p['chain']:14s} | {p['symbol']:10s} | TVL=${p['tvlUsd']/1e6:6.2f}M | Sup={p.get('apy') or 0:5.2f}% | Bor={p.get('apyBaseBorrow') or 0:5.2f}% | BorRew={p.get('apyRewardBorrow') or 0:4.2f}% | meta={p.get('poolMeta') or ''}")