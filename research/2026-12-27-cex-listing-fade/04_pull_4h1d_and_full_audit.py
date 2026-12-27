#!/usr/bin/env python3
"""Stage 4: Pull HL 4h (covers Sep 2024-Dec 2026) and 1d (covers 2023-2026) candles for ALL 97
pre-event-live events + BTC, and run the complete 2024-2026 IS/OOS event study + adversarial audit."""
import json, math, time, urllib.request
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import numpy as np
from scipy import stats

OUT = Path("/workspace/polyclaude-live/research/2026-12-27-cex-listing-fade")
data = json.loads((OUT / "hl_event_data.json").read_text())
valid = [r for r in data if r["pre_funding_hrs"] >= 24]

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
            time.sleep(1.0 * (attempt + 1))

# Pull 4h and 1d candles for events missing 1h candles (or all events so 4h is uniform!)
cache_4h_path = OUT / "hl_event_data_4h1d.json"
if cache_4h_path.exists():
    valid = json.loads(cache_4h_path.read_text())
    print(f"Loaded cached 4h/1d data for {len(valid)} events.")
else:
    print(f"Fetching HL 4h & 1d candles for {len(valid)} valid events...")
    def add_4h1d(rec):
        coin = rec["event"]["hl_coin"]
        t0 = rec["event"]["list_ms"]
        s4 = t0 - 8 * 86400 * 1000
        e4 = t0 + 16 * 86400 * 1000
        c4 = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "4h", "startTime": s4, "endTime": e4}})
        b4 = hl_post({"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "4h", "startTime": t0 - 48*3600*1000, "endTime": e4}})
        cd = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": s4, "endTime": e4}})
        bd = hl_post({"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "1d", "startTime": t0 - 48*3600*1000, "endTime": e4}})
        rec["alt_4h"] = [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in c4]
        rec["btc_4h"] = [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in b4]
        rec["alt_1d"] = [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in cd]
        rec["btc_1d"] = [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in bd]
        return rec

    out = []
    errs = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(add_4h1d, r): r for r in valid}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                out.append(f.result())
            except Exception as e:
                errs += 1
                print("  ERR:", futs[f]["event"]["hl_coin"], e)
            if i % 25 == 0 or i == len(valid):
                print(f"  done {i}/{len(valid)} (errs={errs})")
    # Retry any missed sequentially
    have = {(r["event"]["venue"], r["event"]["hl_coin"], r["event"]["list_ms"]) for r in out}
    for r in valid:
        if (r["event"]["venue"], r["event"]["hl_coin"], r["event"]["list_ms"]) not in have:
            time.sleep(1.5)
            out.append(add_4h1d(r))
    out.sort(key=lambda r: (r["event"]["venue"], r["event"]["list_ms"]))
    valid = out
    cache_4h_path.write_text(json.dumps(valid))
    print(f"Saved {len(valid)} events with 4h/1d candles.")

# Coverage report
for v in ("upbit_krw", "binance_spot"):
    sub = [r for r in valid if r["event"]["venue"] == v]
    n1h = sum(1 for r in sub if any(c[0] >= r["event"]["list_ms"] for c in r["alt_candles"]))
    n4h = sum(1 for r in sub if any(c[0] >= r["event"]["list_ms"] for c in r["alt_4h"]))
    n1d = sum(1 for r in sub if any(c[0] >= r["event"]["list_ms"] for c in r["alt_1d"]))
    print(f"Coverage {v:12s}: total={len(sub)}, 1h={n1h}, 4h={n4h}, 1d={n1d}")

def find_bar_idx(candles, target_ms):
    for i, c in enumerate(candles):
        if c[0] >= target_ms:
            return i
    return None

def simulate_trade(rec, delay_h, hold_h, cost_bps=40.0, hedged=True, stop_loss_pct=None, mode="best"):
    """mode='best' uses 4h when available (Sep 2024-Dec 2026), else 1d (2023-Aug 2024).
    mode='4h' uses strictly 4h bars. mode='1d' uses strictly 1d bars (for uniform 2024-2026 comparison)."""
    ev = rec["event"]
    t0 = ev["list_ms"]
    t_ent_target = t0 + delay_h * 3600 * 1000
    t_ex_target = t_ent_target + hold_h * 3600 * 1000

    # Pick series
    series = None
    if mode in ("best", "4h") and rec.get("alt_4h") and rec.get("btc_4h"):
        ai = find_bar_idx(rec["alt_4h"], t_ent_target)
        bi = find_bar_idx(rec["btc_4h"], t_ent_target)
        if ai is not None and bi is not None and rec["alt_4h"][ai][0] <= t_ent_target + 6 * 3600 * 1000:
            series = ("4h", rec["alt_4h"], rec["btc_4h"], ai, bi)
    if series is None and mode in ("best", "1d") and rec.get("alt_1d") and rec.get("btc_1d"):
        ai = find_bar_idx(rec["alt_1d"], t_ent_target)
        bi = find_bar_idx(rec["btc_1d"], t_ent_target)
        if ai is not None and bi is not None and rec["alt_1d"][ai][0] <= t_ent_target + 26 * 3600 * 1000:
            series = ("1d", rec["alt_1d"], rec["btc_1d"], ai, bi)
    if series is None:
        return None

    tf, alt_c, btc_c, ai_ent, bi_ent = series
    t_ent = alt_c[ai_ent][0]
    alt_ent_px = alt_c[ai_ent][1]
    btc_ent_px = btc_c[bi_ent][1]

    # Causal pre-entry pump
    ai_pre = find_bar_idx(alt_c, t0 - 24 * 3600 * 1000)
    pre_pump = (alt_ent_px / alt_c[ai_pre][1] - 1.0) if (ai_pre is not None and alt_c[ai_pre][1] > 0) else 0.0

    # Pre-event 7d ADV (strictly before t0 - 24h)
    v_start, v_end = t0 - 8 * 86400 * 1000, t0 - 24 * 3600 * 1000
    pre_bars = [c for c in rec["alt_1d"] if v_start <= c[0] < v_end]
    pre_adv = (sum(c[5] * c[4] for c in pre_bars) / len(pre_bars)) if pre_bars else 0.0

    # Exit bar
    ai_ex = find_bar_idx(alt_c, t_ex_target)
    if ai_ex is None:
        ai_ex = len(alt_c) - 1
        alt_ex_px = alt_c[ai_ex][4]
        t_ex = alt_c[ai_ex][0] + (4 if tf == "4h" else 24) * 3600 * 1000
        delisted_early = True
    else:
        alt_ex_px = alt_c[ai_ex][1]
        t_ex = alt_c[ai_ex][0]
        delisted_early = False

    bi_ex = find_bar_idx(btc_c, t_ex)
    if bi_ex is None:
        bi_ex = len(btc_c) - 1
    btc_ex_px = btc_c[bi_ex][1] if not delisted_early else btc_c[bi_ex][4]

    # MAE & stop-loss
    btc_map = {c[0]: c for c in btc_c}
    mae = 0.0
    stopped = False
    for idx in range(ai_ent, ai_ex):
        bar = alt_c[idx]
        bt = bar[0]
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
            t_ex = bt + (4 if tf == "4h" else 24) * 3600 * 1000
            break

    # Exact hourly funding over [t_ent, t_ex)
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
        "venue": ev["venue"], "coin": ev["hl_coin"], "year": ev["year"], "tf": tf,
        "iso_wk": iso_wk, "list_iso": ev["list_iso"], "t_ent": t_ent, "t_ex": t_ex,
        "pre_adv_usd": pre_adv, "pre_pump": pre_pump,
        "gross_price": gross_price, "alt_fund": alt_fund, "btc_fund": btc_fund,
        "net_fund": net_fund, "cost": cost, "net_ret": net_ret,
        "mae": mae, "stopped": stopped, "delisted_early": delisted_early,
    }

rng = np.random.default_rng(42)
def cluster_boot(trades, n_boot=5000):
    if len(trades) < 3:
        return (np.nan, np.nan, np.nan, np.nan, 1.0)
    wks = {}
    for tr in trades:
        wks.setdefault(tr["iso_wk"], []).append(tr["net_ret"])
    wk_arrs = [np.array(wks[k]) for k in wks]
    n_wk = len(wk_arrs)
    means = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n_wk, size=n_wk)
        means[b] = sum(wk_arrs[i].sum() for i in idx) / sum(len(wk_arrs[i]) for i in idx)
    return (np.percentile(means, 5), np.percentile(means, 95), np.percentile(means, 2.5), np.percentile(means, 97.5), float(np.mean(means <= 0.0)))

def deflated_sharpe(rets, n_trials):
    if len(rets) < 5 or np.std(rets, ddof=1) == 0:
        return 0.0
    sr = np.mean(rets) / np.std(rets, ddof=1)
    skew = stats.skew(rets)
    kurt = stats.kurtosis(rets, fisher=False)
    euler = 0.5772156649
    sr0 = math.sqrt(1.0 / max(1, len(rets) - 1)) * (
        (1 - euler) * stats.norm.ppf(1 - 1.0 / n_trials) + euler * stats.norm.ppf(1 - 1.0 / (n_trials * math.e))
    )
    denom = math.sqrt(max(1e-9, (1 - skew * sr + ((kurt - 1) / 4.0) * sr * sr) / max(1, len(rets) - 1)))
    return float(stats.norm.cdf((sr - sr0) / denom))

# Full grid on 4h (Sep 2024-Dec 2026) and best (4h + 1d fallback -> full 2023-2026)
DELAYS = [4, 12, 24]
HOLDS = [24, 72, 168, 336]
FILTERS = [("all", -999.0), ("pump10", 0.10)]

for venue_label, venue_list in [("upbit_krw", ["upbit_krw"]), ("binance_spot", ["binance_spot"])]:
    sub_recs = [r for r in valid if r["event"]["venue"] in venue_list]
    rows = []
    for flt_name, flt_min in FILTERS:
        for d in DELAYS:
            for h in HOLDS:
                trs = [simulate_trade(r, d, h, cost_bps=40.0, hedged=True, mode="best") for r in sub_recs]
                trs = [t for t in trs if t and t["pre_pump"] >= flt_min]
                is_trs = [t for t in trs if t["year"] <= 2025]
                oos_trs = [t for t in trs if t["year"] >= 2026]
                rets_all = [t["net_ret"] for t in trs]
                rets_is = [t["net_ret"] for t in is_trs]
                rets_oos = [t["net_ret"] for t in oos_trs]
                ci90_l, ci90_u, ci95_l, ci95_u, p_all = cluster_boot(trs, 5000)
                oos_ci90_l, oos_ci90_u, _, _, p_oos = cluster_boot(oos_trs, 5000)
                rows.append({
                    "name": f"{flt_name}_d{d}_h{h}", "flt": flt_name, "d": d, "h": h,
                    "n_all": len(trs), "n_is": len(is_trs), "n_oos": len(oos_trs),
                    "mean_all": np.mean(rets_all) if rets_all else np.nan,
                    "med_all": np.median(rets_all) if rets_all else np.nan,
                    "gross_all": np.mean([t["gross_price"] for t in trs]) if trs else np.nan,
                    "fund_all": np.mean([t["net_fund"] for t in trs]) if trs else np.nan,
                    "mean_is": np.mean(rets_is) if rets_is else np.nan,
                    "mean_oos": np.mean(rets_oos) if rets_oos else np.nan,
                    "ci90": (ci90_l, ci90_u), "oos_ci90": (oos_ci90_l, oos_ci90_u),
                    "p_all": p_all, "p_oos": p_oos,
                    "dsr_all": deflated_sharpe(rets_all, 24),
                    "dsr_oos": deflated_sharpe(rets_oos, 24),
                    "mae_min": min([t["mae"] for t in trs]) if trs else np.nan,
                    "trades": trs,
                })
    # Holm-Bonferroni across 24 variants
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p_all"])
    prev = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, max(prev, rows[idx]["p_all"] * (len(rows) - rank)))
        rows[idx]["p_holm"] = adj
        prev = adj

    rows_sorted = sorted(rows, key=lambda x: -x["mean_all"] if not np.isnan(x["mean_all"]) else -999)
    print(f"\n================ FULL 2023-2026 {venue_label.upper()} (BTC-hedged, 40bp RT, 24 variants) ================")
    print(f"{'Variant':16s} {'n(IS/OOS)':10s} {'Gross%':7s} {'Fund%':7s} {'Net%':7s} {'Med%':7s} {'IS%':7s} {'OOS%':7s} {'All_CI90%':15s} {'OOS_CI90%':15s} {'p_Hlm':6s} {'DSR':5s} {'MinMAE':7s}")
    for r in rows_sorted[:10]:
        print(f"{r['name']:16s} {r['n_all']:2d}({r['n_is']:2d}/{r['n_oos']:2d}) "
              f"{r['gross_all']*100:+6.2f}% {r['fund_all']*100:+6.2f}% {r['mean_all']*100:+6.2f}% {r['med_all']*100:+6.2f}% "
              f"{r['mean_is']*100:+6.2f}% {r['mean_oos']*100:+6.2f}% "
              f"[{r['ci90'][0]*100:+5.1f},{r['ci90'][1]*100:+5.1f}] [{r['oos_ci90'][0]*100:+5.1f},{r['oos_ci90'][1]*100:+5.1f}] "
              f"{r['p_holm']:6.3f} {r['dsr_all']:5.2f} {r['mae_min']*100:+6.1f}%")
    print("  Bottom 3:")
    for r in rows_sorted[-3:]:
        print(f"  {r['name']:16s} {r['n_all']:2d}({r['n_is']:2d}/{r['n_oos']:2d}) Net={r['mean_all']*100:+6.2f}% (IS {r['mean_is']*100:+6.2f}%, OOS {r['mean_oos']*100:+6.2f}%) Fund={r['fund_all']*100:+6.2f}%")

    if venue_label == "upbit_krw":
        for pick_name in ("all_d4_h168", "all_d4_h336", "all_d4_h72", "pump10_d4_h168"):
            pick = next(x for x in rows if x["name"] == pick_name)
            trs = pick["trades"]
            print(f"\n--- YEAR-BY-YEAR & ADVERSARIAL AUDIT: upbit_krw {pick_name} (n={len(trs)}) ---")
            for yr in (2024, 2025, 2026):
                yt = [t for t in trs if t["year"] == yr]
                if yt:
                    print(f"  {yr}: n={len(yt):2d}, win={np.mean([t['net_ret']>0 for t in yt])*100:4.1f}%, "
                          f"gross={np.mean([t['gross_price'] for t in yt])*100:+6.2f}%, "
                          f"fund={np.mean([t['net_fund'] for t in yt])*100:+6.2f}%, "
                          f"net={np.mean([t['net_ret'] for t in yt])*100:+6.2f}%, med={np.median([t['net_ret'] for t in yt])*100:+6.2f}%, "
                          f"minMAE={min(t['mae'] for t in yt)*100:+6.1f}%")
            # Strict 4h-only check (no 1d fallback)
            t4 = [t for t in trs if t["tf"] == "4h"]
            print(f"  Strict 4h-only (n={len(t4)}): net={np.mean([t['net_ret'] for t in t4])*100:+.2f}%, IS={np.mean([t['net_ret'] for t in t4 if t['year']<=2025])*100:+.2f}%, OOS={np.mean([t['net_ret'] for t in t4 if t['year']>=2026])*100:+.2f}%")
            s_trs = sorted(trs, key=lambda t: t["net_ret"])
            print(f"  Worst 4: {[(t['coin'], t['list_iso'][:10], round(t['net_ret']*100,1), round(t['net_fund']*100,1), round(t['mae']*100,1)) for t in s_trs[:4]]}")
            print(f"  Best  4: {[(t['coin'], t['list_iso'][:10], round(t['net_ret']*100,1), round(t['net_fund']*100,1), round(t['mae']*100,1)) for t in s_trs[-4:]]}")
            print(f"  Leave-top-3-out: {np.mean([t['net_ret'] for t in s_trs[:-3]])*100:+.2f}% | Winsorized [-50%,+50%]: {np.mean([max(-0.5, min(0.5, t['net_ret'])) for t in trs])*100:+.2f}%")
            for sl in (None, 0.30, 0.50):
                sl_trs = [simulate_trade(r, pick["d"], pick["h"], cost_bps=60.0, hedged=True, stop_loss_pct=sl, mode="best") for r in sub_recs]
                sl_trs = [t for t in sl_trs if t and t["pre_pump"] >= (0.10 if pick["flt"]=="pump10" else -999)]
                n_stop = sum(1 for t in sl_trs if t["stopped"])
                print(f"  Stress (60bp RT, stop={sl}): n={len(sl_trs)}, stopped={n_stop}, all={np.mean([t['net_ret'] for t in sl_trs])*100:+.2f}%, IS={np.mean([t['net_ret'] for t in sl_trs if t['year']<=2025])*100:+.2f}%, OOS={np.mean([t['net_ret'] for t in sl_trs if t['year']>=2026])*100:+.2f}%")
