#!/usr/bin/env python3
import json, time, datetime as dt
import requests, numpy as np

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

def hl_post(payload, retries=3):
    for i in range(retries):
        r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
        if r.status_code == 429:
            time.sleep(1.5 * (i+1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("429 max retries")

def book_spread_bps(coin, sizes_usd=(50, 100, 500)):
    b = hl_post({"type": "l2Book", "coin": coin})
    levels = b.get("levels", [[], []])
    bids, asks = levels[0], levels[1]
    if not bids or not asks:
        return None
    bb = float(bids[0]["px"])
    ba = float(asks[0]["px"])
    mid = 0.5 * (bb + ba)
    if mid <= 0:
        return None
    top_bps = (ba - bb) / mid * 1e4
    bb_sz_usd = float(bids[0]["px"]) * float(bids[0]["sz"])
    ba_sz_usd = float(asks[0]["px"]) * float(asks[0]["sz"])
    res = {"bb": bb, "ba": ba, "mid": mid, "top_bps": top_bps, "bb_usd": bb_sz_usd, "ba_usd": ba_sz_usd}
    for sz in sizes_usd:
        for side_name, side in [("buy", asks), ("sell", bids)]:
            rem = sz
            notional = 0.0
            qty = 0.0
            for lv in side:
                px, q = float(lv["px"]), float(lv["sz"])
                lv_usd = px * q
                take_usd = min(rem, lv_usd)
                notional += take_usd
                qty += take_usd / px
                rem -= take_usd
                if rem <= 1e-6:
                    break
            if rem > 1e-3:
                res[f"{side_name}_{sz}_vwap"] = None
            else:
                res[f"{side_name}_{sz}_vwap"] = notional / qty
        if res[f"buy_{sz}_vwap"] and res[f"sell_{sz}_vwap"]:
            res[f"rt_slip_{sz}_bps"] = (res[f"buy_{sz}_vwap"] - res[f"sell_{sz}_vwap"]) / mid * 1e4
        else:
            res[f"rt_slip_{sz}_bps"] = None
    return res

dexs = hl_post({"type": "perpDexs"})
print(f"Snapshot UTC: {dt.datetime.now(dt.timezone.utc).isoformat()}")
print(f"Total perpDexs entries: {len(dexs)}")

all_assets = []
dex_summaries = []

for d in dexs:
    if d is None:
        continue
    name = d["name"]
    try:
        meta_ctx = hl_post({"type": "metaAndAssetCtxs", "dex": name})
    except Exception as e:
        print(f"DEX {name} failed: {e}")
        continue
    meta, ctxs = meta_ctx[0], meta_ctx[1]
    universe = meta.get("universe", [])
    tot_vol = 0.0
    tot_oi_usd = 0.0
    n_growth = 0
    n_iso = 0
    for u, c in zip(universe, ctxs):
        if u.get("isDelisted"):
            continue
        vol = float(c.get("dayNtlVlm") or 0)
        oi = float(c.get("openInterest") or 0)
        mark = float(c.get("markPx") or 0)
        oracle = float(c.get("oraclePx") or 0)
        mid = float(c.get("midPx") or mark)
        oi_usd = oi * mark
        fund = float(c.get("funding") or 0)  # hourly on HL
        fund_apr = fund * 24 * 365 * 100
        prem = float(c.get("premium") or 0) * 1e4
        gm = u.get("growthMode")
        mm = u.get("marginMode")
        oi_mode = u.get("onlyIsolated", False)
        if gm == "enabled":
            n_growth += 1
        if mm in ("strictIsolated", "noCross") or oi_mode:
            n_iso += 1
        tot_vol += vol
        tot_oi_usd += oi_usd
        all_assets.append({
            "dex": name,
            "fullName": d.get("fullName"),
            "coin": u["name"],
            "maxLev": u.get("maxLeverage"),
            "szDec": u.get("szDecimals"),
            "marginMode": mm,
            "onlyIsolated": oi_mode,
            "growthMode": gm,
            "vol24h": vol,
            "oi_usd": oi_usd,
            "mark": mark,
            "oracle": oracle,
            "mid": mid,
            "basis_bps": ((mark - oracle) / oracle * 1e4) if oracle > 0 else 0,
            "fund_1h_bps": fund * 1e4,
            "fund_apr_pct": fund_apr,
            "prem_bps": prem,
            "lastFeeScale": u.get("lastFeeScale"),
            "assetToFeeScale": None,
            "fundingClamp": dict(d.get("assetToFundingClamp", [])).get(u["name"]),
            "extPerpBound": dict(d.get("assetToExternalPerpPxBound", [])).get(u["name"]),
            "fundMult": dict(d.get("assetToFundingMultiplier", [])).get(u["name"]),
            "fundIntRate": dict(d.get("assetToFundingInterestRate", [])).get(u["name"]),
        })
    dex_summaries.append((name, d.get("fullName"), len(universe), tot_vol, tot_oi_usd, n_growth, n_iso))

print("\n=== HIP-3 DEX SUMMARIES ===")
for row in sorted(dex_summaries, key=lambda x: -x[3]):
    print(f"  {row[0]:6s} ({str(row[1]):20s}) n={row[2]:3d} vol24h=${row[3]:>14,.0f} oi=${row[4]:>14,.0f} growth={row[5]:3d} isoOnly={row[6]:3d}")

# Sample universe keys & dex config on xyz
xyz_meta = hl_post({"type": "metaAndAssetCtxs", "dex": "xyz"})
print("\n=== SAMPLE xyz META KEYS ===")
print("meta keys:", list(xyz_meta[0].keys()))
print("collateralToken:", xyz_meta[0].get("collateralToken"))
print("sample asset[0]:", xyz_meta[0]["universe"][0])
print("sample ctx[0]:", xyz_meta[1][0])

# Top 25 HIP-3 markets by 24h volume
top = sorted(all_assets, key=lambda x: -x["vol24h"])[:25]
print("\n=== TOP 25 HIP-3 MARKETS BY 24H VOLUME (LIVE L2 SPREADS) ===")
print(f"{'coin':16s} {'dex':4s} {'vol24h':>12s} {'oi_usd':>12s} {'lev':>3s} {'gm':>7s} {'mm':>14s} {'fundAPR':>8s} {'basis':>7s} {'top_bps':>7s} {'rt$100':>7s} {'rt$500':>7s}")
l2_results = []
for a in top:
    time.sleep(0.15)
    try:
        sp = book_spread_bps(a["coin"])
    except Exception as e:
        sp = None
    top_s = f"{sp['top_bps']:.2f}" if sp else "ERR"
    rt100 = f"{sp['rt_slip_100_bps']:.2f}" if (sp and sp['rt_slip_100_bps'] is not None) else "THIN"
    rt500 = f"{sp['rt_slip_500_bps']:.2f}" if (sp and sp['rt_slip_500_bps'] is not None) else "THIN"
    a["l2"] = sp
    l2_results.append(a)
    print(f"{a['coin']:16s} {a['dex']:4s} ${a['vol24h']:>11,.0f} ${a['oi_usd']:>11,.0f} {str(a['maxLev']):>3s} {str(a['growthMode']):>7s} {str(a['marginMode']):>14s} {a['fund_apr_pct']:>7.2f}% {a['basis_bps']:>6.1f} {top_s:>7s} {rt100:>7s} {rt500:>7s}")

# Check funding clamp / external bound distribution across xyz
xyz_assets = [a for a in all_assets if a["dex"] == "xyz" and a["vol24h"] > 1e5]
print(f"\n=== xyz ACTIVE (>$100k/day) COUNT: {len(xyz_assets)} ===")
print("Sample fundingClamp:", [(a["coin"], a["fundingClamp"], a["extPerpBound"], a["fundIntRate"]) for a in xyz_assets[:10]])
# Count growth mode vs normal across active
gm_counts = {}
mm_counts = {}
for a in all_assets:
    if a["vol24h"] > 1e5:
        gm_counts[a["growthMode"]] = gm_counts.get(a["growthMode"], 0) + 1
        mm_counts[a["marginMode"]] = mm_counts.get(a["marginMode"], 0) + 1
print("growthMode (vol>$100k):", gm_counts)
print("marginMode (vol>$100k):", mm_counts)

# Extreme funding check (abs APR > 20% with vol > $1M)
ext = sorted([a for a in all_assets if a["vol24h"] > 1e6 and abs(a["fund_apr_pct"]) > 15], key=lambda x: -abs(x["fund_apr_pct"]))
print(f"\n=== EXTREME FUNDING HIP-3 (vol>$1M, |APR|>15%): {len(ext)} ===")
for a in ext[:15]:
    print(f"  {a['coin']:16s} vol=${a['vol24h']:>11,.0f} oi=${a['oi_usd']:>11,.0f} fundAPR={a['fund_apr_pct']:>8.2f}% basis={a['basis_bps']:>6.1f}bps gm={a['growthMode']}")

# Save JSON
out_path = "/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/hip3_snapshot.json"
with open(out_path, "w") as f:
    json.dump({"ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "top25": l2_results, "all_active": [a for a in all_assets if a["vol24h"] > 1e5]}, f, indent=2)
print("\nSaved:", out_path)
