#!/usr/bin/env python3
"""Mechanism 1 — Stage 2: Full BTC-hedged event study on On-Chain Staking Unbonding Queues (ETH Lido, ENA sENA 7d Silo, EIGEN Strategy, AAVE stkAAVE, SOL Trillium Epochs)."""
import json, os, time
import urllib.request
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_eth = pd.read_csv(f"{OUT}/eth_unbonding_daily.csv")
df_sol = pd.read_csv(f"{OUT}/sol_trillium_epochs.csv")
l2_df = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data/l2_spreads.csv")
spread_map = dict(zip(l2_df["coin"].astype(str).str.upper(), l2_df["spread_bps"].astype(float)))
btc_spread = spread_map.get("BTC", 0.5)

# Fetch HL 1d candles + exact hourly funding for ETH, ENA, EIGEN, AAVE, SOL, BTC
HL_URL = "https://api.hyperliquid.xyz/info"
def hl_post(payload, retries=5):
    data = json.dumps(payload).encode()
    for i in range(retries):
        try:
            req = urllib.request.Request(HL_URL, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(0.8 * (i + 1))
    return None

cache_u = f"{OUT}/unbond_hl_panel.pkl"
if os.path.exists(cache_u):
    hl_p = pd.read_pickle(cache_u)
else:
    # Reuse buyback_hl_panel.pkl where possible, fetch EIGEN (and any missing)
    need = ["BTC", "ETH", "ENA", "EIGEN", "AAVE", "SOL"]
    existing = pd.read_pickle(f"{OUT}/buyback_hl_panel.pkl") if os.path.exists(f"{OUT}/buyback_hl_panel.pkl") else pd.DataFrame(columns=["date","coin","open","close","day_fund"])
    have = set(existing["coin"].unique())
    rows = [existing[existing["coin"].isin(need)]]
    start_ms = int(pd.Timestamp("2024-04-01", tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp("2026-12-23", tz="UTC").timestamp() * 1000)
    for c in [x for x in need if x not in have]:
        time.sleep(0.25)
        c1d = hl_post({"type": "candleSnapshot", "req": {"coin": c, "interval": "1d", "startTime": start_ms, "endTime": end_ms}}) or []
        if not c1d:
            continue
        fund, cur = [], int(c1d[0]["t"])
        while cur < end_ms:
            time.sleep(0.15)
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
        f_by_d = {}
        for x in fund:
            d = pd.to_datetime(int(x["time"]), unit="ms", utc=True).strftime("%Y-%m-%d")
            f_by_d[d] = f_by_d.get(d, 0.0) + float(x["fundingRate"])
        r_list = []
        for bar in c1d:
            d = pd.to_datetime(int(bar["t"]), unit="ms", utc=True).strftime("%Y-%m-%d")
            r_list.append({"date": d, "coin": c, "open": float(bar["o"]), "close": float(bar["c"]), "day_fund": f_by_d.get(d, 0.0)})
        rows.append(pd.DataFrame(r_list))
        print(f"  Fetched {c}: {len(c1d)} 1d bars, {len(fund)} 1h funding", flush=True)
    hl_p = pd.concat(rows, ignore_index=True).drop_duplicates(["coin", "date"]).sort_values(["coin", "date"]).reset_index(drop=True)
    hl_p.to_pickle(cache_u)

print("HL unbonding panel coins & date ranges:")
for c, g in hl_p.groupby("coin"):
    print(f"  {c:6s}: {len(g):4d} days ({g['date'].min()} to {g['date'].max()})")

# Build helper: Short Alt / Long BTC from entry_date (close) to exit_date (close)
btc_df = hl_p[hl_p["coin"] == "BTC"].set_index("date")
coin_dfs = {c: g.set_index("date") for c, g in hl_p.groupby("coin") if c != "BTC"}

def eval_short_trades(coin, signal_dates, lag_days, hold_days, non_overlap=True):
    """For each ex-ante signal_date D, enter Short coin / Long BTC at close of D + lag_days, exit at close of D + lag_days + hold_days."""
    cdf = coin_dfs[coin]
    dates_idx = cdf.index.tolist()
    date_pos = {d: i for i, d in enumerate(dates_idx)}
    sp = spread_map.get(coin, 4.0)
    cost = (18.0 + sp + btc_spread) / 10000.0
    trades = []
    last_exit_pos = -1
    for d in sorted(set(signal_dates)):
        if d not in date_pos:
            continue
        ep = date_pos[d] + lag_days
        xp = ep + hold_days
        if xp >= len(dates_idx):
            continue
        if non_overlap and ep < last_exit_pos:
            continue
        ed, xd = dates_idx[ep], dates_idx[xp]
        if ed not in btc_df.index or xd not in btc_df.index:
            continue
        pe, px = cdf.loc[ed, "close"], cdf.loc[xd, "close"]
        bpe, bpx = btc_df.loc[ed, "close"], btc_df.loc[xd, "close"]
        tok_s = (pe - px) / pe
        btc_l = (bpx - bpe) / bpe
        # Funding over (ed, xd]: Short alt receives +day_fund, Long BTC pays -btc_fund
        hold_dates = dates_idx[ep+1 : xp+1]
        tf = float(cdf.loc[hold_dates, "day_fund"].sum())
        bf = float(-btc_df.loc[btc_df.index.intersection(hold_dates), "day_fund"].sum())
        net = tok_s + btc_l + tf + bf - cost
        last_exit_pos = xp
        trades.append({"coin": coin, "sig_date": d, "entry_date": ed, "ym": ed[:7], "year": int(ed[:4]), "gross": tok_s + btc_l, "fund": tf + bf, "cost": cost, "net": net})
    return pd.DataFrame(trades)

def boot_ci(vals, clusters, n_boot=3000, seed=42):
    vals = np.asarray(vals, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    if len(vals) < 4 or len(uniq) < 3:
        return float(np.mean(vals)) if len(vals) else np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    by_cl = [vals[clusters == u] for u in uniq]
    means = np.empty(n_boot)
    m = len(by_cl)
    for b in range(n_boot):
        idx = rng.integers(0, m, size=m)
        means[b] = np.concatenate([by_cl[i] for i in idx]).mean()
    return float(vals.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

def report_strat(label, tdf):
    if len(tdf) == 0:
        print(f"  {label:46s} | N=0")
        return
    m, lo, hi = boot_ci(tdf["net"], tdf["ym"])
    is_t = tdf[tdf["year"] <= 2025]
    oos_t = tdf[tdf["year"] >= 2026]
    m_is = is_t["net"].mean() if len(is_t) else np.nan
    m_oos, lo_oos, hi_oos = boot_ci(oos_t["net"], oos_t["ym"]) if len(oos_t) >= 4 else (oos_t["net"].mean() if len(oos_t) else np.nan, np.nan, np.nan)
    wr = (tdf["net"] > 0).mean() * 100
    print(f"  {label:46s} | N={len(tdf):3d} NET={m*100:+5.2f}% [{lo*100:+5.2f},{hi*100:+5.2f}] (g={tdf['gross'].mean()*100:+5.2f}, f={tdf['fund'].mean()*100:+4.2f}, WR={wr:4.1f}%) | IS(N={len(is_t):2d})={m_is*100:+5.2f}% | OOS26(N={len(oos_t):2d})={m_oos*100:+5.2f}% [{lo_oos*100:+5.2f},{hi_oos*100:+5.2f}]")

# --- Prepare Ethereum on-chain unbonding series (dedup by date, keep last) ---
eth = df_eth.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
print(f"\nETH on-chain unbonding panel: {len(eth)} daily snapshots ({eth['date'].iloc[0]} to {eth['date'].iloc[-1]})")
print("Summary stats (min / med / p90 / max):")
for col in ["lido_unfin", "sena_queued", "sena_staked", "eigen_staked", "stkaave_supply"]:
    s = eth[col].dropna()
    if len(s):
        print(f"  {col:16s}: min={s.min():12,.0f} | med={s.median():12,.0f} | p90={s.quantile(0.9):12,.0f} | max={s.max():12,.0f}")

# Strictly ex-ante rolling features (window 30d, NO future info!)
eth["lido_30m"] = eth["lido_unfin"].rolling(30, min_periods=15).median()
eth["lido_ratio"] = eth["lido_unfin"] / eth["lido_30m"].replace(0, np.nan)
eth["lido_d3"] = eth["lido_unfin"].diff(3)
eth["lido_d3_p85"] = eth["lido_d3"].rolling(90, min_periods=30).quantile(0.85)

eth["sena_q_pct"] = eth["sena_queued"] / eth["sena_staked"].replace(0, np.nan)
eth["sena_30m"] = eth["sena_queued"].rolling(30, min_periods=15).median()
eth["sena_ratio"] = eth["sena_queued"] / eth["sena_30m"].replace(0, np.nan)
eth["sena_d3"] = eth["sena_queued"].diff(3) / eth["sena_staked"].replace(0, np.nan)

eth["eigen_d3_pct"] = eth["eigen_staked"].pct_change(3)
eth["eigen_d7_pct"] = eth["eigen_staked"].pct_change(7)
eth["aave_d7_pct"] = eth["stkaave_supply"].pct_change(7)

print("\n================ MECHANISM 1: ON-CHAIN STAKING UNBONDING QUEUES ================")
pooled = []

# 1. ETH — Lido unfinalizedStETH()
print("\n--- 1A. ETH: Lido WithdrawalQueue unfinalizedStETH() (Short ETH / Long BTC) ---")
for lbl, mask, lag, hold in [
    ("Lido queue >= 2x 30d-med | hold [0,+5d]", eth["lido_ratio"] >= 2.0, 0, 5),
    ("Lido queue >= 2x 30d-med | hold [0,+7d]", eth["lido_ratio"] >= 2.0, 0, 7),
    ("Lido queue >= 3x 30d-med | hold [0,+7d]", eth["lido_ratio"] >= 3.0, 0, 7),
    ("Lido 3d inflow > 90d-P85 | hold [0,+5d]", (eth["lido_d3"] > eth["lido_d3_p85"]) & (eth["lido_d3"] > 20000), 0, 5),
]:
    t = eval_short_trades("ETH", eth.loc[mask, "date"], lag, hold)
    report_strat(lbl, t)
    if lbl == "Lido queue >= 2x 30d-med | hold [0,+7d]": pooled.append(t)

# 2. ENA — Ethena sENA 7.0-day Cooldown Silo
print("\n--- 1B. ENA: Ethena sENA Exact 7-Day Cooldown Silo (Short ENA / Long BTC) ---")
for lbl, mask, lag, hold in [
    ("sENA silo >= 1.5x 30d-med | front-run [0,+7d]", eth["sena_ratio"] >= 1.5, 0, 7),
    ("sENA silo >= 2.0x 30d-med | front-run [0,+7d]", eth["sena_ratio"] >= 2.0, 0, 7),
    ("sENA 3d jump >= +2% staked | front-run [0,+7d]", eth["sena_d3"] >= 0.02, 0, 7),
    ("sENA 3d jump >= +2% staked | expiry [+5,+9d]", eth["sena_d3"] >= 0.02, 5, 4),
    ("sENA silo/staked >= 8%    | hold [0,+7d]", eth["sena_q_pct"] >= 0.08, 0, 7),
]:
    t = eval_short_trades("ENA", eth.loc[mask, "date"], lag, hold)
    report_strat(lbl, t)
    if lbl == "sENA 3d jump >= +2% staked | front-run [0,+7d]": pooled.append(t)

# 3. EIGEN — EigenLayer Strategy totalShares() drops (7d/14d escrow!)
print("\n--- 1C. EIGEN: EigenLayer Strategy Staked Shares Drops (Short EIGEN / Long BTC) ---")
for lbl, mask, lag, hold in [
    ("EIGEN 3d unstake >= 1.0%  | front-run [0,+7d]", eth["eigen_d3_pct"] <= -0.01, 0, 7),
    ("EIGEN 3d unstake >= 1.0%  | expiry [+5,+10d]", eth["eigen_d3_pct"] <= -0.01, 5, 5),
    ("EIGEN 7d unstake >= 2.0%  | hold [0,+7d]", eth["eigen_d7_pct"] <= -0.02, 0, 7),
    ("EIGEN 7d unstake >= 3.0%  | hold [+5,+14d]", eth["eigen_d7_pct"] <= -0.03, 5, 9),
]:
    t = eval_short_trades("EIGEN", eth.loc[mask, "date"], lag, hold)
    report_strat(lbl, t)
    if lbl == "EIGEN 3d unstake >= 1.0%  | front-run [0,+7d]": pooled.append(t)

# 4. AAVE — stkAAVE Safety Module 20-day cooldown
print("\n--- 1D. AAVE: stkAAVE Supply Drops (Short AAVE / Long BTC) ---")
for lbl, mask, lag, hold in [
    ("stkAAVE 7d drop >= 0.5%   | hold [0,+7d]", eth["aave_d7_pct"] <= -0.005, 0, 7),
    ("stkAAVE 7d drop >= 1.0%   | hold [0,+7d]", eth["aave_d7_pct"] <= -0.010, 0, 7),
]:
    t = eval_short_trades("AAVE", eth.loc[mask, "date"], lag, hold)
    report_strat(lbl, t)

# 5. SOL — Solana Trillium 521 Epochs (Epoch Boundary Net Stake Deactivation!)
print("\n--- 1E. SOL: Solana Epoch Boundary Net Stake Drops (Short SOL / Long BTC) ---")
sol = df_sol.sort_values("epoch").reset_index(drop=True)
sol["d_stake"] = sol["total_active_stake"].diff(1)
sol["d_stake_pct"] = sol["total_active_stake"].pct_change(1)
sol["date"] = pd.to_datetime(sol["min_ts"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
sol["d_p15"] = sol["d_stake"].rolling(40, min_periods=20).quantile(0.15)
for lbl, mask, lag, hold in [
    ("SOL epoch net drop > 1M SOL   | hold [0,+3d]", sol["d_stake"] <= -1e6, 0, 3),
    ("SOL epoch net drop > 2M SOL   | hold [0,+3d]", sol["d_stake"] <= -2e6, 0, 3),
    ("SOL epoch net drop > 2M SOL   | hold [0,+7d]", sol["d_stake"] <= -2e6, 0, 7),
    ("SOL epoch drop < 40ep-P15     | hold [0,+3d]", (sol["d_stake"] < sol["d_p15"]) & (sol["d_stake"] < 0), 0, 3),
]:
    t = eval_short_trades("SOL", sol.loc[mask, "date"], lag, hold)
    report_strat(lbl, t)
    if lbl == "SOL epoch net drop > 2M SOL   | hold [0,+3d]": pooled.append(t)

# Pooled Multi-Asset Unbonding Wave Portfolio
if pooled:
    p_df = pd.concat(pooled, ignore_index=True)
    print("\n--- 1F. POOLED MULTI-ASSET UNBONDING-QUEUE PORTFOLIO (ETH+ENA+EIGEN+SOL) ---")
    report_strat("POOLED Unbonding Waves (BTC-hedged short)", p_df)
    p_df.to_csv(f"{OUT}/unbonding_pooled_trades.csv", index=False)
