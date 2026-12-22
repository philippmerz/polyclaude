#!/usr/bin/env python3
"""
03_h2_liquidation_cascade.py
Hypothesis 2: Forced Liquidation-Cascade / Extreme Wick Overreaction Reversion (4h 2.3yr + 1h 208d).
Zero survivorship bias (includes 57 delisted coins in 4h, 5 delisted in 1h).
Strict zero lookahead (signal at bar t close -> entry at t+1 OPEN, plus 1-bar delay stress).
Exact HL Tier 0 costs (4.5 bps taker / 1.5 bps maker + empirical $50 L2 half-spread + exact hourly funding).
"""
import numpy as np
import pandas as pd

OLD_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
NEW_D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"

meta = pd.read_csv(f"{OLD_D}/universe_meta.csv").set_index("coin")
spreads = pd.read_csv(f"{OLD_D}/l2_spreads.csv").set_index("coin")
c4h = pd.read_pickle(f"{OLD_D}/candles_4h.pkl")
f1h_old = pd.read_pickle(f"{OLD_D}/funding_1h.pkl")
hl1h = pd.read_pickle(f"{NEW_D}/hl_1h.pkl")
f1h_new = pd.read_pickle(f"{NEW_D}/hl_funding_1h.pkl")

# Merge funding dictionaries
f1h_all = dict(f1h_old)
f1h_all.update(f1h_new)

TAKER_BPS = 4.5
MAKER_BPS = 1.5

def get_half_spread(coin):
    if coin in spreads.index and pd.notna(spreads.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (spreads.loc[coin, "buy50_slip_bps"] + spreads.loc[coin, "sell50_slip_bps"]))
    return 6.0  # conservative fallback for delisted coins

def block_bootstrap_ci(series, block_len=5, n_boot=1000, seed=42):
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 10:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block_len))
    means = np.empty(n_boot)
    for i in range(n_boot):
        starts = rng.integers(0, max(1, n - block_len + 1), size=n_blocks)
        idx = np.concatenate([np.arange(s, min(s + block_len, n)) for s in starts])[:n]
        means[i] = arr[idx].mean()
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))

def build_cascade_panel(candles_dict, bar_ms, vol_win=60, split_ts_str="2026-01-01"):
    btc = candles_dict["BTC"][["t", "o", "h", "l", "c"]].copy()
    btc = btc.sort_values("t").reset_index(drop=True)
    btc["btc_ret"] = btc["c"].pct_change()
    btc["btc_vol"] = btc["btc_ret"].rolling(vol_win, min_periods=20).std()
    btc["btc_z"] = btc["btc_ret"] / btc["btc_vol"].replace(0, np.nan)
    btc_ref = btc[["t", "o", "c", "btc_ret", "btc_z"]].rename(columns={"o": "btc_o", "c": "btc_c"})

    rows = []
    for coin, df in candles_dict.items():
        if coin == "BTC" or len(df) < 100:
            continue
        m = df[["t", "o", "h", "l", "c", "v"]].sort_values("t").merge(btc_ref, on="t", how="inner")
        if len(m) < 100:
            continue
        m["ret"] = m["c"] / m["o"] - 1.0  # bar return (strictly within bar t)
        m["ret_cc"] = m["c"].pct_change()
        m["rel_ret"] = m["ret"] - (m["btc_c"] / m["btc_o"] - 1.0)
        # Causal rolling volatility & volume baseline (shifted by 1 so bar t's own spike doesn't inflate sigma!)
        m["sigma"] = m["ret_cc"].rolling(vol_win, min_periods=20).std().shift(1)
        m["rel_sigma"] = m["rel_ret"].rolling(vol_win, min_periods=20).std().shift(1)
        m["vol_med"] = m["v"].rolling(vol_win, min_periods=20).median().shift(1)
        m["z_ret"] = m["ret"] / m["sigma"].replace(0, np.nan)
        m["z_rel"] = m["rel_ret"] / m["rel_sigma"].replace(0, np.nan)
        m["vol_ratio"] = m["v"] / m["vol_med"].replace(0, np.nan)

        # Wick geometry (bar t)
        body_lo = np.minimum(m["o"], m["c"])
        body_hi = np.maximum(m["o"], m["c"])
        rng = (m["h"] - m["l"]).replace(0, np.nan)
        m["lower_wick"] = (body_lo - m["l"]) / m["c"]
        m["upper_wick"] = (m["h"] - body_hi) / m["c"]
        m["close_pos"] = (m["c"] - m["l"]) / rng  # 0 = closed at low, 1 = closed at high

        # Trailing hourly funding (annualized %) BEFORE bar t close, and forward funding during hold
        has_fund = coin in f1h_all and len(f1h_all[coin]) > 50
        if has_fund:
            fdf = f1h_all[coin][["time", "fundingRate"]].copy()
            fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
            fmap = fdf.groupby("hr")["fundingRate"].last()
            # Map bar start hour
            hrs = (m["t"] // 3600_000) * 3600_000
            # Trailing 4h mean annualized funding (strictly causal)
            bar_fr = hrs.map(fmap).fillna(0.0)
            m["fr_ann"] = bar_fr.rolling(max(1, int(4 * 3600_000 // bar_ms)), min_periods=1).mean() * 8760 * 100.0
            m["bar_fr_bps"] = bar_fr * (bar_ms / 3600_000.0) * 1e4
        else:
            m["fr_ann"] = np.nan
            m["bar_fr_bps"] = 0.0
        m["has_fund"] = has_fund

        # Forward returns from t+1 OPEN to t+H CLOSE (strictly zero lookahead!)
        dt_next = m["t"].shift(-1) - m["t"]
        next_ok = (dt_next == bar_ms)
        horizons = [1, 2, 3, 6] if bar_ms == 14400_000 else [4, 8, 12, 24]
        for h in horizons:
            ok_h = ((m["t"].shift(-h) - m["t"]) == h * bar_ms) & next_ok
            r_alt = ((m["c"].shift(-h) / m["o"].shift(-1)) - 1.0) * 1e4
            r_btc = ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4
            # Also 1-bar delayed entry (t+2 OPEN -> t+h+1 CLOSE)
            ok_d = ((m["t"].shift(-(h+1)) - m["t"]) == (h+1) * bar_ms) & ((m["t"].shift(-2) - m["t"]) == 2 * bar_ms)
            r_alt_d = ((m["c"].shift(-(h+1)) / m["o"].shift(-2)) - 1.0) * 1e4
            r_btc_d = ((m["btc_c"].shift(-(h+1)) / m["btc_o"].shift(-2)) - 1.0) * 1e4
            f_sum = sum(m["bar_fr_bps"].shift(-k).fillna(0.0) for k in range(1, h + 1))

            m[f"r_alt_{h}"] = np.where(ok_h, r_alt, np.nan)
            m[f"r_btc_{h}"] = np.where(ok_h, r_btc, np.nan)
            m[f"r_alt_d_{h}"] = np.where(ok_d, r_alt_d, np.nan)
            m[f"r_btc_d_{h}"] = np.where(ok_d, r_btc_d, np.nan)
            m[f"fund_{h}"] = np.where(ok_h, f_sum, np.nan)

        m["coin"] = coin
        m["half_spread"] = get_half_spread(coin)
        m["is_delisted"] = bool(meta.loc[coin, "is_delisted"]) if coin in meta.index else False
        rows.append(m)

    panel = pd.concat(rows, ignore_index=True)
    split_ms = int(pd.Timestamp(split_ts_str, tz="UTC").timestamp() * 1000)
    panel["is_oos"] = panel["t"] >= split_ms
    return panel

def run_test(panel, name, mask, direction, horizon, bar_ms, hedged=True, delayed=False):
    col_a = f"r_alt_d_{horizon}" if delayed else f"r_alt_{horizon}"
    col_b = f"r_btc_d_{horizon}" if delayed else f"r_btc_{horizon}"
    sub = panel[mask].dropna(subset=[col_a, col_b]).copy()
    if len(sub) == 0:
        return None
    # Non-overlapping per coin
    sub = sub.sort_values(["coin", "t"])
    keep, last_t = [], {}
    gap_ms = horizon * bar_ms
    for idx, row in sub[["coin", "t"]].iterrows():
        c, ts = row["coin"], row["t"]
        if c not in last_t or ts - last_t[c] >= gap_ms:
            keep.append(idx)
            last_t[c] = ts
    sub = sub.loc[keep].copy()

    ra = sub[col_a].to_numpy()
    rb = sub[col_b].to_numpy()
    fund = sub[f"fund_{horizon}"].to_numpy()
    hs = sub["half_spread"].to_numpy()
    if hedged:
        gross = direction * (ra - rb)
        cost_t = 2.0 * (TAKER_BPS + hs) + 2.0 * (TAKER_BPS + 0.15)
        cost_m = 4.0 * MAKER_BPS
    else:
        gross = direction * ra
        cost_t = 2.0 * (TAKER_BPS + hs)
        cost_m = 2.0 * MAKER_BPS
    fund_pnl = -direction * fund
    net_t = gross + fund_pnl - cost_t
    net_m = gross + fund_pnl - cost_m
    sub["gross"] = gross
    sub["fund_pnl"] = fund_pnl
    sub["net_t"] = net_t
    sub["net_m"] = net_m

    res = {"name": name, "h": horizon, "hedged": hedged}
    for sp, msk in [("IS", ~sub["is_oos"]), ("OOS", sub["is_oos"])]:
        s = sub[msk].sort_values("t")
        if len(s) < 5:
            res[sp] = {"n": len(s), "gr": np.nan, "nt": np.nan, "ci": (np.nan, np.nan), "wr": np.nan, "nm": np.nan}
        else:
            res[sp] = {
                "n": len(s),
                "coins": s["coin"].nunique(),
                "gr": float(s["gross"].mean()),
                "fn": float(s["fund_pnl"].mean()),
                "nt": float(s["net_t"].mean()),
                "nm": float(s["net_m"].mean()),
                "ci": block_bootstrap_ci(s["net_t"].to_numpy(), block_len=5),
                "wr": float((s["net_t"] > 0).mean() * 100),
                "med": float(s["net_t"].median()),
            }
    return res, sub

def print_table(title, tests, panel, bar_ms):
    print(f"\n=== {title} ===")
    print(f"{'Strategy':36s} {'H':>2s} | {'IS_N':>5s} {'IS_Gr':>7s} {'IS_Net':>7s} | {'OOS_N':>5s} {'OOS_Gr':>7s} {'OOS_Net':>7s} {'OOS_95%CI':>18s} {'WR%':>5s}")
    saved = {}
    for name, mask, d, h, hedged in tests:
        out = run_test(panel, name, mask, d, h, bar_ms, hedged=hedged)
        if out is None: continue
        r, sub = out
        saved[name + f"_h{h}"] = (r, sub)
        i, o = r["IS"], r["OOS"]
        if o["n"] < 10: continue
        ci = o["ci"]
        print(f"{name:36s} {h:2d} | {i['n']:5d} {i['gr']:+7.1f} {i['nt']:+7.1f} | {o['n']:5d} {o['gr']:+7.1f} {o['nt']:+7.1f} [{ci[0]:+7.1f},{ci[1]:+7.1f}] {o['wr']:5.1f}")
    return saved

print("Building 4h survivorship-free panel (216 coins, Sep 2024 - Dec 2026, OOS >= 2026-01-01)...")
p4 = build_cascade_panel(c4h, 14400_000, vol_win=60, split_ts_str="2026-01-01")
print(f"4h panel: {len(p4):,} rows, {p4['coin'].nunique()} coins (delisted={p4.groupby('coin')['is_delisted'].first().sum()})")

tests_4h = [
    # 2A: Crash Reversion (Long Alt / Short BTC)
    ("Crash z<-3 + vol>2.5x (hedged)",     (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.5),  +1.0, 2, True),
    ("Crash z<-3 + vol>2.5x (hedged)",     (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.5),  +1.0, 6, True),
    ("Crash z<-4 + vol>2.5x (hedged)",     (p4["z_ret"] < -4.0) & (p4["vol_ratio"] > 2.5),  +1.0, 2, True),
    ("Crash z<-4 + vol>2.5x (hedged)",     (p4["z_ret"] < -4.0) & (p4["vol_ratio"] > 2.5),  +1.0, 6, True),
    ("Crash z<-3 + vol>2.5x (UNHEDGED)",   (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.5),  +1.0, 6, False),
    # 2A-filtered: Crowded-long flush (fr_ann > 0% before crash) vs death spiral (fr_ann <= -50%)
    ("Crash z<-3 + fr>0% (long flush)",    (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.0) & (p4["fr_ann"] > 0), +1.0, 2, True),
    ("Crash z<-3 + fr>0% (long flush)",    (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.0) & (p4["fr_ann"] > 0), +1.0, 6, True),
    ("Crash z<-3 + fr>-50% (no spiral)",   (p4["z_ret"] < -3.0) & (p4["vol_ratio"] > 2.0) & (p4["fr_ann"] > -50), +1.0, 6, True),
    # 2B: Squeeze Fade (Short Alt / Long BTC)
    ("Squeeze z>+3 + vol>2.5x (hedged)",   (p4["z_ret"] > 3.0) & (p4["vol_ratio"] > 2.5),   -1.0, 2, True),
    ("Squeeze z>+3 + vol>2.5x (hedged)",   (p4["z_ret"] > 3.0) & (p4["vol_ratio"] > 2.5),   -1.0, 6, True),
    ("Squeeze z>+4 + vol>2.5x (hedged)",   (p4["z_ret"] > 4.0) & (p4["vol_ratio"] > 2.5),   -1.0, 2, True),
    ("Squeeze z>+4 + vol>2.5x (hedged)",   (p4["z_ret"] > 4.0) & (p4["vol_ratio"] > 2.5),   -1.0, 6, True),
    ("Squeeze z>+5 + vol>3x (hedged)",     (p4["z_ret"] > 5.0) & (p4["vol_ratio"] > 3.0),   -1.0, 6, True),
    ("Squeeze z>+3 + fr<-20% (sh sqz)",    (p4["z_ret"] > 3.0) & (p4["vol_ratio"] > 2.0) & (p4["fr_ann"] < -20), -1.0, 6, True),
    ("Squeeze z>+3 + fr>+20% (fomo)",      (p4["z_ret"] > 3.0) & (p4["vol_ratio"] > 2.0) & (p4["fr_ann"] > 20),  -1.0, 6, True),
    # 2C: Liquidation Wick Rejection Bars
    ("Lower wick >4% + recov>0.35 (L)",    (p4["lower_wick"] > 0.04) & (p4["close_pos"] > 0.35) & (p4["vol_ratio"] > 2.0), +1.0, 2, True),
    ("Lower wick >4% + recov>0.35 (L)",    (p4["lower_wick"] > 0.04) & (p4["close_pos"] > 0.35) & (p4["vol_ratio"] > 2.0), +1.0, 6, True),
    ("Upper wick >4% + rej<0.65 (S)",      (p4["upper_wick"] > 0.04) & (p4["close_pos"] < 0.65) & (p4["vol_ratio"] > 2.0), -1.0, 2, True),
    ("Upper wick >4% + rej<0.65 (S)",      (p4["upper_wick"] > 0.04) & (p4["close_pos"] < 0.65) & (p4["vol_ratio"] > 2.0), -1.0, 6, True),
    ("Upper wick >6% + rej<0.50 (S)",      (p4["upper_wick"] > 0.06) & (p4["close_pos"] < 0.50) & (p4["vol_ratio"] > 2.0), -1.0, 6, True),
    # 2D: Idiosyncratic vs Market-Wide Cascade
    ("Idio crash z_rel<-4 + vol>2.5 (L)",  (p4["z_rel"] < -4.0) & (p4["vol_ratio"] > 2.5),  +1.0, 6, True),
    ("Idio pump  z_rel>+4 + vol>2.5 (S)",  (p4["z_rel"] > 4.0) & (p4["vol_ratio"] > 2.5),   -1.0, 6, True),
    ("Mkt flush btc_z<-2.5 + alt<-4% (L)", (p4["btc_z"] < -2.5) & (p4["ret"] < -0.04),      +1.0, 2, False),
    ("Mkt flush btc_z<-2.5 + alt<-4% (L)", (p4["btc_z"] < -2.5) & (p4["ret"] < -0.04),      +1.0, 6, False),
]
saved_4h = print_table("H2 ON 4H PANEL (216 coins incl 57 delisted; IS=2024-25, OOS=2026)", tests_4h, p4, 14400_000)

print("\nBuilding 1h panel (83 coins incl 5 delisted, May-Dec 2026, OOS >= 2026-09-15)...")
p1 = build_cascade_panel(hl1h, 3600_000, vol_win=120, split_ts_str="2026-09-15")
print(f"1h panel: {len(p1):,} rows, {p1['coin'].nunique()} coins")

tests_1h = [
    ("1h Crash z<-4 + vol>3x (hedged)",    (p1["z_ret"] < -4.0) & (p1["vol_ratio"] > 3.0),  +1.0, 4, True),
    ("1h Crash z<-4 + vol>3x (hedged)",    (p1["z_ret"] < -4.0) & (p1["vol_ratio"] > 3.0),  +1.0, 12, True),
    ("1h Crash z<-4 + fr>0% (flush)",      (p1["z_ret"] < -4.0) & (p1["vol_ratio"] > 2.5) & (p1["fr_ann"] > 0), +1.0, 12, True),
    ("1h Squeeze z>+4 + vol>3x (hedged)",  (p1["z_ret"] > 4.0) & (p1["vol_ratio"] > 3.0),   -1.0, 4, True),
    ("1h Squeeze z>+4 + vol>3x (hedged)",  (p1["z_ret"] > 4.0) & (p1["vol_ratio"] > 3.0),   -1.0, 12, True),
    ("1h Squeeze z>+5 + vol>4x (hedged)",  (p1["z_ret"] > 5.0) & (p1["vol_ratio"] > 4.0),   -1.0, 12, True),
    ("1h Lower wick >3% + recov (L)",      (p1["lower_wick"] > 0.03) & (p1["close_pos"] > 0.35) & (p1["vol_ratio"] > 2.5), +1.0, 8, True),
    ("1h Upper wick >3% + rej (S)",        (p1["upper_wick"] > 0.03) & (p1["close_pos"] < 0.65) & (p1["vol_ratio"] > 2.5), -1.0, 8, True),
    ("1h Upper wick >4% + rej (S)",        (p1["upper_wick"] > 0.04) & (p1["close_pos"] < 0.50) & (p1["vol_ratio"] > 2.5), -1.0, 12, True),
    ("1h Idio pump z_rel>+4 + v>3 (S)",    (p1["z_rel"] > 4.0) & (p1["vol_ratio"] > 3.0),   -1.0, 12, True),
    ("1h Idio crash z_rel<-4 + v>3 (L)",   (p1["z_rel"] < -4.0) & (p1["vol_ratio"] > 3.0),  +1.0, 12, True),
]
saved_1h = print_table("H2 ON 1H PANEL (83 coins; IS=May-Sep 2026, OOS=Sep-Dec 2026)", tests_1h, p1, 3600_000)
