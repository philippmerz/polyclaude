#!/usr/bin/env python3
"""
Step 4: Comprehensive price-return & beta-hedge study across all HL-tradable
cliff unlock events (N=1,053 >=0.5% unlocked) and linear emission rate-change
events (N=336), BEFORE funding (funding overlay runs in Step 5 once all
hourly funding files are downloaded).

Tests:
- Pre-unlock short windows: [-14,-1], [-14,0], [-7,-1], [-7,0], [-3,0]
- Post-unlock drift / rebound windows (long or short): [0,+3], [0,+7], [+1,+7], [+1,+14]
- Hedging modes:
  1. Unhedged (raw short/long return)
  2. 1:1 BTC hedged (dollar-neutral: short token, long BTC)
  3. Rolling 60d ex-ante OLS beta vs BTC (clipped to [0.3, 2.5], estimated strictly ending T-15)
  4. 1:1 Equal-weight HL Alt-Index hedged (constructed from all active HL coins on date t, excluding target coin)
- Segmentation:
  - Unlock size (% of ex-ante unlocked supply): >=0.5%, >=1%, >=2%, >=3%, >=5%, >=10%
  - Recipient type: insider (VC/investor/team) vs ecosystem/other
  - Microstructure shock: unlock_to_adv30 >= 0.5x, >= 1.0x, >= 2.0x
  - Chronological IS (2023–2025) vs OOS (2026)
"""
import os
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
CANDLE_DIR = os.path.join(DATA_DIR, "hl_candles")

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
    # Equal-weight alt index daily return (excluding BTC, ETH)
    alt_cols = [c for c in rets.columns if c not in ("BTC", "ETH")]
    alt_ret = rets[alt_cols].mean(axis=1)
    alt_idx = (1.0 + alt_ret.fillna(0.0)).cumprod()
    return panel, rets, alt_idx

def window_ret(series, t0, d_start, d_end):
    """Exact close-to-close return from t0 + d_start to t0 + d_end.
    If delisted before t0 + d_end, uses last available close (honest liquidation)."""
    s_dt = t0 + pd.Timedelta(days=d_start)
    e_dt = t0 + pd.Timedelta(days=d_end)
    if s_dt not in series.index or pd.isna(series.loc[s_dt]):
        return np.nan, False
    p_start = float(series.loc[s_dt])
    if e_dt in series.index and not pd.isna(series.loc[e_dt]):
        p_end = float(series.loc[e_dt])
        return (p_end / p_start) - 1.0, False
    # Check if coin delisted between s_dt and e_dt (i.e. no data after e_dt)
    after = series.loc[s_dt:e_dt].dropna()
    future = series.loc[e_dt:].dropna()
    if len(future) == 0 and len(after) > 1:
        p_end = float(after.iloc[-1])
        return (p_end / p_start) - 1.0, True
    return np.nan, False

def ex_ante_beta(rets, coin, t0, lookback=60):
    end_dt = t0 - pd.Timedelta(days=15)
    start_dt = end_dt - pd.Timedelta(days=lookback)
    if coin not in rets.columns or "BTC" not in rets.columns:
        return 1.0
    sub = rets.loc[start_dt:end_dt, [coin, "BTC"]].dropna()
    if len(sub) < 20:
        return 1.0
    var_btc = sub["BTC"].var()
    if var_btc <= 1e-10:
        return 1.0
    beta = sub[coin].cov(sub["BTC"]) / var_btc
    return float(np.clip(beta, 0.3, 2.5))

def main():
    panel, rets, alt_idx = load_all_closes()
    cliffs = pd.read_csv(os.path.join(DATA_DIR, "hl_tradable_cliffs.csv"))
    cliffs = cliffs[cliffs["pct_unlocked"] >= 0.5].copy()
    cliffs["t0"] = pd.to_datetime(cliffs["event_date"], utc=True)

    windows = [
        ("pre_14_1", -14, -1, -1),  # short token
        ("pre_14_0", -14,  0, -1),
        ("pre_7_1",   -7, -1, -1),
        ("pre_7_0",   -7,  0, -1),
        ("pre_3_0",   -3,  0, -1),
        ("post_0_3",   0,  3, +1),  # long token (rebound test; negative = post-unlock drift down)
        ("post_0_7",   0,  7, +1),
        ("post_1_7",   1,  7, +1),
        ("post_1_14",  1, 14, +1),
    ]

    # Compute returns for every event
    records = []
    for _, r in cliffs.iterrows():
        coin = r["hl_coin"]
        t0 = r["t0"]
        if coin not in panel.columns:
            continue
        beta = ex_ante_beta(rets, coin, t0)
        rec = r.to_dict()
        rec["beta_btc"] = beta
        for wname, ds, de, sign in windows:
            rt, delist_hit = window_ret(panel[coin], t0, ds, de)
            rb, _ = window_ret(panel["BTC"], t0, ds, de)
            ra, _ = window_ret(alt_idx, t0, ds, de)
            # Strategy return (sign = -1 for short token, +1 for long token)
            # Note: dollar-neutral 1:1 BTC hedge = sign * (rt - rb)
            # Beta-hedged = sign * (rt - beta * rb)
            # Alt-index hedged = sign * (rt - ra)
            rec[f"{wname}_raw"] = sign * rt if not pd.isna(rt) else np.nan
            rec[f"{wname}_btc1"] = sign * (rt - rb) if not (pd.isna(rt) or pd.isna(rb)) else np.nan
            rec[f"{wname}_btcB"] = sign * (rt - beta * rb) if not (pd.isna(rt) or pd.isna(rb)) else np.nan
            rec[f"{wname}_alt1"] = sign * (rt - ra) if not (pd.isna(rt) or pd.isna(ra)) else np.nan
        records.append(rec)

    edf = pd.DataFrame(records)
    edf.to_csv(os.path.join(DATA_DIR, "cliff_returns_gross.csv"), index=False)

    print("=== GROSS RETURNS (BEFORE FUNDING & FEES) — ALL YEARS 2023-2026 ===")
    print("Note: pre_* = SHORT token; post_* = LONG token (so negative post_* means post-unlock price keeps falling)")
    for wname, ds, de, sign in windows:
        print(f"\n--- Window {wname} [{ds:+d}d, {de:+d}d] ({'SHORT' if sign==-1 else 'LONG'} token) ---")
        for label, mask in [
            ("All >=0.5%", edf["pct_unlocked"] >= 0.5),
            ("All >=1.0%", edf["pct_unlocked"] >= 1.0),
            ("All >=2.0%", edf["pct_unlocked"] >= 2.0),
            ("All >=5.0%", edf["pct_unlocked"] >= 5.0),
            ("All >=10%",  edf["pct_unlocked"] >= 10.0),
            ("Insider >=2%", (edf["pct_unlocked"] >= 2.0) & (edf["dom_class"] == "insider")),
            ("Insider >=5%", (edf["pct_unlocked"] >= 5.0) & (edf["dom_class"] == "insider")),
            ("Eco/Oth >=2%", (edf["pct_unlocked"] >= 2.0) & (edf["dom_class"] != "insider")),
            ("ADV>=1x & >=2%", (edf["pct_unlocked"] >= 2.0) & (edf["unlock_to_adv30"] >= 1.0)),
        ]:
            sub = edf[mask]
            raw = sub[f"{wname}_raw"].dropna()
            b1 = sub[f"{wname}_btc1"].dropna()
            a1 = sub[f"{wname}_alt1"].dropna()
            if len(b1) < 10:
                continue
            t_b1 = b1.mean() / (b1.std() / np.sqrt(len(b1))) if b1.std() > 0 else 0
            t_a1 = a1.mean() / (a1.std() / np.sqrt(len(a1))) if a1.std() > 0 else 0
            print(f"  {label:16s} N={len(b1):4d} | raw={raw.mean()*100:+5.2f}% | btc1={b1.mean()*100:+5.2f}% (t={t_b1:+5.2f}, med={b1.median()*100:+5.2f}%) | alt1={a1.mean()*100:+5.2f}% (t={t_a1:+5.2f})")

    # IS (2023-2025) vs OOS (2026) breakdown for key windows
    print("\n=== GROSS IS (2023-2025) vs OOS (2026) — BTC 1:1 Hedged & Alt-Index 1:1 Hedged ===")
    for wname in ["pre_14_1", "pre_14_0", "pre_7_0", "pre_3_0", "post_0_7", "post_1_14"]:
        print(f"\nWindow: {wname}")
        for label, mask in [
            ("All >=1%", edf["pct_unlocked"] >= 1.0),
            ("All >=2%", edf["pct_unlocked"] >= 2.0),
            ("All >=5%", edf["pct_unlocked"] >= 5.0),
            ("Insider >=2%", (edf["pct_unlocked"] >= 2.0) & (edf["dom_class"] == "insider")),
            ("Insider >=5%", (edf["pct_unlocked"] >= 5.0) & (edf["dom_class"] == "insider")),
        ]:
            s_is = edf[mask & (edf["year"] <= 2025)]
            s_oo = edf[mask & (edf["year"] == 2026)]
            b_is = s_is[f"{wname}_btc1"].dropna()
            b_oo = s_oo[f"{wname}_btc1"].dropna()
            a_is = s_is[f"{wname}_alt1"].dropna()
            a_oo = s_oo[f"{wname}_alt1"].dropna()
            print(f"  {label:14s} | IS(N={len(b_is):3d}): btc1={b_is.mean()*100:+5.2f}%, alt1={a_is.mean()*100:+5.2f}% | OOS(N={len(b_oo):3d}): btc1={b_oo.mean()*100:+5.2f}%, alt1={a_oo.mean()*100:+5.2f}%")

    # Also test Linear emission step-downs (LONG token expecting reduced sell pressure) & step-ups (SHORT token)
    lin_path = os.path.join(DATA_DIR, "hl_tradable_linear.csv")
    if os.path.exists(lin_path):
        lin = pd.read_csv(lin_path)
        lin["t0"] = pd.to_datetime(lin["event_date"], utc=True)
        print("\n=== LINEAR EMISSION RATE-CHANGE EVENTS (GROSS, BEFORE FUNDING) ===")
        for direction, sub_l, sign in [
            ("Step-DOWN (all, LONG)", lin[lin["delta_rate_wk"] < 0], +1),
            ("Step-DOWN (>=25% cut, LONG)", lin[lin["pct_rate_change"] <= -25], +1),
            ("Step-UP (all, SHORT)", lin[lin["delta_rate_wk"] > 0], -1),
        ]:
            for wname, ds, de in [("[-7,0]", -7, 0), ("[0,+7]", 0, 7), ("[0,+14]", 0, 14), ("[0,+30]", 0, 30)]:
                b1s, a1s = [], []
                for _, r in sub_l.iterrows():
                    c = r["hl_coin"]
                    if c not in panel.columns:
                        continue
                    rt, _ = window_ret(panel[c], r["t0"], ds, de)
                    rb, _ = window_ret(panel["BTC"], r["t0"], ds, de)
                    ra, _ = window_ret(alt_idx, r["t0"], ds, de)
                    if not pd.isna(rt) and not pd.isna(rb):
                        b1s.append(sign * (rt - rb))
                    if not pd.isna(rt) and not pd.isna(ra):
                        a1s.append(sign * (rt - ra))
                b1s = pd.Series(b1s)
                a1s = pd.Series(a1s)
                if len(b1s) >= 10:
                    tb = b1s.mean() / (b1s.std() / np.sqrt(len(b1s))) if b1s.std() > 0 else 0
                    ta = a1s.mean() / (a1s.std() / np.sqrt(len(a1s))) if a1s.std() > 0 else 0
                    print(f"  {direction:28s} {wname:7s} N={len(b1s):3d} | btc1={b1s.mean()*100:+5.2f}% (t={tb:+5.2f}) | alt1={a1s.mean()*100:+5.2f}% (t={ta:+5.2f})")

if __name__ == "__main__":
    main()
