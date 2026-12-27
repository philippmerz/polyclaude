#!/usr/bin/env python3
"""Stage 3: Complete retry of 3 429-errored events + rigorous BTC-hedged CEX-listing fade
event study, funding decomposition, IS/OOS split, week-clustered bootstrap CIs,
Holm-Bonferroni + DSR multiple-testing correction, squeeze/MAE audit, and discrete $120/$1k sim."""
import json, math, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from scipy import stats

OUT = Path("/workspace/polyclaude-live/research/2026-12-27-cex-listing-fade")
events_all = json.loads((OUT / "universe_events.json").read_text())
data = json.loads((OUT / "hl_event_data.json").read_text())

# 1. Retry any missing events cleanly (single-threaded with sleep)
have = {(r["event"]["venue"], r["event"]["hl_coin"], r["event"]["list_ms"]) for r in data}
missing = [e for e in events_all if (e["venue"], e["hl_coin"], e["list_ms"]) not in have]

def hl_post(payload, retries=5, timeout=20):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                "https://api.hyperliquid.xyz/info",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))

if missing:
    print(f"Retrying {len(missing)} missing events...")
    for ev in missing:
        coin, t0 = ev["hl_coin"], ev["list_ms"]
        time.sleep(1.5)
        alt_c = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h", "startTime": t0 - 8*86400*1000, "endTime": t0 + 16*86400*1000}})
        time.sleep(0.5)
        btc_c = hl_post({"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "1h", "startTime": t0 - 48*3600*1000, "endTime": t0 + 16*86400*1000}})
        time.sleep(0.5)
        alt_f_raw = hl_post({"type": "fundingHistory", "coin": coin, "startTime": t0 - 48*3600*1000, "endTime": t0 + 16*86400*1000})
        time.sleep(0.5)
        btc_f_raw = hl_post({"type": "fundingHistory", "coin": "BTC", "startTime": t0 - 48*3600*1000, "endTime": t0 + 16*86400*1000})
        alt_f = sorted({int(x["time"]): float(x["fundingRate"]) for x in alt_f_raw}.items())
        btc_f = sorted({int(x["time"]): float(x["fundingRate"]) for x in btc_f_raw}.items())
        pre_f = [t for t, _ in alt_f if t < t0]
        v_start, v_end = t0 - 8*86400*1000, t0 - 24*3600*1000
        pre_bars = [c for c in alt_c if v_start <= int(c["t"]) < v_end]
        pre_vol = sum(float(c["v"]) * float(c["c"]) for c in pre_bars)
        pre_adv = pre_vol / max(1.0, len(pre_bars) / 24.0) if pre_bars else 0.0
        data.append({
            "event": ev,
            "pre_funding_hrs": len(pre_f),
            "pre_7d_adv_usd": round(pre_adv, 2),
            "alt_candles": [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in alt_c],
            "btc_candles": [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in btc_c],
            "alt_funding": alt_f,
            "btc_funding": btc_f,
        })
    data.sort(key=lambda r: (r["event"]["venue"], r["event"]["list_ms"]))
    (OUT / "hl_event_data.json").write_text(json.dumps(data))
    print(f"Saved complete dataset: {len(data)} events.")

# Filter strictly to pre-event-verified live HL perps (pre_funding_hrs >= 24)
valid = [r for r in data if r["pre_funding_hrs"] >= 24]
print(f"\nValid pre-event-live events: {len(valid)} / {len(data)}")
for v in ("upbit_krw", "binance_spot"):
    sub = [r for r in valid if r["event"]["venue"] == v]
    yrs = {}
    for r in sub: yrs[r["event"]["year"]] = yrs.get(r["event"]["year"], 0) + 1
    print(f"  {v}: n={len(sub)}, by year={dict(sorted(yrs.items()))}")

# Helper: find bar open at or immediately after target_ms (strictly causal)
def find_bar_idx(candles, target_ms):
    for i, c in enumerate(candles):
        if c[0] >= target_ms:
            return i
    return None

def simulate_trade(rec, delay_h, hold_h, cost_bps=40.0, hedged=True, stop_loss_pct=None):
    ev = rec["event"]
    t0 = ev["list_ms"]
    alt_c = rec["alt_candles"]
    btc_c = rec["btc_candles"]
    if not alt_c or not btc_c:
        return None

    t_ent_target = t0 + delay_h * 3600 * 1000
    t_ex_target = t_ent_target + hold_h * 3600 * 1000

    ai_ent = find_bar_idx(alt_c, t_ent_target)
    bi_ent = find_bar_idx(btc_c, t_ent_target)
    if ai_ent is None or bi_ent is None:
        return None
    # Require entry within 2h of target (no stale gap)
    if alt_c[ai_ent][0] > t_ent_target + 2 * 3600 * 1000:
        return None

    t_ent = alt_c[ai_ent][0]
    alt_ent_px = alt_c[ai_ent][1]  # bar open (causal)
    btc_ent_px = btc_c[bi_ent][1]

    # Pre-entry 24h pump (strictly causal: open at t0-24h -> open at t_ent)
    ai_pre = find_bar_idx(alt_c, t0 - 24 * 3600 * 1000)
    pre_pump = (alt_ent_px / alt_c[ai_pre][1] - 1.0) if (ai_pre is not None and alt_c[ai_pre][1] > 0) else 0.0

    # Exit bar (if delisted before t_ex_target, exit at last available bar close!)
    ai_ex = find_bar_idx(alt_c, t_ex_target)
    if ai_ex is None:
        ai_ex = len(alt_c) - 1
        alt_ex_px = alt_c[ai_ex][4]  # close of last bar
        t_ex = alt_c[ai_ex][0] + 3600 * 1000
        delisted_early = True
    else:
        alt_ex_px = alt_c[ai_ex][1]  # open of exit bar
        t_ex = alt_c[ai_ex][0]
        delisted_early = False

    bi_ex = find_bar_idx(btc_c, t_ex)
    if bi_ex is None:
        bi_ex = len(btc_c) - 1
    btc_ex_px = btc_c[bi_ex][1] if not delisted_early else btc_c[bi_ex][4]

    # Build BTC map by hour for MAE & stop-loss
    btc_map = {c[0]: c for c in btc_c}
    mae = 0.0  # max adverse excursion (negative number = worst drawdown)
    stopped = False
    for idx in range(ai_ent, ai_ex):
        bar = alt_c[idx]
        bt = bar[0]
        # Worst-case adverse within hour: alt high, btc low
        alt_high = bar[2]
        bc = btc_map.get(bt)
        btc_low = bc[3] if bc else btc_ent_px
        s_ret = (alt_ent_px - alt_high) / alt_ent_px
        b_ret = ((btc_low - btc_ent_px) / btc_ent_px) if hedged else 0.0
        worst = s_ret + b_ret
        if worst < mae:
            mae = worst
        if stop_loss_pct is not None and not stopped and worst <= -stop_loss_pct:
            stopped = True
            t_ex = bt + 3600 * 1000
            # Approximate stop execution at -stop_loss_pct (plus extra 20bp stop slip)
            alt_ex_px = None
            break

    # Exact hourly funding over [t_ent, t_ex)
    # Short alt receives +alt_f (if funding > 0) and pays if alt_f < 0
    # Long BTC pays -btc_f (if funding > 0) and receives if btc_f < 0
    alt_fund = sum(f for t, f in rec["alt_funding"] if t_ent <= t < t_ex)
    btc_fund = sum(f for t, f in rec["btc_funding"] if t_ent <= t < t_ex) if hedged else 0.0
    net_fund = alt_fund - btc_fund

    if stopped:
        gross_price = -stop_loss_pct - 0.0020
    else:
        short_alt_ret = (alt_ent_px - alt_ex_px) / alt_ent_px
        long_btc_ret = ((btc_ex_px - btc_ent_px) / btc_ent_px) if hedged else 0.0
        gross_price = short_alt_ret + long_btc_ret

    cost = cost_bps / 10000.0
    net_ret = gross_price + net_fund - cost

    dt = datetime.fromtimestamp(t0 / 1000, tz=timezone.utc)
    iso_wk = f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
    return {
        "venue": ev["venue"],
        "coin": ev["hl_coin"],
        "year": ev["year"],
        "iso_wk": iso_wk,
        "list_iso": ev["list_iso"],
        "t_ent": t_ent,
        "t_ex": t_ex,
        "pre_adv_usd": rec["pre_7d_adv_usd"],
        "pre_pump": pre_pump,
        "gross_price": gross_price,
        "alt_fund": alt_fund,
        "btc_fund": btc_fund,
        "net_fund": net_fund,
        "cost": cost,
        "net_ret": net_ret,
        "mae": mae,
        "stopped": stopped,
        "delisted_early": delisted_early,
    }

# 2. Pre-listing pump distribution
print("\n=== PRE-LISTING 24h PUMP DISTRIBUTION (T_list-24h -> T_list+1h open) ===")
for v in ("upbit_krw", "binance_spot"):
    sub = [r for r in valid if r["event"]["venue"] == v]
    pumps = []
    for r in sub:
        tr = simulate_trade(r, 1, 24)
        if tr: pumps.append(tr["pre_pump"])
    p = np.array(pumps) * 100
    print(f"  {v:12s} (n={len(p)}): mean={p.mean():+6.2f}%, med={np.median(p):+6.2f}%, p25={np.percentile(p,25):+6.2f}%, p75={np.percentile(p,75):+6.2f}%, p90={np.percentile(p,90):+6.2f}%, >=10%: {(p>=10).sum()}/{len(p)}")

# Week-clustered bootstrap CI & one-sided p-value (H0: mean <= 0)
rng = np.random.default_rng(42)
def cluster_boot(trades, n_boot=5000):
    if len(trades) < 3:
        return (np.nan, np.nan, np.nan, np.nan, 1.0)
    wks = {}
    for tr in trades:
        wks.setdefault(tr["iso_wk"], []).append(tr["net_ret"])
    wk_keys = list(wks.keys())
    wk_arrs = [np.array(wks[k]) for k in wk_keys]
    n_wk = len(wk_arrs)
    obs = np.mean([tr["net_ret"] for tr in trades])
    means = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n_wk, size=n_wk)
        s = sum(wk_arrs[i].sum() for i in idx)
        c = sum(len(wk_arrs[i]) for i in idx)
        means[b] = s / c
    ci90 = (np.percentile(means, 5), np.percentile(means, 95))
    ci95 = (np.percentile(means, 2.5), np.percentile(means, 97.5))
    p_val = float(np.mean(means <= 0.0))
    return (ci90[0], ci90[1], ci95[0], ci95[1], p_val)

def deflated_sharpe(rets, n_trials):
    if len(rets) < 5 or np.std(rets, ddof=1) == 0:
        return 0.0
    sr = np.mean(rets) / np.std(rets, ddof=1)  # per-trade SR
    skew = stats.skew(rets)
    kurt = stats.kurtosis(rets, fisher=False)
    # Expected max SR under null of n_trials independent normal strategies
    euler = 0.5772156649
    sr0 = math.sqrt(1.0 / max(1, len(rets) - 1)) * (
        (1 - euler) * stats.norm.ppf(1 - 1.0 / n_trials) + euler * stats.norm.ppf(1 - 1.0 / (n_trials * math.e))
    )
    denom = math.sqrt(max(1e-9, (1 - skew * sr + ((kurt - 1) / 4.0) * sr * sr) / max(1, len(rets) - 1)))
    return float(stats.norm.cdf((sr - sr0) / denom))

# 3. Full grid evaluation
DELAYS = [1, 4, 12, 24]
HOLDS = [24, 72, 168, 336]
FILTERS = [("all", -999.0), ("pump10", 0.10)]

for venue_label, venue_list in [("upbit_krw", ["upbit_krw"]), ("binance_spot", ["binance_spot"]), ("all_cex", ["upbit_krw", "binance_spot"])]:
    sub_recs = [r for r in valid if r["event"]["venue"] in venue_list]
    rows = []
    for flt_name, flt_min in FILTERS:
        for d in DELAYS:
            for h in HOLDS:
                trs = []
                for r in sub_recs:
                    tr = simulate_trade(r, d, h, cost_bps=40.0, hedged=True)
                    if tr and tr["pre_pump"] >= flt_min:
                        trs.append(tr)
                is_trs = [t for t in trs if t["year"] <= 2025]
                oos_trs = [t for t in trs if t["year"] >= 2026]
                rets_all = [t["net_ret"] for t in trs]
                rets_is = [t["net_ret"] for t in is_trs]
                rets_oos = [t["net_ret"] for t in oos_trs]
                ci90_l, ci90_u, ci95_l, ci95_u, p_all = cluster_boot(trs, 4000)
                _, _, _, _, p_oos = cluster_boot(oos_trs, 4000) if len(oos_trs) >= 5 else (np.nan,)*4 + (1.0,)
                rows.append({
                    "name": f"{flt_name}_d{d}_h{h}",
                    "flt": flt_name, "d": d, "h": h,
                    "n_all": len(trs), "n_is": len(is_trs), "n_oos": len(oos_trs),
                    "mean_all": np.mean(rets_all) if rets_all else np.nan,
                    "med_all": np.median(rets_all) if rets_all else np.nan,
                    "gross_all": np.mean([t["gross_price"] for t in trs]) if trs else np.nan,
                    "fund_all": np.mean([t["net_fund"] for t in trs]) if trs else np.nan,
                    "mean_is": np.mean(rets_is) if rets_is else np.nan,
                    "mean_oos": np.mean(rets_oos) if rets_oos else np.nan,
                    "win_all": np.mean([x > 0 for x in rets_all]) if rets_all else np.nan,
                    "ci90": (ci90_l, ci90_u), "ci95": (ci95_l, ci95_u),
                    "p_all": p_all, "p_oos": p_oos,
                    "dsr_all": deflated_sharpe(rets_all, 32),
                    "dsr_oos": deflated_sharpe(rets_oos, 32),
                    "mae_min": min([t["mae"] for t in trs]) if trs else np.nan,
                    "mae_p10": np.percentile([t["mae"] for t in trs], 10) if trs else np.nan,
                    "trades": trs,
                })
    # Holm-Bonferroni on p_all across 32 variants
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p_all"])
    m = len(rows)
    prev = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, max(prev, rows[idx]["p_all"] * (m - rank)))
        rows[idx]["p_holm"] = adj
        prev = adj

    rows_sorted = sorted(rows, key=lambda x: -x["mean_all"] if not np.isnan(x["mean_all"]) else -999)
    print(f"\n================ {venue_label.upper()} (BTC-hedged, 40bp RT cost, 32 variants) ================")
    print(f"{'Variant':18s} {'n(IS/OOS)':10s} {'Gross%':7s} {'Fund%':7s} {'Net%':7s} {'Med%':7s} {'IS%':7s} {'OOS%':7s} {'CI90%':17s} {'p_raw':6s} {'p_Hlm':6s} {'DSR':5s} {'MinMAE':7s}")
    for r in rows_sorted[:10]:
        print(f"{r['name']:18s} {r['n_all']:2d}({r['n_is']:2d}/{r['n_oos']:2d}) "
              f"{r['gross_all']*100:+6.2f}% {r['fund_all']*100:+6.2f}% {r['mean_all']*100:+6.2f}% {r['med_all']*100:+6.2f}% "
              f"{r['mean_is']*100:+6.2f}% {r['mean_oos']*100:+6.2f}% "
              f"[{r['ci90'][0]*100:+5.1f},{r['ci90'][1]*100:+5.1f}] "
              f"{r['p_all']:6.3f} {r['p_holm']:6.3f} {r['dsr_all']:5.2f} {r['mae_min']*100:+6.1f}%")
    print("  Worst 3:")
    for r in rows_sorted[-3:]:
        print(f"  {r['name']:18s} {r['n_all']:2d}({r['n_is']:2d}/{r['n_oos']:2d}) Net={r['mean_all']*100:+6.2f}% (IS {r['mean_is']*100:+6.2f}%, OOS {r['mean_oos']*100:+6.2f}%) Fund={r['fund_all']*100:+6.2f}%")

    # Save best variant trade log for deep audit
    if venue_label == "upbit_krw":
        best_upbit = rows_sorted[0]
        # Deep audit on best Upbit variant + canonical d4_h168 (7d) and d4_h72 (3d)
        for pick_name in sorted(set([best_upbit["name"], "all_d4_h168", "all_d1_h168", "pump10_d4_h168", "all_d4_h72"])):
            pick = next(x for x in rows if x["name"] == pick_name)
            trs = pick["trades"]
            print(f"\n--- DEEP AUDIT: upbit_krw {pick_name} (n={len(trs)}) ---")
            for yr in (2024, 2025, 2026):
                yt = [t for t in trs if t["year"] == yr]
                if yt:
                    print(f"  {yr}: n={len(yt):2d}, win={np.mean([t['net_ret']>0 for t in yt])*100:4.1f}%, "
                          f"gross={np.mean([t['gross_price'] for t in yt])*100:+6.2f}%, "
                          f"fund={np.mean([t['net_fund'] for t in yt])*100:+6.2f}%, "
                          f"net={np.mean([t['net_ret'] for t in yt])*100:+6.2f}%, med={np.median([t['net_ret'] for t in yt])*100:+6.2f}%")
            # Outlier sensitivity (drop top 2 best & top 2 worst)
            s_trs = sorted(trs, key=lambda t: t["net_ret"])
            print(f"  Worst 3: {[(t['coin'], t['list_iso'][:10], round(t['net_ret']*100,1), round(t['net_fund']*100,1), round(t['mae']*100,1)) for t in s_trs[:3]]}")
            print(f"  Best  3: {[(t['coin'], t['list_iso'][:10], round(t['net_ret']*100,1), round(t['net_fund']*100,1), round(t['mae']*100,1)) for t in s_trs[-3:]]}")
            if len(s_trs) > 4:
                ex_top2 = np.mean([t["net_ret"] for t in s_trs[:-2]]) * 100
                print(f"  Leave-top-2-out mean: {ex_top2:+.2f}%")
            # Stop-loss sensitivity (30% and 50%) & 60bp cost stress
            for sl in (None, 0.30, 0.50):
                sl_trs = [simulate_trade(r, pick["d"], pick["h"], cost_bps=60.0, hedged=True, stop_loss_pct=sl) for r in sub_recs]
                sl_trs = [t for t in sl_trs if t and t["pre_pump"] >= (0.10 if pick["flt"]=="pump10" else -999)]
                n_stop = sum(1 for t in sl_trs if t["stopped"])
                print(f"  Stress (60bp RT, stop={sl}): n={len(sl_trs)}, stopped={n_stop}, mean={np.mean([t['net_ret'] for t in sl_trs])*100:+.2f}%, OOS={np.mean([t['net_ret'] for t in sl_trs if t['year']>=2026])*100:+.2f}%")
            # Unhedged comparison
            uh_trs = [simulate_trade(r, pick["d"], pick["h"], cost_bps=25.0, hedged=False) for r in sub_recs]
            uh_trs = [t for t in uh_trs if t and t["pre_pump"] >= (0.10 if pick["flt"]=="pump10" else -999)]
            print(f"  Unhedged (25bp RT): n={len(uh_trs)}, mean={np.mean([t['net_ret'] for t in uh_trs])*100:+.2f}%, IS={np.mean([t['net_ret'] for t in uh_trs if t['year']<=2025])*100:+.2f}%, OOS={np.mean([t['net_ret'] for t in uh_trs if t['year']>=2026])*100:+.2f}%")
