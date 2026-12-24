#!/usr/bin/env python3
import json, time, datetime as dt
import requests, numpy as np

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

def hl_book(coin):
    r = S.post("https://api.hyperliquid.xyz/info", json={"type": "l2Book", "coin": coin}, timeout=12)
    r.raise_for_status()
    lv = r.json().get("levels", [[], []])
    bids = [(float(x["px"]), float(x["sz"])) for x in lv[0]]
    asks = [(float(x["px"]), float(x["sz"])) for x in lv[1]]
    return bids, asks

def lighter_book(market_id):
    r = S.get(f"https://mainnet.zklighter.elliot.ai/api/v1/orderBookOrders?market_id={market_id}&limit=100", timeout=12)
    r.raise_for_status()
    d = r.json()
    # Lighter returns asks ascending or unsorted? Always sort!
    bids = sorted([(float(x["price"]), float(x["remaining_base_amount"])) for x in d.get("bids", [])], key=lambda t: -t[0])
    asks = sorted([(float(x["price"]), float(x["remaining_base_amount"])) for x in d.get("asks", [])], key=lambda t: t[0])
    return bids, asks

def paradex_book(symbol):
    r = S.get(f"https://api.prod.paradex.trade/v1/orderbook/{symbol}?depth=50", timeout=12)
    r.raise_for_status()
    d = r.json()
    bids = sorted([(float(x[0]), float(x[1])) for x in d.get("bids", [])], key=lambda t: -t[0])
    asks = sorted([(float(x[0]), float(x[1])) for x in d.get("asks", [])], key=lambda t: t[0])
    return bids, asks

def calc_slip(bids, asks, sizes=(50, 100, 500)):
    if not bids or not asks:
        return None
    bb, ba = bids[0][0], asks[0][0]
    if bb <= 0 or ba <= 0 or ba < bb:
        return None
    mid = 0.5 * (bb + ba)
    res = {"bb": bb, "ba": ba, "mid": mid, "top_bps": (ba - bb) / mid * 1e4,
           "top_bid_usd": bids[0][0]*bids[0][1], "top_ask_usd": asks[0][0]*asks[0][1]}
    for sz in sizes:
        b_vwap = s_vwap = None
        for is_buy, side in [(True, asks), (False, bids)]:
            rem, ntl, qty = sz, 0.0, 0.0
            for px, q in side:
                take = min(rem, px * q)
                ntl += take; qty += take / px; rem -= take
                if rem <= 1e-6:
                    break
            if rem <= 1e-3:
                if is_buy: b_vwap = ntl / qty
                else: s_vwap = ntl / qty
        res[f"rt_{sz}"] = (b_vwap - s_vwap) / mid * 1e4 if (b_vwap and s_vwap) else None
    return res

# Load Lighter and Paradex metadata
lt_meta = S.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails", timeout=15).json()["order_book_details"]
lt_map = {x["symbol"]: x for x in lt_meta if x.get("market_type") == "perp" and x.get("status") == "active"}
print(f"Lighter active perps: {len(lt_map)}")

pd_meta = S.get("https://api.prod.paradex.trade/v1/markets", timeout=15).json()["results"]
pd_map = {x["base_currency"]: x for x in pd_meta if x.get("asset_kind") == "PERP"}
pd_sum_raw = S.get("https://api.prod.paradex.trade/v1/markets/summary?market=ALL", timeout=15).json().get("results", [])
pd_sum = {x["symbol"]: x for x in pd_sum_raw}
print(f"Paradex active perps: {len(pd_map)}, summary rows: {len(pd_sum)}")

# Check fee configs across Paradex
fee_configs = {}
for base, m in pd_map.items():
    fc = json.dumps(m.get("fee_config"), sort_keys=True)
    fee_configs[fc] = fee_configs.get(fc, 0) + 1
print("Paradex fee_config distribution:", fee_configs)

# Check Lighter fee fields across all active perps
lt_fees = {}
for sym, m in lt_map.items():
    k = (m.get("maker_fee"), m.get("taker_fee"))
    lt_fees[k] = lt_fees.get(k, 0) + 1
print("Lighter (maker_fee, taker_fee) distribution:", lt_fees)
print("Lighter min_quote_amount set:", set(m.get("min_quote_amount") for m in lt_map.values()))
print("Paradex min_notional set:", set(m.get("min_notional") for m in pd_map.values()))
print("Paradex funding_period_hours set:", set(m.get("funding_period_hours") for m in pd_map.values()))

# Check Lighter funding rates endpoint
fr_lt = S.get("https://mainnet.zklighter.elliot.ai/api/v1/funding-rates", timeout=12)
print("Lighter /funding-rates:", fr_lt.status_code, fr_lt.text[:220])

# Matched symbols comparison
symbols = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR", "LTC", "ADA", "TAO", "ARB", "WIF", "NVDA", "TSLA", "XAU"]
print(f"\n=== LIVE L2 SPREAD COMPARISON (bps RT slippage at $100 / $500; NO fees included) — {dt.datetime.now(dt.timezone.utc).strftime('%H:%M:%S UTC')} ===")
print(f"{'SYM':6s} | {'HL_top':>6s} {'HL_$100':>7s} {'HL_$500':>7s} | {'LT_top':>6s} {'LT_$100':>7s} {'LT_$500':>7s} {'LT_vol$M':>8s} | {'PD_top':>6s} {'PD_$100':>7s} {'PD_$500':>7s} {'PD_vol$M':>8s}")
rows = []
for sym in symbols:
    row = {"sym": sym}
    # HL (use xyz: for NVDA/TSLA/XAU if not main)
    hl_coin = f"xyz:{sym}" if sym in ("NVDA", "TSLA", "XAU") else sym
    try:
        b, a = hl_book(hl_coin)
        s = calc_slip(b, a)
        row["hl"] = s
    except Exception as e:
        row["hl"] = None
    # Lighter
    if sym in lt_map:
        try:
            b, a = lighter_book(lt_map[sym]["market_id"])
            s = calc_slip(b, a)
            row["lt"] = s
            row["lt_vol"] = float(lt_map[sym].get("daily_quote_token_volume") or 0) / 1e6
            row["lt_oi_usd"] = float(lt_map[sym].get("open_interest_usd") or 0) / 1e6
        except Exception as e:
            row["lt"] = None
    else:
        row["lt"] = None
    # Paradex
    if sym in pd_map:
        pd_sym = pd_map[sym]["symbol"]
        try:
            b, a = paradex_book(pd_sym)
            s = calc_slip(b, a)
            row["pd"] = s
            ps = pd_sum.get(pd_sym, {})
            row["pd_vol"] = float(ps.get("volume_24h") or 0) / 1e6
            row["pd_oi_usd"] = float(ps.get("open_interest") or 0) * (s["mid"] if s else 0) / 1e6
        except Exception as e:
            row["pd"] = None
    else:
        row["pd"] = None
    rows.append(row)
    def fmt(d, k):
        return f"{d[k]:.2f}" if (d and d.get(k) is not None) else "—"
    ltv = f"{row.get('lt_vol', 0):.1f}" if row.get("lt") else "—"
    pdv = f"{row.get('pd_vol', 0):.1f}" if row.get("pd") else "—"
    print(f"{sym:6s} | {fmt(row['hl'],'top_bps'):>6s} {fmt(row['hl'],'rt_100'):>7s} {fmt(row['hl'],'rt_500'):>7s} | {fmt(row['lt'],'top_bps'):>6s} {fmt(row['lt'],'rt_100'):>7s} {fmt(row['lt'],'rt_500'):>7s} {ltv:>8s} | {fmt(row['pd'],'top_bps'):>6s} {fmt(row['pd'],'rt_100'):>7s} {fmt(row['pd'],'rt_500'):>7s} {pdv:>8s}")
    time.sleep(0.12)

# Check Paradex orderbook RPI flag / fields
pd_btc_raw = S.get("https://api.prod.paradex.trade/v1/orderbook/BTC-USD-PERP?depth=5", timeout=10).json()
print("\nParadex BTC orderbook keys:", list(pd_btc_raw.keys()), "sample ask:", pd_btc_raw.get("asks", [])[:2])
pd_btc_int = S.get("https://api.prod.paradex.trade/v1/orderbook/BTC-USD-PERP/interactive?depth=5", timeout=10)
print("Paradex BTC /interactive:", pd_btc_int.status_code, pd_btc_int.text[:250])

# Also check Lighter 24h volume totals & top 10 alts
lt_tot_vol = sum(float(x.get("daily_quote_token_volume") or 0) for x in lt_map.values())
pd_tot_vol = sum(float(x.get("volume_24h") or 0) for x in pd_sum.values() if x.get("symbol","").endswith("-PERP"))
print(f"\nTOTAL 24H PERP VOLUME: Lighter=${lt_tot_vol/1e9:.2f}B | Paradex=${pd_tot_vol/1e9:.2f}B")

# Check Lighter API top-of-book mid-price comparison vs HL (are quotes aligned or lagging?)
diffs = []
for r in rows:
    if r["hl"] and r["lt"] and r["sym"] not in ("NVDA","TSLA","XAU"):
        diff_bps = (r["lt"]["mid"] - r["hl"]["mid"]) / r["hl"]["mid"] * 1e4
        diffs.append((r["sym"], diff_bps))
print("Lighter - HL mid diff (bps):", [(s, round(d, 2)) for s, d in diffs])

with open("/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/zero_fee_snapshot.json", "w") as f:
    json.dump({"ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "rows": rows, "lt_tot_vol": lt_tot_vol, "pd_tot_vol": pd_tot_vol}, f, indent=2)
