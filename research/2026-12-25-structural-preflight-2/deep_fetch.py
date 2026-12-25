#!/usr/bin/env python3
import json, requests, os

OUT = "/tmp/preflight2"

print("=== 1. MORPHO GRAPHQL DEBUG & FIXED QUERY ===")
# Morpho blue-api schema uses `chainId` in MarketFilters and `supplyApy` etc.
q = """{
  markets(first: 100, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: [42161, 8453, 999] }) {
    items {
      uniqueKey
      lltv
      morphoBlue { chain { id network } }
      loanAsset { symbol address decimals priceUsd }
      collateralAsset { symbol address decimals priceUsd }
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
print("Morpho v2 HTTP:", rm.status_code)
if rm.status_code != 200:
    print("  Body:", rm.text[:500])
else:
    md = rm.json()
    with open(f"{OUT}/morpho_markets.json", "w") as f:
        json.dump(md, f)
    if "errors" in md: print("  Errors:", str(md["errors"])[:400])
    items = ((md.get("data") or {}).get("markets") or {}).get("items") or []
    print(f"  Items: {len(items)}")
    def is_stbl(s):
        su = (s or "").upper()
        return any(k in su for k in ["USD", "DAI", "GHO", "EURC", "EURE", "USR", "PYUSD", "LUSD"])
    sm = [m for m in items if m.get("collateralAsset") and is_stbl(m["loanAsset"]["symbol"]) and is_stbl(m["collateralAsset"]["symbol"]) and (m["state"].get("supplyAssetsUsd") or 0) >= 500_000]
    sm.sort(key=lambda m: -(m["state"].get("supplyAssetsUsd") or 0))
    print(f"  Stable-to-stable Morpho markets (>=$500k): {len(sm)}")
    for m in sm[:30]:
        st = m["state"]
        ch = m["morphoBlue"]["chain"]["network"]
        lltv = float(m["lltv"]) / 1e18 * 100
        rew_s = sum((r.get("supplyApr") or 0) for r in (st.get("rewards") or [])) * 100
        rew_b = sum((r.get("borrowApr") or 0) for r in (st.get("rewards") or [])) * 100
        sup = (st["supplyAssetsUsd"] or 0)/1e6
        util = (st["utilization"] or 0)*100
        sa = (st["supplyApy"] or 0)*100
        ba = (st["borrowApy"] or 0)*100
        print(f"    {ch:10s} | {m['collateralAsset']['symbol']:13s}/{m['loanAsset']['symbol']:7s} | LLTV={lltv:4.1f}% | Sup=${sup:6.2f}M | Util={util:5.1f}% | S={sa:5.2f}% (+{rew_s:4.2f}%) | B={ba:5.2f}% (-{rew_b:4.2f}%)")

print("\n=== 2. DEFILLAMA YIELD CHARTS (HLP, LIGHTER LLP, JLP check) ===")
for label, pid in [("HLP", "c676790b-ba37-5aa8-9ccf-d9a533daafdc"), ("Lighter_LLP", "f85895d2-e409-53e9-8079-c1cb303762f4")]:
    rc = requests.get(f"https://yields.llama.fi/chart/{pid}", timeout=25)
    if rc.status_code == 200:
        pts = rc.json().get("data", [])
        with open(f"{OUT}/chart_{label}.json", "w") as f:
            json.dump(pts, f)
        pts_2026 = [p for p in pts if p.get("timestamp", "").startswith("2026")]
        apys = [p["apy"] for p in pts_2026 if p.get("apy") is not None]
        tvls = [p["tvlUsd"] for p in pts_2026 if p.get("tvlUsd") is not None]
        print(f"  {label}: total={len(pts)}, 2026={len(pts_2026)}, mean26={sum(apys)/len(apys):.2f}%, med26={sorted(apys)[len(apys)//2]:.2f}%, min={min(apys):.2f}%, max={max(apys):.2f}%, tvl_last=${tvls[-1]/1e6:.2f}M, first={pts_2026[0]['timestamp'][:10]}, last={pts_2026[-1]['timestamp'][:10]}")
    else:
        print(f"  {label}: HTTP {rc.status_code}")

print("\n=== 3. DEFILLAMA ALL POOLS MATCHING JLP / GMX / OSTIUM / DRIFT / LIMINAL ===")
with open(f"{OUT}/llama_pools.json") as f:
    pools = json.load(f)
for kw in ["jlp", "glv", "gmx", "ostium", "olp", "llp", "dlp", "drift", "liminal", "growihf"]:
    ms = [p for p in pools if kw in p.get("project","").lower() or (kw in ["jlp","glv","olp","llp","dlp"] and p.get("symbol","").upper()==kw.upper())]
    ms.sort(key=lambda x: -(x.get("tvlUsd") or 0))
    print(f"  [{kw}] {len(ms)} pools:")
    for p in ms[:8]:
        print(f"    {p['project']:20s} | {p['chain']:14s} | {p['symbol']:18s} | TVL=${p['tvlUsd']/1e6:7.2f}M | APY={p.get('apy') or 0:6.2f}% | b={p.get('apyBase') or 0:5.2f}% | r={p.get('apyReward') or 0:5.2f}% | 30d={p.get('apyMean30d') or 0:5.2f}% | id={p['pool'][:12]}")

print("\n=== 4. GMX v2 API CHECK (Arbitrum) ===")
for url in ["https://arbitrum-api.gmxinfra.io/glvs/info", "https://arbitrum-api.gmxinfra.io/markets/info", "https://arbitrum-api.gmxinfra.io/tokens", "https://arbitrum-api.gmxinfra.io/apy/markets"]:
    try:
        rg = requests.get(url, timeout=15)
        print(f"  GMX {url.split('/')[-2:] if 'info' in url else url}: HTTP {rg.status_code}, len={len(rg.text)}")
        if rg.status_code == 200:
            with open(f"{OUT}/gmx_{url.split('/')[-2]}_{url.split('/')[-1]}.json", "w") as f:
                f.write(rg.text)
    except Exception as e:
        print(f"  GMX err {url}: {e}")

print("\n=== 5. OPENJUP / JUPITER API CHECK ===")
for url in ["https://openjup.com/api/apr", "https://perps-api.jup.ag/v1/pool-info", "https://api.jup.ag/perps/v1/pool-info", "https://datapi.jup.ag/v1/perps/pool-info"]:
    try:
        rj = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        print(f"  JUP {url}: HTTP {rj.status_code}, len={len(rj.text)}, sample={rj.text[:140]!r}")
    except Exception as e:
        print(f"  JUP err {url}: {e}")

print("\n=== 6. LIGHTER API / VAULTS CHECK ===")
for url in ["https://mainnet.zklighter.elliot.ai/api/v1/publicPoolsMetadata?index=281474976710656&limit=10", "https://mainnet.zklighter.elliot.ai/api/v1/account?by=index&value=281474976710656", "https://www.lighterpulse.xyz/api/llp"]:
    try:
        rl = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        print(f"  LT {url[:65]}: HTTP {rl.status_code}, len={len(rl.text)}, sample={rl.text[:180]!r}")
    except Exception as e:
        print(f"  LT err {url}: {e}")