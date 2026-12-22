#!/usr/bin/env python3
"""
Step 6: Full Institutional Net Backtest with Exact HL Hourly Funding,
Live L2 Spreads, Fee/Slippage Models, IS/OOS Split, Date-Cluster Bootstrap CIs,
and Realistic <$1k Daily Mark-to-Market Portfolio Simulation.
"""
import os
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
CANDLE_DIR = os.path.join(DATA_DIR, "hl_candles")
FUND_DIR = os.path.join(DATA_DIR, "hl_funding")

def load_all_closes():
    closes = {}
    for fn in os.listdir(CANDLE_DIR):
        if not fn.endswith("_1d.csv"):
            continue
        coin = fn[:-7]
        df = pd.read_csv(os.path.join(CANDLE_DIR, fn))
        if len(df) == 0:
            continue
        s = pd.Series(df["close"].values, index=pd.to_datetime(df["date"], utc=True))
        s = s[~s.index.duplicated(keep="last")].sort_index()
        closes[coin] = s
    panel = pd.DataFrame(closes).sort_index()
    rets = panel.pct_change(fill_method=None)
    alt_cols = [c for c in rets.columns if c not in ("BTC", "ETH")]
    alt_idx = (1.0 + rets[alt_cols].mean(axis=1).fillna(0.0)).cumprod()
    return panel, rets, alt_idx

def load_funding_map():
    fmap = {}
    for fn in os.listdir(FUND_DIR):
        if not fn.endswith("_funding.csv"):
            continue
        coin = fn[:-12]
        df = pd.read_csv(os.path.join(FUND_DIR, fn))
        if len(df) == 0:
            continue
        df = df.sort_values("time_ms").drop_duplicates("time_ms")
        fmap[coin] = (df["time_ms"].values.astype(np.int64), df["funding_rate"].values.astype(float))
    return fmap

def sum_funding(fmap, coin, start_ms, end_ms):
    if coin not in fmap:
        return np.nan, 0
    ts, rates = fmap[coin]
    i0 = np.searchsorted(ts, start_ms, side="right")
    i1 = np.searchsorted(ts, end_ms, side="right")
    n = int(i1 - i0)
    if n == 0:
        return np.nan, 0
    return float(rates[i0:i1].sum()), n

def window_ret(series, t0, d_start, d_end):
    s_dt = t0 + pd.Timedelta(days=d_start)
    e_dt = t0 + pd.Timedelta(days=d_end)
    if s_dt not in series.index or pd.isna(series.loc[s_dt]):
        return np.nan
    p_start = float(series.loc[s_dt])
    if e_dt in series.index and not pd.isna(series.loc[e_dt]):
        return (float(series.loc[e_dt]) / p_start) - 1.0
    after = series.loc[s_dt:e_dt].dropna()
    future = series.loc[e_dt:].dropna()
    if len(future) == 0 and len(after) > 1:
        return (float(after.iloc[-1]) / p_start) - 1.0
    return np.nan

def cluster_bootstrap_ci(df, col, cluster_col="iso_week", n_boot=5000, seed=42):
    sub = df[[col, cluster_col]].dropna()
    if len(sub) < 5:
        return np.nan, np.nan, np.nan
    groups = [g[col].values for _, g in sub.groupby(cluster_col)]
    k = len(groups)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, k, size=k)
        s_sum = 0.0
        s_cnt = 0
        for i in idx:
            arr = groups[i]
            s_sum += arr.sum()
            s_cnt += len(arr)
        means[b] = s_sum / s_cnt
    return float(sub[col].mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

def simulate_sub1k_portfolio(events_df, panel, fmap, spread_map, d_start=-7, d_end=0,
                             account_init=1000.0, bet_frac=0.10, max_concurrent=5,
                             taker_mode=True, start_date=None, end_date=None):
    ev = events_df.copy()
    if start_date:
        ev = ev[ev["event_date"] >= start_date]
    if end_date:
        ev = ev[ev["event_date"] <= end_date]
    ev = ev.sort_values(["event_date", "pct_unlocked"], ascending=[True, False]).reset_index(drop=True)
    if len(ev) == 0:
        return None

    all_dates = panel.index
    sim_start = pd.Timestamp(start_date, tz="UTC") if start_date else (ev["t0"].min() + pd.Timedelta(days=d_start))
    sim_end = pd.Timestamp(end_date, tz="UTC") if end_date else (ev["t0"].max() + pd.Timedelta(days=d_end))
    dates = all_dates[(all_dates >= sim_start) & (all_dates <= sim_end)]

    ev["entry_dt"] = ev["t0"] + pd.Timedelta(days=d_start)
    ev["exit_dt"] = ev["t0"] + pd.Timedelta(days=d_end)
    entries_by_dt = {}
    for _, r in ev.iterrows():
        entries_by_dt.setdefault(r["entry_dt"], []).append(r)

    equity = account_init
    open_pos = []
    daily_eq = []
    daily_ret = []
    n_trades_taken = 0
    n_trades_skipped_cap = 0

    for i, dt in enumerate(dates):
        prev_eq = equity
        pnl_day = 0.0
        if i > 0 and open_pos:
            prev_dt = dates[i - 1]
            t_prev_ms = int((prev_dt + pd.Timedelta(days=1)).timestamp() * 1000)
            t_cur_ms = int((dt + pd.Timedelta(days=1)).timestamp() * 1000)
            p_btc_0 = panel["BTC"].get(prev_dt, np.nan)
            p_btc_1 = panel["BTC"].get(dt, np.nan)
            r_btc = (p_btc_1 / p_btc_0 - 1.0) if (pd.notna(p_btc_0) and pd.notna(p_btc_1) and p_btc_0 > 0) else 0.0
            f_btc, _ = sum_funding(fmap, "BTC", t_prev_ms, t_cur_ms)
            if pd.isna(f_btc):
                f_btc = 0.0

            still_open = []
            for pos in open_pos:
                c = pos["coin"]
                notional = pos["notional"]
                p0 = panel[c].get(prev_dt, np.nan) if c in panel.columns else np.nan
                p1 = panel[c].get(dt, np.nan) if c in panel.columns else np.nan
                r_tok = (p1 / p0 - 1.0) if (pd.notna(p0) and pd.notna(p1) and p0 > 0) else 0.0
                f_tok, _ = sum_funding(fmap, c, t_prev_ms, t_cur_ms)
                if pd.isna(f_tok):
                    f_tok = 0.0
                pnl_day += notional * ((-r_tok + r_btc) + (f_tok - f_btc))
                if dt >= pos["exit_dt"]:
                    rt_bps = pos["rt_cost_bps"]
                    pnl_day -= notional * (rt_bps / 2.0 / 10000.0)
                else:
                    still_open.append(pos)
            open_pos = still_open

        equity += pnl_day

        if dt in entries_by_dt:
            for r in entries_by_dt[dt]:
                c = r["hl_coin"]
                if any(p["coin"] == c for p in open_pos):
                    continue
                if len(open_pos) >= max_concurrent:
                    n_trades_skipped_cap += 1
                    continue
                if c not in panel.columns or pd.isna(panel[c].get(dt, np.nan)):
                    continue
                notional = equity * bet_frac
                slip = spread_map.get(c, 9.2)
                rt_bps = (18.0 + slip + 0.2) if taker_mode else (6.0 + 2.0)
                equity -= notional * (rt_bps / 2.0 / 10000.0)
                open_pos.append({
                    "coin": c,
                    "notional": notional,
                    "entry_dt": dt,
                    "exit_dt": r["exit_dt"],
                    "rt_cost_bps": rt_bps,
                })
                n_trades_taken += 1

        daily_eq.append((dt, equity))
        daily_ret.append((equity / prev_eq) - 1.0 if prev_eq > 0 else 0.0)

    eq_s = pd.Series([x[1] for x in daily_eq], index=[x[0] for x in daily_eq])
    ret_s = pd.Series(daily_ret, index=[x[0] for x in daily_eq])
    n_days = max(1, (eq_s.index[-1] - eq_s.index[0]).days)
    years = n_days / 365.25
    total_ret = (eq_s.iloc[-1] / account_init) - 1.0
    ann_ret = (1.0 + total_ret) ** (1.0 / years) - 1.0 if years > 0 else 0.0
    ann_vol = ret_s.std() * np.sqrt(365.0)
    sharpe = (ret_s.mean() * 365.0) / ann_vol if ann_vol > 0 else 0.0
    dd = (eq_s / eq_s.cummax()) - 1.0
    max_dd = float(dd.min())

    rng = np.random.default_rng(42)
    r_arr = ret_s.values
    n_blocks = len(r_arr) // 7
    boot_ann = []
    if n_blocks >= 4:
        blocks = [r_arr[i*7:(i+1)*7] for i in range(n_blocks)]
        for _ in range(3000):
            idx = rng.integers(0, n_blocks, size=n_blocks)
            sample = np.concatenate([blocks[i] for i in idx])
            cum = np.prod(1.0 + sample)
            boot_ann.append(cum ** (365.0 / len(sample)) - 1.0)
        ci_lo, ci_hi = float(np.percentile(boot_ann, 2.5)), float(np.percentile(boot_ann, 97.5))
    else:
        ci_lo, ci_hi = np.nan, np.nan

    return {
        "years": years,
        "n_trades": n_trades_taken,
        "n_skipped": n_trades_skipped_cap,
        "final_eq": float(eq_s.iloc[-1]),
        "total_ret": total_ret,
        "ann_ret": ann_ret,
        "ann_ci_lo": ci_lo,
        "ann_ci_hi": ci_hi,
        "ann_vol": ann_vol,
        "sharpe": sharpe,
        "max_dd": max_dd,
        "pct_days_in_mkt": float((ret_s != 0).mean()),
    }

def main():
    panel, rets, alt_idx = load_all_closes()
    fmap = load_funding_map()
    spreads_df = pd.read_csv(os.path.join(DATA_DIR, "hl_l2_spreads.csv"))
    spread_map = dict(zip(spreads_df["coin"], spreads_df["rt_slip_50_bps"]))

    cliffs = pd.read_csv(os.path.join(DATA_DIR, "hl_tradable_cliffs.csv"))
    cliffs = cliffs[(cliffs["pct_unlocked"] >= 1.0) & (cliffs["pct_unlocked"] <= 100.0) & (cliffs["days_listed_pre"] >= 30)].copy()
    cliffs["t0"] = pd.to_datetime(cliffs["event_date"], utc=True)
    cliffs["iso_week"] = cliffs["t0"].dt.strftime("%Y-W%W")

    print(f"Loaded {len(fmap)} coins with hourly funding history. Clean cliff events (>=1%, listed>=30d): {len(cliffs)}")

    windows = [
        ("pre_7_0",  -7,  0),
        ("pre_7_p1", -7,  1),
        ("pre_7_m1", -7, -1),
        ("pre_14_0", -14, 0),
        ("pre_3_0",  -3,  0),
    ]

    rows = []
    for _, r in cliffs.iterrows():
        c = r["hl_coin"]
        t0 = r["t0"]
        if c not in panel.columns:
            continue
        slip = spread_map.get(c, 9.2)
        taker_cost = (18.0 + slip + 0.2) / 10000.0
        maker_cost = (6.0 + 2.0) / 10000.0

        t_m8_start = int((t0 + pd.Timedelta(days=-8)).timestamp() * 1000)
        t_m8_end = int((t0 + pd.Timedelta(days=-7)).timestamp() * 1000)
        f_pre24, n_pre24 = sum_funding(fmap, c, t_m8_start, t_m8_end)
        ann_pre24_fund = f_pre24 * 365.0 if (not pd.isna(f_pre24) and n_pre24 >= 12) else np.nan

        rec = r.to_dict()
        rec["taker_cost"] = taker_cost
        rec["maker_cost"] = maker_cost
        rec["ex_ante_fund_ann"] = ann_pre24_fund

        for wname, ds, de in windows:
            rt = window_ret(panel[c], t0, ds, de)
            rb = window_ret(panel["BTC"], t0, ds, de)
            ra = window_ret(alt_idx, t0, ds, de)
            s_ms = int((t0 + pd.Timedelta(days=ds + 1)).timestamp() * 1000)
            e_ms = int((t0 + pd.Timedelta(days=de + 1)).timestamp() * 1000)
            exp_hrs = (de - ds) * 24
            f_tok, n_tok = sum_funding(fmap, c, s_ms, e_ms)
            f_btc, n_btc = sum_funding(fmap, "BTC", s_ms, e_ms)
            has_fund = (n_tok >= exp_hrs * 0.8) and (n_btc >= exp_hrs * 0.8)

            rec[f"{wname}_raw_short"] = -rt if pd.notna(rt) else np.nan
            rec[f"{wname}_btc_hedge"] = +rb if pd.notna(rb) else np.nan
            rec[f"{wname}_gross_btc1"] = (rb - rt) if (pd.notna(rt) and pd.notna(rb)) else np.nan
            rec[f"{wname}_gross_alt1"] = (ra - rt) if (pd.notna(rt) and pd.notna(ra)) else np.nan
            rec[f"{wname}_f_tok"] = +f_tok if has_fund else np.nan
            rec[f"{wname}_f_btc"] = -f_btc if has_fund else np.nan
            rec[f"{wname}_f_net"] = (f_tok - f_btc) if has_fund else np.nan
            rec[f"{wname}_net_taker"] = ((rb - rt) + (f_tok - f_btc) - taker_cost) if (has_fund and pd.notna(rt) and pd.notna(rb)) else np.nan
            rec[f"{wname}_net_maker"] = ((rb - rt) + (f_tok - f_btc) - maker_cost) if (has_fund and pd.notna(rt) and pd.notna(rb)) else np.nan
            rec[f"{wname}_has_fund"] = has_fund
        rows.append(rec)

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "cliff_net_decomposed.csv"), index=False)

    cov = df["pre_7_0_has_fund"].mean() * 100
    print(f"Exact hourly funding coverage on pre_7_0: {df['pre_7_0_has_fund'].sum()}/{len(df)} ({cov:.1f}%)")

    for wname in ["pre_7_0", "pre_7_p1", "pre_14_0"]:
        print(f"\n================ FULL PNL DECOMPOSITION: {wname} (SHORT token + LONG BTC 1:1) ================")
        hdr = f"{'Tier':15s} | {'N':4s} | {'RawSht':7s} {'BtcHdg':7s} {'GrsBTC1':7s} | {'TokFnd':7s} {'BtcFnd':7s} {'NetFnd':7s} | {'Fees':6s} | {'NetTkr':7s} {'95% Cluster CI':18s} | {'NetMkr':7s} {'Win%':5s}"
        print(hdr)
        print("-" * len(hdr))
        for label, mask in [
            ("All >=1%",       df["pct_unlocked"] >= 1.0),
            ("All >=2%",       df["pct_unlocked"] >= 2.0),
            ("All >=3%",       df["pct_unlocked"] >= 3.0),
            ("All >=5%",       df["pct_unlocked"] >= 5.0),
            ("All >=10%",      df["pct_unlocked"] >= 10.0),
            ("Insider >=2%",   (df["pct_unlocked"] >= 2.0) & (df["dom_class"] == "insider")),
            ("Insider >=5%",   (df["pct_unlocked"] >= 5.0) & (df["dom_class"] == "insider")),
            ("Eco/Oth >=5%",   (df["pct_unlocked"] >= 5.0) & (df["dom_class"] != "insider")),
            (">=5% Fnd>-50%",  (df["pct_unlocked"] >= 5.0) & (df["ex_ante_fund_ann"] > -0.50)),
        ]:
            sub = df[mask & df[f"{wname}_has_fund"]].dropna(subset=[f"{wname}_net_taker"])
            if len(sub) < 10:
                continue
            m, lo, hi = cluster_bootstrap_ci(sub, f"{wname}_net_taker")
            wr = (sub[f"{wname}_net_taker"] > 0).mean() * 100
            print(f"{label:15s} | {len(sub):4d} | {sub[f'{wname}_raw_short'].mean()*100:+6.2f}% {sub[f'{wname}_btc_hedge'].mean()*100:+6.2f}% {sub[f'{wname}_gross_btc1'].mean()*100:+6.2f}% | "
                  f"{sub[f'{wname}_f_tok'].mean()*100:+6.2f}% {sub[f'{wname}_f_btc'].mean()*100:+6.2f}% {sub[f'{wname}_f_net'].mean()*100:+6.2f}% | "
                  f"{-sub['taker_cost'].mean()*100:+5.2f}% | {m*100:+6.2f}% [{lo*100:+6.2f}%, {hi*100:+6.2f}%] | "
                  f"{sub[f'{wname}_net_maker'].mean()*100:+6.2f}% {wr:4.1f}%")

    print("\n================ FUNDING DISTRIBUTION AUDIT (pre_7_0, >=5% Unlocks) ================")
    s5 = df[(df["pct_unlocked"] >= 5.0) & df["pre_7_0_has_fund"]]
    print("Token short funding (+f_tok) percentiles (in %, over 7 days):")
    print((s5["pre_7_0_f_tok"] * 100).describe(percentiles=[0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]).to_string())
    print("\nWorst 10 token short funding events (most negative crowded shorts):")
    worst_f = s5.sort_values("pre_7_0_f_tok").head(10)
    for _, r in worst_f.iterrows():
        print(f"  {r['event_date']} {r['hl_coin']:8s} pct={r['pct_unlocked']:5.1f}% | f_tok={r['pre_7_0_f_tok']*100:+6.2f}% | gross_btc1={r['pre_7_0_gross_btc1']*100:+6.2f}% | net_taker={r['pre_7_0_net_taker']*100:+6.2f}%")

    print("\n================ IS (2023-2025) vs OOS (2026) NET TAKER (pre_7_0) ================")
    for label, mask in [
        ("All >=2%",       df["pct_unlocked"] >= 2.0),
        ("All >=3%",       df["pct_unlocked"] >= 3.0),
        ("All >=5%",       df["pct_unlocked"] >= 5.0),
        ("All >=10%",      df["pct_unlocked"] >= 10.0),
        ("Insider >=5%",   (df["pct_unlocked"] >= 5.0) & (df["dom_class"] == "insider")),
    ]:
        s_is = df[mask & (df["year"] <= 2025) & df["pre_7_0_has_fund"]].dropna(subset=["pre_7_0_net_taker"])
        s_oo = df[mask & (df["year"] == 2026) & df["pre_7_0_has_fund"]].dropna(subset=["pre_7_0_net_taker"])
        m_is, lo_is, hi_is = cluster_bootstrap_ci(s_is, "pre_7_0_net_taker")
        m_oo, lo_oo, hi_oo = cluster_bootstrap_ci(s_oo, "pre_7_0_net_taker")
        print(f"{label:14s} | IS (N={len(s_is):3d}): net={m_is*100:+6.2f}% [{lo_is*100:+6.2f}, {hi_is*100:+6.2f}] (f_net={s_is['pre_7_0_f_net'].mean()*100:+5.2f}%) "
              f"| OOS 2026 (N={len(s_oo):3d}): net={m_oo*100:+6.2f}% [{lo_oo*100:+6.2f}, {hi_oo*100:+6.2f}] (f_net={s_oo['pre_7_0_f_net'].mean()*100:+5.2f}%)")

    print("\n================ YEAR-BY-YEAR NET TAKER (pre_7_0) ================")
    for tier_name, thresh in [(">=2%", 2.0), (">=5%", 5.0), (">=10%", 10.0)]:
        print(f"--- Tier {tier_name} ---")
        for yr in [2023, 2024, 2025, 2026]:
            s = df[(df["pct_unlocked"] >= thresh) & (df["year"] == yr) & df["pre_7_0_has_fund"]].dropna(subset=["pre_7_0_net_taker"])
            if len(s) == 0:
                continue
            print(f"  {yr}: N={len(s):3d} | gross_btc1={s['pre_7_0_gross_btc1'].mean()*100:+6.2f}% | f_tok={s['pre_7_0_f_tok'].mean()*100:+5.2f}% | f_net={s['pre_7_0_f_net'].mean()*100:+5.2f}% | net_taker={s['pre_7_0_net_taker'].mean()*100:+6.2f}% | win={(s['pre_7_0_net_taker']>0).mean()*100:4.1f}%")

    print("\n================ <$1,000 PORTFOLIO SIMULATION (10% bet/event, max 5 concurrent, 1:1 BTC hedge, Taker) ================")
    for tier_name, mask in [
        ("All >=2% [-7,0]",  df["pct_unlocked"] >= 2.0),
        ("All >=3% [-7,0]",  df["pct_unlocked"] >= 3.0),
        ("All >=5% [-7,0]",  df["pct_unlocked"] >= 5.0),
        ("All >=5% [-7,+1]", df["pct_unlocked"] >= 5.0),
        ("All >=10% [-7,0]", df["pct_unlocked"] >= 10.0),
    ]:
        de = 1 if "+1" in tier_name else 0
        sub_ev = df[mask].copy()
        res_full = simulate_sub1k_portfolio(sub_ev, panel, fmap, spread_map, d_start=-7, d_end=de,
                                            account_init=1000.0, bet_frac=0.10, max_concurrent=5, taker_mode=True)
        res_is = simulate_sub1k_portfolio(sub_ev, panel, fmap, spread_map, d_start=-7, d_end=de,
                                          account_init=1000.0, bet_frac=0.10, max_concurrent=5, taker_mode=True,
                                          start_date="2023-05-01", end_date="2025-12-31")
        res_oo = simulate_sub1k_portfolio(sub_ev, panel, fmap, spread_map, d_start=-7, d_end=de,
                                          account_init=1000.0, bet_frac=0.10, max_concurrent=5, taker_mode=True,
                                          start_date="2026-01-01", end_date="2026-12-15")
        print(f"\nStrategy: {tier_name}")
        for tag, res in [("FULL", res_full), ("IS (23-25)", res_is), ("OOS (2026)", res_oo)]:
            if not res:
                continue
            print(f"  {tag:10s}: trades={res['n_trades']:3d} (skip={res['n_skipped']:2d}) | Ann={res['ann_ret']*100:+6.1f}% [{res['ann_ci_lo']*100:+5.1f}%, {res['ann_ci_hi']*100:+5.1f}%] "
                  f"| Sharpe={res['sharpe']:+5.2f} | MaxDD={res['max_dd']*100:+6.1f}% | Final=USD {res['final_eq']:7.1f} | InMkt={res['pct_days_in_mkt']*100:4.1f}%")

if __name__ == "__main__":
    main()