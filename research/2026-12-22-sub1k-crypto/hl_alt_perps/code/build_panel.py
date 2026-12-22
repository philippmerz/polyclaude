#!/usr/bin/env python3
"""Build aligned, zero-lookahead 4h panel from candles_4h.pkl, funding_1h.pkl, universe_meta.csv, and l2_spreads.csv."""
import os
import numpy as np
import pandas as pd

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"

def main():
    c4h = pd.read_pickle(f"{DATA_DIR}/candles_4h.pkl")
    f1h = pd.read_pickle(f"{DATA_DIR}/funding_1h.pkl")
    meta = pd.read_csv(f"{DATA_DIR}/universe_meta.csv").set_index("coin")
    l2 = pd.read_csv(f"{DATA_DIR}/l2_spreads.csv").set_index("coin")

    coins = sorted(set(c4h.keys()) & set(f1h.keys()))
    print(f"Aligning {len(coins)} coins with both 4h candles and 1h funding...")

    # Master 4h grid from 2024-09-09 00:00 UTC to 2026-12-22 00:00 UTC
    t_start = pd.Timestamp("2024-09-09 00:00:00", tz="UTC")
    t_end   = pd.Timestamp("2026-12-22 00:00:00", tz="UTC")
    grid = pd.date_range(t_start, t_end, freq="4h", tz="UTC")
    grid_ms = grid.as_unit("ms").astype("int64").values

    nT, nC = len(grid), len(coins)
    close = np.full((nT, nC), np.nan, dtype=np.float64)
    open_ = np.full((nT, nC), np.nan, dtype=np.float64)
    high  = np.full((nT, nC), np.nan, dtype=np.float64)
    low   = np.full((nT, nC), np.nan, dtype=np.float64)
    vol_usd = np.full((nT, nC), np.nan, dtype=np.float64)
    fund_4h = np.full((nT, nC), np.nan, dtype=np.float64)
    prem_4h = np.full((nT, nC), np.nan, dtype=np.float64)
    fund_max_1h = np.full((nT, nC), np.nan, dtype=np.float64)
    fund_min_1h = np.full((nT, nC), np.nan, dtype=np.float64)
    fund_cnt = np.zeros((nT, nC), dtype=np.int16)

    grid_idx = pd.Series(np.arange(nT), index=grid_ms)
    FOUR_H_MS = 4 * 3600 * 1000

    for j, c in enumerate(coins):
        df = c4h[c].copy()
        df = df.drop_duplicates("t").sort_values("t")
        idx = grid_idx.reindex(df["t"].values).dropna()
        if len(idx) == 0:
            continue
        pos = idx.astype(int).values
        df_m = df[df["t"].isin(idx.index)]
        open_[pos, j] = df_m["o"].values
        high[pos, j]  = df_m["h"].values
        low[pos, j]   = df_m["l"].values
        close[pos, j] = df_m["c"].values
        vol_usd[pos, j] = df_m["v"].values * df_m["c"].values

        # Align hourly funding into 4h buckets:
        # Bar t covers [t, t + 4h). Funding printed at t+1h, t+2h, t+3h, t+4h (or t..t+4h-1ms?):
        # On HL, funding prints at exact hour marks (e.g. 00:00, 01:00, 02:00, 03:00).
        # A position opened at open[t] (00:00:01) and closed at close[t] (03:59:59) experiences
        # the funding prints at 01:00, 02:00, 03:00, and 04:00 (i.e. t < funding_time <= t + 4h).
        # We subtract 1ms (or 60s tolerance for ms jitter like 00:00:00.028) so 04:00:00.028 maps to bar 00:00.
        fdf = f1h[c]
        if len(fdf) > 0:
            # Round timestamp to nearest hour to eliminate 10-50ms HL jitter
            ft_hr = ((fdf["time"].values + 1800_000) // 3600_000) * 3600_000
            # Map hour H to bar start = ((H - 3600_000) // FOUR_H_MS) * FOUR_H_MS
            # Check: H=01:00 -> 00:00; H=02:00 -> 00:00; H=03:00 -> 00:00; H=04:00 -> 00:00; H=05:00 -> 04:00.
            bar_t = ((ft_hr - 3600_000) // FOUR_H_MS) * FOUR_H_MS
            tmp = pd.DataFrame({
                "bar_t": bar_t,
                "fr": fdf["fundingRate"].values,
                "pr": fdf["premium"].values,
            })
            grp = tmp.groupby("bar_t").agg(
                fr_sum=("fr", "sum"),
                fr_max=("fr", "max"),
                fr_min=("fr", "min"),
                pr_mean=("pr", "mean"),
                cnt=("fr", "count"),
            )
            fidx = grid_idx.reindex(grp.index).dropna()
            if len(fidx) > 0:
                fpos = fidx.astype(int).values
                grp_m = grp.loc[fidx.index]
                fund_4h[fpos, j] = grp_m["fr_sum"].values
                prem_4h[fpos, j] = grp_m["pr_mean"].values
                fund_max_1h[fpos, j] = grp_m["fr_max"].values
                fund_min_1h[fpos, j] = grp_m["fr_min"].values
                fund_cnt[fpos, j] = grp_m["cnt"].values

    # Build per-coin cost / metadata table
    coin_info = []
    # Median spread by volume bucket from live L2 for delisted coins
    l2_valid = l2.dropna(subset=["spread_bps", "day_ntl_vlm"])
    for j, c in enumerate(coins):
        is_del = bool(meta.loc[c, "is_delisted"]) if c in meta.index else False
        max_lev = float(meta.loc[c, "max_leverage"]) if c in meta.index else 5.0
        med_4h_vol = float(np.nanmedian(vol_usd[:, j])) if np.any(~np.isnan(vol_usd[:, j])) else 0.0
        med_day_vol = med_4h_vol * 6.0
        if c in l2.index and pd.notna(l2.loc[c, "buy50_slip_bps"]) and pd.notna(l2.loc[c, "sell50_slip_bps"]):
            half_spr_bps = 0.5 * (float(l2.loc[c, "buy50_slip_bps"]) + float(l2.loc[c, "sell50_slip_bps"]))
            spr_bps = float(l2.loc[c, "spread_bps"])
        else:
            # Estimate from volume-matched active coins
            if med_day_vol >= 5e6:
                half_spr_bps, spr_bps = 1.0, 1.8
            elif med_day_vol >= 1e6:
                half_spr_bps, spr_bps = 2.0, 3.8
            elif med_day_vol >= 2e5:
                half_spr_bps, spr_bps = 4.0, 7.5
            else:
                half_spr_bps, spr_bps = 7.0, 14.0
        valid_bars = int(np.sum(~np.isnan(close[:, j]) & ~np.isnan(fund_4h[:, j])))
        coin_info.append({
            "coin": c,
            "is_delisted": is_del,
            "is_major": c in ("BTC", "ETH", "SOL"),
            "max_leverage": max_lev,
            "med_day_vol_usd": med_day_vol,
            "spread_bps": spr_bps,
            "half_spr_bps": half_spr_bps,
            "valid_bars": valid_bars,
        })
    coin_info_df = pd.DataFrame(coin_info)

    panel = {
        "grid": grid,
        "coins": coins,
        "coin_info": coin_info_df,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "vol_usd": vol_usd,
        "fund_4h": fund_4h,
        "prem_4h": prem_4h,
        "fund_max_1h": fund_max_1h,
        "fund_min_1h": fund_min_1h,
        "fund_cnt": fund_cnt,
    }
    pd.to_pickle(panel, f"{DATA_DIR}/panel_4h.pkl")
    print(f"Saved panel_4h.pkl: shape={close.shape}, active={(~coin_info_df['is_delisted']).sum()}, delisted={coin_info_df['is_delisted'].sum()}")
    print(f"Median valid 4h bars per coin: {coin_info_df['valid_bars'].median():.0f} (of {nT})")

if __name__ == "__main__":
    main()
