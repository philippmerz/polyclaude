#!/usr/bin/env python3
"""
Step 2: Pull exact HL 4h/1d candles + hourly funding for all 66 Bithumb KRW events
(plus BTC + 7-alt placebo basket + live L2 spreads), and run full OOS + 6-part adversarial audit.
"""
import json
import math
import pathlib
import time
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
import requests
from scipy import stats

DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = DIR / "data"
UNIV_PATH = DATA_DIR / "bithumb_universe.json"
CACHE_PATH = DATA_DIR / "bithumb_hl_data.json"

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-quant-research/1.0"})

PLACEBO_ALTS = ["ETH", "SOL", "ARB", "OP", "LINK", "SUI", "AVAX"]

def hl_post(payload, retries=8):
    for i in range(retries):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=20)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                time.sleep(2.5 * (i + 1))
            else:
                time.sleep(0.6 * (i + 1))
        except Exception:
            time.sleep(0.8 * (i + 1))
    raise RuntimeError(f"HL POST failed: {payload}")

def fetch_candles_range(coin, interval, start_ms, end_ms):
    step_ms = (4 * 3600 * 1000 if interval == "4h" else 86400 * 1000) * 3500
    out = []
    cur = start_ms
    while cur < end_ms:
        nxt = min(end_ms, cur + step_ms)
        c = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": cur, "endTime": nxt}})
        time.sleep(0.22)
        if c:
            out.extend(c)
        cur = nxt + 1
    by_t = {x["t"]: x for x in out}
    return [by_t[k] for k in sorted(by_t)]

def fetch_funding_range(coin, start_ms, end_ms):
    out = []
    cur = start_ms
    while cur < end_ms:
        fh = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms})
        time.sleep(0.22)
        if not fh:
            break
        out.extend(fh)
        last_t = max(int(x["time"]) for x in fh)
        if len(fh) < 500 or last_t <= cur:
            break
        cur = last_t + 1
    by_t = {int(x["time"]): float(x["fundingRate"]) for x in out}
    return [{"time": k, "fundingRate": by_t[k]} for k in sorted(by_t)]

def pull_data():
    if CACHE_PATH.exists():
        print("Using cached bithumb_hl_data.json")
        return json.loads(CACHE_PATH.read_text())

    univ = json.loads(UNIV_PATH.read_text())["valid"]
    min_t = min(e["t_ms"] for e in univ) - 72 * 3600 * 1000
    max_t = max(e["t_ms"] for e in univ) + 240 * 3600 * 1000

    print(f"Pulling BTC & {len(PLACEBO_ALTS)} placebo alts over full span...")
    ref_candles_4h = {}
    ref_candles_1d = {}
    for sym in ["BTC"] + PLACEBO_ALTS:
        ref_candles_4h[sym] = fetch_candles_range(sym, "4h", min_t, max_t)
        ref_candles_1d[sym] = fetch_candles_range(sym, "1d", min_t, max_t)
        print(f"  {sym}: 4h={len(ref_candles_4h[sym])}, 1d={len(ref_candles_1d[sym])}")

    print(f"Pulling per-event HL candles & funding for {len(univ)} Bithumb events...")
    events_data = []
    for i, ev in enumerate(univ):
        coin = ev["hl_coin"]
        t0 = ev["t_ms"]
        s_ms = t0 - 48 * 3600 * 1000
        e_ms = t0 + 216 * 3600 * 1000
        c4 = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "4h", "startTime": s_ms, "endTime": e_ms}})
        time.sleep(0.22)
        c1 = hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": s_ms, "endTime": e_ms}})
        time.sleep(0.22)
        f_alt = fetch_funding_range(coin, t0 - 12 * 3600 * 1000, e_ms)
        f_btc = fetch_funding_range("BTC", t0 - 12 * 3600 * 1000, e_ms)
        events_data.append({
            "meta": ev,
            "c4": c4 or [],
            "c1": c1 or [],
            "f_alt": f_alt,
            "f_btc": f_btc,
        })
        if (i + 1) % 15 == 0 or i + 1 == len(univ):
            print(f"  pulled {i+1}/{len(univ)}")

    spreads = {}
    coins_2026 = [e["hl_coin"] for e in univ if e["utc"].startswith("2026") and not e["hl_is_delisted"]]
    for c in sorted(set(coins_2026)):
        bk = hl_post({"type": "l2Book", "coin": c})
        time.sleep(0.18)
        if bk and bk.get("levels") and bk["levels"][0] and bk["levels"][1]:
            bid = float(bk["levels"][0][0]["px"])
            ask = float(bk["levels"][1][0]["px"])
            mid = 0.5 * (bid + ask)
            spreads[c] = round((ask - bid) / mid * 10000, 2) if mid > 0 else None

    payload = {
        "ref_4h": ref_candles_4h,
        "ref_1d": ref_candles_1d,
        "events": events_data,
        "live_spreads_2026_bps": spreads,
    }
    CACHE_PATH.write_text(json.dumps(payload))
    print(f"Saved {CACHE_PATH.name} ({CACHE_PATH.stat().st_size / 1e6:.2f} MB)")
    return payload

def find_next_bar_open(bars, target_ms, max_gap_ms=48*3600*1000):
    for b in bars:
        if b["t"] >= target_ms:
            if b["t"] - target_ms <= max_gap_ms:
                return b["t"], float(b["o"])
            return None, None
    return None, None

def find_bar_at_or_before(bars, target_ms, max_gap_ms=48*3600*1000):
    best = None
    for b in bars:
        if b["t"] <= target_ms:
            best = b
        else:
            break
    if best and target_ms - best["t"] <= max_gap_ms:
        return best["t"], float(best["c"])
    return None, None

def eval_trade(ev_data, ref_4h, ref_1d, delay_h, hold_h, rt_bps=40.0, hedge_mode="BTC"):
    meta = ev_data["meta"]
    t0 = meta["t_ms"]
    target_entry = t0 + delay_h * 3600 * 1000
    target_exit = target_entry + hold_h * 3600 * 1000

    c4 = ev_data["c4"]
    c1 = ev_data["c1"]
    use_4h = False
    et, e_px = find_next_bar_open(c4, target_entry, max_gap_ms=8*3600*1000)
    if et is not None:
        use_4h = True
        bars_alt = c4
        bars_ref = ref_4h
    else:
        et, e_px = find_next_bar_open(c1, target_entry, max_gap_ms=36*3600*1000)
        bars_alt = c1
        bars_ref = ref_1d
    if et is None or e_px <= 0:
        return None

    xt, x_px = find_next_bar_open(bars_alt, target_exit, max_gap_ms=36*3600*1000)
    delisted_exit = False
    if xt is None:
        later = [b for b in bars_alt if b["t"] > et]
        if not later:
            return None
        xt, x_px = later[-1]["t"], float(later[-1]["c"])
        delisted_exit = True

    _, px_pre24 = find_bar_at_or_before(bars_alt, t0 - 24 * 3600 * 1000, max_gap_ms=48*3600*1000)
    pump24 = (e_px / px_pre24 - 1.0) if (px_pre24 and px_pre24 > 0) else 0.0

    alt_short_ret = (e_px - x_px) / e_px

    if hedge_mode == "BTC":
        _, bh_e = find_next_bar_open(bars_ref["BTC"], et, max_gap_ms=36*3600*1000)
        _, bh_x = find_next_bar_open(bars_ref["BTC"], xt, max_gap_ms=36*3600*1000)
        if not bh_e or not bh_x:
            return None
        hedge_ret = (bh_x - bh_e) / bh_e
    elif hedge_mode == "ETH":
        _, bh_e = find_next_bar_open(bars_ref["ETH"], et, max_gap_ms=36*3600*1000)
        _, bh_x = find_next_bar_open(bars_ref["ETH"], xt, max_gap_ms=36*3600*1000)
        if not bh_e or not bh_x:
            return None
        hedge_ret = (bh_x - bh_e) / bh_e
    elif hedge_mode == "ALT7":
        rets = []
        for sym in PLACEBO_ALTS:
            _, ae = find_next_bar_open(bars_ref[sym], et, max_gap_ms=36*3600*1000)
            _, ax = find_next_bar_open(bars_ref[sym], xt, max_gap_ms=36*3600*1000)
            if ae and ax and ae > 0:
                rets.append((ax - ae) / ae)
        if not rets:
            return None
        hedge_ret = float(np.mean(rets))
    else:
        hedge_ret = 0.0

    p_rets = []
    for sym in PLACEBO_ALTS:
        _, ae = find_next_bar_open(bars_ref[sym], et, max_gap_ms=36*3600*1000)
        _, ax = find_next_bar_open(bars_ref[sym], xt, max_gap_ms=36*3600*1000)
        if ae and ax and ae > 0:
            p_rets.append((ax - ae) / ae)
    _, be = find_next_bar_open(bars_ref["BTC"], et, max_gap_ms=36*3600*1000)
    _, bx = find_next_bar_open(bars_ref["BTC"], xt, max_gap_ms=36*3600*1000)
    btc_r = (bx - be) / be if (be and bx) else 0.0
    placebo_alt_minus_btc = (float(np.mean(p_rets)) - btc_r) if p_rets else 0.0

    f_alt_sum = sum(x["fundingRate"] for x in ev_data["f_alt"] if et < x["time"] <= xt)
    f_btc_sum = sum(x["fundingRate"] for x in ev_data["f_btc"] if et < x["time"] <= xt)
    net_fund = f_alt_sum - f_btc_sum

    f4_pre = [x["fundingRate"] for x in ev_data["f_alt"] if et - 4 * 3600 * 1000 <= x["time"] <= et]
    ann_f4h = (sum(f4_pre) / len(f4_pre) * 24 * 365) if f4_pre else 0.0

    mae = 0.0
    in_bars = [b for b in bars_alt if et <= b["t"] <= xt]
    btc_map = {b["t"]: b for b in bars_ref["BTC"]}
    for b in in_bars:
        hi = float(b["h"])
        bb = btc_map.get(b["t"])
        b_px = float(bb["l"]) if bb else (be or 1.0)
        pair_r = (e_px - hi) / e_px + ((b_px - be) / be if be else 0.0)
        if pair_r < mae:
            mae = pair_r

    gross = alt_short_ret + hedge_ret
    net = gross + net_fund - (rt_bps / 10000.0)
    dt = datetime.fromtimestamp(et / 1000, tz=timezone.utc)
    iso_wk = f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"

    return {
        "coin": meta["hl_coin"],
        "sym": meta["sym"],
        "utc": meta["utc"],
        "year": int(meta["utc"][:4]),
        "week": iso_wk,
        "upbit_overlap": meta["upbit_overlap"],
        "pre_7d_adv_usd": meta["pre_7d_adv_usd"],
        "parity_ratio": meta.get("parity_ratio"),
        "use_4h": use_4h,
        "et": et,
        "xt": xt,
        "pump24": pump24,
        "ann_f4h": ann_f4h,
        "gross": gross,
        "fund": net_fund,
        "net": net,
        "mae": mae,
        "placebo_alt_minus_btc": placebo_alt_minus_btc,
        "delisted_exit": delisted_exit,
    }

def week_bootstrap_ci(trades, alpha=0.10, reps=4000, seed=42):
    if len(trades) < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    by_wk = defaultdict(list)
    for t in trades:
        by_wk[t["week"]].append(t["net"])
    wks = list(by_wk.keys())
    n_wks = len(wks)
    means = np.empty(reps)
    for r in range(reps):
        idx = rng.integers(0, n_wks, size=n_wks)
        vals = []
        for i in idx:
            vals.extend(by_wk[wks[i]])
        means[r] = np.mean(vals)
    lo = float(np.quantile(means, alpha / 2))
    hi = float(np.quantile(means, 1 - alpha / 2))
    return lo, hi

def deflated_sharpe(rets, n_trials=18):
    r = np.asarray(rets, dtype=float)
    n = len(r)
    if n < 3 or np.std(r, ddof=1) == 0:
        return 0.0
    sr = np.mean(r) / np.std(r, ddof=1)
    skew = float(stats.skew(r))
    kurt = float(stats.kurtosis(r, fisher=False))
    emc = 0.5772156649
    sr0 = math.sqrt(1.0 / n) * ((1 - emc) * stats.norm.ppf(1 - 1.0 / n_trials) + emc * stats.norm.ppf(1 - 1.0 / (n_trials * math.e)))
    denom = math.sqrt(max(1e-12, (1 - skew * sr + ((kurt - 1) / 4.0) * sr * sr) / (n - 1)))
    z = (sr - sr0) / denom
    return float(stats.norm.cdf(z))

def sim_discrete(trades, start_eq=120.0, leg_frac=0.25, max_conc=3, stop_loss=-0.50, min_notional=10.0):
    events = []
    for i, t in enumerate(sorted(trades, key=lambda x: x["et"])):
        events.append((t["et"], 1, i, t))
        events.append((t["xt"], 0, i, t))
    events.sort(key=lambda x: (x[0], x[1]))
    eq = start_eq
    peak = start_eq
    max_dd = 0.0
    open_pos = {}
    skipped_cap = 0
    skipped_min = 0
    taken = 0
    eq_2026_start = None
    for ts, kind, i, t in events:
        if eq_2026_start is None and ts >= int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000):
            eq_2026_start = eq
        if kind == 0:
            if i in open_pos:
                notional = open_pos.pop(i)
                ret = t["net"]
                if stop_loss is not None and t["mae"] <= stop_loss:
                    ret = stop_loss + t["fund"] - 0.0040
                eq += notional * ret
                peak = max(peak, eq)
                dd = (eq - peak) / peak
                max_dd = min(max_dd, dd)
        else:
            if len(open_pos) >= max_conc:
                skipped_cap += 1
                continue
            notional = eq * leg_frac
            if notional < min_notional:
                skipped_min += 1
                continue
            open_pos[i] = notional
            taken += 1
    years = 3.0
    cagr = (eq / start_eq) ** (1.0 / years) - 1.0 if eq > 0 else -1.0
    oos_2026 = (eq / eq_2026_start - 1.0) if (eq_2026_start and eq_2026_start > 0) else float("nan")
    return {
        "end_eq": round(eq, 2),
        "cagr": cagr,
        "oos_2026": oos_2026,
        "max_dd": max_dd,
        "taken": taken,
        "skipped_cap": skipped_cap,
        "skipped_min": skipped_min,
    }

def main():
    data = pull_data()
    ref_4h, ref_1d = data["ref_4h"], data["ref_1d"]
    evs = data["events"]

    ratios = [e["meta"].get("parity_ratio") for e in evs]
    valid_ratios = [r for r in ratios if r is not None]
    null_ratios = sum(1 for r in ratios if r is None)
    print(f"=== PARITY AUDIT (n={len(evs)}) ===")
    print(f"  valid={len(valid_ratios)}, null={null_ratios}, min={min(valid_ratios):.4f}, max={max(valid_ratios):.4f}")

    sp = [v for v in data["live_spreads_2026_bps"].values() if v is not None]
    print(f"=== LIVE 2026 HL L2 SPREADS (n={len(sp)}) ===")
    if sp:
        print(f"  median={np.median(sp):.2f} bps, mean={np.mean(sp):.2f} bps, max={max(sp):.2f} bps")
        print(" ", data["live_spreads_2026_bps"])

    pure_evs = [e for e in evs if e["meta"]["upbit_overlap"] != "simultaneous_upbit"]
    print(f"\n=== 18-VARIANT GRID: PURE EX-UPBIT BITHUMB (n_raw={len(pure_evs)}, 40bps RT, BTC-hedged) ===")
    grid_rows = []
    for delay_h in [4, 12, 24]:
        for hold_h in [72, 168]:
            all_t = [eval_trade(e, ref_4h, ref_1d, delay_h, hold_h, 40.0, "BTC") for e in pure_evs]
            all_t = [t for t in all_t if t is not None]
            for flt_name, flt_fn in [("all", lambda t: True), ("pump5", lambda t: t["pump24"] >= 0.05), ("pump10", lambda t: t["pump24"] >= 0.10)]:
                ts = [t for t in all_t if flt_fn(t)]
                if len(ts) < 5:
                    continue
                rets = [t["net"] for t in ts]
                is_r = [t["net"] for t in ts if t["year"] < 2026]
                oos_r = [t["net"] for t in ts if t["year"] == 2026]
                ci90 = week_bootstrap_ci(ts, 0.10, 4000)
                ci95 = week_bootstrap_ci(ts, 0.05, 4000)
                tstat, p2 = stats.ttest_1samp(rets, 0.0)
                p1 = p2 / 2.0 if tstat > 0 else 1.0 - p2 / 2.0
                dsr = deflated_sharpe(rets, 18)
                grid_rows.append({
                    "name": f"{flt_name}_d{delay_h}_h{hold_h}",
                    "n": len(ts), "n_is": len(is_r), "n_oos": len(oos_r),
                    "gross": np.mean([t["gross"] for t in ts]),
                    "fund": np.mean([t["fund"] for t in ts]),
                    "net": np.mean(rets),
                    "med": np.median(rets),
                    "is_net": np.mean(is_r) if is_r else float("nan"),
                    "oos_net": np.mean(oos_r) if oos_r else float("nan"),
                    "ci90": ci90, "ci95": ci95,
                    "p1": p1, "dsr": dsr,
                    "min_mae": min(t["mae"] for t in ts),
                    "win": np.mean([1 if r > 0 else 0 for r in rets]),
                })

    order = np.argsort([r["p1"] for r in grid_rows])
    m = len(grid_rows)
    prev = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, max(prev, grid_rows[idx]["p1"] * (m - rank)))
        grid_rows[idx]["p_holm"] = adj
        prev = adj

    grid_rows.sort(key=lambda r: r["p1"])
    print(f"{'Variant':18s} {'n(IS/OOS)':>10s} {'Gross%':>7s} {'Fund%':>7s} {'Net%':>7s} {'Med%':>7s} {'IS%':>7s} {'OOS%':>7s} {'CI90%':>15s} {'p_Holm':>7s} {'DSR':>5s} {'MAE%':>7s}")
    for r in grid_rows:
        print(f"{r['name']:18s} {r['n']:2d}({r['n_is']:2d}/{r['n_oos']:2d}) {r['gross']*100:+6.2f}% {r['fund']*100:+6.2f}% {r['net']*100:+6.2f}% {r['med']*100:+6.2f}% {r['is_net']*100:+6.2f}% {r['oos_net']*100:+6.2f}% [{r['ci90'][0]*100:+5.1f},{r['ci90'][1]*100:+5.1f}] {r['p_holm']:7.3f} {r['dsr']:5.2f} {r['min_mae']*100:+6.1f}%")

    print("\n=== PRIMARY SPEC (all_d12_h168, 40bps RT) DECOMPOSITION BY UPBIT OVERLAP ===")
    all_d12 = [eval_trade(e, ref_4h, ref_1d, 12, 168, 40.0, "BTC") for e in evs]
    all_d12 = [t for t in all_d12 if t is not None]
    for grp_name, pred in [
        ("ALL Bithumb (incl sim Upbit)", lambda t: True),
        ("PURE ex-Upbit (PRIMARY)", lambda t: t["upbit_overlap"] != "simultaneous_upbit"),
        ("  bithumb_only", lambda t: t["upbit_overlap"] == "bithumb_only"),
        ("  bithumb_before_upbit", lambda t: t["upbit_overlap"] == "bithumb_before_upbit"),
        ("  bithumb_after_upbit (all)", lambda t: t["upbit_overlap"] in ("bithumb_after_upbit", "bithumb_after_upbit_old")),
        ("  simultaneous_upbit (EXCL)", lambda t: t["upbit_overlap"] == "simultaneous_upbit"),
    ]:
        ts = [t for t in all_d12 if pred(t)]
        if not ts:
            continue
        ci90 = week_bootstrap_ci(ts, 0.10, 4000)
        is_r = [t["net"] for t in ts if t["year"] < 2026]
        oos_r = [t["net"] for t in ts if t["year"] == 2026]
        print(f"  {grp_name:32s} n={len(ts):2d} net={np.mean([t['net'] for t in ts])*100:+6.2f}% med={np.median([t['net'] for t in ts])*100:+6.2f}% IS={np.mean(is_r)*100 if is_r else 0:+6.2f}%(n={len(is_r)}) OOS={np.mean(oos_r)*100 if oos_r else 0:+6.2f}%(n={len(oos_r)}) CI90=[{ci90[0]*100:+5.1f},{ci90[1]*100:+5.1f}] win={np.mean([t['net']>0 for t in ts])*100:4.1f}%")

    pure_d12 = [t for t in all_d12 if t["upbit_overlap"] != "simultaneous_upbit"]
    print("\n=== PURE EX-UPBIT all_d12_h168 BY YEAR ===")
    for yr in [2024, 2025, 2026]:
        ts = [t for t in pure_d12 if t["year"] == yr]
        if ts:
            print(f"  {yr}: n={len(ts):2d} net={np.mean([t['net'] for t in ts])*100:+6.2f}% med={np.median([t['net'] for t in ts])*100:+6.2f}% win={np.mean([t['net']>0 for t in ts])*100:4.1f}% pump24_mean={np.mean([t['pump24'] for t in ts])*100:+5.1f}%")

    print("\n=== ADVERSARIAL AUDIT: ALT-BETA PLACEBO & COST STRESS (PURE EX-UPBIT all_d12_h168) ===")
    print(f"  Placebo 7-alt minus BTC on exact same {len(pure_d12)} windows: {np.mean([t['placebo_alt_minus_btc'] for t in pure_d12])*100:+.2f}%")
    for hm in ["BTC", "ETH", "ALT7"]:
        ts = [eval_trade(e, ref_4h, ref_1d, 12, 168, 40.0, hm) for e in pure_evs]
        ts = [t for t in ts if t is not None]
        is_r = [t["net"] for t in ts if t["year"] < 2026]
        oos_r = [t["net"] for t in ts if t["year"] == 2026]
        ci90 = week_bootstrap_ci(ts, 0.10, 4000)
        print(f"  Hedge={hm:4s} (40bps): n={len(ts)} net={np.mean([t['net'] for t in ts])*100:+6.2f}% IS={np.mean(is_r)*100:+6.2f}% OOS={np.mean(oos_r)*100:+6.2f}% CI90=[{ci90[0]*100:+5.1f},{ci90[1]*100:+5.1f}]")
    ts60 = [eval_trade(e, ref_4h, ref_1d, 12, 168, 60.0, "BTC") for e in pure_evs]
    ts60 = [t for t in ts60 if t is not None]
    print(f"  Cost stress 60bps RT (BTC): n={len(ts60)} net={np.mean([t['net'] for t in ts60])*100:+6.2f}%")

    print("\n=== ADVERSARIAL AUDIT: CAUSAL PRE-EVENT 7D ADV FILTER (PURE EX-UPBIT all_d12_h168) ===")
    for adv_min in [0, 250_000, 500_000, 1_000_000, 2_000_000]:
        ts = [t for t in pure_d12 if t["pre_7d_adv_usd"] >= adv_min]
        if ts:
            ci90 = week_bootstrap_ci(ts, 0.10, 4000)
            oos_r = [t["net"] for t in ts if t["year"] == 2026]
            print(f"  ADV >= USD {adv_min/1e6:4.2f}M: n={len(ts):2d} net={np.mean([t['net'] for t in ts])*100:+6.2f}% OOS={np.mean(oos_r)*100 if oos_r else 0:+6.2f}%(n={len(oos_r)}) CI90=[{ci90[0]*100:+5.1f},{ci90[1]*100:+5.1f}]")

    nf_in = [t for t in pure_d12 if t["ann_f4h"] <= -0.75]
    nf_out = [t for t in pure_d12 if t["ann_f4h"] > -0.75]
    print("\n=== ADVERSARIAL AUDIT: INTERACTION WITH hl_negfund (ann_f4h <= -75%) ===")
    if nf_in:
        print(f"  Inside negfund zone (n={len(nf_in)}): short net={np.mean([t['net'] for t in nf_in])*100:+6.2f}% (fund={np.mean([t['fund'] for t in nf_in])*100:+5.2f}%)")
    if nf_out:
        print(f"  Outside negfund zone (n={len(nf_out)}): short net={np.mean([t['net'] for t in nf_out])*100:+6.2f}% (fund={np.mean([t['fund'] for t in nf_out])*100:+5.2f}%)")

    print("\n=== DISCRETE PORTFOLIO SIM (PURE EX-UPBIT BITHUMB all_d12_h168, 25%/leg, max 3 conc) ===")
    for eq0 in [120.0, 1000.0]:
        for sl in [None, -0.50]:
            s = sim_discrete(pure_d12, eq0, 0.25, 3, sl)
            print(f"  USD {eq0:6.0f} stop={str(sl):5s}: end=USD {s['end_eq']:7.2f} CAGR={s['cagr']*100:+5.1f}% 2026_OOS={s['oos_2026']*100:+5.1f}% MaxDD={s['max_dd']*100:+5.1f}% taken={s['taken']} skip_cap={s['skipped_cap']} skip_min={s['skipped_min']}")

    pure_sorted = sorted(pure_d12, key=lambda x: x["net"])
    print("\n=== WORST 5 & BEST 5 PURE EX-UPBIT TRADES (all_d12_h168) ===")
    print("  WORST:", [(t["coin"], t["utc"][:10], round(t["net"]*100, 1), round(t["mae"]*100, 1), round(t["fund"]*100, 1)) for t in pure_sorted[:5]])
    print("  BEST: ", [(t["coin"], t["utc"][:10], round(t["net"]*100, 1), round(t["mae"]*100, 1), round(t["fund"]*100, 1)) for t in pure_sorted[-5:]])

if __name__ == "__main__":
    main()
