#!/usr/bin/env python3
"""
Step 5: Ruthless data & artifact audit on HL-tradable cliff unlocks:
1. Inspect distribution of pct_unlocked, days_listed_pre, coin concentration.
2. Print ALL 33 OOS (2026) >= 5% events with exact coin, date, pct_unlocked,
   category, gross return, and description to verify ex-ante schedulability.
3. Placebo test: compare [-7, 0] short return on unlock weeks vs ALL non-unlock
   7-day periods of the EXACT SAME coins (controlling for secular coin bleed!).
4. Day-by-day event-study curve from T-21 to T+14 (mean & median, btc1 & alt1).
5. Check overlap between Linear Step-UP events and Cliff unlocks.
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
    alt_cols = [c for c in rets.columns if c not in ("BTC", "ETH")]
    alt_idx = (1.0 + rets[alt_cols].mean(axis=1).fillna(0.0)).cumprod()
    return panel, alt_idx

def main():
    edf = pd.read_csv(os.path.join(DATA_DIR, "cliff_returns_gross.csv"))
    edf["t0"] = pd.to_datetime(edf["event_date"], utc=True)
    raw_cliffs = pd.read_csv(os.path.join(DATA_DIR, "dl_cliff_events_raw.csv"))

    # 1. Check extreme pct_unlocked & days_listed_pre
    print("=== 1. Data Hygiene & Outlier Audit ===")
    for thresh in [2.0, 5.0, 10.0]:
        sub = edf[edf["pct_unlocked"] >= thresh]
        print(f"pct_unlocked >= {thresh}%: N={len(sub)}, coins={sub['hl_coin'].nunique()}, "
              f"pct>50%={(sub['pct_unlocked']>50).sum()}, days_listed<30={(sub['days_listed_pre']<30).sum()}, "
              f"top5 coins={sub['hl_coin'].value_counts().head(5).to_dict()}")

    # Check sensitivity to excluding days_listed_pre < 30 and pct_unlocked > 100%
    clean = edf[(edf["days_listed_pre"] >= 30) & (edf["pct_unlocked"] <= 100.0)]
    print("\n=== Sensitivity: excluding days_listed_pre < 30 and pct_unlocked > 100% (pre_7_0) ===")
    for thresh in [1.0, 2.0, 5.0, 10.0]:
        s_all = clean[clean["pct_unlocked"] >= thresh]
        s_is = s_all[s_all["year"] <= 2025]
        s_oo = s_all[s_all["year"] == 2026]
        print(f"  >={thresh:4.1f}%: Full N={len(s_all):3d} btc1={s_all['pre_7_0_btc1'].mean()*100:+5.2f}% alt1={s_all['pre_7_0_alt1'].mean()*100:+5.2f}% | "
              f"IS(N={len(s_is):3d}) btc1={s_is['pre_7_0_btc1'].mean()*100:+5.2f}% alt1={s_is['pre_7_0_alt1'].mean()*100:+5.2f}% | "
              f"OOS(N={len(s_oo):3d}) btc1={s_oo['pre_7_0_btc1'].mean()*100:+5.2f}% alt1={s_oo['pre_7_0_alt1'].mean()*100:+5.2f}%")

    # 2. Inspect ALL OOS (2026) >= 5% events
    oos5 = edf[(edf["year"] == 2026) & (edf["pct_unlocked"] >= 5.0)].sort_values("event_date")
    print(f"\n=== 2. ALL {len(oos5)} OOS (2026) Cliff Unlocks >= 5% ===")
    for _, r in oos5.iterrows():
        # Get sample description from raw_cliffs
        descs = raw_cliffs[(raw_cliffs["hl_coin"] == r["hl_coin"]) & (raw_cliffs["event_date"] == r["event_date"])]["description"].tolist()
        d0 = descs[0][:65] if descs else ""
        print(f"  {r['event_date']} {r['hl_coin']:8s} pct={r['pct_unlocked']:6.1f}% cls={r['dom_class']:9s} "
              f"list_d={int(r['days_listed_pre']):4d} pre7_btc1={r['pre_7_0_btc1']*100:+6.2f}% pre7_alt1={r['pre_7_0_alt1']*100:+6.2f}% | {d0}")

    # 3. Placebo test: same coins on NON-unlock 7-day windows
    panel, alt_idx = load_all_closes()
    print("\n=== 3. PLACEBO TEST: Event [-7,0] vs Non-Event 7d windows of the EXACT SAME COINS ===")
    for thresh in [2.0, 5.0]:
        sub = clean[clean["pct_unlocked"] >= thresh]
        event_dates_by_coin = sub.groupby("hl_coin")["t0"].apply(set).to_dict()
        placebo_btc1 = []
        placebo_alt1 = []
        for coin, ev_set in event_dates_by_coin.items():
            if coin not in panel.columns:
                continue
            s = panel[coin].dropna()
            if len(s) < 60:
                continue
            # Sample every 7th day that is NOT within +-14 days of any unlock event >= 0.5% for this coin
            all_ev_coin = set(edf.loc[edf["hl_coin"] == coin, "t0"])
            dates = s.index[30::7]
            for dt in dates:
                if dt < pd.Timestamp("2023-05-01", tz="UTC") or dt > pd.Timestamp("2026-12-15", tz="UTC"):
                    continue
                if any(abs((dt - ev).days) <= 14 for ev in all_ev_coin):
                    continue
                dt_prev = dt - pd.Timedelta(days=7)
                if dt_prev not in s.index or dt_prev not in panel["BTC"].index or dt not in panel["BTC"].index:
                    continue
                rt = (s.loc[dt] / s.loc[dt_prev]) - 1.0
                rb = (panel["BTC"].loc[dt] / panel["BTC"].loc[dt_prev]) - 1.0
                ra = (alt_idx.loc[dt] / alt_idx.loc[dt_prev]) - 1.0
                if not pd.isna(rt) and not pd.isna(rb) and not pd.isna(ra):
                    placebo_btc1.append(-(rt - rb))  # short return
                    placebo_alt1.append(-(rt - ra))
        pb = pd.Series(placebo_btc1)
        pa = pd.Series(placebo_alt1)
        eb = sub["pre_7_0_btc1"].dropna()
        ea = sub["pre_7_0_alt1"].dropna()
        print(f"  Tier >= {thresh}% ({len(event_dates_by_coin)} coins):")
        print(f"    EVENT [-7,0]   (N={len(eb):4d}): btc1={eb.mean()*100:+5.2f}% (med={eb.median()*100:+5.2f}%), alt1={ea.mean()*100:+5.2f}% (med={ea.median()*100:+5.2f}%)")
        print(f"    PLACEBO non-ev (N={len(pb):4d}): btc1={pb.mean()*100:+5.2f}% (med={pb.median()*100:+5.2f}%), alt1={pa.mean()*100:+5.2f}% (med={pa.median()*100:+5.2f}%)")
        print(f"    EXCESS (Event - Placebo) : btc1={(eb.mean()-pb.mean())*100:+5.2f}%, alt1={(ea.mean()-pa.mean())*100:+5.2f}%")

    # 4. Day-by-day event-study cumulative short return from T-14 to T+14 (relative to T-14)
    print("\n=== 4. Day-by-Day Event Study (All >= 2% clean, N={} | All >= 5% clean, N={}) ===".format(
        (clean["pct_unlocked"] >= 2.0).sum(), (clean["pct_unlocked"] >= 5.0).sum()
    ))
    print("Day |  >=2% daily_alt1  cum_alt1(T-14) |  >=5% daily_alt1  cum_alt1(T-14)")
    for d in range(-13, 15):
        vals2, vals5 = [], []
        for thresh, bucket in [(2.0, vals2), (5.0, vals5)]:
            for _, r in clean[clean["pct_unlocked"] >= thresh].iterrows():
                c = r["hl_coin"]
                t0 = r["t0"]
                d0 = t0 + pd.Timedelta(days=d-1)
                d1 = t0 + pd.Timedelta(days=d)
                if c in panel.columns and d0 in panel.index and d1 in panel.index:
                    p0, p1 = panel.loc[d0, c], panel.loc[d1, c]
                    a0, a1 = alt_idx.loc[d0], alt_idx.loc[d1]
                    if pd.notna(p0) and pd.notna(p1) and pd.notna(a0) and pd.notna(a1) and p0 > 0 and a0 > 0:
                        bucket.append(-((p1/p0 - 1.0) - (a1/a0 - 1.0)))  # short alt1 daily return
        if d == -13:
            c2, c5 = 0.0, 0.0
        m2 = np.mean(vals2) * 100
        m5 = np.mean(vals5) * 100
        c2 += m2
        c5 += m5
        print(f"T{d:+3d} |   {m2:+6.2f}%        {c2:+6.2f}%      |   {m5:+6.2f}%        {c5:+6.2f}%")

    # 5. Overlap of Linear Step-UPs with Cliff Unlocks
    lin = pd.read_csv(os.path.join(DATA_DIR, "hl_tradable_linear.csv"))
    su = lin[lin["delta_rate_wk"] > 0]
    cliff_pairs = set(zip(edf["hl_coin"], edf["event_date"]))
    overlap = sum((r["hl_coin"], r["event_date"]) in cliff_pairs for _, r in su.iterrows())
    print(f"\n=== 5. Linear Step-UP overlap with Cliff unlocks: {overlap}/{len(su)} ({overlap/len(su)*100:.1f}%) on exact same date ===")

if __name__ == "__main__":
    main()
