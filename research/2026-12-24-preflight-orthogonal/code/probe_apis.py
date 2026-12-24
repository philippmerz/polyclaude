#!/usr/bin/env python3
import json, time, datetime as dt
import requests

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

now_utc = dt.datetime.now(dt.timezone.utc)
print(f"=== LIVE SNAPSHOT: {now_utc.isoformat()} (UTC) ===")

# 1. Hyperliquid HLP benchmark + main perp metaAndAssetCtxs + perpDexs
def hl_post(payload):
    r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
    r.raise_for_status()
    return r.json()

try:
    hlp = hl_post({"type": "vaultDetails", "vaultAddress": "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"})
    print("\n--- HL HLP VAULT ---")
    print("Name:", hlp.get("name"), "APR:", hlp.get("apr"), "maxDist:", hlp.get("maxDistributable"))
    pf = hlp.get("portfolio", [])
    for item in pf:
        if item[0] in ("month", "allTime", "week"):
            d = item[1]
            print(f"  {item[0]}: vlm={d.get('vlm')} pnl_last={d.get('pnlHistory', [[0,0]])[-1]} av_last={d.get('accountValueHistory', [[0,0]])[-1]}")
except Exception as e:
    print("HLP ERR:", e)

try:
    dexs = hl_post({"type": "perpDexs"})
    print("\n--- HL PERP DEXS (HIP-3) ---")
    print("Count:", len(dexs))
    for i, d in enumerate(dexs):
        if d is None:
            print(f"  [{i}] None (main DEX)")
        else:
            print(f"  [{i}] name={d.get('name')} fullName={d.get('fullName')} deployer={d.get('deployer')} feeScale={d.get('feeScale')} oracleUpdater={d.get('oracleUpdater')} nAssets={len(d.get('assetToStreamingOiCap', []))}")
            if i <= 3:
                print("     keys:", list(d.keys()))
except Exception as e:
    print("perpDexs ERR:", e)

# 2. Lighter API probe
try:
    r = S.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails", timeout=15)
    print("\n--- LIGHTER orderBookDetails ---", r.status_code)
    if r.ok:
        data = r.json()
        print("Keys:", list(data.keys()))
        obs = data.get("order_book_details", [])
        print("Count:", len(obs))
        if obs:
            print("Sample keys:", list(obs[0].keys()))
            print("Sample BTC:", json.dumps({k: obs[0][k] for k in list(obs[0].keys())[:15]})[:300])
            top = sorted(obs, key=lambda x: float(x.get("daily_quote_token_volume") or 0), reverse=True)[:10]
            for x in top:
                print(f"  {x.get('symbol'):10s} id={x.get('market_id')} vol24h=${float(x.get('daily_quote_token_volume') or 0):>12,.0f} oi={x.get('open_interest')} minBase={x.get('min_base_amount')} minQuote={x.get('min_quote_amount')} makerFee={x.get('maker_fee')} takerFee={x.get('taker_fee')}")
except Exception as e:
    print("Lighter ERR:", e)

# 3. Paradex API probe
try:
    r = S.get("https://api.prod.paradex.trade/v1/markets", timeout=15)
    print("\n--- PARADEX /v1/markets ---", r.status_code)
    if r.ok:
        ms = r.json().get("results", [])
        perps = [m for m in ms if m.get("asset_kind") == "PERP"]
        print(f"Total={len(ms)}, PERP={len(perps)}")
        if perps:
            print("Sample:", {k: perps[0].get(k) for k in ["symbol", "order_size_increment", "price_tick_size", "min_notional", "fee_config", "funding_period_hours", "position_limit", "max_order_size"]})
except Exception as e:
    print("Paradex ERR:", e)

# 4. Boros API probe
for url in [
    "https://api-boros.pendle.finance/core/v1/markets?limit=100",
    "https://api-boros.pendle.finance/apis/v1/markets?limit=100",
    "https://api-boros.pendle.finance/core/v2/markets?limit=100",
    "https://api-boros.pendle.finance/apis/core/v1/markets?limit=100",
]:
    try:
        r = S.get(url, timeout=10)
        print(f"\nBOROS {url} -> {r.status_code} len={len(r.text)} head={r.text[:220]}")
        if r.ok and len(r.text) > 50:
            break
    except Exception as e:
        print(f"BOROS {url} ERR: {e}")

# 5. Also check DefiLlama / CoinGecko / DexScreener? Let's test Boros openapi json
for url in ["https://api-boros.pendle.finance/apis/docs-json", "https://api-boros.pendle.finance/apis/openapi.json"]:
    try:
        r = S.get(url, timeout=10)
        print(f"BOROS OAS {url} -> {r.status_code} len={len(r.text)}")
        if r.ok:
            oas = r.json()
            paths = [p for p in oas.get("paths", {}).keys() if "market" in p.lower() or "order" in p.lower() or "fund" in p.lower()]
            print("Paths:", paths[:25])
            break
    except Exception as e:
        print(f"OAS err: {e}")
