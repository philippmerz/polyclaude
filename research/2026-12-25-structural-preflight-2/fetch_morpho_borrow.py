#!/usr/bin/env python3
import json, requests

OUT = "/tmp/preflight2"

print("=== 1. MORPHO GRAPHQL (FIXED) ===")
q = """{
  markets(first: 200, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: [42161, 8453, 999] }) {
    items {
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
    print(f"  Total Morpho markets: {len(items)}")
    def is_stbl(s):
        su = (s or "").upper()
        return any(k in su for k in ["USD", "DAI", "GHO", "EURC", "EURE", "USR", "PYUSD", "LUSD"])
    sm = [m for m in items if m.get("collateralAsset") and is_stbl(m["loanAsset"]["symbol"]) and is_stbl(m["collateralAsset"]["symbol"]) and (m["state"].get("supplyAssetsUsd") or 0) >= 500_000]
    sm.sort(key=lambda m: -(m["state"].get("supplyAssetsUsd") or 0))
    print(f"  Stable-to-stable (>=$500k): {len(sm)}")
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
        nsa = (st.get("netSupplyApy") or 0)*100
        nba = (st.get("netBorrowApy") or 0)*100
        print(f"    {ch:9s} | {m['collateralAsset']['symbol']:13s}/{m['loanAsset']['symbol']:7s} | LLTV={lltv:4.1f}% | Sup=${sup:6.2f}M | U={util:5.1f}% | S={sa:5.2f}% (net {nsa:5.2f}%, rew+{rew_s:4.2f}%) | B={ba:5.2f}% (net {nba:5.2f}%)")

print("\n=== 2. DEFILLAMA poolsBorrow ENDPOINT (Aave v3, Euler, Fluid, HyperLend) ===")
rb = requests.get("https://yields.llama.fi/poolsBorrow", timeout=45)
print("poolsBorrow HTTP:", rb.status_code)
if rb.status_code == 200:
    bp = rb.json()["data"]
    with open(f"{OUT}/llama_borrow.json", "w") as f: json.dump(bp, f)
    print("  Total borrow pools:", len(bp))
    f_bp = [p for p in bp if p.get("chain") in {"Arbitrum","Base","Hyperliquid L1"} and (p.get("tvlUsd") or 0)>=500_000 and p.get("stablecoin") is True and any(x in p.get("project","").lower() for x in ["aave-v3","euler","fluid","hyperlend","morpho"])]
    f_bp.sort(key=lambda x: -(x.get("tvlUsd") or 0))
    for p in f_bp[:30]:
        print(f"  {p['project']:16s} | {p['chain']:14s} | {p['symbol']:10s} | TVL=${p['tvlUsd']/1e6:6.2f}M | Sup={p.get('apy') or 0:5.2f}% | Bor={p.get('apyBaseBorrow') or 0:5.2f}% | BorRew={p.get('apyRewardBorrow') or 0:4.2f}% | meta={p.get('poolMeta') or ''}")

print("\n=== 3. MORPHO CHAIN 999 (HYPEREVM) CHECK ===")
q999 = """{ markets(first: 50, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: [999] }) { items { lltv loanAsset { symbol } collateralAsset { symbol } state { supplyAssetsUsd utilization supplyApy borrowApy netSupplyApy netBorrowApy rewards { supplyApr borrowApr asset { symbol } } } } } }"""
r999 = requests.post("https://blue-api.morpho.org/graphql", json={"query": q999}, timeout=20)
print("Morpho 999 HTTP:", r999.status_code)
if r999.status_code == 200:
    d999 = r999.json()
    items999 = ((d999.get("data") or {}).get("markets") or {}).get("items") or []
    print(f"  HyperEVM Morpho markets: {len(items999)}")
    if "errors" in d999: print("  errors:", str(d999["errors"])[:200])
    for m in items999[:15]:
        st = m["state"]
        col = (m.get("collateralAsset") or {}).get("symbol", "None")
        print(f"    {col:14s}/{m['loanAsset']['symbol']:7s} | LLTV={float(m['lltv'])/1e18*100:4.1f}% | Sup=${(st['supplyAssetsUsd'] or 0)/1e6:5.2f}M | U={(st['utilization'] or 0)*100:5.1f}% | S={(st['supplyApy'] or 0)*100:5.2f}% | B={(st['borrowApy'] or 0)*100:5.2f}%")

print("\n=== 4. GMX GLV MARKETS & APY ===")
with open(f"{OUT}/gmx_glvs_info.json") as f: glv = json.load(f)
for g in glv.get("glvs", []):
    print("  GLV:", g.get("name"), "addr=", g.get("glvToken"), "keys=", list(g.keys()))
with open(f"{OUT}/gmx_markets_info.json") as f: mkts = json.load(f)
print("  GMX markets count:", len(mkts.get("markets", [])))
usdg_m = [m for m in mkts.get("markets", []) if "USDG" in m.get("name","")]
print(f"  USDG markets ({len(usdg_m)}):", [m.get("name") for m in usdg_m[:10]])