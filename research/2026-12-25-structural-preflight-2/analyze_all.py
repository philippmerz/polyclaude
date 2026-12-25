#!/usr/bin/env python3
import json, math, datetime
import numpy as np
import pandas as pd

OUT = "/tmp/preflight2"

print("=" * 80)
print("PART 0: LIVE HLP BENCHMARK REFRESH (2026-12-25 ~12:58 UTC)")
print("=" * 80)
with open(f"{OUT}/hl_hlp.json") as f:
    hlp = json.load(f)
hlp_apr_api = float(hlp["apr"])
port = {k: v for k, v in hlp["portfolio"]}
tvl_now = float(port["day"]["accountValueHistory"][-1][1])
print(f"HLP API apr field: {hlp_apr_api*100:.4f}% | TVL: ${tvl_now/1e6:.2f}M")
for tf in ["day", "week", "month", "allTime"]:
    accts = port[tf]["accountValueHistory"]
    pnls = port[tf]["pnlHistory"]
    t0, t1 = accts[0][0], accts[-1][0]
    dpnl = float(pnls[-1][1]) - float(pnls[0][1])
    days = (t1 - t0) / 86400000.0
    avg_tvl = np.mean([float(x[1]) for x in accts])
    ann = (dpnl / avg_tvl) * (365.0 / days) if days > 0 else 0
    print(f"  {tf:8s}: days={days:6.1f} | avgTVL=${avg_tvl/1e6:6.2f}M | dPnL=${dpnl:12,.0f} | simple_ann={ann*100:6.2f}%")

at_pnl = port["allTime"]["pnlHistory"]
at_tvl = port["allTime"]["accountValueHistory"]
eq = [1.0]
for i in range(1, len(at_pnl)):
    dt_dpnl = float(at_pnl[i][1]) - float(at_pnl[i-1][1])
    tvl_i = max(float(at_tvl[i-1][1]), 1e6)
    eq.append(eq[-1] * (1.0 + dt_dpnl / tvl_i))
eq = np.array(eq)
dd = eq / np.maximum.accumulate(eq) - 1.0
idx26 = [i for i, x in enumerate(at_pnl) if x[0] >= int(datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc).timestamp()*1000)]
eq26 = eq[idx26[0]:] / eq[idx26[0]]
dd26 = eq26 / np.maximum.accumulate(eq26) - 1.0
d26 = (at_pnl[-1][0] - at_pnl[idx26[0]][0]) / 86400000.0
ret26 = eq26[-1] - 1.0
print(f"  HLP allTime approx MaxDD: {dd.min()*100:.2f}% | 2026 YTD ({d26:.1f}d): cum={ret26*100:+.2f}%, ann={((1+ret26)**(365/d26)-1)*100:.2f}%, MaxDD={dd26.min()*100:.2f}%")

print("\n" + "=" * 80)
print("PART 1: HYPERLIQUID 2026 REALIZED FUNDING RATES (BTC, ETH, SOL, LIT)")
print("=" * 80)
fund_dfs = {}
for sym in ["BTC", "ETH", "SOL", "LIT"]:
    with open(f"{OUT}/hl_funding_{sym}.json") as f:
        rows = json.load(f)
    df = pd.DataFrame(rows)
    df["dt"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    df["fr"] = df["fundingRate"].astype(float)
    df["quarter"] = df["dt"].dt.tz_convert(None).dt.to_period("Q")
    fund_dfs[sym] = df
    ann_mean = df["fr"].mean() * 24 * 365 * 100
    ann_med = df["fr"].median() * 24 * 365 * 100
    pct_pos = (df["fr"] > 0).mean() * 100
    pct_neg = (df["fr"] < 0).mean() * 100
    cum_pct = df["fr"].sum() * 100
    q_stats = df.groupby("quarter")["fr"].mean() * 24 * 365 * 100
    q_str = " | ".join([f"{k}: {v:+.2f}%" for k, v in q_stats.items()])
    print(f"  {sym:4s} (n={len(df):4d}h): mean_APR={ann_mean:+6.2f}% | med={ann_med:+6.2f}% | pos={pct_pos:5.1f}% | neg={pct_neg:5.1f}% | cum_short={cum_pct:+6.2f}%")
    print(f"         quarters: {q_str}")

print("\n" + "=" * 80)
print("PART 1B: FIXED MERGE_ASOF 2026 HEDGED JLP BACKTEST (ALL 359 DAYS)")
print("=" * 80)
def load_coin(name, cid):
    with open(f"{OUT}/coin_{name}.json") as f:
        pts = json.load(f)["coins"][cid]["prices"]
    df = pd.DataFrame(pts)
    df["dt"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
    return df[["dt", "price"]].rename(columns={"price": name}).sort_values("dt")

jlp = load_coin("JLP", "solana:27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4")
sol = load_coin("SOL", "coingecko:solana")
eth = load_coin("ETH", "coingecko:ethereum")
btc = load_coin("BTC", "coingecko:bitcoin")

m = pd.merge_asof(jlp, sol, on="dt", direction="nearest", tolerance=pd.Timedelta("6h"))
m = pd.merge_asof(m, eth, on="dt", direction="nearest", tolerance=pd.Timedelta("6h"))
m = pd.merge_asof(m, btc, on="dt", direction="nearest", tolerance=pd.Timedelta("6h"))
m = m.dropna().set_index("dt")
days_tot = (m.index[-1] - m.index[0]).total_seconds() / 86400.0
print(f"Aligned panel: {len(m)} pts ({m.index[0]} -> {m.index[-1]}, {days_tot:.2f} days)")
for col in m.columns:
    print(f"  {col}: {m[col].iloc[0]:,.4f} -> {m[col].iloc[-1]:,.4f} ({(m[col].iloc[-1]/m[col].iloc[0]-1)*100:+.2f}%)")

rets = m.pct_change().dropna()

# Exact hourly funding summed between consecutive JLP timestamps!
dfund = pd.DataFrame(index=rets.index)
for sym in ["SOL", "ETH", "BTC"]:
    fdf = fund_dfs[sym]
    vals = []
    for i in range(1, len(m.index)):
        t0, t1 = m.index[i-1], m.index[i]
        vals.append(fdf[(fdf["dt"] > t0) & (fdf["dt"] <= t1)]["fr"].sum())
    dfund[sym] = vals

# OLS across horizons
print("\nOLS regression (JLP = alpha + bSOL*SOL + bETH*ETH + bBTC*BTC):")
for h in [1, 7, 30]:
    rh = m.pct_change(h).dropna()
    X = np.column_stack([np.ones(len(rh)), rh[["SOL","ETH","BTC"]].values])
    b, _, _, _ = np.linalg.lstsq(X, rh["JLP"].values, rcond=None)
    res = rh["JLP"].values - X @ b
    r2 = 1.0 - np.var(res)/np.var(rh["JLP"].values)
    print(f"  {h:2d}d (n={len(rh):3d}): alpha={b[0]*(365/h)*100:+6.2f}%/yr | bSOL={b[1]:.3f} bETH={b[2]:.3f} bBTC={b[3]:.3f} (sum={sum(b[1:]):.3f}) | R2={r2:.4f} | resid_vol={np.std(res)*np.sqrt(365/h)*100:.2f}%/yr")

# Daily-rebalanced static weights
print("\n--- Daily-rebalanced hedge (1.0x JLP notional, GROSS of trading fees) ---")
for wname, w in [
    ("target_47_8_13", {"SOL": 0.47, "ETH": 0.08, "BTC": 0.13}),
    ("actual_47.8_8.3_12.4", {"SOL": 0.478, "ETH": 0.0832, "BTC": 0.1243}),
    ("ols_1d_45.4_7.7_12.1", {"SOL": 0.454, "ETH": 0.077, "BTC": 0.121}),
]:
    hx = sum(w[s]*rets[s] for s in ["SOL","ETH","BTC"])
    hf = sum(w[s]*dfund[s] for s in ["SOL","ETH","BTC"])
    alpha_r = rets["JLP"] - hx
    tot_r = alpha_r + hf
    eq_a = (1 + alpha_r).cumprod()
    eq_t = (1 + tot_r).cumprod()
    dd_t = (eq_t / eq_t.cummax() - 1).min()
    vol_t = tot_r.std() * np.sqrt(365)
    ann_a = eq_a.iloc[-1]**(365/days_tot) - 1
    ann_f = hf.sum() * (365/days_tot)
    ann_t = eq_t.iloc[-1]**(365/days_tot) - 1
    sr = (tot_r.mean()*365)/vol_t
    print(f"  [{wname:22s}] ex_fund_alpha={ann_a*100:+6.2f}% | HL_fund={ann_f*100:+5.2f}% | GROSS={ann_t*100:+6.2f}% | vol={vol_t*100:4.2f}% | SR={sr:.2f} | MaxDD={dd_t*100:6.2f}%")

# Quarterly breakdown (target_47_8_13)
w = {"SOL": 0.47, "ETH": 0.08, "BTC": 0.13}
hx = sum(w[s]*rets[s] for s in ["SOL","ETH","BTC"])
hf = sum(w[s]*dfund[s] for s in ["SOL","ETH","BTC"])
alpha_r = rets["JLP"] - hx
tot_r = alpha_r + hf
q_idx = tot_r.index.tz_convert(None).to_period("Q")
print("\n--- Quarterly breakdown (target_47_8_13, 1.0x JLP notional, GROSS) ---")
for q, grp in tot_r.groupby(q_idx):
    ag = alpha_r.loc[grp.index]
    fg = hf.loc[grp.index]
    c_t = (1+grp).prod()-1
    c_a = (1+ag).prod()-1
    c_f = fg.sum()
    qdd = ((1+grp).cumprod()/(1+grp).cumprod().cummax()-1).min()
    sol_q = (1+rets.loc[grp.index,"SOL"]).prod()-1
    print(f"  {str(q):6s} ({len(grp):2d}d, SOL={sol_q*100:+5.1f}%): cum={c_t*100:+5.2f}% (ann={c_t*365/len(grp)*100:+5.2f}%) | alpha={c_a*100:+5.2f}% | fund={c_f*100:+5.2f}% | MaxDD={qdd*100:5.2f}%")

# Unhedged static buy-and-hold short hedge (NO rebalancing at all — shows bear market drift!)
print("\n--- Buy-and-hold drift test (target 47/8/13 opened 2025-12-31, NEVER rebalanced) ---")
sh = {}
for s in ["SOL","ETH","BTC"]:
    sh[s] = w[s] / m[s].iloc[0]
jlp_sh = 1.0 / m["JLP"].iloc[0]
# Daily equity: long JLP + short fixed units + cumulative funding in USD
jlp_val = jlp_sh * m["JLP"]
short_pnl = sum(sh[s] * (m[s].iloc[0] - m[s]) for s in ["SOL","ETH","BTC"])
fund_usd = sum(w[s] * dfund[s].cumsum().reindex(m.index).fillna(0.0) for s in ["SOL","ETH","BTC"])
eq_bh = jlp_val + short_pnl + fund_usd
# Peak/max margin needed on HL during 2026 (if SOL rallied!)
max_hl_loss = (-short_pnl).max()
dd_bh = (eq_bh / eq_bh.cummax() - 1).min()
print(f"  End value (1.0x JLP start): {eq_bh.iloc[-1]:.4f} (cum={(eq_bh.iloc[-1]-1)*100:+.2f}%, ann={((eq_bh.iloc[-1])**(365/days_tot)-1)*100:+.2f}%, MaxDD={dd_bh*100:.2f}%)")
print(f"  Max adverse short-leg PnL (peak rally squeeze): {max_hl_loss*100:.2f}% of JLP notional")
print(f"  Note: at year-end, JLP fell -27.7% -> JLP leg=$0.72, SOL leg dropped -55.2% -> short drift residual={((m['SOL'].iloc[-1]/m['SOL'].iloc[0]*0.47)/jlp_val.iloc[-1])*100:.1f}% vs 47% target!")

# Capital-efficiency & net APR table at $1,000 total capital
print("\n--- Net APR at $1,000 total capital (target 47/8/13 = 68% short) ---")
gross_1x_2026 = (1+tot_r).prod()**(365/days_tot) - 1
live_fee_apr = 0.0908  # official Jupiter API jlpAprPct
live_fund_w = sum(w[s]*fund_dfs[s]["fr"].mean()*24*365 for s in ["SOL","ETH","BTC"])
# Check openjup staking share: ~1.77% gross * 0.75 = 1.33% net (SOL staking is inside the 9.08%!)
print(f"  2026 empirical gross (1.0x JLP): {gross_1x_2026*100:.2f}% | Live JLP fee APR: {live_fee_apr*100:.2f}% | 2026 avg weighted HL fund: {live_fund_w*100:+.2f}% | Live fee+26fund={((live_fee_apr+live_fund_w)*100):.2f}%")
print(f"  Benchmark HLP live = {hlp_apr_api*100:.2f}% (HLP 2026 YTD ann = {((1+ret26)**(365/d26)-1)*100:.2f}%)")
print("  Costs: JLP mint/burn 0.20%/leg (0.40% RT) + HL taker 4.5bp/leg (9bp RT on 0.68x) + bridge $2 RT + ~4bp/yr reb")
for hold_label, hold_yr in [("6m", 0.5), ("12m", 1.0)]:
    for jlp_sh, hl_sh, label in [
        (1.00, 0.00, "1.00x (theoretical, 0 margin)"),
        (0.75, 0.25, "0.75x (2.04x HL lev, liq ~+45%)"),
        (0.65, 0.35, "0.65x (1.26x HL lev, liq ~+75%)"),
        (0.60, 0.40, "0.60x (1.02x HL lev, liq ~+93%)"),
        (0.50, 0.50, "0.50x (0.68x HL lev, liq ~+140%)"),
    ]:
        jlp_rt = 0.0040 * jlp_sh
        hl_rt = 0.0009 * (0.68 * jlp_sh)
        bridge_rt = 0.0020
        drag = (jlp_rt + hl_rt + bridge_rt) / hold_yr + 0.0004 * jlp_sh
        net_26 = gross_1x_2026 * jlp_sh - drag
        net_live = (live_fee_apr + live_fund_w) * jlp_sh - drag
        print(f"  hold={hold_label} | {label:32s} | net26={net_26*100:5.2f}% (vsHLP {(net_26-hlp_apr_api)*100:+5.2f}%) | netLive={net_live*100:5.2f}% (vsHLP {(net_live-hlp_apr_api)*100:+5.2f}%) | drag={drag*100:.2f}%")

# Realistic rebalance sim with $10 min order size at $1,000, $600, $120!
print("\n--- HL $10 Minimum Order Size Trap (0.60x JLP / 0.40x HL) ---")
for cap in [1000, 600, 500, 250, 120]:
    ju = 0.60 * cap
    legs = {s: ju * w[s] for s in ["SOL","BTC","ETH"]}
    dr = {s: 10.0 / legs[s] * 100 for s in ["SOL","BTC","ETH"]}
    print(f"  ${cap:4d} (JLP=${ju:5.1f}, HL=${0.40*cap:5.1f}): SOL=${legs['SOL']:5.1f} (min reb {dr['SOL']:4.1f}%), BTC=${legs['BTC']:5.1f} (min reb {dr['BTC']:4.1f}%), ETH=${legs['ETH']:5.1f} (min reb {dr['ETH']:4.1f}%)")

print("\n--- Also check: what if JLP held via 60/40 in a 2024-style BULL market (+100% SOL) or trader squeeze? ---")
# Compute 100% SOL rally impact on 0.75x (2.04x HL lev) vs 0.60x (1.02x HL lev)
for jlp_sh, hl_sh in [(0.75, 0.25), (0.60, 0.40)]:
    short_not = 0.68 * jlp_sh * 1000
    hl_margin = hl_sh * 1000
    lev = short_not / hl_margin
    # HL maintenance margin ~2.5% for SOL (20x), 2% for ETH, 1.25% for BTC -> ~2.2% blended
    liq_move = (hl_margin - 0.022 * short_not) / short_not
    print(f"  JLP=${jlp_sh*1000:.0f} / HL=${hl_margin:.0f} | short=${short_not:.0f} ({lev:.2f}x lev) | uniform rally to HL LIQUIDATION: +{liq_move*100:.1f}%")
    # Note: cross-venue liquidation means JLP gains in Phantom while HL liquidates you!

print("\n" + "=" * 80)
print("PART 2: LIGHTER LLP + LIT HEDGE CHECK (LIVE 2026 DATA)")
print("=" * 80)
# Already verify LIT 30d/90d/2026 & check worst 3d rally vs HL short leverage!
with open(f"{OUT}/hl_candles_LIT.json") as f:
    lit_c = json.load(f)
lit_df = pd.DataFrame([{"d": pd.to_datetime(b["t"], unit="ms", utc=True).date(), "o": float(b["o"]), "h": float(b["h"]), "l": float(b["l"]), "c": float(b["c"])} for b in lit_c])
lit_px = lit_df["c"].iloc[-1]
# Intraday peak-to-trough max 3-day rally (since LIT unstake takes 3 DAYS!)
lit_df["h_roll3"] = lit_df["h"].rolling(3).max()
lit_max_3d_intraday = (lit_df["h_roll3"] / lit_df["l"].shift(2) - 1).max()
lit_max_1d_intraday = (lit_df["h"] / lit_df["l"] - 1).max()
print(f"LIT intraday worst squeeze (high/low): 1d={lit_max_1d_intraday*100:+.1f}% | 3d (unstake lockup window!)={lit_max_3d_intraday*100:+.1f}%")
# Also check exact LIT staking cost at $1k AND $120!
k = lit_px / 10.0
for cap in [1000, 120]:
    w_llp = 1.0 / (1.0 + k + k / 1.0) # 1x HL short LIT (safe vs +50% 3d rally)
    w_lit = k * w_llp
    w_hl = w_lit
    print(f"  At ${cap} (1x HL LIT hedge): LLP=${cap*w_llp:.1f} | staked LIT=${cap*w_lit:.1f} ({cap*w_lit/lit_px:.1f} LIT) | HL short=${cap*w_hl:.1f} (vs $10 HL min!)")
