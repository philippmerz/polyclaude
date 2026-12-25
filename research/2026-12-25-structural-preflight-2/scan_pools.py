#!/usr/bin/env python3
import json, requests, os

OUT = "/tmp/preflight2"
with open(f"{OUT}/llama_pools.json") as f:
    pools = json.load(f)

print("=== CANDIDATE 1 & 2: PERP DEX LP POOLS IN DEFILLAMA ===")
matches = [p for p in pools if any(t in p.get("project", "").lower() for t in ["jupiter-perp", "gmx-v2", "hyperliquid-hlp", "lighter", "ostium", "drift"])]
matches.sort(key=lambda x: -(x.get("tvlUsd") or 0))
print(f"Found {len(matches)} matching pools. Top 35 by TVL:")
for p in matches[:35]:
    print(f"  {p['project']:22s} | {p['chain']:10s} | {p['symbol']:20s} | TVL=${p['tvlUsd']/1e6:7.2f}M | APY={p.get('apy') or 0:6.2f}% | base={p.get('apyBase') or 0:5.2f}% | rew={p.get('apyReward') or 0:5.2f}% | 30d={p.get('apyMean30d') or 0:5.2f}% | id={p['pool']}")

print("\n=== CANDIDATE 3: STABLECOIN POOLS (TVL >= $500k) ON ARBITRUM, BASE, HYPEREVM ===")
projs = ["morpho", "euler", "fluid", "aave-v3"]
hyper_chains = sorted({p["chain"] for p in pools if "hyper" in p.get("chain", "").lower()})
print("Hyper-related chains in DeFiLlama:", hyper_chains)
all_chains = {"Arbitrum", "Base"} | set(hyper_chains)

stables = [
    p for p in pools
    if p.get("chain") in all_chains
    and (p.get("tvlUsd") or 0) >= 500_000
    and p.get("stablecoin") is True
    and any(pr in p.get("project", "").lower() for pr in projs)
]
stables.sort(key=lambda x: -(x.get("apy") or 0))
print(f"Found {len(stables)} stablecoin pools (TVL>=$500k, Morpho/Euler/Fluid/Aave). Top 35 by APY:")
for p in stables[:35]:
    print(f"  {p['project']:16s} | {p['chain']:14s} | {p['symbol']:22s} | TVL=${p['tvlUsd']/1e6:6.2f}M | APY={p.get('apy') or 0:5.2f}% | b={p.get('apyBase') or 0:5.2f}% | r={p.get('apyReward') or 0:5.2f}% | 30d={p.get('apyMean30d') or 0:5.2f}% | bor={p.get('apyBaseBorrow') or 0:5.2f}% | meta={p.get('poolMeta') or ''}")

print("\n=== HYPEREVM ALL STABLECOIN POOLS (TVL >= $250k) ===")
he = [p for p in pools if p.get("chain") in hyper_chains and (p.get("tvlUsd") or 0) >= 250_000 and p.get("stablecoin") is True]
he.sort(key=lambda x: -(x.get("apy") or 0))
for p in he[:25]:
    print(f"  {p['project']:18s} | {p['chain']:14s} | {p['symbol']:22s} | TVL=${p['tvlUsd']/1e6:6.2f}M | APY={p.get('apy') or 0:5.2f}% | b={p.get('apyBase') or 0:5.2f}% | r={p.get('apyReward') or 0:5.2f}% | 30d={p.get('apyMean30d') or 0:5.2f}% | meta={p.get('poolMeta') or ''}")

print("\n=== MORPHO GRAPHQL (Arbitrum 42161, Base 8453, HyperEVM 999) ===")
q = """
query($chainIds: [Int!]) {
  markets(first: 150, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: $chainIds }) {
    items {
      uniqueKey
      lltv
      morphoBlue { chain { id network } }
      loanAsset { symbol decimals }
      collateralAsset { symbol decimals }
      state {
        supplyAssetsUsd
        borrowAssetsUsd
        utilization
        supplyApy
        borrowApy
        avgNetSupplyApy
        avgNetBorrowApy
        rewards { supplyApr borrowApr asset { symbol } }
      }
    }
  }
}
"""
try:
    rm = requests.post("https://blue-api.morpho.org/graphql", json={"query": q, "variables": {"chainIds": [42161, 8453, 999]}}, timeout=25)
    print("Morpho HTTP:", rm.status_code)
    if rm.status_code == 200:
        md = rm.json()
        with open(f"{OUT}/morpho_markets.json", "w") as f:
            json.dump(md, f)
        items = (md.get("data") or {}).get("markets", {}).get("items", [])
        print(f"Morpho returned {len(items)} top markets")
        if "errors" in md: print("Morpho errors:", md["errors"][:2])
        def is_stbl(s):
            su = (s or "").upper()
            return any(k in su for k in ["USD", "DAI", "GHO", "EURC", "EURE", "MIM", "FRAX", "USR", "LUSD"])
        sm = [m for m in items if m.get("collateralAsset") and is_stbl(m["loanAsset"]["symbol"]) and is_stbl(m["collateralAsset"]["symbol"]) and (m["state"].get("supplyAssetsUsd") or 0) >= 500_000]
        print(f"Stable-to-stable Morpho markets (>=$500k): {len(sm)}")
        for m in sm[:35]:
            st = m["state"]
            ch = m["morphoBlue"]["chain"]["network"]
            lltv = float(m["lltv"]) / 1e18 * 100
            rew_s = sum((r.get("supplyApr") or 0) for r in (st.get("rewards") or [])) * 100
            rew_b = sum((r.get("borrowApr") or 0) for r in (st.get("rewards") or [])) * 100
            sup = (st["supplyAssetsUsd"] or 0)/1e6
            util = (st["utilization"] or 0)*100
            sa = (st["supplyApy"] or 0)*100
            ba = (st["borrowApy"] or 0)*100
            print(f"  {ch:10s} | {m['collateralAsset']['symbol']:14s}/{m['loanAsset']['symbol']:8s} | LLTV={lltv:4.1f}% | Sup=${sup:6.2f}M | Util={util:5.1f}% | S={sa:5.2f}% (+{rew_s:4.2f}%) | B={ba:5.2f}% (-{rew_b:4.2f}%)")
except Exception as e:
    print("Morpho err:", e)

print("\n=== MERKL v4 OPPORTUNITIES ===")
for cid, cname in [(42161, "Arbitrum"), (8453, "Base"), (999, "HyperEVM")]:
    try:
        rk = requests.get(f"https://api.merkl.xyz/v4/opportunities?chainId={cid}&status=LIVE&items=100", timeout=20)
        print(f"Merkl {cname} ({cid}): HTTP {rk.status_code}")
        if rk.status_code == 200:
            kd = rk.json()
            with open(f"{OUT}/merkl_{cid}.json", "w") as f:
                json.dump(kd, f)
            ops = kd if isinstance(kd, list) else kd.get("opportunities", [])
            good = [o for o in ops if (o.get("tvl") or 0) >= 500_000 and any(k in (o.get("name") or "").upper() for k in ["USD", "DAI", "GHO", "MORPHO", "EULER", "FLUID", "AAVE", "SYRUP", "USDE", "SUSDS"])]
            good.sort(key=lambda x: -(x.get("apr") or 0))
            print(f"  Total={len(ops)}, filtered(>=$500k)={len(good)}")
            for o in good[:15]:
                tvl = (o.get("tvl") or 0)/1e6
                apr = o.get("apr") or 0
                print(f"    {str(o.get('name',''))[:50]:50s} | TVL=${tvl:6.2f}M | APR={apr:6.2f}% | act={o.get('action')}")
    except Exception as e:
        print(f"Merkl {cname} err:", e)