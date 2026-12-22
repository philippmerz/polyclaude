#!/usr/bin/env python3
"""Build unified survivorship-free 4h panel for Hyperliquid stat-arb & ML study:
- Candles: 214+ HL perps (excluding non-crypto PAXG, NFTI), Sep 2024 - Dec 2026
- Hourly funding/premium: merged from expanded funding_coins + prior alt_perps/microstructure caches
- Cost model: live $50 L2 half-spread + 4.5 bps taker fee per side (delisted = 75th pct active alt spread)
- Cross-venue basis overlay: Binance Spot/Perp 1h aggregated to 4h (May 28 - Dec 22 2026)
"""
import os, glob
import numpy as np
import pandas as pd

OLD_ALT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
OLD_MIC = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/hl_microstructure/data"
OUT_DIR = "/workspace/polyclaude-live/research/2026-12-22-cutting-edge/hl_stat_arb_ml/data"
NON_CRYPTO = {"PAXG", "NFTI"}
TAKER_BPS = 4.5
MAKER_BPS = 1.5

def main():
    c4 = pd.read_pickle(f"{OLD_ALT}/candles_4h.pkl")
    um = pd.read_csv(f"{OLD_ALT}/universe_meta.csv")
    l2 = pd.read_csv(f"{OLD_ALT}/l2_spreads.csv")

    dl_set = set(um[um["is_delisted"] == True]["coin"])
    coins = sorted([k for k, df in c4.items() if k not in NON_CRYPTO and len(df) >= 180])

    # Build canonical 4h UTC grid
    all_ts = set()
    for k in coins:
        all_ts.update(c4[k]["t"].astype("int64").tolist())
    grid_ms = sorted(all_ts)
    grid = pd.to_datetime(grid_ms, unit="ms", utc=True)
    # Verify spacing
    print(f"Panel grid: {grid[0]} -> {grid[-1]} ({len(grid)} 4h bars), coins={len(coins)}")

    # Populate OHLCV wide DataFrames
    mats = {m: pd.DataFrame(np.nan, index=grid, columns=coins, dtype=np.float64)
            for m in ("open", "high", "low", "close", "vol_usd")}
    for k in coins:
        df = c4[k].drop_duplicates("t").sort_values("t")
        idx = pd.to_datetime(df["t"].astype("int64"), unit="ms", utc=True)
        mats["open"].loc[idx, k] = df["o"].values.astype(float)
        mats["high"].loc[idx, k] = df["h"].values.astype(float)
        mats["low"].loc[idx, k] = df["l"].values.astype(float)
        mats["close"].loc[idx, k] = df["c"].values.astype(float)
        mats["vol_usd"].loc[idx, k] = (df["c"].values * df["v"].values).astype(float)

    # Load funding from expanded coins dir + old caches
    fund_dict = {}
    exp_pkl = f"{OUT_DIR}/funding_1h_expanded.pkl"
    if os.path.exists(exp_pkl):
        fd = pd.read_pickle(exp_pkl)
        for k, df in fd.items():
            if len(df) > 0:
                fund_dict[k] = df
    # Also read individual coin files written so far
    for fp in glob.glob(f"{OUT_DIR}/funding_coins/*.pkl"):
        k = os.path.basename(fp)[:-4]
        try:
            df = pd.read_pickle(fp)
            if len(df) > 0 and (k not in fund_dict or len(df) > len(fund_dict[k])):
                fund_dict[k] = df
        except Exception:
            pass
    # Fallback merge with old caches
    for src_path in (f"{OLD_ALT}/funding_1h.pkl", f"{OLD_MIC}/hl_funding_1h.pkl"):
        d = pd.read_pickle(src_path)
        for k, df in d.items():
            if len(df) > 0 and (k not in fund_dict or len(df) > len(fund_dict[k])):
                fund_dict[k] = df

    fund_4h = pd.DataFrame(np.nan, index=grid, columns=coins, dtype=np.float64)
    prem_4h = pd.DataFrame(np.nan, index=grid, columns=coins, dtype=np.float64)
    fund_counts = {}
    for k in coins:
        if k not in fund_dict:
            continue
        df = fund_dict[k].copy()
        if len(df) == 0:
            continue
        df = df.drop_duplicates("time").sort_values("time")
        # Floor hourly funding timestamp to 4h bar open timestamp (matching candle 't')
        # A funding print at HH:00:00 inside [T, T+4h) belongs to bar T.
        t_ms = df["time"].astype("int64")
        # Handle tiny +50ms API jitter by rounding down after -60s? No, funding is HH:00:00.050 -> floor to 4h!
        bar_ms = (t_ms // (4 * 3600 * 1000)) * (4 * 3600 * 1000)
        df["bar_dt"] = pd.to_datetime(bar_ms, unit="ms", utc=True)
        df["fundingRate"] = pd.to_numeric(df["fundingRate"], errors="coerce")
        df["premium"] = pd.to_numeric(df["premium"], errors="coerce")
        agg_f = df.groupby("bar_dt")["fundingRate"].sum().astype(float)
        agg_p = df.groupby("bar_dt")["premium"].mean().astype(float)
        cnt_f = df.groupby("bar_dt")["fundingRate"].count()
        agg_f = agg_f[cnt_f >= 1]
        common_f = agg_f.index.intersection(grid)
        fund_4h.loc[common_f, k] = agg_f.loc[common_f].values
        prem_4h.loc[common_f, k] = agg_p.loc[common_f].values
        fund_counts[k] = int(len(common_f))

    # Build cost map per coin (one-way bps = fee + empirical $50 half-spread)
    alt_sprs = l2[~l2["coin"].isin(["BTC", "ETH", "SOL"])]["buy50_slip_bps"].dropna()
    dl_default_half_spr = float(np.percentile(alt_sprs, 75))  # conservative 75th pct (~6.5 bps half-spread -> ~11 bps one-way w/ taker)
    cost_taker_map = {}
    cost_maker_map = {}
    spr_map = {}
    for k in coins:
        row = l2[l2["coin"] == k]
        if len(row) > 0:
            hs = 0.5 * (float(row["buy50_slip_bps"].iloc[0]) + float(row["sell50_slip_bps"].iloc[0]))
            spr = float(row["spread_bps"].iloc[0])
        else:
            # delisted coin without live L2 snapshot
            hs = dl_default_half_spr
            spr = 2.0 * hs
        spr_map[k] = spr
        cost_taker_map[k] = TAKER_BPS + hs
        # Maker sensitivity: 1.5 bps maker fee + 1.0 bps adverse selection haircut (or 0.25*half-spread)
        cost_maker_map[k] = MAKER_BPS + max(1.0, 0.25 * hs)

    # Also build cross-venue HL-Binance basis overlay (May 28 - Dec 22 2026)
    basis_spot_4h = pd.DataFrame(np.nan, index=grid, columns=coins, dtype=np.float64)
    basis_perp_4h = pd.DataFrame(np.nan, index=grid, columns=coins, dtype=np.float64)
    try:
        hl_1h = pd.read_pickle(f"{OLD_MIC}/hl_1h.pkl")
        bn_s1h = pd.read_pickle(f"{OLD_MIC}/bn_spot_1h.pkl")
        bn_p1h = pd.read_pickle(f"{OLD_MIC}/bn_perp_1h.pkl")
        for k in coins:
            if k not in hl_1h:
                continue
            h = hl_1h[k].drop_duplicates("t").set_index("t")["c"].astype(float)
            if k in bn_s1h and len(bn_s1h[k]) > 0:
                bs = bn_s1h[k].drop_duplicates("t").set_index("t")["c"].astype(float)
                com = h.index.intersection(bs.index)
                if len(com) > 200:
                    rel = (h.loc[com] / bs.loc[com] - 1.0)
                    bar_ms = (com.astype("int64") // (4 * 3600 * 1000)) * (4 * 3600 * 1000)
                    s_4h = pd.Series(rel.values, index=pd.to_datetime(bar_ms, unit="ms", utc=True)).groupby(level=0).mean()
                    ci = s_4h.index.intersection(grid)
                    basis_spot_4h.loc[ci, k] = s_4h.loc[ci].values
            if k in bn_p1h and len(bn_p1h[k]) > 0:
                bp = bn_p1h[k].drop_duplicates("t").set_index("t")["c"].astype(float)
                com = h.index.intersection(bp.index)
                if len(com) > 200:
                    rel = (h.loc[com] / bp.loc[com] - 1.0)
                    bar_ms = (com.astype("int64") // (4 * 3600 * 1000)) * (4 * 3600 * 1000)
                    p_4h = pd.Series(rel.values, index=pd.to_datetime(bar_ms, unit="ms", utc=True)).groupby(level=0).mean()
                    ci = p_4h.index.intersection(grid)
                    basis_perp_4h.loc[ci, k] = p_4h.loc[ci].values
        n_bs = int((basis_spot_4h.notna().sum() > 100).sum())
        n_bp = int((basis_perp_4h.notna().sum() > 100).sum())
        print(f"Cross-venue basis overlay: {n_bs} coins HL-vs-BN spot, {n_bp} coins HL-vs-BN perp")
    except Exception as e:
        print(f"Warning: basis overlay skipped ({e})")

    # Summary diagnostics
    n_dl = sum(1 for k in coins if k in dl_set)
    n_f_1y = sum(1 for k, cnt in fund_counts.items() if cnt >= 2000)
    n_f_2y = sum(1 for k, cnt in fund_counts.items() if cnt >= 3500)
    n_f_any = sum(1 for k, cnt in fund_counts.items() if cnt >= 500)
    print(f"Coins: {len(coins)} (delisted={n_dl}, active={len(coins)-n_dl})")
    print(f"Funding coverage: >=500 bars: {n_f_any}, >=2000 bars (~11m): {n_f_1y}, >=3500 bars (~19m): {n_f_2y}")
    print(f"Cost model: median active alt half-spread = {np.median([spr_map[k]/2 for k in coins if k not in dl_set]):.2f} bps, delisted default half-spread = {dl_default_half_spr:.2f} bps")

    panel = {
        "grid": grid,
        "coins": coins,
        "delisted_set": dl_set & set(coins),
        "open": mats["open"],
        "high": mats["high"],
        "low": mats["low"],
        "close": mats["close"],
        "vol_usd": mats["vol_usd"],
        "fund_4h": fund_4h,
        "prem_4h": prem_4h,
        "basis_spot_4h": basis_spot_4h,
        "basis_perp_4h": basis_perp_4h,
        "spread_bps_map": spr_map,
        "cost_taker_map": cost_taker_map,
        "cost_maker_map": cost_maker_map,
        "fund_counts": fund_counts,
        "l2_df": l2,
        "um_df": um,
    }
    out_p = f"{OUT_DIR}/panel_4h_unified.pkl"
    pd.to_pickle(panel, out_p)
    print(f"Saved {out_p} ({os.path.getsize(out_p)/1e6:.1f} MB)")

if __name__ == "__main__":
    main()
