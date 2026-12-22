#!/usr/bin/env python3
"""Mechanism 3 — Stage 3: Full BTC-hedged event study & PnL decomposition on Binance x HL delistings (2023-2026)."""
import json, os
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_raw = pd.read_csv(f"{OUT}/binance_hl_delist_events_raw.csv")
with open(f"{OUT}/delist_hl_event_data.json") as f:
    ev_cache = json.load(f)

l2_df = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data/l2_spreads.csv")
spread_map = dict(zip(l2_df["coin"].astype(str).str.upper(), l2_df["spread_bps"].astype(float)))
btc_spread = spread_map.get("BTC", 0.5)
med_alt_spread = float(l2_df["spread_bps"].median())

# Deduplicate identically
def refine_cat(row):
    cat = row["category"]
    t = str(row["title"]).upper()
    if cat == "futures":
        return "futures_secondary" if ("COIN-M" in t or "BUSD" in t) else "futures_usdt"
    return cat
df_raw["subcat"] = df_raw.apply(refine_cat, axis=1)
df_raw = df_raw.sort_values("announce_ts_ms").reset_index(drop=True)
keep_idx, last_seen = [], {}
for idx, r in df_raw.iterrows():
    key = (r["coin"], r["subcat"])
    if key in last_seen and (r["announce_ts_ms"] - last_seen[key]) < 7 * 86400 * 1000:
        continue
    last_seen[key] = r["announce_ts_ms"]
    keep_idx.append(idx)
df = df_raw.loc[keep_idx].reset_index(drop=True)
df["key"] = df["coin"] + "_" + df["announce_ts_ms"].astype(str)
df["year"] = pd.to_datetime(df["announce_ts_ms"], unit="ms", utc=True).dt.year

btc4h = ev_cache.get("__BTC_4H__", [])
btc1d = ev_cache.get("__BTC_1D__", [])

def get_px_at(bars, target_ms, side="open_after"):
    """Find bar price strictly at or after target_ms (zero lookahead).
    bars = list of (t_ms, o, c).
    If side == 'open_after': first bar with t >= target_ms, return its open (or if target_ms falls inside bar, use bar's close at end of that bar -> strictly after target_ms!).
    """
    if not bars:
        return None, None
    # bars sorted by t
    for t, o, c in bars:
        if t >= target_ms:
            return t, o
    return None, None

def get_px_before(bars, target_ms):
    """Last bar with t < target_ms, return its close."""
    best = (None, None)
    for t, o, c in bars:
        if t < target_ms:
            best = (t, c)
        else:
            break
    return best

def sum_funding(fund_list, start_ms, end_ms):
    return sum(r for t, r in fund_list if start_ms < t <= end_ms)

def cluster_boot_ci(vals, clusters, n_boot=4000, seed=42):
    vals = np.asarray(vals, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    if len(vals) < 3 or len(uniq) < 2:
        return float(np.mean(vals)) if len(vals) else np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    by_cl = [vals[clusters == u] for u in uniq]
    means = np.empty(n_boot)
    m = len(by_cl)
    for b in range(n_boot):
        idx = rng.integers(0, m, size=m)
        s = np.concatenate([by_cl[i] for i in idx])
        means[b] = s.mean()
    return float(vals.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

# Count valid events
df["ok"] = df["key"].map(lambda k: ev_cache.get(k, {}).get("ok", False))
print("=== Valid HL-tradable Binance Delisting Events (2023-2026) ===")
print(df[df["ok"]].groupby("subcat").agg(events=("coin", "count"), unique_coins=("coin", "nunique"), hl_delisted=("hl_is_delisted", "sum")))
print("\nBy (subcat, year):")
print(df[df["ok"]].groupby(["subcat", "year"]).size().unstack(fill_value=0))

# Build trade table across multiple entry/exit windows
# Windows: (label, entry_offset_h, exit_offset_h, use_gran)
# Note: for 4h/1d events, entry_offset_h=4 means first 4h bar open >= T_ann + 4h (strictly ex-ante!)
WINDOWS = [
    ("imm_-1h_to_+4h", -1, 4),       # Announcement shock (NOT tradable without HFT, diagnostic!)
    ("drift_+4h_to_+24h", 4, 24),
    ("drift_+4h_to_+72h", 4, 72),
    ("drift_+4h_to_+168h", 4, 168),
    ("drift_+24h_to_+168h", 24, 168),
]

records = []
for _, r in df[df["ok"]].iterrows():
    ev = ev_cache[r["key"]]
    t0 = int(r["announce_ts_ms"])
    coin = r["coin"]
    # Pick finest available candle series for token & BTC
    if ev.get("c1h"):
        tok_bars = ev["c1h"]
        btc_bars = ev["btc1h"]
        gran = "1h"
    elif ev.get("c4h") and len(ev["c4h"]) >= 4:
        tok_bars = ev["c4h"]
        btc_bars = btc4h
        gran = "4h"
    else:
        tok_bars = ev.get("c1d", [])
        btc_bars = btc1d
        gran = "1d"
    fund = ev.get("fund", [])
    btcf = ev.get("btcf", [])

    # Round-trip taker fees (4.5 bps * 2 sides * 2 legs = 18 bps) + measured L2 spread (alt + BTC; if delisted/missing use max(med_alt_spread, 10 bps))
    alt_sp = spread_map.get(coin, max(med_alt_spread, 10.0))
    cost_rt = (18.0 + alt_sp + btc_spread) / 10000.0

    # Also check 5m immediate reaction if available
    c5m = ev.get("c5m", [])
    btc5m = ev.get("btc5m", [])
    if c5m and btc5m:
        for wname, e_min, x_min in [("imm5m_-5m_to_+5m", -5, 5), ("drift5m_+5m_to_+4h", 5, 240), ("drift5m_+15m_to_+72h", 15, 72*60)]:
            te, pe = get_px_before(c5m, t0) if e_min < 0 else get_px_at(c5m, t0 + e_min*60*1000)
            _, bpe = get_px_before(btc5m, t0) if e_min < 0 else get_px_at(btc5m, t0 + e_min*60*1000)
            if x_min <= 240:
                tx, px = get_px_at(c5m, t0 + x_min*60*1000)
                _, bpx = get_px_at(btc5m, t0 + x_min*60*1000)
            else:
                tx, px = get_px_at(tok_bars, t0 + x_min*60*1000)
                _, bpx = get_px_at(btc_bars, t0 + x_min*60*1000)
            if pe and px and bpe and bpx and pe > 0 and bpe > 0:
                tok_s = (pe - px) / pe
                btc_l = (bpx - bpe) / bpe
                # Clamp extreme delist print? No, keep exact!
                tf = sum_funding(fund, te, tx)
                bf = -sum_funding(btcf, te, tx)
                net = tok_s + btc_l + tf + bf - cost_rt
                records.append({
                    "window": wname, "subcat": r["subcat"], "coin": coin, "year": r["year"],
                    "cluster": r["article_code"], "gran": "5m", "hl_delisted": r["hl_is_delisted"],
                    "tok_short": tok_s, "btc_long": btc_l, "gross": tok_s + btc_l,
                    "tok_fund": tf, "btc_fund": bf, "net_fund": tf + bf,
                    "cost": cost_rt, "net": net,
                })

    for wname, eh, xh in WINDOWS:
        if gran == "1d" and eh < 24 and eh > 0:
            continue  # 1d bars can't resolve +4h without lookahead
        te, pe = get_px_before(tok_bars, t0) if eh < 0 else get_px_at(tok_bars, t0 + eh*3600*1000)
        tx, px = get_px_at(tok_bars, t0 + xh*3600*1000)
        _, bpe = get_px_before(btc_bars, t0) if eh < 0 else get_px_at(btc_bars, t0 + eh*3600*1000)
        _, bpx = get_px_at(btc_bars, t0 + xh*3600*1000)
        if not (pe and px and bpe and bpx and pe > 0 and bpe > 0):
            continue
        # Ensure exit is strictly after entry and within reasonable gap
        if tx <= te:
            continue
        tok_s = (pe - px) / pe
        btc_l = (bpx - bpe) / bpe
        tf = sum_funding(fund, te, tx)
        bf = -sum_funding(btcf, te, tx)
        net = tok_s + btc_l + tf + bf - cost_rt
        records.append({
            "window": wname, "subcat": r["subcat"], "coin": coin, "year": r["year"],
            "cluster": r["article_code"], "gran": gran, "hl_delisted": r["hl_is_delisted"],
            "tok_short": tok_s, "btc_long": btc_l, "gross": tok_s + btc_l,
            "tok_fund": tf, "btc_fund": bf, "net_fund": tf + bf,
            "cost": cost_rt, "net": net,
        })

res_df = pd.DataFrame(records)
res_df.to_csv(f"{OUT}/delist_event_study_results.csv", index=False)

# Print clean summary tables
print("\n================ MECHANISM 3: BINANCE DELISTING EVENT STUDY ================")
groups = [
    ("SEVERE (spot_full + futures_usdt)", ["spot_full_delist", "futures_usdt"]),
    ("  spot_full_delist", ["spot_full_delist"]),
    ("  futures_usdt", ["futures_usdt"]),
    ("MARGIN delist", ["margin"]),
    ("SPOT_PAIR_REMOVAL (control)", ["spot_pair_removal"]),
    ("FUTURES_SECONDARY (COIN-M/BUSD)", ["futures_secondary"]),
]

for w in ["imm5m_-5m_to_+5m", "drift5m_+5m_to_+4h", "drift5m_+15m_to_+72h", "imm_-1h_to_+4h", "drift_+4h_to_+24h", "drift_+4h_to_+72h", "drift_+4h_to_+168h", "drift_+24h_to_+168h"]:
    sub_w = res_df[res_df["window"] == w]
    if len(sub_w) == 0:
        continue
    print(f"\n--- Window: {w} ---")
    for gname, cats in groups:
        g = sub_w[sub_w["subcat"].isin(cats)]
        if len(g) == 0:
            continue
        m, lo, hi = cluster_boot_ci(g["net"], g["cluster"])
        wr = (g["net"] > 0).mean() * 100
        print(f"  {gname:34s} N={len(g):3d} | gross={g['gross'].mean()*100:+6.2f}% | fund={g['net_fund'].mean()*100:+6.2f}% | cost={g['cost'].mean()*100:4.2f}% | NET={m*100:+6.2f}% [{lo*100:+6.2f}%, {hi*100:+6.2f}%] | med={g['net'].median()*100:+6.2f}% | WR={wr:4.1f}%")

# IS (<=2025) vs OOS (2026) for SEVERE and MARGIN on +4h->+72h and +4h->+168h
print("\n=== CHRONOLOGICAL IS (2023-2025) vs OOS (2026) ===")
for gname, cats in [("SEVERE (spot+fut_usdt)", ["spot_full_delist", "futures_usdt"]), ("MARGIN", ["margin"]), ("SPOT_PAIR_REMOVAL", ["spot_pair_removal"])]:
    for w in ["drift_+4h_to_+72h", "drift_+4h_to_+168h"]:
        g = res_df[(res_df["window"] == w) & (res_df["subcat"].isin(cats))]
        for split, cond in [("IS (<=2025)", g["year"] <= 2025), ("OOS (2026)", g["year"] >= 2026)]:
            s = g[cond]
            if len(s) == 0:
                print(f"  {gname:22s} | {w:18s} | {split:11s} | N=0")
                continue
            m, lo, hi = cluster_boot_ci(s["net"], s["cluster"])
            print(f"  {gname:22s} | {w:18s} | {split:11s} | N={len(s):3d} | gross={s['gross'].mean()*100:+6.2f}% | fund={s['net_fund'].mean()*100:+6.2f}% | NET={m*100:+6.2f}% [{lo*100:+6.2f}%, {hi*100:+6.2f}%]")

# Print individual SEVERE events for auditability
print("\n=== INDIVIDUAL SEVERE DELISTING EVENTS (+4h -> +72h and +168h) ===")
sev = res_df[(res_df["subcat"].isin(["spot_full_delist", "futures_usdt"])) & (res_df["window"].isin(["imm_-1h_to_+4h", "drift_+4h_to_+72h", "drift_+4h_to_+168h"]))]
print(sev[["year", "subcat", "coin", "window", "gross", "net_fund", "net"]].to_string(index=False))
