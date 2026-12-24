#!/usr/bin/env python3
import json, time, datetime as dt
import concurrent.futures as cf
import requests, numpy as np

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

# 1. Paradex /interactive orderbooks + real summary fields
pd_meta = {x["base_currency"]: x for x in S.get("https://api.prod.paradex.trade/v1/markets", timeout=15).json()["results"] if x.get("asset_kind") == "PERP"}
pd_sum_raw = S.get("https://api.prod.paradex.trade/v1/markets/summary?market=ALL", timeout=15).json()["results"]
pd_sum = {x["symbol"]: x for x in pd_sum_raw}
print("Paradex BTC summary sample:", json.dumps(pd_sum.get("BTC-USD-PERP"), indent=2))

def calc_slip(bids, asks, sizes=(100, 500)):
    if not bids or not asks: return None
    bb, ba = bids[0][0], asks[0][0]
    if bb <= 0 or ba <= 0 or ba < bb: return None
    mid = 0.5*(bb+ba)
    res = {"top_bps": (ba-bb)/mid*1e4, "mid": mid, "bb_usd": bb*bids[0][1], "ba_usd": ba*asks[0][1]}
    for sz in sizes:
        bv = sv = None
        for is_b, side in [(True, asks), (False, bids)]:
            rem, ntl, qty = sz, 0.0, 0.0
            for px, q in side:
                tk = min(rem, px*q)
                ntl += tk; qty += tk/px; rem -= tk
                if rem <= 1e-6: break
            if rem <= 1e-3:
                if is_b: bv = ntl/qty
                else: sv = ntl/qty
        res[f"rt_{sz}"] = (bv-sv)/mid*1e4 if (bv and sv) else None
    return res

print("\n=== PARADEX /interactive ORDERBOOK (RETAIL TIER: 0/0 fee, 300ms submit + 300ms cancel bump) ===")
syms = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR", "LTC", "ADA", "TAO", "NVDA", "TSLA", "XAU"]
print(f"{'SYM':6s} {'vol24h$':>12s} {'oi$':>12s} {'fund%':>7s} {'int_top':>8s} {'int_$100':>8s} {'int_$500':>8s} {'pro_top':>8s}")
for sym in syms:
    if sym not in pd_meta: continue
    psym = pd_meta[sym]["symbol"]
    ps = pd_sum.get(psym, {})
    try:
        d_int = S.get(f"https://api.prod.paradex.trade/v1/orderbook/{psym}/interactive?depth=30", timeout=10).json()
        d_pro = S.get(f"https://api.prod.paradex.trade/v1/orderbook/{psym}?depth=10", timeout=10).json()
        b_i = sorted([(float(x[0]), float(x[1])) for x in d_int.get("bids", [])], key=lambda t: -t[0])
        a_i = sorted([(float(x[0]), float(x[1])) for x in d_int.get("asks", [])], key=lambda t: t[0])
        b_p = sorted([(float(x[0]), float(x[1])) for x in d_pro.get("bids", [])], key=lambda t: -t[0])
        a_p = sorted([(float(x[0]), float(x[1])) for x in d_pro.get("asks", [])], key=lambda t: t[0])
        si = calc_slip(b_i, a_i)
        sp = calc_slip(b_p, a_p)
        vol = float(ps.get("volume_24h") or 0)
        oi = float(ps.get("open_interest") or 0) * (si["mid"] if si else 0)
        fr = float(ps.get("funding_rate") or 0) * 100
        it = f"{si['top_bps']:.2f}" if si else "—"
        i100 = f"{si['rt_100']:.2f}" if (si and si.get('rt_100') is not None) else "—"
        i500 = f"{si['rt_500']:.2f}" if (si and si.get('rt_500') is not None) else "—"
        pt = f"{sp['top_bps']:.2f}" if sp else "—"
        print(f"{sym:6s} ${vol:>11,.0f} ${oi:>11,.0f} {fr:>6.4f}% {it:>8s} {i100:>8s} {i500:>8s} {pt:>8s}")
    except Exception as e:
        print(sym, "ERR:", e)

# Check Paradex top 10 by volume_24h
top_pd = sorted([x for x in pd_sum_raw if x.get("symbol","").endswith("-PERP")], key=lambda x: -float(x.get("volume_24h") or 0))[:10]
print("\nTop 10 Paradex perps by volume_24h:")
for x in top_pd:
    print(f"  {x['symbol']:18s} vol24h=${float(x.get('volume_24h') or 0):>13,.0f} oi_base={x.get('open_interest')}")

# 2. Simultaneous HL vs Lighter vs Binance mid-price check (using ThreadPoolExecutor)
lt_meta = {x["symbol"]: x for x in S.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails", timeout=15).json()["order_book_details"] if x.get("market_type") == "perp" and x.get("status") == "active"}

def fetch_hl_mid(coin):
    r = requests.post("https://api.hyperliquid.xyz/info", json={"type": "l2Book", "coin": coin}, timeout=10).json()
    return 0.5*(float(r["levels"][0][0]["px"]) + float(r["levels"][1][0]["px"]))

def fetch_lt_mid(mid):
    r = requests.get(f"https://mainnet.zklighter.elliot.ai/api/v1/orderBookOrders?market_id={mid}&limit=5", timeout=10).json()
    b = max(float(x["price"]) for x in r["bids"])
    a = min(float(x["price"]) for x in r["asks"])
    return 0.5*(b+a), (a-b)/(0.5*(b+a))*1e4

def fetch_bn_mid(sym):
    r = requests.get(f"https://fapi.binance.com/fapi/v1/ticker/bookTicker?symbol={sym}USDT", timeout=10).json()
    return 0.5*(float(r["bidPrice"]) + float(r["askPrice"]))

print("\n=== SIMULTANEOUS MID-PRICE BASIS CHECK (HL vs Lighter vs Binance Futures) ===")
print(f"{'SYM':6s} {'HL_mid':>10s} {'LT_mid':>10s} {'BN_mid':>10s} {'LT-HL bps':>10s} {'LT-BN bps':>10s} {'HL-BN bps':>10s} {'LT_spr':>7s}")
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for sym in ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR", "ARB"]:
        if sym not in lt_meta: continue
        fh = ex.submit(fetch_hl_mid, sym)
        fl = ex.submit(fetch_lt_mid, lt_meta[sym]["market_id"])
        fb = ex.submit(fetch_bn_mid, sym) if sym != "HYPE" else None
        try:
            hm = fh.result(); lm, lspr = fl.result()
            bm = None
            if fb:
                try: bm = fb.result()
                except: bm = None
            l_h = (lm - hm)/hm*1e4
            l_b = f"{(lm-bm)/bm*1e4:>10.2f}" if bm else f"{'—':>10s}"
            h_b = f"{(hm-bm)/bm*1e4:>10.2f}" if bm else f"{'—':>10s}"
            bm_s = f"{bm:>10.4f}" if bm else f"{'—':>10s}"
            print(f"{sym:6s} {hm:>10.4f} {lm:>10.4f} {bm_s} {l_h:>10.2f} {l_b} {h_b} {lspr:>7.2f}")
        except Exception as e:
            print(sym, "ERR:", e)

# 3. Check Lighter candlesticks endpoint & sample 300ms-scale volatility on BTC/ETH/SOL
for url in [
    "https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id=1&resolution=1m&start_timestamp=" + str(int((time.time()-3600)*1000)) + "&end_timestamp=" + str(int(time.time()*1000)) + "&count_back=60",
    "https://mainnet.zklighter.elliot.ai/api/v1/candlesticks?market_id=1&resolution=1m&start_timestamp=" + str(int((time.time()-3600)*1000)) + "&end_timestamp=" + str(int(time.time()*1000)) + "&count_back=60",
]:
    r = S.get(url, timeout=10)
    print(f"\nLighter candles probe {url.split('?')[0]}: {r.status_code} {r.text[:250]}")

# Also measure Lighter BTC/SOL/AAVE mid changes over 20 polls ~0.4s apart
print("\n=== LIGHTER 350-500ms MID DRIFT (LIVE SAMPLE, 15 ticks each) ===")
for sym in ["BTC", "ETH", "SOL", "NVDA"]:
    mid_id = lt_meta[sym]["market_id"]
    mids = []
    ts_list = []
    for _ in range(15):
        t0 = time.time()
        lm, lspr = fetch_lt_mid(mid_id)
        mids.append(lm); ts_list.append(t0)
        time.sleep(0.35)
    rets_bps = np.abs(np.diff(mids)) / np.array(mids[:-1]) * 1e4
    dts = np.diff(ts_list) * 1000
    print(f"  {sym:5s}: median_dt={np.median(dts):.0f}ms | mean|dMid|={np.mean(rets_bps):.3f}bps | max|dMid|={np.max(rets_bps):.3f}bps | p90={np.percentile(rets_bps,90):.3f}bps")
