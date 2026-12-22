#!/usr/bin/env python3
"""Audit all 11 severe Binance delistings (exit at min(T_ann+168h, last_HL_bar)) so we don't drop coins that HL also delisted!"""
import json
import numpy as np
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
df_raw = pd.read_csv(f"{OUT}/binance_hl_delist_events_raw.csv")
with open(f"{OUT}/delist_hl_event_data.json") as f:
    ev_cache = json.load(f)

def refine_cat(row):
    cat = row["category"]
    t = str(row["title"]).upper()
    if cat == "futures":
        return "futures_secondary" if ("COIN-M" in t or "BUSD" in t) else "futures_usdt"
    return cat
df_raw["subcat"] = df_raw.apply(refine_cat, axis=1)
df_raw = df_raw.sort_values("announce_ts_ms").reset_index(drop=True)
keep_idx, last_seen = [], {}
for idx, r in df_raw.iterrows():
    key = (r["coin"], r["subcat"])
    if key in last_seen and (r["announce_ts_ms"] - last_seen[key]) < 7 * 86400 * 1000:
        continue
    last_seen[key] = r["announce_ts_ms"]
    keep_idx.append(idx)
df = df_raw.loc[keep_idx].reset_index(drop=True)
df["key"] = df["coin"] + "_" + df["announce_ts_ms"].astype(str)

btc4h = ev_cache.get("__BTC_4H__", [])
btc1d = ev_cache.get("__BTC_1D__", [])

sev = df[df["subcat"].isin(["spot_full_delist", "futures_usdt"])]
print(f"=== ALL {len(sev)} SEVERE BINANCE DELISTINGS MATCHED TO HL (AUDIT) ===")
for _, r in sev.iterrows():
    ev = ev_cache.get(r["key"], {})
    t0 = int(r["announce_ts_ms"])
    ok = ev.get("ok", False)
    if not ok:
        print(f"  {r['announce_utc'][:16]} | {r['subcat']:16s} | {r['coin']:9s} | SKIP ({ev.get('reason')})")
        continue
    bars = ev.get("c1h") or ev.get("c4h") or ev.get("c1d") or []
    btc_bars = ev.get("btc1h") if ev.get("c1h") else (btc4h if ev.get("c4h") else btc1d)
    last_t = bars[-1][0] if bars else 0
    hrs_after = (last_t - t0) / 3600000.0
    # Entry at first bar >= t0 + 4h (or +1h if 1h)
    ent = next(((t, o) for t, o, c in bars if t >= t0 + 4*3600*1000), None)
    # Exit at min(t0 + 168h, last bar)
    ex_bar = None
    for t, o, c in bars:
        if t <= t0 + 168*3600*1000:
            ex_bar = (t, c)
    if ent and ex_bar and ex_bar[0] > ent[0]:
        be = next((o for t, o, c in btc_bars if t >= ent[0]), None)
        bx = next((c for t, o, c in reversed(btc_bars) if t <= ex_bar[0]), None)
        tok_s = (ent[1] - ex_bar[1]) / ent[1]
        btc_l = (bx - be) / be if (be and bx) else 0.0
        fund = sum(f for t, f in ev.get("fund", []) if ent[0] < t <= ex_bar[0])
        btcf = -sum(f for t, f in ev.get("btcf", []) if ent[0] < t <= ex_bar[0])
        net = tok_s + btc_l + fund + btcf - 0.0028
        hold_h = (ex_bar[0] - ent[0]) / 3600000.0
        print(f"  {r['announce_utc'][:16]} | {r['subcat']:16s} | {r['coin']:9s} | last_bar=+{hrs_after:5.1f}h | hold={hold_h:5.1f}h | gross={(tok_s+btc_l)*100:+6.2f}% | fund={(fund+btcf)*100:+6.2f}% | NET={net*100:+6.2f}%")
    else:
        print(f"  {r['announce_utc'][:16]} | {r['subcat']:16s} | {r['coin']:9s} | last_bar=+{hrs_after:5.1f}h | NO_EXIT_AFTER_+4h (HL delisted immediately!)")
