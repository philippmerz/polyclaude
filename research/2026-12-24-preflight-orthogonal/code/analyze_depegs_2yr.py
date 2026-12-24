#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np

S = requests.Session()
def llama_chunk(coin_id, end_ts, span=365):
    r = S.get(f"https://coins.llama.fi/chart/{coin_id}", params={"end": int(end_ts), "span": span, "period": "1d"}, timeout=25)
    if not r.ok:
        # fallback without end
        r = S.get(f"https://coins.llama.fi/chart/{coin_id}", params={"span": min(span, 365), "period": "1d"}, timeout=25)
    if not r.ok:
        return {}
    pts = r.json().get("coins", {}).get(coin_id, {}).get("prices", [])
    return {dt.datetime.fromtimestamp(p["timestamp"], dt.timezone.utc).strftime("%Y-%m-%d"): p["price"] for p in pts}

def llama_2yr(coin_id):
    now = int(time.time())
    d1 = llama_chunk(coin_id, now, 365)
    time.sleep(0.1)
    d2 = llama_chunk(coin_id, now - 365*86400, 365)
    d2.update(d1)
    return d2

tokens = {
    "ETH": "ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
    "wstETH": "ethereum:0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0",
    "rETH": "ethereum:0xae78736Cd615f374D3085123A210448E74Fc6393",
    "stETH": "ethereum:0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84",
    "SOL": "solana:So11111111111111111111111111111111111111112",
    "jitoSOL": "solana:J1toso1uCk3RLmjorhTtrVwY9HJ7X8V9yYac6Y7kGCPn",
    "mSOL": "solana:mSoLzYCxHdYgdzU16g5QSh3i5K3z3KZK7ytfqcJm7So",
    "USDe": "ethereum:0x4c9EDD5852cd905f086C759E8383e09bff1E68B3",
    "sUSDe": "ethereum:0x9D39A5DE30e57443BfF2A8307A4256c8797A3497",
    "USDC": "ethereum:0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
    "USDT": "ethereum:0xdAC17F958D2ee523a2206206994597C13D831ec7",
    "DAI": "ethereum:0x6B175474E89094C44Da98b954EedeAC495271d0F",
    "crvUSD": "ethereum:0xf939E0A03FB07F59A73314E73794Be0E57ac1b4E",
}
series = {}
for k, cid in tokens.items():
    series[k] = llama_2yr(cid)
    time.sleep(0.1)

print("=== DEFILLAMA 2025-2026 DAILY ON-CHAIN RATIO CHECK ===")
for name, nk, dk in [("stETH/ETH","stETH","ETH"), ("wstETH/ETH","wstETH","ETH"), ("rETH/ETH","rETH","ETH"),
                     ("jitoSOL/SOL","jitoSOL","SOL"), ("mSOL/SOL","mSOL","SOL"),
                     ("USDe/USD","USDe",None), ("sUSDe/USDe","sUSDe","USDe"),
                     ("USDC/USD","USDC",None), ("USDT/USD","USDT",None), ("DAI/USD","DAI",None), ("crvUSD/USD","crvUSD",None)]:
    sn = series.get(nk)
    if not sn:
        print(f"  {name:14s}: NO DATA"); continue
    if dk is None:
        dates = sorted(sn.keys()); vals = np.array([sn[d] for d in dates])
        disc = (1.0 - vals) * 1e4; ref = "vs $1.00"
    else:
        sd = series.get(dk)
        dates = sorted(set(sn.keys()) & set(sd.keys()))
        vals = np.array([sn[d]/sd[d] for d in dates])
        if nk == "stETH":
            disc = (1.0 - vals) * 1e4; ref = "vs 1.00"
        else:
            rmed = np.array([np.median(vals[max(0,i-14):i]) if i >= 5 else vals[i] for i in range(len(vals))])
            disc = (rmed - vals) / rmed * 1e4; ref = "vs 14d med"
    print(f"  {name:14s} ({ref:10s}, {len(dates):3d}d {dates[0]}..{dates[-1]}): >30b={(disc>30).sum():3d}d >50b={(disc>50).sum():3d}d >100b={(disc>100).sum():3d}d | max={disc.max():6.1f}b ({dates[int(np.argmax(disc))]})")
    top = np.argsort(-disc)[:5]
    ev = [(dates[i], round(float(disc[i]),1)) for i in top if disc[i] > 40]
    if ev:
        print(f"     worst: {ev}")
