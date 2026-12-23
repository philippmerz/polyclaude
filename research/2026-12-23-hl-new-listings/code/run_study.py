#!/usr/bin/env python3
"""
Empirical Study: Hyperliquid New-Listing Shorts (BTC-Hedged & Alt-Basket-Hedged)
Under Realistic Isolated Margin, Intraday Gap-Aware Stops, Real Funding & Costs.
"""
from __future__ import annotations
import json, math, os, pickle, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
import requests
from scipy import stats

REPO = Path("/workspace/polyclaude-live")
STUDY_DIR = REPO / "research" / "2026-12-23-hl-new-listings"
DATA_DIR = STUDY_DIR / "data"
RES_DIR = STUDY_DIR / "results"
SRC_DATA = REPO / "research" / "2026-12-22-sub1k-crypto" / "hl_alt_perps" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)

HL_INFO = "https://api.hyperliquid.xyz/info"
TAKER_BPS_SIDE = 4.5
NEW_ALT_HALF_SPREAD_BPS = 25.0
BTC_HALF_SPREAD_BPS = 1.0
STOP_SLIP_BPS = 20.0
LIQ_TRIGGER_PCT = 0.95
ALT_MIN_VOL_7D_USD = 200_000.0
ENTRY_DELAYS_H = [24, 72]
HOLD_DAYS = [7, 14, 30]
CAPS = ["iso_liq", "stop_50"]

def fetch_funding_window(coin: str, start_ms: int, end_ms: int) -> List[Dict[str, Any]]:
    cache_p = DATA_DIR / f"fund_{coin}.json"
    if cache_p.exists():
        return json.loads(cache_p.read_text())
    rows: List[Dict[str, Any]] = []
    cur = start_ms
    for _ in range(8):
        if cur >= end_ms:
            break
        ok = False
        batch = []
        for att in range(5):
            try:
                r = requests.post(HL_INFO, json={"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms}, timeout=15, headers={"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"})
                if r.status_code == 200:
                    batch = r.json()
                    ok = True
                    break
                time.sleep(0.8 * (1.7 ** att))
            except Exception:
                time.sleep(0.8 * (1.7 ** att))
        if not ok or not batch:
            break
        rows.extend(batch)
        last_t = int(batch[-1]["time"])
        if len(batch) < 400 or last_t <= cur:
            break
        cur = last_t + 1
        time.sleep(0.08)
    slim = [{"t": int(x["time"]), "r": float(x["fundingRate"])} for x in rows]
    cache_p.write_text(json.dumps(slim))
    return slim

def funding_sum(rows: List[Dict[str, Any]], t0_ms: int, t1_ms: int) -> Tuple[float, int]:
    s = 0.0
    n = 0
    for x in rows:
        t = x["t"]
        if t0_ms < t <= t1_ms:
            s += x["r"]
            n += 1
    return s, n

def load_or_fetch_all_funding(new_coins: List[Tuple[str, int, int]]):
    btc_start = min(s for _, s, _ in new_coins) - 86400 * 1000
    btc_end = max(e for _, _, e in new_coins) + 86400 * 1000
    btc_fund = fetch_funding_window("BTC", btc_start, btc_end)
    fund_map: Dict[str, List[Dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_funding_window, coin, t0, t1): coin for coin, t0, t1 in new_coins}
        for fut in as_completed(futs):
            coin = futs[fut]
            try:
                fund_map[coin] = fut.result()
            except Exception:
                fund_map[coin] = []
    return fund_map, btc_fund

def cluster_bootstrap_ci(vals, clusters, n_boot=4000, alpha=0.10, seed=42):
    if len(vals) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    uniq = np.unique(clusters)
    if len(uniq) < 2:
        m = float(np.mean(vals))
        return (m, m)
    groups = [vals[clusters == u] for u in uniq]
    means = np.empty(n_boot)
    k = len(groups)
    for i in range(n_boot):
        idx = rng.integers(0, k, size=k)
        means[i] = float(np.mean(np.concatenate([groups[j] for j in idx])))
    return float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))

def deflated_sharpe(sr_obs, n_obs, n_trials, skew=0.0, kurt=3.0):
    if n_obs < 3 or not math.isfinite(sr_obs):
        return float("nan")
    emc = 0.5772156649
    if n_trials <= 1:
        sr0 = 0.0
    else:
        sr_var = 1.0 / max(1.0, n_obs - 1.0)
        z1 = stats.norm.ppf(1.0 - 1.0 / n_trials)
        z2 = stats.norm.ppf(1.0 - 1.0 / (n_trials * math.e))
        sr0 = math.sqrt(sr_var) * ((1.0 - emc) * z1 + emc * z2)
    denom_sq = max(1e-9, 1.0 - skew * sr_obs + ((kurt - 1.0) / 4.0) * (sr_obs ** 2))
    z = (sr_obs - sr0) * math.sqrt(n_obs - 1.0) / math.sqrt(denom_sq)
    return float(stats.norm.cdf(z))

def build_alt_basket_matrix(candles, btc_times):
    closes, vols = {}, {}
    for coin, df in candles.items():
        if coin == "BTC" or len(df) < 50:
            continue
        s = df.drop_duplicates("t").set_index("t")
        closes[coin] = s["c"].astype(float)
        vols[coin] = s["v"].astype(float) * s["c"].astype(float)
    return pd.DataFrame(closes).reindex(btc_times), pd.DataFrame(vols).reindex(btc_times)

def main():
    candles = pickle.load(open(SRC_DATA / "candles_4h.pkl", "rb"))
    univ_meta = pd.read_csv(SRC_DATA / "universe_meta.csv")
    delisted_set = set(univ_meta.loc[univ_meta["is_delisted"] == True, "coin"].tolist())
    btc = candles["BTC"].drop_duplicates("t").sort_values("t").reset_index(drop=True)
    btc_times = btc["t"].to_numpy(dtype=np.int64)
    btc_t_idx = {int(t): i for i, t in enumerate(btc_times)}
    btc_t0, btc_t1 = int(btc_times[0]), int(btc_times[-1])

    new_list = []
    for coin, df in candles.items():
        if coin == "BTC" or len(df) < 12:
            continue
        d = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
        t0 = int(d["t"].iloc[0])
        if t0 > btc_t0 + 7 * 86400 * 1000:
            new_list.append((coin, d, t0))
    new_list.sort(key=lambda x: (x[2], x[0]))
    print(f"Loaded {len(candles)} HL perps (delisted={len(delisted_set)}). New listings: {len(new_list)}")

    need_fund = [(coin, t0, min(btc_t1 + 86400 * 1000, t0 + 40 * 86400 * 1000)) for coin, _, t0 in new_list]
    print("Fetching/loading exact hourly HL funding for new listings...")
    fund_map, btc_fund = load_or_fetch_all_funding(need_fund)
    with_fund = sum(1 for c, _, _ in new_list if len(fund_map.get(c, [])) > 0)
    print(f"Funding coverage: {with_fund}/{len(new_list)} new coins, BTC prints={len(btc_fund)}")

    df_c, df_v = build_alt_basket_matrix(candles, btc_times)
    roll_7d_daily_v = (df_v.rolling(42, min_periods=18).sum() / 7.0).shift(1)
    age_bars = df_c.notna().cumsum().shift(1)

    cost_alt_rt = 2.0 * (TAKER_BPS_SIDE + NEW_ALT_HALF_SPREAD_BPS) / 10000.0
    cost_btc_rt = 2.0 * (TAKER_BPS_SIDE + BTC_HALF_SPREAD_BPS) / 10000.0
    cost_hedged_rt = cost_alt_rt + cost_btc_rt
    cost_hedged_stress = 0.0100

    all_trades, summaries = [], []
    for delay_h in ENTRY_DELAYS_H:
        delay_bars = delay_h // 4
        for hold_d in HOLD_DAYS:
            hold_bars = hold_d * 6
            for cap in CAPS:
                rows = []
                for coin, d, t0 in new_list:
                    if len(d) <= delay_bars + 2:
                        continue
                    ent_row = d.iloc[delay_bars]
                    ent_t = int(ent_row["t"])
                    ent_px = float(ent_row["o"])
                    if ent_px <= 0 or ent_t not in btc_t_idx:
                        continue
                    b_ent_i = btc_t_idx[ent_t]
                    btc_ent_px = float(btc.iloc[b_ent_i]["o"])
                    max_i = min(len(d) - 1, delay_bars + hold_bars)
                    exit_reason = "horizon" if (delay_bars + hold_bars) < len(d) else "delisted_or_end"
                    ex_i = max_i
                    ex_px = float(d.iloc[ex_i]["c"])
                    ex_t = int(d.iloc[ex_i]["t"]) + 4 * 3600 * 1000
                    stop_px = ent_px * 1.50
                    liq_px = ent_px * (1.0 + LIQ_TRIGGER_PCT)
                    for i in range(delay_bars, max_i + 1):
                        br = d.iloc[i]
                        hi, op, bt = float(br["h"]), float(br["o"]), int(br["t"])
                        if cap == "stop_50" and hi >= stop_px:
                            ex_i = i
                            ex_px = min(max(stop_px, op) * (1.0 + STOP_SLIP_BPS / 10000.0), liq_px * 1.05)
                            ex_t = bt + 4 * 3600 * 1000
                            exit_reason = "stop_50"
                            break
                        if hi >= liq_px:
                            ex_i = i
                            ex_px = ent_px * 2.0
                            ex_t = bt + 4 * 3600 * 1000
                            exit_reason = "isolated_liq"
                            break
                    raw_short_ret = max(-1.0, (ent_px - ex_px) / ent_px)
                    btc_ex_bar_t = int(d.iloc[ex_i]["t"])
                    b_ex_i = btc_t_idx.get(btc_ex_bar_t, min(len(btc) - 1, b_ent_i + (ex_i - delay_bars)))
                    btc_ex_px = float(btc.iloc[b_ex_i]["c"])
                    btc_long_ret = (btc_ex_px - btc_ent_px) / btc_ent_px

                    elig = (roll_7d_daily_v.iloc[b_ent_i] >= ALT_MIN_VOL_7D_USD) & (age_bars.iloc[b_ent_i] >= 180)
                    elig_cols = [c for c in elig[elig].index.tolist() if c != coin]
                    alt_mkt_ret, n_alt_mkt = float("nan"), 0
                    if len(elig_cols) >= 10:
                        p0 = df_c.iloc[b_ent_i][elig_cols]
                        p1 = df_c.iloc[b_ex_i][elig_cols]
                        valid = (p0 > 0) & (p1 > 0) & p0.notna() & p1.notna()
                        if valid.sum() >= 5:
                            alt_mkt_ret = float(((p1[valid] - p0[valid]) / p0[valid]).mean())
                            n_alt_mkt = int(valid.sum())

                    f_alt_sum, n_fa = funding_sum(fund_map.get(coin, []), ent_t, ex_t)
                    f_btc_sum, _ = funding_sum(btc_fund, ent_t, ex_t)
                    fund_hedged = f_alt_sum - f_btc_sum
                    ent_day_vol = float((d.iloc[:delay_bars]["v"] * d.iloc[:delay_bars]["c"]).sum()) * (24.0 / delay_h)
                    net_unhedged = max(-1.0, raw_short_ret + f_alt_sum - cost_alt_rt)
                    net_btc = max(-1.0, raw_short_ret + btc_long_ret + fund_hedged - cost_hedged_rt)
                    net_btc_stress = max(-1.0, raw_short_ret + btc_long_ret + fund_hedged - cost_hedged_stress)
                    net_alt_hedge = max(-1.0, raw_short_ret + alt_mkt_ret + f_alt_sum - cost_hedged_rt) if math.isfinite(alt_mkt_ret) else float("nan")
                    is_censored = (exit_reason == "delisted_or_end") and (coin not in delisted_set) and (int(d.iloc[ex_i]["t"]) >= btc_t1 - 4 * 3600 * 1000)
                    dt_ent = datetime.fromtimestamp(ent_t / 1000.0, tz=timezone.utc)
                    rec = {
                        "config": f"d{delay_h}_h{hold_d}_{cap}", "delay_h": delay_h, "hold_d": hold_d, "cap": cap,
                        "coin": coin, "delisted": coin in delisted_set, "entry_date": dt_ent.strftime("%Y-%m-%d"),
                        "year": dt_ent.year, "month": dt_ent.strftime("%Y-%m"), "exit_reason": exit_reason,
                        "hold_bars_actual": ex_i - delay_bars + 1, "ent_day_vol_usd": round(ent_day_vol, 0),
                        "raw_short_ret": raw_short_ret, "btc_long_ret": btc_long_ret, "alt_mkt_ret": alt_mkt_ret,
                        "n_alt_mkt": n_alt_mkt, "fund_alt": f_alt_sum, "fund_btc": f_btc_sum, "n_fund_alt": n_fa,
                        "net_unhedged": net_unhedged, "net_btc": net_btc, "net_btc_stress": net_btc_stress, "net_alt_hedge": net_alt_hedge,
                    }
                    if not is_censored:
                        rows.append(rec)
                        all_trades.append(rec)
                df_r = pd.DataFrame(rows)
                if len(df_r) == 0:
                    continue
                for mode, col in [("unhedged", "net_unhedged"), ("btc_hedged", "net_btc"), ("alt_hedged", "net_alt_hedge"), ("btc_stress100", "net_btc_stress")]:
                    sub = df_r.dropna(subset=[col])
                    vals = sub[col].to_numpy(dtype=float)
                    cl = sub["month"].to_numpy()
                    ci90 = cluster_bootstrap_ci(vals, cl, n_boot=4000, alpha=0.10)
                    ci95 = cluster_bootstrap_ci(vals, cl, n_boot=4000, alpha=0.05)
                    mean = float(np.mean(vals))
                    med = float(np.median(vals))
                    sd = float(np.std(vals, ddof=1)) if len(vals) > 1 else float("nan")
                    sr_tr = mean / sd if sd > 0 else float("nan")
                    sr_ann = sr_tr * math.sqrt(len(vals) / 2.28) if math.isfinite(sr_tr) else float("nan")
                    sk = float(stats.skew(vals)) if len(vals) > 3 else 0.0
                    ku = float(stats.kurtosis(vals, fisher=False)) if len(vals) > 3 else 3.0
                    dsr = deflated_sharpe(sr_tr, len(vals), 12, sk, ku)
                    y24 = sub.loc[sub["year"] == 2024, col].mean() if (sub["year"] == 2024).any() else float("nan")
                    y25 = sub.loc[sub["year"] == 2025, col].mean() if (sub["year"] == 2025).any() else float("nan")
                    y26 = sub.loc[sub["year"] == 2026, col].mean() if (sub["year"] == 2026).any() else float("nan")
                    t_stat = mean / (sd / math.sqrt(len(vals))) if sd > 0 else float("nan")
                    p_val = float(1.0 - stats.t.cdf(t_stat, df=len(vals) - 1)) if math.isfinite(t_stat) else float("nan")
                    summaries.append({
                        "config": f"d{delay_h}_h{hold_d}_{cap}", "mode": mode, "n": len(vals),
                        "mean_pct": round(mean*100,2), "med_pct": round(med*100,2), "win_pct": round(float((vals>0).mean()*100),1),
                        "ci90_lo": round(ci90[0]*100,2), "ci90_hi": round(ci90[1]*100,2),
                        "ci95_lo": round(ci95[0]*100,2), "ci95_hi": round(ci95[1]*100,2),
                        "sr_trade": round(sr_tr,3), "sr_ann": round(sr_ann,2), "dsr_12": round(dsr,3),
                        "t_stat": round(t_stat,2), "p_one_sided": round(p_val,4),
                        "y2024_pct": round(float(y24)*100,2) if math.isfinite(y24) else None,
                        "y2025_pct": round(float(y25)*100,2) if math.isfinite(y25) else None,
                        "y2026_pct": round(float(y26)*100,2) if math.isfinite(y26) else None,
                        "n_stops": int((sub["exit_reason"]=="stop_50").sum()),
                        "n_liqs": int((sub["exit_reason"]=="isolated_liq").sum()),
                        "fund_alt_mean_pct": round(float(sub["fund_alt"].mean()*100),2),
                    })

    df_sum = pd.DataFrame(summaries)
    df_tr = pd.DataFrame(all_trades)
    df_sum.to_csv(RES_DIR / "summary.csv", index=False)
    df_tr.to_csv(RES_DIR / "trades.csv", index=False)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 220)
    for mode in ["btc_hedged", "alt_hedged", "unhedged", "btc_stress100"]:
        print(f"\n=== MODE: {mode} ===")
        cols = ["config","n","mean_pct","med_pct","win_pct","ci90_lo","ci90_hi","sr_ann","dsr_12","t_stat","y2024_pct","y2025_pct","y2026_pct","n_stops","n_liqs","fund_alt_mean_pct"]
        print(df_sum[df_sum["mode"] == mode][cols].to_string(index=False))

    bc = df_sum[df_sum["mode"]=="btc_hedged"].sort_values("mean_pct", ascending=False).iloc[0]["config"]
    print(f"\n=== ADVERSARIAL AUDIT ON BEST BTC-HEDGED: {bc} ===")
    sub = df_tr[df_tr["config"] == bc].sort_values("entry_date").copy()
    no_top3 = sub.sort_values("net_btc", ascending=False).iloc[3:]
    print(f"Drop top-3: btc={no_top3['net_btc'].mean()*100:+.2f}%, alt={no_top3['net_alt_hedge'].mean()*100:+.2f}%")
    no_jan25 = sub[sub["month"] != "2025-01"]
    print(f"Drop 2025-01 (dropped {len(sub)-len(no_jan25)}): btc={no_jan25['net_btc'].mean()*100:+.2f}%, alt={no_jan25['net_alt_hedge'].mean()*100:+.2f}%")
    liq = sub[sub["ent_day_vol_usd"] >= 2_000_000]
    print(f"Vol >= $2M/d (n={len(liq)}/{len(sub)}): btc={liq['net_btc'].mean()*100:+.2f}%, alt={liq['net_alt_hedge'].mean()*100:+.2f}%")
    print("Worst 5 (btc_hedged):")
    for _, r in sub.sort_values("net_btc").head(5).iterrows():
        print(f"  {r['coin']:10s} {r['entry_date']} {r['exit_reason']:12s} raw={r['raw_short_ret']*100:+6.1f}% btc={r['btc_long_ret']*100:+5.1f}% altMkt={r['alt_mkt_ret']*100:+5.1f}% fund={r['fund_alt']*100:+5.1f}% netBTC={r['net_btc']*100:+6.1f}%")
    print("Best 5 (btc_hedged):")
    for _, r in sub.sort_values("net_btc", ascending=False).head(5).iterrows():
        print(f"  {r['coin']:10s} {r['entry_date']} {r['exit_reason']:12s} raw={r['raw_short_ret']*100:+6.1f}% btc={r['btc_long_ret']*100:+5.1f}% altMkt={r['alt_mkt_ret']*100:+5.1f}% fund={r['fund_alt']*100:+5.1f}% netBTC={r['net_btc']*100:+6.1f}%")

    for label, col in [("BTC-HEDGED", "net_btc"), ("ALT-HEDGED", "net_alt_hedge")]:
        eq, pk, mdd, act, taken, skip = 1000.0, 1000.0, 0.0, [], 0, 0
        for _, r in sub.dropna(subset=[col]).iterrows():
            ed = pd.Timestamp(r["entry_date"])
            xd = ed + pd.Timedelta(hours=int(r["hold_bars_actual"]) * 4)
            still = []
            for xt, pnl in act:
                if xt <= ed:
                    eq += pnl; pk = max(pk, eq); mdd = min(mdd, eq/pk - 1.0)
                else:
                    still.append((xt, pnl))
            act = still
            if len(act) >= 5:
                skip += 1; continue
            act.append((xd, eq * 0.10 * float(r[col])))
            taken += 1
        for _, pnl in sorted(act):
            eq += pnl; pk = max(pk, eq); mdd = min(mdd, eq/pk - 1.0)
        cagr = (eq/1000.0)**(1.0/2.28) - 1.0
        print(f"Discrete $1k (5x10% eq, {bc}, {label}): taken={taken}, skip={skip}, end=USD {eq:.2f}, CAGR={cagr*100:+.2f}%, MaxDD={mdd*100:.2f}%")

    for mode in ["btc_hedged", "alt_hedged"]:
        print(f"\nHolm-Bonferroni ({mode}):")
        hh = df_sum[df_sum["mode"] == mode].sort_values("p_one_sided").reset_index(drop=True)
        for idx, r in hh.iterrows():
            p_adj = min(1.0, float(r["p_one_sided"]) * (len(hh) - idx))
            print(f"  {r['config']:18s} mean={r['mean_pct']:+6.2f}% p_raw={r['p_one_sided']:.4f} p_holm={p_adj:.4f} dsr={r['dsr_12']:.3f}")

if __name__ == "__main__":
    main()