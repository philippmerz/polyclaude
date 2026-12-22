#!/usr/bin/env python3
"""Broad 90-coin x 150-day (2026-07-11 to 2026-12-08) panel builder & runner using cached hl_funding_150d.json + candles_4h.pkl."""
import json, os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from stats_utils import perf_metrics, block_bootstrap_ci, BARS_PER_YEAR
from study1_extreme_funding import run_event_strategy
from study2_xsec_funding import run_xsec_strategy

DATA_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/hl_alt_perps/data"
CACHED_F = "/workspace/polyclaude-live/research/2026-12-08-c2/hl_funding_150d.json"

def build_90coin_panel():
    raw_f = json.load(open(CACHED_F))
    c4h = pd.read_pickle(f"{DATA_DIR}/candles_4h.pkl")
    meta = pd.read_csv(f"{DATA_DIR}/universe_meta.csv").set_index("coin")
    l2 = pd.read_csv(f"{DATA_DIR}/l2_spreads.csv").set_index("coin")

    coins = sorted(set(raw_f.keys()) & set(c4h.keys()))
    # Find timestamp range
    all_ts = [row[0] for c in coins for row in raw_f[c].get("f", [])[:1] + raw_f[c].get("f", [])[-1:]]
    t_min = pd.to_datetime(min(all_ts), unit="ms", utc=True).floor("4h")
    t_max = pd.to_datetime(max(all_ts), unit="ms", utc=True).floor("4h")
    grid = pd.date_range(t_min, t_max, freq="4h", tz="UTC")
    grid_ms = grid.as_unit("ms").astype("int64").values
    grid_idx = pd.Series(np.arange(len(grid)), index=grid_ms)
    FOUR_H_MS = 4 * 3600 * 1000

    nT, nC = len(grid), len(coins)
    open_ = np.full((nT, nC), np.nan)
    high  = np.full((nT, nC), np.nan)
    low   = np.full((nT, nC), np.nan)
    close = np.full((nT, nC), np.nan)
    vol   = np.full((nT, nC), np.nan)
    fund  = np.full((nT, nC), np.nan)
    prem  = np.full((nT, nC), np.nan)

    cinfo_rows = []
    for j, c in enumerate(coins):
        df = c4h[c].drop_duplicates("t").sort_values("t")
        idx = grid_idx.reindex(df["t"].values).dropna()
        if len(idx) > 0:
            pos = idx.astype(int).values
            df_m = df[df["t"].isin(idx.index)]
            open_[pos, j] = df_m["o"].values
            high[pos, j]  = df_m["h"].values
            low[pos, j]   = df_m["l"].values
            close[pos, j] = df_m["c"].values
            vol[pos, j]   = df_m["v"].values * df_m["c"].values

        f_rows = raw_f[c].get("f", [])
        if f_rows:
            arr = np.array(f_rows, dtype=np.float64)
            ft_hr = ((arr[:, 0].astype(np.int64) + 1800_000) // 3600_000) * 3600_000
            bar_t = ((ft_hr - 3600_000) // FOUR_H_MS) * FOUR_H_MS
            grp = pd.DataFrame({"bar_t": bar_t, "fr": arr[:, 1]}).groupby("bar_t")["fr"].sum()
            fidx = grid_idx.reindex(grp.index).dropna()
            if len(fidx) > 0:
                fund[fidx.astype(int).values, j] = grp.loc[fidx.index].values

        is_del = bool(meta.loc[c, "is_delisted"]) if c in meta.index else False
        if c in l2.index and pd.notna(l2.loc[c, "buy50_slip_bps"]):
            hs = 0.5 * (float(l2.loc[c, "buy50_slip_bps"]) + float(l2.loc[c, "sell50_slip_bps"]))
            sp = float(l2.loc[c, "spread_bps"])
        else:
            hs, sp = 3.0, 6.0
        cinfo_rows.append({"coin": c, "is_delisted": is_del, "is_major": c in ("BTC", "ETH", "SOL"), "half_spr_bps": hs, "spread_bps": sp})

    return {
        "grid": grid, "coins": coins, "coin_info": pd.DataFrame(cinfo_rows),
        "open": open_, "high": high, "low": low, "close": close, "vol_usd": vol,
        "fund_4h": fund, "prem_4h": prem,
    }

def main():
    panel = build_90coin_panel()
    grid = panel["grid"]
    cinfo = panel["coin_info"]
    fund = panel["fund_4h"]
    nT, nC = fund.shape
    alt_mask = (~cinfo["is_major"]).values
    print(f"90-coin broad verification panel: {nC} coins ({alt_mask.sum()} alts), {nT} 4h bars ({grid[0].date()} to {grid[-1].date()})")

    # 1. Cross-sectional Carry vs Momentum across 90 coins
    f_df = pd.DataFrame(fund)
    sigs = {
        "f4h": fund,
        "f24h": f_df.rolling(6, min_periods=4).mean().values,
        "f72h": f_df.rolling(18, min_periods=10).mean().values,
        "f7d":  f_df.rolling(42, min_periods=20).mean().values,
    }
    print("\n--- 90-COIN BROAD XSEC (Taker 4.5bp + L2 Spread, Gross=1.0x, K=8, Buf=14) ---")
    print(f"{'Strategy':26s} {'CAGR':>8} {'SR':>6} {'MaxDD':>8} {'PxAnn':>8} {'FnAnn':>8} {'CsAnn':>8} {'Turn/yr':>8}")
    for sname, smat in sigs.items():
        for d, dl in [(-1, "Carry"), (+1, "Mom")]:
            for reb in [6, 18, 42]:
                m, r, _ = run_xsec_strategy(panel, smat, k_leg=8, buffer_k=14, rebal_every=reb, direction=d,
                                            fee_bps_side=4.5, spread_mult=1.0, mask_coins=alt_mask, t_start_idx=42)
                print(f"{dl+'_'+sname+'_R'+str(reb*4)+'h':26s} {m['cagr']*100:+7.1f}% {m['sharpe']:+6.2f} {m['max_dd']*100:+7.1f}% {m['price_ann']*100:+7.1f}% {m['fund_ann']*100:+7.1f}% {m['cost_ann']*100:+7.1f}% {m['ann_turnover']:8.1f}")

    # 2. Extreme funding fades across 90 coins
    ann_f4h = fund * BARS_PER_YEAR
    print("\n--- 90-COIN EXTREME FUNDING EVENTS (Taker 4.5bp + L2 Spread, 10% leg, max 10 slots) ---")
    print(f"{'Strategy':32s} {'N':>5} {'CAGR':>8} {'SR':>6} {'MaxDD':>8} {'PxAnn':>8} {'FnAnn':>8} {'CsAnn':>8} {'TrBps':>7} {'MaxAdv':>7}")
    for label, thr, side_val, hb, hdg in [
        ("Short_f4h>=100%_H24h",  1.00, -1, 6, False),
        ("Short_f4h>=200%_H24h",  2.00, -1, 6, False),
        ("Short_f4h>=100%_H72h",  1.00, -1, 18, False),
        ("Short_f4h>=100%_H24h_BTChdg", 1.00, -1, 6, True),
        ("Long_f4h<=-100%_H24h", -1.00, +1, 6, False),
        ("Long_f4h<=-200%_H24h", -2.00, +1, 6, False),
        ("Long_f4h<=-100%_H72h", -1.00, +1, 18, False),
        ("Long_f4h<=-100%_H24h_BTChdg", -1.00, +1, 6, True),
    ]:
        sig = (np.isfinite(ann_f4h) & (ann_f4h >= thr)) if side_val == -1 else (np.isfinite(ann_f4h) & (ann_f4h <= thr))
        side_mat = np.full((nT, nC), side_val, dtype=np.int8)
        m, r, tdf = run_event_strategy(panel, sig, side_mat, hb, fee_bps_side=4.5, spread_mult=1.0,
                                       btc_hedge=hdg, mask_coins=alt_mask, t_start_idx=42)
        print(f"{label:32s} {m['n_trades']:5d} {m['cagr']*100:+7.1f}% {m['sharpe']:+6.2f} {m['max_dd']*100:+7.1f}% {m['price_ann']*100:+7.1f}% {m['fund_ann']*100:+7.1f}% {m['cost_ann']*100:+7.1f}% {m['mean_trade_bps']:+7.1f} {m['max_adv_bar']*100:6.1f}%")

if __name__ == "__main__":
    main()
