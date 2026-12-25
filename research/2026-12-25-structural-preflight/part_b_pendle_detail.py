#!/usr/bin/env python3
"""Pull detailed Pendle v2 market stats + DeFiLlama remaining categories."""
import json, urllib.request, datetime

now = datetime.datetime.now(datetime.timezone.utc)

# 1. DeFiLlama remaining categories
d = json.load(open("/tmp/llama_pools.json"))["data"]
def show(label, filt, limit=18):
    rows = [p for p in d if filt(p)]
    rows.sort(key=lambda x: -(x.get("tvlUsd") or 0))
    print(f"\n=== {label} (matched={len(rows)}) ===")
    for p in rows[:limit]:
        tvl = (p.get("tvlUsd") or 0) / 1e6
        apy = p.get("apy") or 0
        base = p.get("apyBase") or 0
        rew = p.get("apyReward") or 0
        m30 = p.get("apyMean30d") or 0
        print(f"  {p.get('chain',''):12s} | {p.get('project',''):20s} | {p.get('symbol',''):18s} | TVL=${tvl:8.1f}M | APY={apy:6.2f}% (b={base:5.2f}%, r={rew:5.2f}%) | 30d={m30:6.2f}%")

show("Morpho/Euler/Fluid USDC (TVL>=$10M)", lambda p: p.get("project") in ("morpho-blue","morpho-v1","euler-v2","fluid-lending","fluid") and "USDC" in (p.get("symbol") or "").upper() and p.get("exposure")=="single" and (p.get("tvlUsd") or 0)>=10e6, 15)
show("Top Stablecoin Single-Sided (TVL>=$50M, Eth/Arb/Base/HL)", lambda p: p.get("stablecoin") is True and p.get("exposure")=="single" and (p.get("tvlUsd") or 0)>=50e6 and p.get("chain") in ("Ethereum","Arbitrum","Base","Hyperliquid","HyperEVM"), 20)
show("HyperEVM / Hyperliquid USD pools", lambda p: p.get("chain") in ("Hyperliquid","HyperEVM","Hyperliquid L1") and "USD" in (p.get("symbol") or "").upper(), 15)
show("USDai / sUSDai / reUSD / USD3 / siUSD pools", lambda p: any(k in (p.get("symbol") or "").upper() for k in ("SUSDAI","USDAI","REUSD","USD3","SIUSD","SUSD.INFRA","SUSDFR","APXUSD","APYUSD","STRUSD")), 20)

# 2. Check Pendle v2 /core/v2/{cid}/markets/{addr}/data for key Arbitrum/Base/Eth markets
print("\n=== PENDLE V2 DETAILED /data ENDPOINT ===")
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=15).read().decode())

for cid, cname in [(42161, "Arbitrum"), (8453, "Base")]:
    act = get_json(f"https://api-v2.pendle.finance/core/v1/{cid}/markets/active")["markets"]
    print(f"\n--- {cname} ({cid}) ---")
    for m in act:
        name = m.get("name","")
        if not any(k in name.upper() for k in ("USD", "DAI")): continue
        addr = m["address"]
        try:
            md = get_json(f"https://api-v2.pendle.finance/core/v2/{cid}/markets/{addr}/data")
        except Exception as e:
            print(f"  {name}: error {e}")
            continue
        days = (datetime.datetime.fromisoformat(m["expiry"].replace("Z","+00:00")) - now).total_seconds()/86400
        print(f"  {name:14s} ({days:5.1f}d) | impAPY={md.get('impliedApy',0)*100:6.2f}% | undAPY={md.get('underlyingApy',0)*100:5.2f}% | undIntAPY={md.get('underlyingInterestApy',0)*100:5.2f}% | undRewAPY={md.get('underlyingRewardApy',0)*100:5.2f}% | ptDisc={md.get('ptDiscount',0)*100:5.2f}% | liq=${(md.get('liquidity',{}).get('usd',0) if isinstance(md.get('liquidity'),dict) else md.get('liquidity',0))/1e6:5.2f}M | totTvl=${(md.get('totalTvl',{}).get('usd',0) if isinstance(md.get('totalTvl'),dict) else md.get('totalTvl',0))/1e6:5.2f}M | vol24h=${(md.get('tradingVolume',{}).get('usd',0) if isinstance(md.get('tradingVolume'),dict) else md.get('tradingVolume',0))/1e6:5.2f}M | feeApy={md.get('swapFeeApy',0)*100:.2f}% | addr={addr}")
        # Check underlying asset / details keys if first
        if days < 100 and name in ("sUSDai", "USD3", "reUSD", "sUSD.infra"):
            print(f"    detail keys: totalPt={md.get('totalPt')} totalSy={md.get('totalSy')} ptPriceUsd={(md.get('assetPriceUsd') or 0)} impliedApy={md.get('impliedApy')} maxBoostedApy={md.get('maxBoostedApy')} aggregatedApy={md.get('aggregatedApy')} pendleApy={md.get('pendleApy')}")
            print(f"    exact feeRate={m.get('details',{}).get('feeRate')} expiry={m.get('expiry')} pt={m.get('pt')}")
# Check top 3 Ethereum USD markets too
act_eth = get_json("https://api-v2.pendle.finance/core/v1/1/markets/active")["markets"]
print("\n--- Ethereum (1) sample high-liquidity USD markets ---")
for m in act_eth:
    if m.get("name","") in ("siUSD", "sUSDfr", "reUSD", "USD3", "sUSDx", "strUSD", "apyUSD"):
        addr = m["address"]
        try:
            md = get_json(f"https://api-v2.pendle.finance/core/v2/1/markets/{addr}/data")
            days = (datetime.datetime.fromisoformat(m["expiry"].replace("Z","+00:00")) - now).total_seconds()/86400
            liq = (md.get('liquidity',{}).get('usd',0) if isinstance(md.get('liquidity'),dict) else md.get('liquidity',0))/1e6
            tvl = (md.get('totalTvl',{}).get('usd',0) if isinstance(md.get('totalTvl'),dict) else md.get('totalTvl',0))/1e6
            print(f"  {m['name']:10s} ({days:5.1f}d) | imp={md.get('impliedApy',0)*100:6.2f}% | und={md.get('underlyingApy',0)*100:5.2f}% (int={md.get('underlyingInterestApy',0)*100:5.2f}%, rew={md.get('underlyingRewardApy',0)*100:5.2f}%) | liq=${liq:5.2f}M | tvl=${tvl:6.2f}M | feeRate={m.get('details',{}).get('feeRate'):.5f}")
        except Exception as e:
            print(f"  {m['name']}: {e}")
