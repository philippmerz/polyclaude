#!/usr/bin/env python3
"""Mechanism 4 — Stage 2: Pull HL 1d candles & exact hourly funding for all 22 buyback/holder-rev coins + BTC and run full IS/OOS backtest."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_bb = pd.read_csv(f"{OUT}/llama_buybacks_daily.csv")
coins = sorted(df_bb["coin"].unique().tolist())
all_coins = sorted(set(coins + ["BTC"]))

l2_df = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data/l2_spreads.csv")
spread_map = dict(zip(l2_df["coin"].astype(str).str.upper(), l2_df["spread_bps"].astype(float)))
btc_spread = spread_map.get("BTC", 0.5)

HL_URL = "https://api.hyperliquid.xyz/info"
def hl_post(payload, retries=4):
    data = json.dumps(payload).encode()
    for i in range(retries):
        try:
            req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(0.4 * (i + 1))
    return None

start_ms = int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)
end_ms = int(pd.Timestamp("2026-12-23", tz="UTC").timestamp() * 1000)

def fetch_coin(c):
    c1d = hl_post({"type": "candleSnapshot", "req": {"coin": c, "interval": "1d", "startTime": start_ms, "endTime": end_ms}}) or []
    # Funding in chunks
    fund = []
    cur = start_ms
    while cur < end_ms:
        res = hl_post({"type": "fundingHistory", "coin": c, "startTime": cur, "endTime": end_ms})
        if not res:
            break
        fund.extend(res)
        if len(res) < 500:
            break
        nxt = int(res[-1]["time"]) + 1
        if nxt <= cur:
            break
        cur = nxt
    return c, c1d, fund

cache_p = f"{OUT}/buyback_hl_panel.pkl"
if os.path.exists(cache_p):
    panel = pd.read_pickle(cache_p)
    print(f"Loaded cached buyback_hl_panel.pkl: {len(panel)} rows", flush=True)
else:
    print(f"Pulling HL 1d candles + exact hourly funding for {len(all_coins)} coins...", flush=True)
    t0 = time.time()
    rows = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_coin, c) for c in all_coins]
        for fut in as_completed(futs):
            c, c1d, fund = fut.result()
            if not c1d:
                continue
            # Aggregate hourly funding by UTC date
            f_by_d = {}
            for x in fund:
                d = pd.to_datetime(int(x["time"]), unit="ms", utc=True).strftime("%Y-%m-%d")
                f_by_d[d] = f_by_d.get(d, 0.0) + float(x["fundingRate"])
            for bar in c1d:
                d = pd.to_datetime(int(bar["t"]), unit="ms", utc=True).strftime("%Y-%m-%d")
                rows.append({
                    "date": d, "coin": c,
                    "open": float(bar["o"]), "close": float(bar["c"]),
                    "day_fund": f_by_d.get(d, 0.0),
                })
    panel = pd.DataFrame(rows).sort_values(["coin", "date"]).reset_index(drop=True)
    panel.to_pickle(cache_p)
    print(f"Saved buyback_hl_panel.pkl: {len(panel)} rows ({time.time()-t0:.1f}s)", flush=True)

# Merge with buybacks
btc = panel[panel["coin"] == "BTC"][["date", "open", "close", "day_fund"]].rename(columns={"open": "btc_open", "close": "btc_close", "day_fund": "btc_fund"})
df = panel[panel["coin"] != "BTC"].merge(btc, on="date", how="inner").merge(df_bb, on=["date", "coin"], how="left")
df["holders_rev_usd"] = df["holders_rev_usd"].fillna(0.0)
df = df.sort_values(["coin", "date"]).reset_index(drop=True)
df["year"] = pd.to_datetime(df["date"]).dt.year

# Pure protocol buybacks/fee-share (exclude L1 base-fee burns ETH/SOL/TRX/AVAX/POL)
L1_BURNS = {"ETH", "SOL", "TRX", "AVAX", "POL"}
df["is_protocol_bb"] = ~df["coin"].isin(L1_BURNS)

# Compute strictly ex-ante features on day t (observed after day t closes at 00:00 UTC -> enter at day t+2 open to allow full 24h DefiLlama lag! Or t+1 open = 00:00 UTC next day; let's test BOTH t+1 open and t+2 open!)
def add_feats(g):
    g = g.sort_values("date").copy()
    g["rev_3d"] = g["holders_rev_usd"].rolling(3, min_periods=3).mean()
    g["rev_7d"] = g["holders_rev_usd"].rolling(7, min_periods=7).mean()
    g["rev_30d_med"] = g["holders_rev_usd"].rolling(30, min_periods=20).median()
    g["surge_3d"] = g["rev_3d"] / g["rev_30d_med"].replace(0, np.nan)
    g["surge_7d"] = g["rev_7d"] / g["rev_30d_med"].replace(0, np.nan)
    # Forward returns entering at t+1 close (= t+2 open, 1 FULL DAY lag after DefiLlama bar closes -> ZERO lookahead!)
    # Hold H days: entry = close[t+1], exit = close[t+1+H]
    for H in [3, 7, 14]:
        tok_r = (g["close"].shift(-(1+H)) - g["close"].shift(-1)) / g["close"].shift(-1)
        btc_r = (g["btc_close"].shift(-(1+H)) - g["btc_close"].shift(-1)) / g["btc_close"].shift(-1)
        # Funding paid by Long Alt / Short BTC over days t+2 .. t+1+H
        tf = sum(-g["day_fund"].shift(-(1+k)) for k in range(1, H+1))
        bf = sum(+g["btc_fund"].shift(-(1+k)) for k in range(1, H+1))
        g[f"gross_{H}d"] = tok_r - btc_r
        g[f"fund_{H}d"] = tf + bf
    return g

df = pd.concat([add_feats(g) for _, g in df.groupby("coin")], ignore_index=True)

def cluster_boot_ci(vals, clusters, n_boot=3000, seed=42):
    vals = np.asarray(vals, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    if len(vals) < 5 or len(uniq) < 3:
        return float(np.mean(vals)) if len(vals) else np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    by_cl = [vals[clusters == u] for u in uniq]
    means = np.empty(n_boot)
    m = len(by_cl)
    for b in range(n_boot):
        idx = rng.integers(0, m, size=m)
        means[b] = np.concatenate([by_cl[i] for i in idx]).mean()
    return float(vals.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

print("\n================ MECHANISM 4: PROTOCOL BUYBACK / BURN SURGE STUDY ================")
print(f"Panel: {len(df)} coin-days across {df['coin'].nunique()} coins ({df['date'].min()} to {df['date'].max()})")

# Strategy 1: Non-overlapping Time-Series Buyback Surge (Long Coin / Short BTC, 1-day publication lag)
for cohort_name, mask_c in [("ALL 22 coins", df["coin"].notnull()), ("PURE PROTOCOL BUYBACKS (17 coins, ex-L1)", df["is_protocol_bb"])]:
    print(f"\n--- Cohort: {cohort_name} ---")
    for sig_col, thresh, min_usd in [("surge_3d", 2.0, 50000), ("surge_3d", 3.0, 50000), ("surge_7d", 2.0, 50000)]:
        for H in [3, 7, 14]:
            sub = df[mask_c & (df[sig_col] >= thresh) & (df["rev_3d"] >= min_usd) & df[f"gross_{H}d"].notnull()].copy()
            # Non-overlapping per coin: at least H days between entries
            trades = []
            for c, g in sub.groupby("coin"):
                last_d = None
                sp = spread_map.get(c, 5.0)
                cost = (18.0 + sp + btc_spread) / 10000.0
                for _, r in g.sort_values("date").iterrows():
                    dt = pd.Timestamp(r["date"])
                    if last_d is not None and (dt - last_d).days < H:
                        continue
                    last_d = dt
                    net = r[f"gross_{H}d"] + r[f"fund_{H}d"] - cost
                    trades.append({"date": r["date"], "ym": r["date"][:7], "year": r["year"], "coin": c, "gross": r[f"gross_{H}d"], "fund": r[f"fund_{H}d"], "cost": cost, "net": net})
            tdf = pd.DataFrame(trades)
            if len(tdf) < 10:
                continue
            m, lo, hi = cluster_boot_ci(tdf["net"], tdf["ym"])
            is_t = tdf[tdf["year"] <= 2025]
            oos_t = tdf[tdf["year"] >= 2026]
            m_is, lo_is, hi_is = cluster_boot_ci(is_t["net"], is_t["ym"]) if len(is_t) >= 5 else (np.nan, np.nan, np.nan)
            m_oos, lo_oos, hi_oos = cluster_boot_ci(oos_t["net"], oos_t["ym"]) if len(oos_t) >= 5 else (np.nan, np.nan, np.nan)
            print(f"  {sig_col}>={thresh:.0f}x H={H:2d}d | ALL N={len(tdf):3d} NET={m*100:+5.2f}% [{lo*100:+5.2f},{hi*100:+5.2f}] (g={tdf['gross'].mean()*100:+5.2f}, f={tdf['fund'].mean()*100:+4.2f}) | IS(N={len(is_t):3d})={m_is*100:+5.2f}% | OOS26(N={len(oos_t):3d})={m_oos*100:+5.2f}% [{lo_oos*100:+5.2f},{hi_oos*100:+5.2f}]")

# Strategy 2: Cross-Sectional Weekly Buyback Acceleration L/S (Long Top-3 / Short Bottom-3 among active protocol buyback coins)
print("\n--- Strategy 2: Cross-Sectional Weekly Buyback Acceleration (Long Top-3 / Short Bot-3, 1d lag) ---")
df["dow"] = pd.to_datetime(df["date"]).dt.dayofweek
mondays = sorted(df[df["dow"] == 0]["date"].unique())
ls_rows = []
for md in mondays:
    sub = df[(df["date"] == md) & df["is_protocol_bb"] & df["surge_7d"].notnull() & (df["rev_30d_med"] >= 10000) & df["gross_7d"].notnull()]
    if len(sub) < 6:
        continue
    sub = sub.sort_values("surge_7d", ascending=False)
    top = sub.head(3)
    bot = sub.tail(3)
    # Long top vs Short bot (BTC cancels out!)
    # gross_7d = tok_r - btc_r, so top.gross_7d - bot.gross_7d = top.tok_r - bot.tok_r
    # fund_7d = -tok_fund + btc_fund, so top.fund_7d - bot.fund_7d = -top.tok_fund + bot.tok_fund
    g_ret = 0.5 * (top["gross_7d"].mean() - bot["gross_7d"].mean())
    f_ret = 0.5 * (top["fund_7d"].mean() - bot["fund_7d"].mean())
    # 2 legs round-trip cost (18 bps taker + avg spread ~ 5 bps) * 0.5 (since 50% long / 50% short)
    cost = 0.5 * (18.0 + 10.0) / 10000.0
    ls_rows.append({"date": md, "year": int(md[:4]), "ym": md[:7], "n_uni": len(sub), "gross": g_ret, "fund": f_ret, "net": g_ret + f_ret - cost})

ls_df = pd.DataFrame(ls_rows)
if len(ls_df):
    for label, s in [("ALL", ls_df), ("IS (<=2025)", ls_df[ls_df["year"] <= 2025]), ("OOS (2026)", ls_df[ls_df["year"] >= 2026])]:
        if len(s) < 4:
            continue
        m, lo, hi = cluster_boot_ci(s["net"], s["ym"])
        sr = (s["net"].mean() / s["net"].std() * np.sqrt(52)) if s["net"].std() > 0 else 0
        cagr = ((1 + s["net"]).prod() ** (52 / len(s)) - 1) * 100
        print(f"  {label:12s} | wks={len(s):3d} | wk_gross={s['gross'].mean()*100:+5.2f}% | wk_fund={s['fund'].mean()*100:+5.2f}% | wk_NET={m*100:+5.2f}% [{lo*100:+5.2f},{hi*100:+5.2f}] | CAGR={cagr:+6.1f}% | SR={sr:+.2f}")
