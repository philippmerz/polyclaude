#!/usr/bin/env python3
"""
Step 3: Complete 100% parity audit (using daily KRW-BTC / HL BTC) + check all_d4_h168
adversarial controls + ex-outlier sensitivity for REPORT.md.
"""
import json, pathlib, time
from datetime import datetime, timezone
import numpy as np
import requests
import sys, importlib.util

DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = DIR / "data"
data = json.loads((DATA_DIR / "bithumb_hl_data.json").read_text())
ref_4h, ref_1d, evs = data["ref_4h"], data["ref_1d"], data["events"]

S = requests.Session()
btc_krw_days = {}
to_dt = datetime(2026, 12, 29, 0, 0, 0, tzinfo=timezone.utc)
for _ in range(7):
    r = S.get("https://api.bithumb.com/v1/candles/days", params={"market": "KRW-BTC", "to": to_dt.strftime("%Y-%m-%d %H:%M:%S"), "count": 200}, timeout=12).json()
    time.sleep(0.1)
    if not isinstance(r, list) or not r:
        break
    for c in r:
        day_str = c["candle_date_time_utc"][:10]
        btc_krw_days[day_str] = float(c["trade_price"])
    earliest = datetime.strptime(r[-1]["candle_date_time_utc"], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    if earliest.year < 2024:
        break
    to_dt = earliest

hl_btc_days = {datetime.fromtimestamp(b["t"]/1000, tz=timezone.utc).strftime("%Y-%m-%d"): float(b["c"]) for b in ref_1d["BTC"]}

ratios = []
bad = []
for e in evs:
    m = e["meta"]
    d = m["utc"][:10]
    bk = btc_krw_days.get(d)
    hb = hl_btc_days.get(d)
    if bk and hb and m.get("open_krw") and m.get("hl_px_at_tlist"):
        fx = bk / hb
        b_usd = float(m["open_krw"]) / fx
        hl_unit = float(m["hl_px_at_tlist"]) / float(m["k_factor"])
        ratio = b_usd / hl_unit
        ratios.append(ratio)
        if not (0.80 <= ratio <= 1.25):
            bad.append((m["sym"], m["hl_coin"], d, round(ratio, 4), round(b_usd, 5), round(hl_unit, 5)))
print(f"=== FULL 66-EVENT PARITY AUDIT ===")
print(f"  covered={len(ratios)}/{len(evs)}, min={min(ratios):.4f}, max={max(ratios):.4f}, outside [0.80,1.25]={len(bad)}")
for b in bad:
    print("  OUTLIER:", b)

sys.path.insert(0, str(DIR))
spec = importlib.util.spec_from_file_location("m2", str(DIR / "02_pull_hl_and_analyze.py"))
m2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m2)

pure_evs = [e for e in evs if e["meta"]["upbit_overlap"] != "simultaneous_upbit"]
print("\n=== CHECK BEST GRID VARIANT all_d4_h168 (PURE EX-UPBIT) ===")
for hm in ["BTC", "ETH", "ALT7"]:
    ts = [m2.eval_trade(e, ref_4h, ref_1d, 4, 168, 40.0, hm) for e in pure_evs]
    ts = [t for t in ts if t is not None]
    ci90 = m2.week_bootstrap_ci(ts, 0.10, 4000)
    ci95 = m2.week_bootstrap_ci(ts, 0.05, 4000)
    is_r = [t["net"] for t in ts if t["year"] < 2026]
    oos_r = [t["net"] for t in ts if t["year"] == 2026]
    print(f"  d4_h168 {hm:4s}: n={len(ts)} net={np.mean([t['net'] for t in ts])*100:+6.2f}% IS={np.mean(is_r)*100:+6.2f}% OOS={np.mean(oos_r)*100:+6.2f}% CI90=[{ci90[0]*100:+5.1f},{ci90[1]*100:+5.1f}] CI95=[{ci95[0]*100:+5.1f},{ci95[1]*100:+5.1f}]")

ts_d4 = [m2.eval_trade(e, ref_4h, ref_1d, 4, 168, 40.0, "BTC") for e in pure_evs]
ts_d4 = [t for t in ts_d4 if t is not None]
for yr in [2024, 2025, 2026]:
    ys = [t for t in ts_d4 if t["year"] == yr]
    print(f"  d4_h168 {yr}: n={len(ys)} net={np.mean([t['net'] for t in ys])*100:+6.2f}% med={np.median([t['net'] for t in ys])*100:+6.2f}% win={np.mean([t['net']>0 for t in ys])*100:4.1f}%")
for sl in [None, -0.50]:
    s = m2.sim_discrete(ts_d4, 120.0, 0.25, 3, sl)
    print(f"  d4_h168 USD120 stop={str(sl):5s}: end=USD {s['end_eq']:6.2f} CAGR={s['cagr']*100:+5.1f}% 2026_OOS={s['oos_2026']*100:+5.1f}% MaxDD={s['max_dd']*100:+5.1f}%")

ts_d12 = [m2.eval_trade(e, ref_4h, ref_1d, 12, 168, 40.0, "BTC") for e in pure_evs]
ts_d12 = [t for t in ts_d12 if t is not None]
ex_bio = [t for t in ts_d12 if t["coin"] != "BIO"]
ci_ex = m2.week_bootstrap_ci(ex_bio, 0.10, 4000)
print(f"\n=== d12_h168 EX-BIO SENSITIVITY (n={len(ex_bio)}) ===")
print(f"  net={np.mean([t['net'] for t in ex_bio])*100:+6.2f}% CI90=[{ci_ex[0]*100:+5.1f},{ci_ex[1]*100:+5.1f}] DSR={m2.deflated_sharpe([t['net'] for t in ex_bio], 18):.2f}")
