import os, sys, json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("ts_mod", os.path.join(os.path.dirname(__file__), "02_run_trend_study.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

RES = os.path.join(M.ROOT, "results")
st = pd.read_csv(os.path.join(RES, "stress_tests.csv"))
grid = pd.read_csv(os.path.join(RES, "grid_28_variants.csv"))

print("=== STRESS TESTS & DISCRETE $500 / $1000 SIMS (SELECTED CANDIDATES) ===")
focus = ["A_TSMOM_ENS_LS", "A_TSMOM_ENS_LF", "A_EMA_10_30_LS", "A_TSMOM_14d_LS",
         "B10_EMA_10_30_LS", "B10_TSMOM_ENS_LS", "B10_TSMOM_ENS_LS_FUND50", "B20_TSMOM_ENS_LS"]
for nm in focus:
    sub = st[st["name"] == nm][["test","oos_cagr","oos_sr","oos_mdd","oos_cs","oos_turn","full_cagr","full_sr","end_eq"]]
    print("")
    print(f"--- {nm} ---")
    print(sub.to_string(index=False))

print("")
print("=== FULL 28-VARIANT CI90 / CI95 & ATTRIBUTION ===")
cols = ["name","oos_cagr","oos_ci90_lo","oos_ci90_hi","oos_ci95_lo","oos_ci95_hi","oos_sr","oos_dsr","oos_alpha","oos_alpha_t","oos_corr_btc","full_cagr","full_ci95_lo","full_ci95_hi","full_sr","full_dsr"]
print(grid.sort_values("oos_sr", ascending=False)[cols].to_string(index=False))

# Per-year, per-coin, and Long-vs-Short attribution for top candidates
pan_a, pan_b = M.build_daily_panels()
elig_a = M.build_eligible_mask(pan_a, top_n=None, min_age=30)
elig_b10 = M.build_eligible_mask(pan_b, top_n=10, min_age=30)

def decomp_run(name, wt, pan, start, end):
    op, cl, fn = pan["open"].values, pan["close"].values, pan["fund"].fillna(0.0).values
    dates, coins = pan["close"].index, list(pan["close"].columns)
    T, C = cl.shape
    hs = np.array([pan["half_spr"].get(c, 5e-4) for c in coins])
    c1w = 4.5e-4 + hs
    w_exec = np.zeros_like(wt.values); w_exec[1:] = wt.values[:-1]
    i0 = int(dates.searchsorted(pd.Timestamp(start, tz="UTC")))
    i1 = int(dates.searchsorted(pd.Timestamp(end, tz="UTC"), side="right"))
    long_pnl = np.zeros(i1 - i0); short_pnl = np.zeros(i1 - i0)
    coin_pnl = np.zeros(C)
    w_held = np.zeros(C)
    for k, t in enumerate(range(i0, i1)):
        tgt = np.where(np.isfinite(op[t]), w_exec[t], 0.0)
        dw = tgt - w_held
        cost_c = np.abs(dw) * c1w
        pret = np.zeros(C)
        for j in range(C):
            if abs(tgt[j]) > 1e-12:
                if t + 1 < T and np.isfinite(op[t + 1, j]) and op[t, j] > 0:
                    pret[j] = op[t + 1, j] / op[t, j] - 1.0
                elif np.isfinite(cl[t, j]) and op[t, j] > 0:
                    pret[j] = cl[t, j] / op[t, j] - 1.0
        net_c = tgt * pret - tgt * fn[t] - cost_c
        long_pnl[k] = net_c[tgt > 0].sum() - cost_c[(tgt == 0) & (w_held > 0)].sum()
        short_pnl[k] = net_c[tgt < 0].sum() - cost_c[(tgt == 0) & (w_held < 0)].sum()
        coin_pnl += net_c
        tot = net_c.sum()
        w_held = (tgt * (1.0 + pret)) / max(1.0 + tot, 1e-6)
    yrs = (i1 - i0) / 365.0
    df_ls = pd.DataFrame({"ret": long_pnl + short_pnl, "long": long_pnl, "short": short_pnl}, index=dates[i0:i1])
    print("")
    print(f"=== DECOMP: {name} ({start}..{end}) ===")
    print(f"  Long ann: {long_pnl.mean()*365:+.2%} | Short ann: {short_pnl.mean()*365:+.2%} | Total ann: {(long_pnl+short_pnl).mean()*365:+.2%}")
    print("  By Calendar Year:")
    for yr, g in df_ls.groupby(df_ls.index.year):
        r_yr = float(np.prod(1.0 + g["ret"].values) - 1.0)
        l_yr = float(g["long"].sum())
        s_yr = float(g["short"].sum())
        print(f"    {yr} (n={len(g):3d}d): ret={r_yr:+.2%} | long_sum={l_yr:+.2%} | short_sum={s_yr:+.2%}")
    top_c = pd.Series(coin_pnl, index=coins).sort_values(ascending=False)
    print("  Top 5 coins (cum sum):", {k: round(float(v), 4) for k, v in top_c.head(5).items()})
    print("  Bot 5 coins (cum sum):", {k: round(float(v), 4) for k, v in top_c.tail(5).items()})

# Check discrete A_TSMOM_ENS_LS, B10_EMA_10_30_LS, B10_TSMOM_ENS_LS, and ALSO check 33%-cap A_TSMOM_ENS_LS
wt_a_ens = M.compute_target_weights(M.sig_tsmom_ens(pan_a["close"], (7,14,30,60), "LS"), pan_a, elig_a)
wt_a_lf  = M.compute_target_weights(M.sig_tsmom_ens(pan_a["close"], (7,14,30,60), "LF"), pan_a, elig_a)
wt_b_ema = M.compute_target_weights(M.sig_dual_ema(pan_b["close"], 10, 30, "LS"), pan_b, elig_b10, deadzone_frac=0.25)
wt_b_ens = M.compute_target_weights(M.sig_tsmom_ens(pan_b["close"], (7,14,30,60), "LS"), pan_b, elig_b10)

decomp_run("A_TSMOM_ENS_LS", wt_a_ens, pan_a, "2023-07-01", "2026-12-21")
decomp_run("A_TSMOM_ENS_LF", wt_a_lf,  pan_a, "2023-07-01", "2026-12-21")
decomp_run("B10_EMA_10_30_LS", wt_b_ema, pan_b, "2024-10-09", "2026-12-21")
decomp_run("B10_TSMOM_ENS_LS", wt_b_ens, pan_b, "2024-10-09", "2026-12-21")

# Check cross-check with 4h panel for Majors BTC/ETH/SOL/HYPE (2024-09-10..2026-12-21)
wt_a_ens_b = M.compute_target_weights(M.sig_tsmom_ens(pan_b[["open","high","low","close","vol_usd","fund"]["close" and 3] if False else "close"], (7,14,30,60), "LS"), pan_b, M.build_eligible_mask(dict(close=pan_b["close"][["BTC","ETH","SOL","HYPE"]], vol_usd=pan_b["vol_usd"][["BTC","ETH","SOL","HYPE"]]), None, 30).reindex(columns=pan_b["close"].columns, fill_value=False))
da1, _, _ = M.simulate(wt_a_ens, pan_a, "2024-10-09", "2026-12-21")
da2, _, _ = M.simulate(wt_a_ens_b, pan_b, "2024-10-09", "2026-12-21")
corr_chk = float(da1["ret"].corr(da2["ret"]))
print("")
print(f"=== 1d-extended vs 4h-resampled Majors consistency (2024-10..2026-12) ===")
print(f"  Daily return corr: {corr_chk:.6f} | A_1d CAGR={M.calc_metrics(da1)['cagr']:+.2%} | A_4h_resamp CAGR={M.calc_metrics(da2)['cagr']:+.2%}")

# Check worst intraday 4h adverse move on B10_EMA_10_30_LS & B10_TSMOM_ENS_LS
h4r = pan_b["h4_ret"].reindex(wt_b_ens.index).fillna(0.0).values
l4r = pan_b["l4_ret"].reindex(wt_b_ens.index).fillna(0.0).values
for nm, wt in [("B10_EMA_10_30_LS", wt_b_ema), ("B10_TSMOM_ENS_LS", wt_b_ens)]:
    wv = np.zeros_like(wt.values); wv[1:] = wt.values[:-1]
    # Worst single coin move inside any 4h bar while held (with <=15% leg cap)
    adv_coin = np.where(wv > 0.01, l4r, np.where(wv < -0.01, -h4r, 0.0))
    worst_leg = float(adv_coin.min())
    worst_leg_contrib = float((np.abs(wv) * adv_coin).min())
    print(f"  Liquidation audit {nm}: worst held-coin 4h adverse={worst_leg:+.1%}, worst single-leg portfolio hit={worst_leg_contrib:+.2%}")
