#!/usr/bin/env python3
"""
02_h1_basis_dislocation.py
Hypothesis 1: Hyperliquid Perp vs Binance Perp/Spot Basis Dislocation & Snapback (1h & 15m).
Strict zero-lookahead, empirical L2 $50 half-spreads, exact HL Tier 0 fees (4.5 bps taker / 1.5 bps maker),
exact hourly HL funding during hold, chronological IS/OOS split, block-bootstrap 95% CIs.
"""
import os, json
import numpy as np
import pandas as pd

D = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"
uni = pd.read_csv(f"{D}/universe.csv").set_index("coin")
hl1h = pd.read_pickle(f"{D}/hl_1h.pkl")
bp1h = pd.read_pickle(f"{D}/bn_perp_1h.pkl")
bs1h = pd.read_pickle(f"{D}/bn_spot_1h.pkl")
f1h  = pd.read_pickle(f"{D}/hl_funding_1h.pkl")
hl15 = pd.read_pickle(f"{D}/hl_15m.pkl")
bp15 = pd.read_pickle(f"{D}/bn_perp_15m.pkl")

TAKER_BPS = 4.5   # HL Tier 0 taker per side
MAKER_BPS = 1.5   # HL Tier 0 maker per side
BN_TAKER_BPS = 5.0 # Binance USDT-M perp VIP0 taker per side
BN_MAKER_BPS = 2.0

def get_half_spread(coin):
    if coin in uni.index and pd.notna(uni.loc[coin, "buy50_slip_bps"]):
        return float(0.5 * (uni.loc[coin, "buy50_slip_bps"] + uni.loc[coin, "sell50_slip_bps"]))
    return 6.0  # conservative fallback for delisted coins without live L2 snapshot

def get_liq_tier(coin):
    if coin not in uni.index:
        return "other"
    if bool(uni.loc[coin, "is_delisted"]):
        return "delisted"
    v = float(uni.loc[coin, "day_ntl_vlm"]) if pd.notna(uni.loc[coin, "day_ntl_vlm"]) else 0.0
    if v >= 1e7: return ">$10M"
    if v >= 1e6: return "$1M-$10M"
    if v >= 1e5: return "$100k-$1M"
    return "<$100k"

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

def align_funding(df_t, coin):
    """Map exact hourly fundingRate to bar timestamps t (ms)."""
    if coin not in f1h or len(f1h[coin]) == 0:
        return np.zeros(len(df_t), dtype=float)
    fdf = f1h[coin].copy()
    fdf["hr"] = (fdf["time"] // 3600_000) * 3600_000
    fmap = fdf.groupby("hr")["fundingRate"].last()
    hrs = (df_t // 3600_000) * 3600_000
    return hrs.map(fmap).fillna(0.0).to_numpy(dtype=float)

# Build BTC 1h & 15m reference series
btc_1h = hl1h["BTC"][["t", "o", "c"]].rename(columns={"o": "btc_o", "c": "btc_c"})
btc_15 = hl15["BTC"][["t", "o", "c"]].rename(columns={"o": "btc_o", "c": "btc_c"})

def build_basis_panel(hl_dict, bn_dict, btc_df, bar_ms, roll_win=72):
    rows = []
    skipped = []
    for coin in sorted(set(hl_dict.keys()) & set(bn_dict.keys())):
        if coin == "BTC":
            continue
        m = hl_dict[coin][["t", "o", "h", "l", "c", "v"]].merge(
            bn_dict[coin][["t", "o", "c", "v"]], on="t", suffixes=("_hl", "_bn")
        ).merge(btc_df, on="t", how="inner")
        if len(m) < 200:
            continue
        ratio = (m["c_hl"] / m["c_bn"]).median()
        if abs(ratio - 1.0) > 0.05:
            skipped.append((coin, ratio))
            continue
        m = m.sort_values("t").reset_index(drop=True)
        # Ensure contiguous bar checks
        dt_next = m["t"].shift(-1) - m["t"]
        m["basis_c"] = ((m["c_hl"] / m["c_bn"]) - 1.0) * 1e4
        m["basis_o"] = ((m["o_hl"] / m["o_bn"]) - 1.0) * 1e4
        # Rolling median basis (strictly causal: up to t)
        m["basis_med"] = m["basis_c"].rolling(roll_win, min_periods=max(12, roll_win//3)).median()
        m["basis_dm"] = m["basis_c"] - m["basis_med"]
        m["basis_std"] = m["basis_c"].rolling(roll_win, min_periods=max(12, roll_win//3)).std()
        m["basis_z"] = m["basis_dm"] / m["basis_std"].replace(0, np.nan)
        # Exact hourly funding rate
        m["fr"] = align_funding(m["t"], coin)
        # Execution prices:
        # Strict zero-lookahead: signal at bar t close -> enter at t+1 OPEN (or t+1 CLOSE for 1-bar delay stress)
        # Wait: check if o_hl(t+1) is genuinely different from c_hl(t) (captures bid-ask bounce!)
        m["next_ok"] = (dt_next == bar_ms)
        for h in [1, 2, 4, 8]:
            ok_h = ((m["t"].shift(-h) - m["t"]) == h * bar_ms) & m["next_ok"]
            # Entry at t+1 open, exit at t+h close (so h=1 is t+1 open -> t+1 close, 1 full bar!)
            # Actually for h bars hold from t+1 open: exit at t+h close
            r_hl_open = ((m["c_hl"].shift(-h) / m["o_hl"].shift(-1)) - 1.0) * 1e4
            r_bn_open = ((m["c_bn"].shift(-h) / m["o_bn"].shift(-1)) - 1.0) * 1e4
            r_btc_open = ((m["btc_c"].shift(-h) / m["btc_o"].shift(-1)) - 1.0) * 1e4
            # Also from t close (to diagnose bid-ask bounce between c(t) and o(t+1)!)
            r_hl_close = ((m["c_hl"].shift(-h) / m["c_hl"]) - 1.0) * 1e4
            r_bn_close = ((m["c_bn"].shift(-h) / m["c_bn"]) - 1.0) * 1e4
            # Funding over hold (sum of hourly funding during bars t+1..t+h, scaled by bar_ms/3600_000)
            f_sum = sum(m["fr"].shift(-k).fillna(0.0) for k in range(1, h + 1)) * (bar_ms / 3600_000.0) * 1e4

            m[f"r_hl_o_{h}"] = np.where(ok_h, r_hl_open, np.nan)
            m[f"r_bn_o_{h}"] = np.where(ok_h, r_bn_open, np.nan)
            m[f"r_btc_o_{h}"] = np.where(ok_h, r_btc_open, np.nan)
            m[f"r_hl_c_{h}"] = np.where(ok_h, r_hl_close, np.nan)
            m[f"r_bn_c_{h}"] = np.where(ok_h, r_bn_close, np.nan)
            m[f"fund_{h}"] = np.where(ok_h, f_sum, np.nan)

        m["coin"] = coin
        m["half_spread"] = get_half_spread(coin)
        m["tier"] = get_liq_tier(coin)
        rows.append(m)
    panel = pd.concat(rows, ignore_index=True)
    return panel, skipped

print("=== Building 1h HL vs BN Perp panel ===")
p1h, skip1h = build_basis_panel(hl1h, bp1h, btc_1h, 3600_000, roll_win=72)
print(f"1h panel: {len(p1h):,} rows, {p1h['coin'].nunique()} coins, skipped={skip1h}")

# Split 1h chronologically: IS = before 2026-09-15, OOS = >= 2026-09-15
SPLIT_1H = int(pd.Timestamp("2026-09-15", tz="UTC").timestamp() * 1000)
p1h["is_oos"] = p1h["t"] >= SPLIT_1H

def eval_basis_strategy(df, signal_col, thresh, horizon, mode="hl_btc", require_gt_2spread=False, use_close_entry=False):
    """
    mode:
      'hl_only'  : trade HL only (short if sig > thresh, long if sig < -thresh)
      'hl_btc'   : trade HL hedged 1:1 with BTC
      'hl_bn'    : cross-venue pairs arb (HL vs Binance Perp)
    """
    sub = df.dropna(subset=[signal_col, f"r_hl_o_{horizon}", f"r_bn_o_{horizon}", f"r_btc_o_{horizon}"]).copy()
    if require_gt_2spread:
        sub = sub[sub[signal_col].abs() > np.maximum(thresh, 2.0 * sub["half_spread"] * 2.0)]
    else:
        sub = sub[sub[signal_col].abs() >= thresh]
    if len(sub) == 0:
        return None
    # Non-overlapping per coin: thin signals so a coin isn't re-entered during its hold
    sub = sub.sort_values(["coin", "t"])
    keep = []
    last_t = {}
    gap_ms = horizon * (3600_000 if "1h" else 900_000)
    # infer bar_ms from median positive diff
    bar_ms = 3600_000 if sub["t"].diff().median() >= 1800_000 else 900_000
    gap_ms = horizon * bar_ms
    for idx, row in sub[["coin", "t"]].iterrows():
        c, ts = row["coin"], row["t"]
        if c not in last_t or ts - last_t[c] >= gap_ms:
            keep.append(idx)
            last_t[c] = ts
    sub = sub.loc[keep].copy()

    # Direction: +1 = long HL (when HL is cheap vs BN, sig < -thresh), -1 = short HL (when HL > BN + thresh)
    direction = np.where(sub[signal_col] > 0, -1.0, 1.0)
    sfx = "c" if use_close_entry else "o"
    r_hl = sub[f"r_hl_{sfx}_{horizon}"].to_numpy()
    r_bn = sub[f"r_bn_{sfx}_{horizon}"].to_numpy()
    r_btc = sub[f"r_btc_o_{horizon}"].to_numpy()
    fund = sub[f"fund_{horizon}"].to_numpy() # positive fundingRate => longs pay shorts
    hs = sub["half_spread"].to_numpy()

    if mode == "hl_only":
        gross = direction * r_hl
        fund_pnl = -direction * fund
        taker_cost = 2.0 * (TAKER_BPS + hs)
        maker_cost = 2.0 * MAKER_BPS  # optimistic zero-adverse-selection maker bound
    elif mode == "hl_btc":
        gross = direction * (r_hl - r_btc)
        fund_pnl = -direction * fund  # BTC funding ~0.01%/8h, small; ignore or note
        taker_cost = 2.0 * (TAKER_BPS + hs) + 2.0 * (TAKER_BPS + 0.15)
        maker_cost = 2.0 * MAKER_BPS + 2.0 * MAKER_BPS
    elif mode == "hl_bn":
        gross = direction * (r_hl - r_bn)
        fund_pnl = -direction * fund
        taker_cost = 2.0 * (TAKER_BPS + hs) + 2.0 * (BN_TAKER_BPS + 1.5)
        maker_cost = 2.0 * MAKER_BPS + 2.0 * BN_MAKER_BPS

    net_taker = gross + fund_pnl - taker_cost
    net_maker = gross + fund_pnl - maker_cost
    sub["gross"] = gross
    sub["fund_pnl"] = fund_pnl
    sub["net_taker"] = net_taker
    sub["net_maker"] = net_maker

    out = {}
    for split_name, mask in [("IS", ~sub["is_oos"]), ("OOS", sub["is_oos"]), ("ALL", np.ones(len(sub), dtype=bool))]:
        s = sub[mask].sort_values("t")
        n = len(s)
        if n == 0:
            out[split_name] = {"n": 0}
            continue
        ci_t = block_bootstrap_ci(s["net_taker"].to_numpy(), block_len=5)
        ci_g = block_bootstrap_ci(s["gross"].to_numpy(), block_len=5)
        out[split_name] = {
            "n": n,
            "gross_bps": float(s["gross"].mean()),
            "gross_ci": ci_g,
            "fund_bps": float(s["fund_pnl"].mean()),
            "cost_bps": float((s["gross"] + s["fund_pnl"] - s["net_taker"]).mean()),
            "net_taker_bps": float(s["net_taker"].mean()),
            "net_taker_ci": ci_t,
            "net_maker_bps": float(s["net_maker"].mean()),
            "win_rate": float((s["net_taker"] > 0).mean()),
            "med_taker_bps": float(s["net_taker"].median()),
        }
    return out, sub

print("\n--- H1A: 1h Demeaned Basis Dislocation (Entry t+1 OPEN, strict zero lookahead) ---")
print(f"{'Mode':8s} {'Thr':>4s} {'H':>2s} | {'IS_N':>5s} {'IS_Gr':>7s} {'IS_NetT':>8s} | {'OOS_N':>5s} {'OOS_Gr':>7s} {'OOS_NetT':>8s} {'OOS_95%CI':>18s} {'OOS_Mkr':>8s}")
for mode in ["hl_only", "hl_btc", "hl_bn"]:
    for thr in [25, 40, 60, 100]:
        for h in [1, 4]:
            res = eval_basis_strategy(p1h, "basis_dm", thr, h, mode=mode)
            if res is None: continue
            r, _ = res
            is_r, oos_r = r["IS"], r["OOS"]
            if oos_r["n"] < 15: continue
            ci = oos_r["net_taker_ci"]
            print(f"{mode:8s} {thr:4d} {h:2d} | {is_r['n']:5d} {is_r['gross_bps']:+7.1f} {is_r['net_taker_bps']:+8.1f} | {oos_r['n']:5d} {oos_r['gross_bps']:+7.1f} {oos_r['net_taker_bps']:+8.1f} [{ci[0]:+7.1f},{ci[1]:+7.1f}] {oos_r['net_maker_bps']:+8.1f}")

print("\n--- DIAGNOSTIC: Bid-Ask Bounce Check (c(t) entry vs o(t+1) entry on hl_bn, thr=40, h=1) ---")
for use_c, lbl in [(True, "t CLOSE (naive)"), (False, "t+1 OPEN (causal)")]:
    r, _ = eval_basis_strategy(p1h, "basis_dm", 40, 1, mode="hl_bn", use_close_entry=use_c)
    print(f"  {lbl:20s}: IS gross={r['IS']['gross_bps']:+.1f} bps (N={r['IS']['n']}), OOS gross={r['OOS']['gross_bps']:+.1f} bps (N={r['OOS']['n']})")

print("\n--- H1D: Liquidity Tier Breakdown on 1h hl_bn (thr=40, h=4, ALL) ---")
_, sub40 = eval_basis_strategy(p1h, "basis_dm", 40, 4, mode="hl_bn")
for tier, g in sub40.groupby("tier"):
    print(f"  {tier:10s}: N={len(g):4d}, gross={g['gross'].mean():+6.1f}, fund={g['fund_pnl'].mean():+5.1f}, net_taker={g['net_taker'].mean():+6.1f}, net_maker={g['net_maker'].mean():+6.1f}, med_hs={g['half_spread'].median():.1f}")

print("\n--- H1C: 1h HL Perp vs Binance SPOT Dislocation (hl_btc & hl_bn=HL vs Spot) ---")
p1h_sp, skip_sp = build_basis_panel(hl1h, bs1h, btc_1h, 3600_000, roll_win=72)
p1h_sp["is_oos"] = p1h_sp["t"] >= SPLIT_1H
for mode in ["hl_btc", "hl_bn"]:
    for thr in [40, 60, 100]:
        res = eval_basis_strategy(p1h_sp, "basis_dm", thr, 4, mode=mode)
        if res is None: continue
        r, _ = res
        if r["OOS"]["n"] < 15: continue
        ci = r["OOS"]["net_taker_ci"]
        print(f"  SPOT {mode:7s} thr={thr:3d} h=4 | IS N={r['IS']['n']:4d} gr={r['IS']['gross_bps']:+6.1f} netT={r['IS']['net_taker_bps']:+6.1f} | OOS N={r['OOS']['n']:4d} gr={r['OOS']['gross_bps']:+6.1f} netT={r['OOS']['net_taker_bps']:+6.1f} [{ci[0]:+6.1f},{ci[1]:+6.1f}]")

print("\n=== Building 15m HL vs BN Perp panel (52 days: IS < Nov 26, OOS >= Nov 26) ===")
p15, skip15 = build_basis_panel(hl15, bp15, btc_15, 900_000, roll_win=96)
SPLIT_15 = int(pd.Timestamp("2026-11-26", tz="UTC").timestamp() * 1000)
p15["is_oos"] = p15["t"] >= SPLIT_15
print(f"15m panel: {len(p15):,} rows, {p15['coin'].nunique()} coins")
print(f"{'Mode':8s} {'Thr':>4s} {'H':>2s} | {'IS_N':>5s} {'IS_Gr':>7s} {'IS_NetT':>8s} | {'OOS_N':>5s} {'OOS_Gr':>7s} {'OOS_NetT':>8s} {'OOS_95%CI':>18s} {'OOS_Mkr':>8s}")
for mode in ["hl_only", "hl_btc", "hl_bn"]:
    for thr in [25, 40, 60]:
        for h in [1, 4]:
            res = eval_basis_strategy(p15, "basis_dm", thr, h, mode=mode)
            if res is None: continue
            r, _ = res
            is_r, oos_r = r["IS"], r["OOS"]
            if oos_r["n"] < 15: continue
            ci = oos_r["net_taker_ci"]
            print(f"{mode:8s} {thr:4d} {h:2d} | {is_r['n']:5d} {is_r['gross_bps']:+7.1f} {is_r['net_taker_bps']:+8.1f} | {oos_r['n']:5d} {oos_r['gross_bps']:+7.1f} {oos_r['net_taker_bps']:+8.1f} [{ci[0]:+7.1f},{ci[1]:+7.1f}] {oos_r['net_maker_bps']:+8.1f}")

print("\n--- CONCENTRATION CHECK: 1h hl_bn thr=100 h=4 (OOS) ---")
_, sub100 = eval_basis_strategy(p1h, "basis_dm", 100, 4, mode="hl_bn")
oos100 = sub100[sub100["is_oos"]]
print(oos100.groupby("coin").agg(n=("gross","size"), gross=("gross","mean"), net_taker=("net_taker","mean")).sort_values("n", ascending=False).head(10).round(1).to_string())
