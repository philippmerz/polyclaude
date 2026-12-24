#!/usr/bin/env python3
import json, time, datetime as dt
import requests

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})
BASE = "https://api-boros.pendle.finance/apis"

now_ts = time.time()
r = S.get(f"{BASE}/v1/markets?limit=200&isWhitelisted=true", timeout=20)
if not r.ok:
    r = S.get(f"{BASE}/v1/markets?limit=200", timeout=20)
print("Markets status:", r.status_code, "total keys:", list(r.json().keys()))
data = r.json()
results = data.get("results", [])
print(f"Returned markets: {len(results)}, total: {data.get('total')}")
if results:
    print("Sample market keys:", list(results[0].keys()))
    print("Sample imData keys:", list(results[0].get("imData", {}).keys()))
    print("Sample config keys:", list(results[0].get("config", {}).keys()))
    print("Sample data keys:", list(results[0].get("data", {}).keys()))
    print("Sample metadata:", results[0].get("metadata"))

# Check pagination if total > len(results)
all_mkts = list(results)
skip = len(results)
while len(all_mkts) < (data.get("total") or 0) and skip < 1000:
    rr = S.get(f"{BASE}/v1/markets?limit=200&skip={skip}", timeout=20)
    if not rr.ok: break
    batch = rr.json().get("results", [])
    if not batch: break
    all_mkts.extend(batch)
    skip += len(batch)
print(f"Fetched total markets: {len(all_mkts)}")

active = [m for m in all_mkts if m.get("imData", {}).get("maturity", 0) > now_ts and m.get("state") == "Normal"]
if not active:
    active = [m for m in all_mkts if m.get("imData", {}).get("maturity", 0) > now_ts]
    print("States of unmatured:", set(m.get("state") for m in active))
print(f"Active (unmatured) markets: {len(active)}")

# Token mapping from metadata or tokenId
tok_names = {}
for m in all_mkts:
    tid = m.get("tokenId")
    md = m.get("metadata") or {}
    if tid not in tok_names and md:
        tok_names[tid] = (md.get("assetSymbol"), md.get("platformName"))
print("Sample tokenIds:", list(tok_names.items())[:10])

# Print full detail of one active market
if active:
    a0 = active[0]
    print("\nSample active market (trimmed):")
    print(json.dumps({
        "marketId": a0.get("marketId"),
        "tokenId": a0.get("tokenId"),
        "state": a0.get("state"),
        "imData": a0.get("imData"),
        "config": a0.get("config"),
        "data": a0.get("data"),
        "metadata": a0.get("metadata"),
    }, indent=2)[:2200])

# Sort active by 24h volume or OI
def fnum(x, scale=1.0):
    try: return float(x) / scale
    except: return 0.0

rows = []
for m in active:
    imd = m.get("imData", {})
    cfg = m.get("config", {})
    d = m.get("data", {})
    md = m.get("metadata", {}) or {}
    mat = imd.get("maturity", 0)
    ttm_d = max(0, (mat - now_ts) / 86400.0)
    # Inspect APR fields
    imp = fnum(d.get("impliedApr")) * 100
    mid_apr = fnum(d.get("midApr")) * 100
    mark_apr = fnum(d.get("markApr")) * 100
    float_apr = fnum(d.get("floatingApr")) * 100
    ma7_apr = fnum(d.get("assetMarkApr")) * 100
    best_bid = fnum(d.get("bestBid")) * 100
    best_ask = fnum(d.get("bestAsk")) * 100
    vol24 = fnum(d.get("volume24h"))
    notional_oi = fnum(d.get("notionalOI"))
    rows.append({
        "id": m.get("marketId"),
        "sym": imd.get("symbol"),
        "tok": m.get("tokenId"),
        "iso": imd.get("isIsolatedOnly"),
        "ttm_d": ttm_d,
        "imp": imp,
        "mid": mid_apr,
        "mark": mark_apr,
        "float": float_apr,
        "bid": best_bid,
        "ask": best_ask,
        "vol24": vol24,
        "oi": notional_oi,
        "takerFee": fnum(cfg.get("takerFee")) / 1e18 if fnum(cfg.get("takerFee")) > 1 else fnum(cfg.get("takerFee")),
        "otcFee": fnum(cfg.get("otcFee")) / 1e18 if fnum(cfg.get("otcFee")) > 1 else fnum(cfg.get("otcFee")),
        "settleFee": fnum(cfg.get("settleFeeRate")) / 1e18 if fnum(cfg.get("settleFeeRate")) > 1 else fnum(cfg.get("settleFeeRate")),
        "imFactor": cfg.get("kIM"),
        "raw_cfg": cfg,
        "raw_data": d,
        "md": md,
    })

rows_sorted = sorted(rows, key=lambda x: -x["oi"])
print(f"\n=== TOP 25 ACTIVE BOROS MARKETS (sorted by raw notionalOI) ===")
print(f"{'id':>4s} {'symbol':28s} {'ttm':>5s} {'iso':>5s} {'bid%':>6s} {'ask%':>6s} {'mid%':>6s} {'flt%':>6s} {'spr%':>5s} {'vol24':>12s} {'oi':>12s}")
for x in rows_sorted[:25]:
    print(f"{x['id']:4d} {str(x['sym']):28s} {x['ttm_d']:5.1f} {str(x['iso']):>5s} {x['bid']:6.2f} {x['ask']:6.2f} {x['mid']:6.2f} {x['float']:6.2f} {x['ask']-x['bid']:5.2f} {x['vol24']:12.2f} {x['oi']:12.2f}")

# Check orderbook on top 5 active markets
print("\n=== ORDERBOOK CHECK (TOP 5) ===")
for x in rows_sorted[:5]:
    ob = S.get(f"{BASE}/v1/markets/order-book?marketId={x['id']}&tickSize=0.001", timeout=10)
    print(f"market {x['id']} ({x['sym']}): status={ob.status_code} body={ob.text[:400]}")

# Save summary
with open("/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/boros_snapshot.json", "w") as f:
    json.dump({"ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "n_total": len(all_mkts), "n_active": len(active), "top25": rows_sorted[:25]}, f, indent=2)
