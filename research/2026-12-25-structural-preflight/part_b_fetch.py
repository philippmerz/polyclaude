#!/usr/bin/env python3
"""Parse DeFiLlama pools + live Pendle v2 markets (Arbitrum 42161, Base 8453, HyperEVM 999)."""
import json, datetime, urllib.request

# 1. DeFiLlama pools
d = json.load(open("/tmp/llama_pools.json"))["data"]
print(f"Total DeFiLlama pools: {len(d)}")
def show(label, filt, limit=15):
    rows = [p for p in d if filt(p)]
    rows.sort(key=lambda x: -(x.get("tvlUsd") or 0))
    print(f"\n=== {label} (matched={len(rows)}) ===")
    for p in rows[:limit]:
        tvl = (p.get("tvlUsd") or 0) / 1e6
        apy = p.get("apy") or 0
        base = p.get("apyBase") or 0
        rew = p.get("apyReward") or 0
        m30 = p.get("apyMean30d") or 0
        print(f"  {p.get('chain',''):12s} | {p.get('project',''):20s} | {p.get('symbol',''):18s} | TVL=${tvl:8.1f}M | APY={apy:6.2f}% (base={base:5.2f}%, rew={rew:5.2f}%) | 30d={m30:6.2f}% | pool={p.get('pool','')[:12]}")

show("Aave v3 USDC (Base/Arb/Eth/HL)", lambda p: p.get("project")=="aave-v3" and (p.get("symbol") or "").upper()=="USDC" and p.get("chain") in ("Base","Arbitrum","Ethereum","Hyperliquid"))
show("Ethena sUSDe / USDe", lambda p: "ethena" in (p.get("project") or "").lower() and "USD" in (p.get("symbol") or "").upper(), 10)
show("Morpho / Euler / Fluid USDC (TVL >= $5M)", lambda p: p.get("project") in ("morpho-blue","morpho-v1","euler-v2","fluid-lending","fluid") and "USDC" in (p.get("symbol") or "").upper() and p.get("exposure")=="single" and (p.get("tvlUsd") or 0) >= 5e6, 25)
show("Hyperliquid / HyperEVM Lending USDC/USD*", lambda p: p.get("chain") in ("Hyperliquid","HyperEVM") and "USD" in (p.get("symbol") or "").upper(), 20)
show("Top Stablecoin Single-Sided Pools (TVL >= $50M)", lambda p: p.get("stablecoin") is True and p.get("exposure")=="single" and (p.get("tvlUsd") or 0) >= 50e6 and p.get("chain") in ("Ethereum","Arbitrum","Base","Hyperliquid","HyperEVM"), 25)

# 2. Pendle v2 live markets
print("\n\n=== PENDLE V2 LIVE MARKETS ===")
now = datetime.datetime.now(datetime.timezone.utc)
usd_kw = ("USD", "DAI", "FRAX", "GHO", "LUSD", "PYUSD", "SUSDE", "USDE", "USDS", "CRVUSD", "RLP", "DEUSD", "USR", "AUSD", "THBILL", "BUIDL", "SYRUP")
for cid, cname in [(42161, "Arbitrum"), (8453, "Base"), (999, "HyperEVM")]:
    url = f"https://api-v2.pendle.finance/core/v1/{cid}/markets/active"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        mkts = data.get("markets", data if isinstance(data, list) else [])
    except Exception as e:
        print(f"  [{cname} ({cid})] active endpoint error: {e}")
        mkts = []
    # Also fetch /markets paginated?
    print(f"\n--- {cname} (chain {cid}): total active markets = {len(mkts)} ---")
    if mkts:
        print("  sample keys:", list(mkts[0].keys())[:25])
    # Filter USD-like
    rows = []
    for m in mkts:
        name = m.get("name") or (m.get("proName") or "")
        sym = m.get("symbol") or ""
        # check details or direct fields
        det = m.get("details") or {}
        u_apy = det.get("underlyingApy") or m.get("underlyingApy") or 0
        imp = det.get("impliedApy") or m.get("impliedApy") or 0
        liq = det.get("liquidity") or m.get("liquidity") or 0
        if isinstance(liq, dict): liq = liq.get("usd", 0)
        tot_tvl = det.get("totalTvl") or m.get("totalTvl") or 0
        if isinstance(tot_tvl, dict): tot_tvl = tot_tvl.get("usd", 0)
        exp = m.get("expiry") or ""
        days = None
        if exp:
            try:
                edt = datetime.datetime.fromisoformat(exp.replace("Z", "+00:00"))
                days = (edt - now).total_seconds() / 86400.0
            except: pass
        # also get ptDiscount / feeRate / swapFeeApy
        pt_disc = det.get("ptDiscount") or m.get("ptDiscount")
        fee_apy = det.get("swapFeeApy") or m.get("swapFeeApy") or 0
        txt = (name + " " + sym).upper()
        is_usd = any(k in txt for k in usd_kw)
        # exclude obvious ETH/BTC/SOL/HYPE markets even if paired?
        if is_usd:
            rows.append((imp*100, u_apy*100, days, liq, tot_tvl, name, m.get("address",""), exp[:10], det.get("feeRate") or m.get("feeRate")))
    rows.sort(key=lambda x: -x[0])
    print(f"  USD-keyword active markets: {len(rows)}")
    for r in rows[:30]:
        imp, uapy, days, liq, tvl, name, addr, exp, fr = r
        dstr = f"{days:5.1f}d" if days is not None else "  ?  "
        print(f"  {name:24s} | exp={exp} ({dstr}) | impAPY={imp:6.2f}% | undAPY={uapy:5.2f}% | liq=${(liq or 0)/1e6:6.2f}M | tvl=${(tvl or 0)/1e6:6.2f}M | feeRate={fr} | {addr[:10]}")
