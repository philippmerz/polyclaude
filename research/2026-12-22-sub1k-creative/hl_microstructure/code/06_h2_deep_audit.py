#!/usr/bin/env python3
"""
06_h2_deep_audit.py
Ruthless institutional-grade audit of Hypothesis 2 (4h & 1h Liquidation-Cascade Crash Reversion):
  1. Calendar-time / date-clustered event audit (collapsing simultaneous flash-crash triggers)
  2. Top-day concentration test (drop top 1, 3, 5 days)
  3. Sub-period (quarterly) stability across 2024-Q4 .. 2026-Q4
  4. Liquidity-tier & delisted-coin decomposition
  5. Idiosyncratic (non-BTC-crash) vs market-wide crash decomposition
  6. Realistic $1,000 portfolio simulation (capped concurrent slots, exact fees/spreads/funding)
  7. Execution-delay (t+2 open) & 2x-cost stress tests
"""
import numpy as np
import pandas as pd

OLD_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
NEW_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"

meta = pd.read_csv(f"{OLD_D}/universe_meta.csv").set_index("coin")
spreads = pd.read_csv(f"{OLD_D}/l2_spreads.csv").set_index("coin")
c4h = pd.read_pickle(f"{OLD_D}/candles_4h.pkl")
f1h_old = pd.read_pickle(f"{OLD_D}/funding_1h.pkl")
f1h_new = pd.read_pickle(f"{NEW_D}/hl_funding_1h.pkl")
f1h_all = dict(f1h_old); f1h_all.update(f1h_new)

TAKER_BPS = 4.5

def get_hs(coin):
    if coin in spreads.index and pd.notna(spreads.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (spreads.loc[coin, "buy50_slip_bps"] + spreads.loc[coin, "sell50_slip_bps"]))
    return 6.0

def get_tier(coin):
    if coin not in meta.index: return "other"
    if bool(meta.loc[coin, "is_delisted"]): return "delisted"
    v = float(meta.loc[coin, "day_ntl_vlm"]) if pd.notna(meta.loc[coin, "day_ntl_vlm"]) else 0.0
    if v >= 1e7: return ">$10M"
    if v >= 1e6: return "$1M-$10M"
    if v >= 1e5: return "$100k-$1M"
    return "<$100k"

def block_bootstrap_ci(series, block_len=5, n_boot=2000, seed=42):
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 8: return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block_len))
    means = np.empty(n_boot)
    for i in range(n_boot):
        starts = rng.integers(0, max(1, n - block_len + 1), size=nb)
        idx = np.concatenate([np.arange(s, min(s + block_len, n)) for s in starts])[:n]
        means[i] = arr[idx].mean()
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))

# Build full 4h panel
btc = c4h["BTC"][["t", "o", "h", "l", "c"]].sort_values("t").reset_index(drop=True)
btc["btc_ret"] = btc["c"].pct_change()
btc["btc_z"] = btc["btc_ret"] / btc["btc_ret"].rolling(60, min_periods=20).std().shift(1).replace(0, np.nan)
btc_ref = btc[["t", "o", "c", "btc_ret", "btc_z"]].rename(columns={"o": "btc_o", "c": "btc_c"})

BAR_MS = 14400_000
rows = []
for coin, df in c4h.items():
    if coin == "BTC" or len(df) < 100: continue
    m = df[["t", "o", "h", "l", "c", "v"]].sort_values("t").merge(btc_ref, on="t", how="inner")
    if len(m) < 100: continue
    m["ret"] = m["c"] / m["o"] - 1.0
    m["ret_cc"] = m["c"].pct_change()
    m["rel_ret"] = m["ret"] - (m["btc_c"] / m["btc_o"] - 1.0)
    m["sigma"] = m["ret_cc"].rolling(60, min_periods=20).std().shift(1)
    m["rel_sigma"] = m["rel_ret"].rolling(60, min_periods=20).std().shift(1)
    m["vol_med"] = m["v"].rolling(60, min_periods=20).median().shift(1)
    m["z_ret"] = m["ret"] / m["sigma"].replace(0, np.nan)
    m["z_rel"] = m["rel_ret"] / m["rel_sigma"].replace(0, np.nan)
    m["vol_ratio"] = m["v"] / m["vol_med"].replace(0, np.nan)

    # Funding
    if coin in f1h_all and len(f1h_all[coin]) > 50:
        fdf = f1h_all[coin][["time", "fundingRate"]].copy()
        fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
        fmap = fdf.groupby("hr")["fundingRate"].last()
        hrs = (m["t"] // 3600_000) * 3600_000
        bar_fr = hrs.map(fmap).fillna(0.0)
        m["fr_ann"] = bar_fr * 8760 * 100.0
        m["bar_fr_bps"] = bar_fr * 4.0 * 1e4
    else:
        m["fr_ann"] = np.nan
        m["bar_fr_bps"] = 0.0

    next_ok = (m["t"].shift(-1) - m["t"]) == BAR_MS
    for h in [2, 6]:
        ok_h = ((m["t"].shift(-h) - m["t"]) == h * BAR_MS) & next_ok
        m[f"r_alt_{h}"] = np.where(ok_h, ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_{h}"] = np.where(ok_h, ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4, np.nan)
        # 1-bar delayed entry: t+2 OPEN -> t+h+1 CLOSE
        ok_d = ((m["t"].shift(-(h+1)) - m["t"]) == (h+1) * BAR_MS) & ((m["t"].shift(-2) - m["t"]) == 2 * BAR_MS)
        m[f"r_alt_d_{h}"] = np.where(ok_d, ((m["c"].shift(-(h+1)) / m["o"].shift(-2)) - 1.0) * 1e4, np.nan)
        m[f"r_btc_d_{h}"] = np.where(ok_d, ((m["btc_c"].shift(-(h+1)) / m["btc_o"].shift(-2)) - 1.0) * 1e4, np.nan)
        m[f"fund_{h}"] = np.where(ok_h, sum(m["bar_fr_bps"].shift(-k).fillna(0.0) for k in range(1, h+1)), np.nan)

    m["coin"] = coin
    m["hs"] = get_hs(coin)
    m["tier"] = get_tier(coin)
    rows.append(m)

p4 = pd.concat(rows, ignore_index=True)
p4["dt"] = pd.to_datetime(p4["t"], unit="ms", utc=True)
p4["date"] = p4["dt"].dt.strftime("%Y-%m-%d")
p4["quarter"] = p4["dt"].dt.tz_localize(None).dt.to_period("Q").astype(str)
SPLIT_MS = int(pd.Timestamp("2026-01-01", tz="UTC").timestamp() * 1000)
p4["is_oos"] = p4["t"] >= SPLIT_MS

def audit_signal(name, mask, h=6, hedged=True, cost_mult=1.0, delayed=False):
    col_a = f"r_alt_d_{h}" if delayed else f"r_alt_{h}"
    col_b = f"r_btc_d_{h}" if delayed else f"r_btc_{h}"
    sub = p4[mask].dropna(subset=[col_a, col_b]).sort_values(["coin", "t"]).copy()
    keep, last_t = [], {}
    for idx, row in sub[["coin", "t"]].iterrows():
        c, ts = row["coin"], row["t"]
        if c not in last_t or ts - last_t[c] >= h * BAR_MS:
            keep.append(idx); last_t[c] = ts
    sub = sub.loc[keep].copy()

    ra, rb = sub[col_a].to_numpy(), sub[col_b].to_numpy()
    fn = -sub[f"fund_{h}"].to_numpy()
    hs = sub["hs"].to_numpy()
    if hedged:
        gr = ra - rb
        cost = cost_mult * (2.0 * (TAKER_BPS + hs) + 2.0 * (TAKER_BPS + 0.15))
    else:
        gr = ra
        cost = cost_mult * (2.0 * (TAKER_BPS + hs))
    sub["gross"] = gr
    sub["fund_pnl"] = fn
    sub["net"] = gr + fn - cost

    print(f"\n{'='*90}")
    print(f"DEEP AUDIT: {name} (h={h*4}h, hedged={hedged}, cost_mult={cost_mult}x, delayed={delayed})")
    print(f"{'='*90}")

    for sp, msk in [("IS (2024-25)", ~sub["is_oos"]), ("OOS (2026)", sub["is_oos"])]:
        s = sub[msk]
        bar_ew = s.groupby("t").agg(n_coins=("net","size"), net=("net","mean"), gross=("gross","mean"), date=("date","first")).reset_index().sort_values("t")
        day_ew = s.groupby("date").agg(n_trades=("net","size"), net=("net","mean")).reset_index().sort_values("date")
        ci_bar = block_bootstrap_ci(bar_ew["net"].to_numpy(), block_len=3)
        ci_day = block_bootstrap_ci(day_ew["net"].to_numpy(), block_len=3)
        print(f"\n  [{sp}] Raw trades={len(s)}, Distinct 4h bars={len(bar_ew)}, Distinct calendar days={len(day_ew)}")
        print(f"    Naive trade-level mean : {s['net'].mean():+7.1f} bps (med={s['net'].median():+6.1f}, WR={(s['net']>0).mean()*100:.1f}%, min={s['net'].min():+.0f} bps)")
        print(f"    4h-bar EW basket mean  : {bar_ew['net'].mean():+7.1f} bps (med={bar_ew['net'].median():+6.1f}, 95% CI=[{ci_bar[0]:+6.1f}, {ci_bar[1]:+6.1f}], WR={(bar_ew['net']>0).mean()*100:.1f}%)")
        print(f"    Day EW basket mean     : {day_ew['net'].mean():+7.1f} bps (med={day_ew['net'].median():+6.1f}, 95% CI=[{ci_day[0]:+6.1f}, {ci_day[1]:+6.1f}])")
        day_ew["contrib_raw"] = day_ew["n_trades"] * day_ew["net"]
        top5 = day_ew.sort_values("contrib_raw", ascending=False).head(5)
        print(f"    Top 5 days by trade-weighted contribution:")
        for _, r in top5.iterrows():
            print(f"      {r['date']}: n_trades={int(r['n_trades']):3d}, mean_net={r['net']:+7.1f} bps")
        for k in [1, 3, 5]:
            drop_dates = set(day_ew.sort_values("contrib_raw", ascending=False).head(k)["date"])
            s_ex = s[~s["date"].isin(drop_dates)]
            b_ex = bar_ew[~bar_ew["date"].isin(drop_dates)]
            print(f"    Ex-Top-{k} days: trade_mean={s_ex['net'].mean():+7.1f} bps (N={len(s_ex)}), 4h-bar_EW={b_ex['net'].mean():+7.1f} bps (bars={len(b_ex)})")

    print("\n  Quarterly Stability (4h-bar EW mean & trade-level mean):")
    q_rows = []
    for q, g in sub.groupby("quarter"):
        bew = g.groupby("t")["net"].mean()
        q_rows.append((q, len(g), len(bew), g["net"].mean(), bew.mean(), (bew > 0).mean()*100))
    print(pd.DataFrame(q_rows, columns=["Quarter","Trades","Bars","TradeMean","BarEWMean","BarWR%"]).round(1).to_string(index=False))

    print("\n  Liquidity Tier & Delisted Breakdown (IS / OOS trade mean bps):")
    for tier in [">$10M", "$1M-$10M", "$100k-$1M", "<$100k", "delisted"]:
        gi = sub[(sub["tier"]==tier) & (~sub["is_oos"])]
        go = sub[(sub["tier"]==tier) & (sub["is_oos"])]
        print(f"    {tier:10s} | IS: N={len(gi):4d} net={gi['net'].mean() if len(gi) else np.nan:+7.1f} | OOS: N={len(go):4d} net={go['net'].mean() if len(go) else np.nan:+7.1f}")

    print("\n  BTC-Crash vs Non-BTC-Crash Days (btc_z < -2.0 vs >= -2.0):")
    for lbl, cond in [("BTC crash (btc_z < -2)", sub["btc_z"] < -2.0), ("Normal BTC (btc_z >= -2)", sub["btc_z"] >= -2.0)]:
        gi = sub[cond & (~sub["is_oos"])]
        go = sub[cond & (sub["is_oos"])]
        bi = gi.groupby("t")["net"].mean()
        bo = go.groupby("t")["net"].mean()
        print(f"    {lbl:25s} | IS: bars={len(bi):3d} N={len(gi):4d} barEW={bi.mean() if len(bi) else np.nan:+7.1f} | OOS: bars={len(bo):3d} N={len(go):4d} barEW={bo.mean() if len(bo) else np.nan:+7.1f}")

    return sub

m_crash4 = (p4["z_ret"] < -4.0) & (p4["vol_ratio"] > 2.5)
m_idio4  = (p4["z_rel"] < -4.0) & (p4["vol_ratio"] > 2.5)

sub_c4 = audit_signal("4h Crash z<-4 + vol>2.5x (BTC-hedged)", m_crash4, h=6, hedged=True)
audit_signal("4h Crash z<-4 + vol>2.5x DELAYED 1-BAR (4h late!)", m_crash4, h=6, hedged=True, delayed=True)
audit_signal("4h Crash z<-4 + vol>2.5x 2x-COST STRESS", m_crash4, h=6, hedged=True, cost_mult=2.0)
sub_i4 = audit_signal("4h Idio Crash z_rel<-4 + vol>2.5x (BTC-hedged)", m_idio4, h=6, hedged=True)

print("\n" + "="*90)
print("REALISTIC $1,000 PORTFOLIO SIMULATION (Max 5 concurrent slots, $100/leg = 10% equity per slot)")
print("="*90)

def sim_portfolio(sub_df, leg_frac=0.10, max_slots=5, hold_bars=6, rank_col="z_ret"):
    all_ts = np.sort(p4["t"].unique())
    split_ts = SPLIT_MS
    for sp, ts_arr in [("IS (2024-25)", all_ts[all_ts < split_ts]), ("OOS (2026)", all_ts[all_ts >= split_ts])]:
        eq = 1000.0
        eq_curve = []
        active = []
        s_sp = sub_df[(sub_df["t"] >= ts_arr[0]) & (sub_df["t"] <= ts_arr[-1])].copy()
        by_t = {t: g.sort_values(rank_col, ascending=True) for t, g in s_sp.groupby("t")}
        n_taken = 0
        days_span = (ts_arr[-1] - ts_arr[0]) / (86400_000.0)
        for ts in ts_arr:
            still = []
            for ex_t, pnl_usd in active:
                if ts >= ex_t:
                    eq += pnl_usd
                else:
                    still.append((ex_t, pnl_usd))
            active = still
            if ts in by_t and len(active) < max_slots:
                cands = by_t[ts]
                for _, row in cands.iterrows():
                    if len(active) >= max_slots: break
                    leg_usd = eq * leg_frac
                    pnl_usd = leg_usd * (row["net"] / 1e4)
                    active.append((ts + hold_bars * BAR_MS, pnl_usd))
                    n_taken += 1
            eq_curve.append((ts, eq))
        for _, pnl_usd in active:
            eq += pnl_usd
        ec = pd.DataFrame(eq_curve, columns=["t", "eq"])
        ec["date"] = pd.to_datetime(ec["t"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
        daily = ec.groupby("date")["eq"].last()
        dret = daily.pct_change().dropna()
        cagr = ((eq / 1000.0) ** (365.0 / days_span) - 1.0) * 100.0
        sharpe = (dret.mean() / dret.std() * np.sqrt(365)) if dret.std() > 0 else 0.0
        peak = daily.cummax()
        maxdd = ((daily / peak) - 1.0).min() * 100.0
        ci_d = block_bootstrap_ci(dret.to_numpy() * 365 * 100, block_len=5)
        print(f"  [{sp:12s}] Trades={n_taken:4d}, EndEq=USD {eq:7.2f}, CAGR={cagr:+6.1f}%, AnnRet95%CI=[{ci_d[0]:+6.1f}%, {ci_d[1]:+6.1f}%], Sharpe={sharpe:+.2f}, MaxDD={maxdd:+.1f}%")

print("\nVariant A: 4h Crash z<-4 + vol>2.5x (BTC-hedged, 24h hold, all coins, rank by z_ret):")
sim_portfolio(sub_c4, leg_frac=0.10, max_slots=5, hold_bars=6, rank_col="z_ret")

print("\nVariant B: 4h Crash z<-4 + vol>2.5x (BTC-hedged, 24h hold, LIQUID ONLY >$1M/day):")
sim_portfolio(sub_c4[sub_c4["tier"].isin([">$10M", "$1M-$10M"])], leg_frac=0.10, max_slots=5, hold_bars=6, rank_col="z_ret")

print("\nVariant C: 4h Idio Crash z_rel<-4 + vol>2.5x (BTC-hedged, 24h hold, all coins):")
sim_portfolio(sub_i4, leg_frac=0.10, max_slots=5, hold_bars=6, rank_col="z_rel")
