#!/usr/bin/env python3
"""
Step 7: Ruthless Self-Audit & Stress Tests:
1. Inspect the 45 events missing funding (why missing? what were their gross returns?).
2. Check [-7, -1] (strictly pre-unlock-day exit) and [-6, 0] net of exact funding & fees.
3. Outlier & concentration stress test: winsorize +-30%, drop top 5 best events, leave-one-coin-out, worst 10 trades.
4. Stress-test costs: 2x taker slippage (~45 bps) and 3x funding drag.
5. Check ex-ante live forward calendar: upcoming HL-tradable cliff unlocks >=3% and >=5% from Dec 22, 2026 through Jun 30, 2027!
"""
import os
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")

def main():
    df = pd.read_csv(os.path.join(DATA_DIR, "cliff_net_decomposed.csv"))
    df["t0"] = pd.to_datetime(df["event_date"], utc=True)

    # 1. Audit missing funding events
    miss = df[~df["pre_7_0_has_fund"]]
    print(f"=== 1. Missing Funding Audit: {len(miss)}/{len(df)} events ===")
    print("Missing by year:", miss["year"].value_counts().sort_index().to_dict())
    print("Missing by coin (top 10):", miss["hl_coin"].value_counts().head(10).to_dict())
    print("Missing delisted count:", miss["is_delisted"].sum(), "of", len(miss))
    print("Gross btc1 return of missing events (all >=1%):", f"{miss['pre_7_0_gross_btc1'].mean()*100:+.2f}%",
          "| >=5% (N={}):".format((miss['pct_unlocked']>=5).sum()),
          f"{miss.loc[miss['pct_unlocked']>=5, 'pre_7_0_gross_btc1'].mean()*100:+.2f}%")

    # 2. Strictly pre-unlock-day exit: pre_7_m1 [-7, -1]
    print("\n=== 2. Strictly Pre-Unlock-Day Exit: pre_7_m1 [-7d, -1d] (Net Taker) ===")
    for label, mask in [("All >=2%", df["pct_unlocked"]>=2), ("All >=5%", df["pct_unlocked"]>=5), ("All >=10%", df["pct_unlocked"]>=10)]:
        s = df[mask & df["pre_7_m1_has_fund"]].dropna(subset=["pre_7_m1_net_taker"])
        s_is = s[s["year"] <= 2025]
        s_oo = s[s["year"] == 2026]
        print(f"  {label:10s} | Full(N={len(s):3d}): gross={s['pre_7_m1_gross_btc1'].mean()*100:+5.2f}%, f_net={s['pre_7_m1_f_net'].mean()*100:+5.2f}%, net={s['pre_7_m1_net_taker'].mean()*100:+5.2f}% "
              f"| IS(N={len(s_is):3d})={s_is['pre_7_m1_net_taker'].mean()*100:+5.2f}% | OOS(N={len(s_oo):3d})={s_oo['pre_7_m1_net_taker'].mean()*100:+5.2f}%")

    # 3. Outlier, Winsorization, Drop-Top-5, Worst-10, Leave-One-Coin-Out on All >=5% pre_7_0
    s5 = df[(df["pct_unlocked"] >= 5.0) & df["pre_7_0_has_fund"]].dropna(subset=["pre_7_0_net_taker"]).copy()
    r5 = s5["pre_7_0_net_taker"]
    print("\n=== 3. Outlier & Robustness Stress Tests (All >=5%, pre_7_0, N={}) ===".format(len(s5)))
    print(f"  Baseline mean:             {r5.mean()*100:+6.2f}% | median: {r5.median()*100:+6.2f}% | std: {r5.std()*100:5.2f}%")
    print(f"  Winsorized [+-30%]:        {r5.clip(-0.30, 0.30).mean()*100:+6.2f}%")
    print(f"  Winsorized [+-20%]:        {r5.clip(-0.20, 0.20).mean()*100:+6.2f}%")
    print(f"  Drop top 5 best trades:    {r5.sort_values().iloc[:-5].mean()*100:+6.2f}%")
    print(f"  Drop top 10 best trades:   {r5.sort_values().iloc[:-10].mean()*100:+6.2f}%")
    # Leave-one-coin-out
    loco = []
    for c in s5["hl_coin"].unique():
        loco.append((c, len(s5[s5["hl_coin"]==c]), s5[s5["hl_coin"]!=c]["pre_7_0_net_taker"].mean()))
    loco.sort(key=lambda x: x[2])
    print(f"  Leave-one-coin-out worst:  drop {loco[0][0]} (n={loco[0][1]}) -> mean = {loco[0][2]*100:+6.2f}%")
    print(f"  2x taker fees+slip (~50bp):{(r5 - s5['taker_cost']).mean()*100:+6.2f}%")
    print(f"  3x funding drag stress:    {(r5 + 2*s5['pre_7_0_f_net']).mean()*100:+6.2f}%")
    # Exclude uncategorized/airdrop
    non_air = s5[~s5["dom_class"].isin(["airdrop"])]
    print(f"  Only 1-yr cliff age (>=330d listed, N={(s5['days_listed_pre']>=330).sum()}): {s5[s5['days_listed_pre']>=330]['pre_7_0_net_taker'].mean()*100:+6.2f}%")
    print(f"  Delisted coins included (N={s5['is_delisted'].sum()}): mean={s5[s5['is_delisted']]['pre_7_0_net_taker'].mean()*100:+6.2f}% | Active only (N={(~s5['is_delisted']).sum()}): mean={s5[~s5['is_delisted']]['pre_7_0_net_taker'].mean()*100:+6.2f}%")

    print("\n  Worst 10 single trades (All >=5%, pre_7_0, Net Taker):")
    for _, r in s5.sort_values("pre_7_0_net_taker").head(10).iterrows():
        print(f"    {r['event_date']} {r['hl_coin']:8s} pct={r['pct_unlocked']:5.1f}% | raw_sht={r['pre_7_0_raw_short']*100:+6.2f}% | btc={r['pre_7_0_btc_hedge']*100:+5.2f}% | f_net={r['pre_7_0_f_net']*100:+5.2f}% | net={r['pre_7_0_net_taker']*100:+6.2f}%")

    # 4. Also check Alt-Index hedge (long equal-weight 5-coin liquid alt basket vs long BTC) & Short-Only (unhedged)
    print("\n=== 4. Hedge Comparison on All >=5% (pre_7_0, N={}) ===".format(len(s5)))
    for h_name, col in [("Unhedged short", "pre_7_0_raw_short"), ("1:1 BTC hedged", "pre_7_0_gross_btc1"), ("1:1 Alt-Index hedged", "pre_7_0_gross_alt1")]:
        vals = s5[col].dropna()
        sh_ev = vals.mean() / vals.std() if vals.std() > 0 else 0
        print(f"  {h_name:22s}: mean={vals.mean()*100:+6.2f}%, std={vals.std()*100:5.2f}%, event_IR={sh_ev:+.3f}, worst={vals.min()*100:+6.2f}%")

    # 5. Live Forward Calendar: Upcoming HL-tradable cliff unlocks Dec 23, 2026 - Jun 30, 2027
    raw = pd.read_csv(os.path.join(DATA_DIR, "dl_cliff_events_raw.csv"))
    clean_map = pd.read_csv(os.path.join(DATA_DIR, "dl_hl_mapping_clean.csv"))
    active_map = clean_map[~clean_map["is_delisted"]]
    raw = raw[raw["slug"].isin(set(active_map["slug"]))].copy()
    raw["hl_coin"] = raw["slug"].map(dict(zip(active_map["slug"], active_map["hl_coin"])))
    fwd = raw[(raw["event_date"] >= "2026-12-23") & (raw["event_date"] <= "2027-06-30")].copy()
    agg_fwd = fwd.groupby(["hl_coin", "event_date"]).agg(
        tokens=("tokens", "sum"),
        pre_unlocked=("pre_unlocked", "max"),
    ).reset_index()
    agg_fwd["pct_unlocked"] = agg_fwd["tokens"] / agg_fwd["pre_unlocked"] * 100.0
    fwd3 = agg_fwd[(agg_fwd["pct_unlocked"] >= 3.0) & (agg_fwd["pct_unlocked"] <= 100.0)].sort_values("event_date")
    fwd5 = fwd3[fwd3["pct_unlocked"] >= 5.0]
    print(f"\n=== 5. Forward Live Calendar (Dec 23, 2026 - Jun 30, 2027, Active HL Perps) ===")
    print(f"  Upcoming >=3% cliff unlocks: {len(fwd3)} events (~{len(fwd3)*2:.0f}/yr) across {fwd3['hl_coin'].nunique()} coins")
    print(f"  Upcoming >=5% cliff unlocks: {len(fwd5)} events (~{len(fwd5)*2:.0f}/yr) across {fwd5['hl_coin'].nunique()} coins")
    print("  Next 15 upcoming >=5% HL cliff unlocks:")
    for _, r in fwd5.head(15).iterrows():
        print(f"    {r['event_date']} {r['hl_coin']:8s} pct_unlocked={r['pct_unlocked']:5.1f}%")

if __name__ == "__main__":
    main()