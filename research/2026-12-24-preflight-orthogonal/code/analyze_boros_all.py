#!/usr/bin/env python3
import json, time, datetime as dt
import requests

S = requests.Session()
BASE = "https://api-boros.pendle.finance/apis"
now_ts = time.time()

all_mkts = []
token = None
for page in range(15):
    url = f"{BASE}/v1/markets?limit=100"
    if token:
        url += f"&resumeToken={token}"
    r = S.get(url, timeout=20)
    r.raise_for_status()
    d = r.json()
    batch = d.get("results", [])
    all_mkts.extend(batch)
    token = d.get("resumeToken")
    print(f"page {page}: +{len(batch)} (total={len(all_mkts)}) resumeToken={'yes' if token else 'no'}")
    if not token or not batch:
        break

# Deduplicate by marketId
by_id = {m["marketId"]: m for m in all_mkts}
all_mkts = list(by_id.values())
active = [m for m in all_mkts if m.get("imData", {}).get("maturity", 0) > now_ts]
print(f"Unique markets: {len(all_mkts)} | Unmatured (active): {len(active)}")

# Token symbols via collateral or markets endpoint
tok_info = {}
for path in ["/v1/collaterals", "/v1/assets", "/v1/tokens"]:
    rr = S.get(BASE + path, timeout=10)
    if rr.ok:
        print(f"Found {path}:", rr.text[:400])

def fnum(x, s=1.0):
    try: return float(x)/s
    except: return 0.0

rows = []
for m in active:
    imd = m.get("imData", {})
    cfg = m.get("config", {})
    d = m.get("data", {})
    md = m.get("metadata", {}) or {}
    mat = imd.get("maturity", 0)
    ttm_d = max(0.0, (mat - now_ts)/86400.0)
    asset_px = fnum(d.get("assetMarkPrice"))
    vol_raw = fnum(d.get("volume24h"))
    oi_raw = fnum(d.get("notionalOI"))
    rows.append({
        "id": m["marketId"],
        "sym": imd.get("symbol"),
        "tok": m.get("tokenId"),
        "iso": imd.get("isIsolatedOnly"),
        "ttm_d": ttm_d,
        "mat_iso": dt.datetime.fromtimestamp(mat, dt.timezone.utc).strftime("%Y-%m-%d"),
        "bid_pct": fnum(d.get("bestBid"))*100,
        "ask_pct": fnum(d.get("bestAsk"))*100,
        "mid_pct": fnum(d.get("midApr"))*100,
        "mark_pct": fnum(d.get("markApr"))*100,
        "flt_pct": fnum(d.get("floatingApr"))*100,
        "long_yld_pct": fnum(d.get("longYieldApr"))*100,
        "spread_pct": (fnum(d.get("bestAsk")) - fnum(d.get("bestBid")))*100,
        "imp_minus_flt_pct": (fnum(d.get("midApr")) - fnum(d.get("floatingApr")))*100,
        "vol24_usd": vol_raw * (asset_px if asset_px > 0 else 1.0),
        "oi_usd": oi_raw * (asset_px if asset_px > 0 else 1.0),
        "oi_raw": oi_raw,
        "asset_px": asset_px,
        "taker_fee_ann_pct": fnum(cfg.get("takerFee"), 1e18)*100,
        "taker_fee_on_ntl_bps": fnum(cfg.get("takerFee"), 1e18)*(ttm_d/365.0)*1e4,
        "max_lev": md.get("maxLeverage"),
        "margin_floor": imd.get("marginFloor"),
        "kIM": fnum(cfg.get("kIM"), 1e18),
        "daily_vol_pct": fnum(d.get("dailyVolatility"))*100,
        "is_spread": md.get("isSpreadMarket"),
        "whitelisted": md.get("isUiWhitelisted"),
    })

rows.sort(key=lambda x: -x["oi_usd"])
print(f"\n=== ALL ACTIVE BOROS MARKETS (sorted by OI USD, showing top 40 of {len(rows)}) ===")
print(f"{'id':>3s} {'symbol':30s} {'ttm':>5s} {'iso':>5s} {'bid%':>6s} {'ask%':>6s} {'spr%':>5s} {'flt%':>6s} {'mid-f':>6s} {'tkBps':>5s} {'lev':>4s} {'vol24$':>11s} {'OI$':>12s}")
for x in rows[:40]:
    print(f"{x['id']:3d} {str(x['sym'])[:30]:30s} {x['ttm_d']:5.1f} {str(x['iso'])[:5]:>5s} {x['bid_pct']:6.2f} {x['ask_pct']:6.2f} {x['spread_pct']:5.2f} {x['flt_pct']:6.2f} {x['imp_minus_flt_pct']:6.2f} {x['taker_fee_on_ntl_bps']:5.2f} {str(x['max_lev']):>4s} ${x['vol24_usd']:>10,.0f} ${x['oi_usd']:>11,.0f}")

# Print exact summary stats
tot_vol = sum(x["vol24_usd"] for x in rows)
tot_oi = sum(x["oi_usd"] for x in rows)
print(f"\nACTIVE TOTAL: {len(rows)} markets | 24h Vol=${tot_vol:,.0f} | OI=${tot_oi:,.0f}")
print("Wait check unit of vol24/oi! Check market 128:", [x for x in rows if x["id"] == 128])

# Check orderbook depth in USD for top 5 longest-dated/highest-vol markets
cands = [x for x in rows if x["ttm_d"] >= 7][:5]
print("\n=== ORDERBOOK DEPTH CHECK (ttm>=7d) ===")
for x in cands:
    ob = S.get(f"{BASE}/v1/markets/order-book?marketId={x['id']}&tickSize=0.001", timeout=10).json()
    l_sz = ob.get("long", {}).get("sz", [])
    s_sz = ob.get("short", {}).get("sz", [])
    l_ia = ob.get("long", {}).get("ia", [])
    s_ia = ob.get("short", {}).get("ia", [])
    l_top_usd = float(l_sz[0])/1e18 * x["asset_px"] if l_sz else 0
    s_top_usd = float(s_sz[0])/1e18 * x["asset_px"] if s_sz else 0
    print(f"  {x['id']:3d} {x['sym']:30s} ttm={x['ttm_d']:.0f}d | bid_top={l_ia[0] if l_ia else None} (×0.1%=APR) sz=${l_top_usd:,.0f} | ask_top={s_ia[0] if s_ia else None} sz=${s_top_usd:,.0f} | raw_len_b={len(l_ia)} a={len(s_ia)}")

with open("/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/boros_active.json", "w") as f:
    json.dump({"ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "active": rows}, f, indent=2)
