#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

def llama_chart(coin_id, span=720, period="1d"):
    start = int(time.time()) - span*86400
    r = S.get(f"https://coins.llama.fi/chart/{coin_id}", params={"start": start, "span": span, "period": period}, timeout=25)
    if not r.ok:
        return None
    pts = r.json().get("coins", {}).get(coin_id, {}).get("prices", [])
    return {dt.datetime.fromtimestamp(p["timestamp"], dt.timezone.utc).strftime("%Y-%m-%d"): p["price"] for p in pts}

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
    "crvUSD": "ethereum:0xf939E0A03FB07F59A73314E73794Be0E57ac1b4E",
    "DAI": "ethereum:0x6B175474E89094C44Da98b954EedeAC495271d0F",
}
series = {}
for k, cid in tokens.items():
    try:
        series[k] = llama_chart(cid, 720, "1d")
    except Exception:
        series[k] = None
    print(f"  loaded {k:8s}: {len(series[k]) if series[k] else 0} pts")
    time.sleep(0.15)

def check_ratio(name, num_k, den_k=None):
    sn = series.get(num_k)
    if not sn: return
    if den_k is None:
        dates = sorted(sn.keys())
        vals = np.array([sn[d] for d in dates])
        disc_bps = (1.0 - vals) * 1e4
        ref_desc = "vs $1.00"
    else:
        sd = series.get(den_k)
        if not sd: return
        dates = sorted(set(sn.keys()) & set(sd.keys()))
        vals = np.array([sn[d]/sd[d] for d in dates])
        if num_k == "stETH":
            disc_bps = (1.0 - vals) * 1e4
            ref_desc = "vs 1.00"
        else:
            ref = np.array([np.median(vals[max(0,i-14):i]) if i >= 5 else vals[i] for i in range(len(vals))])
            disc_bps = (ref - vals) / ref * 1e4
            ref_desc = "vs 14d causal med"
    print(f"  {name:14s} ({ref_desc}, {len(dates)}d): >30bps={(disc_bps>30).sum():3d}d >50bps={(disc_bps>50).sum():3d}d >100bps={(disc_bps>100).sum():3d}d | max={disc_bps.max():6.1f}bps ({dates[int(np.argmax(disc_bps))]})")
    top_idx = np.argsort(-disc_bps)[:5]
    top_ev = [(dates[i], round(float(disc_bps[i]), 1)) for i in top_idx if disc_bps[i] > 30]
    if top_ev:
        print(f"     worst days: {top_ev}")

print("\n=== DEFILLAMA DAILY ON-CHAIN RATIO CHECK (~2025-01 to 2026-12) ===")
check_ratio("stETH/ETH", "stETH", "ETH")
check_ratio("wstETH/ETH", "wstETH", "ETH")
check_ratio("rETH/ETH", "rETH", "ETH")
check_ratio("jitoSOL/SOL", "jitoSOL", "SOL")
check_ratio("mSOL/SOL", "mSOL", "SOL")
check_ratio("USDe/USD", "USDe", None)
check_ratio("sUSDe/USDe", "sUSDe", "USDe")
check_ratio("USDC/USD", "USDC", None)
check_ratio("USDT/USD", "USDT", None)
check_ratio("crvUSD/USD", "crvUSD", None)
check_ratio("DAI/USD", "DAI", None)

print("\n=== BINANCE USDEUSDT EXACT >50 BPS WICK HOURS ===")
end_ms = int(time.time()*1000)
rows = []
cur = end_ms - 365*86400*1000
while cur < end_ms:
    r = S.get("https://api.binance.com/api/v3/klines", params={"symbol":"USDEUSDT","interval":"1h","startTime":cur,"endTime":end_ms,"limit":1000}, timeout=15)
    b = r.json()
    if not b: break
    rows.extend(b); cur = b[-1][0]+1
    if len(b)<1000: break
for x in rows:
    low = float(x[3])
    if low < 0.995:
        ts_s = dt.datetime.fromtimestamp(x[0]/1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
        vol_u = float(x[7])
        print(f"  {ts_s} UTC: o={x[1]} h={x[2]} l={x[3]} c={x[4]} vol=${vol_u:,.0f}")
