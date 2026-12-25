#!/usr/bin/env python3
import json, requests

OUT = "/tmp/preflight2"

print("=== 1. JLP FULL CUSTODIES ===")
jlp = requests.get("https://perps-api.jup.ag/v1/jlp-info", timeout=15).json()
with open(f"{OUT}/jup_jlp_info.json", "w") as f: json.dump(jlp, f)
print(f"AUM: ${float(jlp['aumUsdFormatted']):,.2f} | JLP px: ${jlp['jlpPriceUsdFormatted']} | APR: {jlp['jlpAprPct']}% | APY: {jlp['jlpApyPct']}%")
for c in jlp["custodies"]:
    print(f"  {c['symbol']:6s} | curr={c['currentWeightagePct']:>6s}% | target={c['targetWeightagePct']:>6s}% | AUM=${float(c['aumUsdFormatted'])/1e6:7.2f}M | util={c['utilizationPct']:>6s}% | staked=${float(c.get('totalStakedAmountUsdFormatted',0))/1e6:6.2f}M")

print("\n=== 2. LIGHTER PROTOCOL POOLS + LLP ===")
for u in [
    "https://mainnet.zklighter.elliot.ai/api/v1/publicPoolsMetadata?filter=protocol&limit=20&index=0",
    "https://mainnet.zklighter.elliot.ai/api/v1/publicPoolsMetadata?filter=all&limit=5&index=0",
    "https://mainnet.zklighter.elliot.ai/api/v1/publicPools?filter=protocol&limit=5&index=0",
    "https://mainnet.zklighter.elliot.ai/api/v1/account?by=index&value=281474976710654",
]:
    try:
        rx = requests.get(u, timeout=12)
        if rx.status_code == 200:
            d = rx.json()
            if "public_pools" in d:
                print(f"  {u.split("?")[1][:30]}: {len(d['public_pools'])} pools")
                for p in d["public_pools"][:5]:
                    print(f"    idx={p.get('account_index')} name={p.get('name')} tvl={p.get('total_asset_value')} apy={p.get('annual_percentage_yield')} sharpe={p.get('sharpe_ratio')} fee={p.get('operator_fee')} shares={p.get('total_shares')}")
            elif "accounts" in d:
                a = d["accounts"][0]
                print(f"  account LLP: collateral={a.get('collateral')} total_asset={a.get('total_asset_value')} avail={a.get('available_balance')} pos={len(a.get('positions',[]))}")
            else:
                print(f"  {u[40:70]}: {str(d)[:220]}")
        else:
            print(f"  {u[40:70]}: HTTP {rx.status_code} {rx.text[:100]}")
    except Exception as e:
        print(f"  err: {e}")

print("\n=== 3. MORPHO GRAPHQL (Arbitrum, Base, HyperEVM) ===")
q = """{
  markets(first: 200, orderBy: SupplyAssetsUsd, orderDirection: Desc, where: { chainId_in: [42161, 8453, 999] }) {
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
    print(f"  Total Morpho markets fetched: {len(items)}")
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
        print(f"    {ch:9s} | {m['collateralAsset']['symbol']:13s}/{m['loanAsset']['symbol']:7s} | LLTV={lltv:4.1f}% | Sup=${sup:6.2f}M | U={util:5.1f}% | S={sa:5.2f}% (+{rew_s:4.2f}%) | B={ba:5.2f}% (-{rew_b:4.2f}%)")
else:
    print("  Body:", rm.text[:300])

print("\n=== 4. GMX GLV INFO ===")
with open(f"{OUT}/gmx_glvs_info.json") as f: glv = json.load(f)
if isinstance(glv, dict):
    print("  GLV top keys:", list(glv.keys()))
    for k in list(glv.keys())[:3]:
        v = glv[k]
        if isinstance(v, list):
            for x in v[:10]: print("   ", x.get("name"), x.get("glvToken"), "markets=", len(x.get("markets",[])), "long=", x.get("longToken"), "short=", x.get("shortToken"))
        else:
            print("   ", k, str(v)[:180])

print("\n=== 5. DEFILLAMA BORROW RATES (Aave v3, Euler, Fluid, HyperLend) ===")
with open(f"{OUT}/llama_pools.json") as f: pools = json.load(f)
b_pools = [p for p in pools if p.get("chain") in {"Arbitrum","Base","Hyperliquid L1"} and (p.get("tvlUsd") or 0)>=500_000 and p.get("stablecoin") is True and p.get("apyBaseBorrow") is not None and any(x in p.get("project","").lower() for x in ["aave-v3","euler","fluid","hyperlend"])]
b_pools.sort(key=lambda x: -(x.get("tvlUsd") or 0))
for p in b_pools[:25]:
    print(f"  {p['project']:16s} | {p['chain']:14s} | {p['symbol']:10s} | TVL=${p['tvlUsd']/1e6:6.2f}M | Sup={p.get('apy') or 0:5.2f}% | Bor={p.get('apyBaseBorrow') or 0:5.2f}% | BorRew={p.get('apyRewardBorrow') or 0:4.2f}% | meta={p.get('poolMeta') or ''}")