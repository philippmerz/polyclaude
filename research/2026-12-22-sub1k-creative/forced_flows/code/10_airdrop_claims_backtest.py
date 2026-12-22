#!/usr/bin/env python3
"""Mechanism 2: Airdrop Claim-Window Openings ([0,+3d], [0,+7d], [-1,+7d], [-7,0d]) on already-listed HL perps using cached DefiLlama + HL data."""
import os
import numpy as np
import pandas as pd

TU = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data"
OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"

raw_c = pd.read_csv(f"{TU}/dl_cliff_events_raw.csv")
l2_df = pd.read_csv(f"{TU}/hl_l2_spreads.csv")
spread_col = "spread_bps" if "spread_bps" in l2_df.columns else [c for c in l2_df.columns if "spread" in c.lower()][0]
coin_col = "coin" if "coin" in l2_df.columns else [c for c in l2_df.columns if "coin" in c.lower()][0]
spread_map = dict(zip(l2_df[coin_col].astype(str).str.upper(), l2_df[spread_col].astype(float)))
btc_spread = spread_map.get("BTC", 0.5)
med_spread = float(l2_df[spread_col].median())

# Filter to airdrop-labeled cliff events (category == 'airdrop' OR description matches airdrop/retroactive/season/claim)
pat = r"airdrop|retroactive|season\s*\d|claim|merkle|jupuary"
mask = (raw_c["category"].astype(str).str.lower() == "airdrop") | raw_c["description"].astype(str).str.contains(pat, case=False, na=False)
ad_raw = raw_c[mask].copy()

# Aggregate same (hl_coin, event_date)
ad = ad_raw.groupby(["hl_coin", "event_date"], as_index=False).agg(
    slug=("slug", "first"),
    is_delisted=("is_delisted", "first"),
    tokens=("tokens", "sum"),
    pre_unlocked=("pre_unlocked", "max"),
    max_supply=("max_supply", "max"),
    pct_unlocked=("pct_unlocked", "sum"),
    pct_max_supply=("pct_max_supply", "sum"),
    desc=("description", "first"),
)
ad["year"] = pd.to_datetime(ad["event_date"]).dt.year
ad = ad[ad["event_date"] <= "2026-12-15"].sort_values(["event_date", "hl_coin"]).reset_index(drop=True)

# Load BTC candles + daily aggregated hourly funding
def load_hl_coin(c):
    cp = f"{TU}/hl_candles/{c}_1d.csv"
    fp = f"{TU}/hl_funding/{c}_funding.csv"
    if not os.path.exists(cp):
        return None
    cdf = pd.read_csv(cp)
    # Normalize date column
    if "date" not in cdf.columns:
        tcol = "t" if "t" in cdf.columns else [x for x in cdf.columns if "time" in x.lower() or x == "ts"][0]
        unit = "ms" if cdf[tcol].max() > 1e11 else "s"
        cdf["date"] = pd.to_datetime(cdf[tcol], unit=unit, utc=True).dt.strftime("%Y-%m-%d")
    ccol = "c" if "c" in cdf.columns else "close"
    cdf = cdf.rename(columns={ccol: "close"})[["date", "close"]].drop_duplicates("date").sort_values("date").set_index("date")
    f_by_d = {}
    if os.path.exists(fp):
        fdf = pd.read_csv(fp)
        if len(fdf):
            ftcol = "time" if "time" in fdf.columns else [x for x in fdf.columns if "time" in x.lower() or x in ("t","ts")][0]
            frcol = "fundingRate" if "fundingRate" in fdf.columns else [x for x in fdf.columns if "fund" in x.lower() or "rate" in x.lower()][0]
            unit = "ms" if fdf[ftcol].max() > 1e11 else "s"
            fdf["date"] = pd.to_datetime(fdf[ftcol], unit=unit, utc=True).dt.strftime("%Y-%m-%d")
            f_by_d = fdf.groupby("date")[frcol].sum().to_dict()
    cdf["day_fund"] = [f_by_d.get(d, 0.0) for d in cdf.index]
    return cdf

btc = load_hl_coin("BTC")
cache = {}
rows = []
for _, r in ad.iterrows():
    c = str(r["hl_coin"])
    if c not in cache:
        cache[c] = load_hl_coin(c)
    cdf = cache[c]
    if cdf is None or len(cdf) < 10:
        continue
    dates = cdf.index.tolist()
    dpos = {d: i for i, d in enumerate(dates)}
    ev_d = r["event_date"]
    # Find first trading date >= ev_d (must be within 1 day)
    i0 = dpos.get(ev_d)
    if i0 is None:
        continue
    # Strictly ALREADY-LISTED HL perp: at least 7 trading days BEFORE T0!
    if i0 < 7:
        continue
    sp = spread_map.get(c.upper(), med_spread)
    cost = (18.0 + sp + btc_spread) / 10000.0
    rec = {
        "coin": c, "event_date": ev_d, "year": int(r["year"]), "ym": ev_d[:7],
        "is_delisted": bool(r["is_delisted"]),
        "pct_unlocked": float(r["pct_unlocked"]) if pd.notna(r["pct_unlocked"]) else np.nan,
        "pct_max": float(r["pct_max_supply"]) if pd.notna(r["pct_max_supply"]) else np.nan,
        "cost": cost, "desc": str(r["desc"])[:70],
    }
    for wname, s_off, e_off in [("post_0_3d", 0, 3), ("post_0_7d", 0, 7), ("claim_m1_p7d", -1, 7), ("pre_m7_0d", -7, 0)]:
        ia, ib = i0 + s_off, i0 + e_off
        if ia < 0 or ib >= len(dates):
            continue
        da, db = dates[ia], dates[ib]
        if da not in btc.index or db not in btc.index:
            continue
        pe, px = cdf.loc[da, "close"], cdf.loc[db, "close"]
        bpe, bpx = btc.loc[da, "close"], btc.loc[db, "close"]
        tok_s = (pe - px) / pe
        btc_l = (bpx - bpe) / bpe
        hd = dates[ia+1 : ib+1]
        tf = float(cdf.loc[hd, "day_fund"].sum())
        bf = float(-btc.loc[btc.index.intersection(hd), "day_fund"].sum())
        rec[f"{wname}_gross"] = tok_s + btc_l
        rec[f"{wname}_fund"] = tf + bf
        rec[f"{wname}_net"] = tok_s + btc_l + tf + bf - cost
    rows.append(rec)

df_ad = pd.DataFrame(rows)
df_ad.to_csv(f"{OUT}/airdrop_claim_events.csv", index=False)

def boot_ci(vals, clusters, n_boot=4000, seed=42):
    vals = np.asarray(vals, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    if len(vals) < 4 or len(uniq) < 3:
        return float(np.mean(vals)) if len(vals) else np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    by_cl = [vals[clusters == u] for u in uniq]
    means = np.array([np.concatenate([by_cl[i] for i in rng.integers(0, len(by_cl), len(by_cl))]).mean() for _ in range(n_boot)])
    return float(vals.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

print(f"=== MECHANISM 2: AIRDROP CLAIM-WINDOW OPENINGS ON ALREADY-LISTED HL PERPS (>=7d pre-listed) ===")
print(f"Total tradable events: {len(df_ad)} across {df_ad['coin'].nunique()} coins (delisted={df_ad['is_delisted'].sum()})")
print("By year:", df_ad["year"].value_counts().sort_index().to_dict())

for tier_name, sub in [("ALL airdrop claims", df_ad), ("Material (>=1% unlocked)", df_ad[df_ad["pct_unlocked"] >= 1.0]), ("Large (>=3% unlocked)", df_ad[df_ad["pct_unlocked"] >= 3.0])]:
    print(f"\n--- Tier: {tier_name} (N={len(sub)}) ---")
    for w in ["post_0_3d", "post_0_7d", "claim_m1_p7d", "pre_m7_0d"]:
        s = sub.dropna(subset=[f"{w}_net"])
        if len(s) == 0: continue
        m, lo, hi = boot_ci(s[f"{w}_net"], s["ym"])
        g = s[f"{w}_gross"].mean(); f = s[f"{w}_fund"].mean(); wr = (s[f"{w}_net"] > 0).mean()*100
        sis = s[s["year"] <= 2025]; soos = s[s["year"] == 2026]
        mis, _, _ = boot_ci(sis[f"{w}_net"], sis["ym"]) if len(sis) else (np.nan, np.nan, np.nan)
        moos, loo, hio = boot_ci(soos[f"{w}_net"], soos["ym"]) if len(soos) else (np.nan, np.nan, np.nan)
        print(f"  {w:14s} | ALL N={len(s):3d} NET={m*100:+6.2f}% [{lo*100:+6.2f},{hi*100:+6.2f}] (g={g*100:+5.2f}, f={f*100:+5.2f}, WR={wr:4.1f}%) | IS(N={len(sis):3d})={mis*100:+6.2f}% | OOS26(N={len(soos):2d})={moos*100:+6.2f}% [{loo*100:+6.2f},{hio*100:+6.2f}]")
