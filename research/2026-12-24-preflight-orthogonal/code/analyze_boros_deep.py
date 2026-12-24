#!/usr/bin/env python3
import json, time, datetime as dt
import requests, numpy as np

S = requests.Session()
BASE = "https://api-boros.pendle.finance/apis"

assets = S.get(f"{BASE}/v1/assets", timeout=15).json()["results"]
print("=== BOROS COLLATERAL ASSETS ===")
for a in assets:
    print(f"  tokenId={a['tokenId']} sym={a['symbol']:6s} name={a['name']:20s} px=${float(a['usdPrice']):>10,.2f} dec={a['decimals']} isCol={a['isCollateral']}")

m_all = {}
tok = None
for _ in range(10):
    url = f"{BASE}/v1/markets?limit=100" + (f"&resumeToken={tok}" if tok else "")
    d = S.get(url, timeout=20).json()
    for m in d["results"]: m_all[m["marketId"]] = m
    tok = d.get("resumeToken")
    if not tok: break

asset_map = {a["tokenId"]: a for a in assets}
print("\n=== HISTORICAL UNDERLYING APR vs CURRENT IMPLIED APR ===")
for mid in [254, 247, 264, 259, 251, 256, 258, 260, 263, 262]:
    m = m_all.get(mid)
    if not m: continue
    sym = m["imData"]["symbol"]
    tid = m["tokenId"]
    a = asset_map.get(tid, {})
    d = m["data"]; cfg = m["config"]; imd = m["imData"]
    now_s = int(time.time())
    r = S.get(f"{BASE}/v1/markets/historical-underlying-apr", params={"marketId": mid, "timeFrame": "1d", "startTimestamp": now_s - 60*86400, "endTimestamp": now_s}, timeout=12)
    hist_desc = f"err {r.status_code}"
    if r.ok:
        pts = r.json().get("results", [])
        if pts:
            vals = [float(p.get("u", p.get("apr", p.get("v", 0)))) for p in pts]
            hist_desc = f"n={len(vals)} mean={np.mean(vals)*100:.2f}% med={np.median(vals)*100:.2f}% min={np.min(vals)*100:.2f}% max={np.max(vals)*100:.2f}%"
            if mid in (254, 259):
                print(f"    sample hist pt keys={list(pts[0].keys())} pt={pts[0]}")
    ro = S.get(f"{BASE}/v1/markets/ohlcv", params={"marketId": mid, "timeFrame": "1d", "startTimestamp": now_s - 30*86400, "endTimestamp": now_s}, timeout=12)
    ohlc_desc = ""
    if ro.ok:
        opts = ro.json().get("results", [])
        if opts:
            cs = [float(p.get("c", 0)) for p in opts]
            ohlc_desc = f"imp_hist(n={len(cs)}, med={np.median(cs)*100:.2f}%)"
    ttm_d = max(0, (imd["maturity"] - now_s)/86400.0)
    imp = float(d.get("midApr") or 0)
    flt = float(d.get("floatingApr") or 0)
    kIM = float(cfg["kIM"])/1e18
    t_thresh_y = float(cfg["tThresh"])/31536000.0
    mfloor = float(imd.get("marginFloor") or 0)
    im_pct_ntl = kIM * max(ttm_d/365.0, t_thresh_y) * max(abs(imp), mfloor)
    print(f"  {mid:3d} {sym:34s} col={a.get('symbol','?'):5s} ttm={ttm_d:4.1f}d bid={float(d.get('bestBid') or 0)*100:6.2f}% ask={float(d.get('bestAsk') or 0)*100:6.2f}% flt={flt*100:5.2f}% kIM={kIM:.2f} mFloor={mfloor*100:.1f}% IM/ntl={im_pct_ntl*100:.2f}%")
    print(f"      vol24_raw={d.get('volume24h'):.2f} oi_raw={d.get('notionalOI'):.2f} | {hist_desc} | {ohlc_desc}")

print("\n=== GROUND TRUTH: HL 90d REALIZED FUNDING APR (2026-09-25 to 2026-12-24) ===")
now_ms = int(time.time()*1000)
for coin in ["BTC", "ETH", "HYPE", "SOL"]:
    rows = []
    cur = now_ms - 90*86400*1000
    while cur < now_ms:
        rr = S.post("https://api.hyperliquid.xyz/info", json={"type":"fundingHistory","coin":coin,"startTime":cur,"endTime":now_ms}, timeout=15).json()
        if not rr: break
        rows.extend(rr)
        nxt = rr[-1]["time"] + 1
        if nxt <= cur or len(rr) < 500: break
        cur = nxt
    rates = np.array([float(x["fundingRate"]) for x in rows])
    aprs = rates * 24 * 365 * 100
    last30 = aprs[-720:] if len(aprs) >= 720 else aprs
    print(f"  HL {coin:5s} (n={len(aprs)}h): 90d mean={np.mean(aprs):6.2f}% med={np.median(aprs):6.2f}% | 30d mean={np.mean(last30):6.2f}% med={np.median(last30):6.2f}% | pct>7.3%={(last30>7.3).mean()*100:.1f}% | p10={np.percentile(last30,10):.1f}% p90={np.percentile(last30,90):.1f}%")
