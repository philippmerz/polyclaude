#!/usr/bin/env python3
import os, numpy as np, pandas as pd

CACHE_DIR = "/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/cache"
lt_data = pd.read_pickle(os.path.join(CACHE_DIR, "lt_1h.pkl"))
hl_data = pd.read_pickle(os.path.join(CACHE_DIR, "hl_1h.pkl"))
bn_data = pd.read_pickle(os.path.join(CACHE_DIR, "bn_1h.pkl"))

SYMS = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR"]
LT_SPREAD_BPS = {
    "BTC": 0.21, "ETH": 0.25, "SOL": 0.50, "HYPE": 1.40, "ZEC": 1.09,
    "XRP": 1.49, "DOGE": 1.99, "BNB": 1.92, "AAVE": 3.38, "UNI": 4.91,
    "LINK": 2.99, "AVAX": 2.68, "SUI": 4.82, "ENA": 2.25, "NEAR": 1.64,
}
close_lt = pd.DataFrame({s: lt_data[s]["c"] for s in SYMS}).sort_index().iloc[:-1]
open_lt = pd.DataFrame({s: lt_data[s]["o"] for s in SYMS}).sort_index().iloc[:-1]
close_hl = pd.DataFrame({s: hl_data[s]["c"] for s in SYMS if hl_data.get(s) is not None}).sort_index()
open_hl = pd.DataFrame({s: hl_data[s]["o"] for s in SYMS if hl_data.get(s) is not None}).sort_index()
close_bn = pd.DataFrame({s: bn_data[s]["c"] for s in SYMS if bn_data.get(s) is not None}).sort_index()
open_bn = pd.DataFrame({s: bn_data[s]["o"] for s in SYMS if bn_data.get(s) is not None}).sort_index()

# 1. DIAGNOSE S4 c2c vs o2o GAP!
print("=== AUDIT 1: WHY S4 (LT-vs-BN/HL) VANISHES FROM c2c -> o2o ===")
for sym in ["BTC", "ETH", "SOL", "DOGE", "LINK"]:
    m = pd.DataFrame({
        "lt_c": close_lt[sym], "lt_o1": open_lt[sym].shift(-1),
        "bn_c": close_bn[sym], "bn_o1": open_bn[sym].shift(-1),
    }).dropna()
    basis_t = (m["lt_c"]/m["bn_c"] - 1)*1e4
    basis_o1 = (m["lt_o1"]/m["bn_o1"] - 1)*1e4
    lt_jump = (m["lt_o1"]/m["lt_c"] - 1)*1e4
    bn_jump = (m["bn_o1"]/m["bn_c"] - 1)*1e4
    corr_lt = basis_t.corr(lt_jump)
    corr_bn = basis_t.corr(bn_jump)
    print(f"  {sym:5s}: sd(LT_c->o1)={lt_jump.std():5.2f}b sd(BN_c->o1)={bn_jump.std():5.2f}b | corr(basis_t, LT_jump)={corr_lt:+.3f} corr(basis_t, BN_jump)={corr_bn:+.3f} | sd(basis_t)={basis_t.std():.2f}b sd(basis_o1)={basis_o1.std():.2f}b")

# Check S4b Hedged LT-BN and LT-HL using o2o (REAL executable next-bar open!)
print("\n=== AUDIT 2: S4b HEDGED 2-LEG BASIS CONVERGENCE ON o2o (TRUE EXECUTABLE) ===")
for ref_name, rc, ro in [("BN", close_bn, open_bn), ("HL", close_hl, open_hl)]:
    trs_c2c, trs_o2o, trs_o2o_0 = [], [], []
    for s in SYMS:
        if s not in rc.columns: continue
        m = pd.DataFrame({"lt_c": close_lt[s], "lt_o": open_lt[s], "rf_c": rc[s], "rf_o": ro[s]}).dropna()
        basis_c = (m["lt_c"]/m["rf_c"] - 1)*1e4
        basis_o = (m["lt_o"]/m["rf_o"] - 1)*1e4
        bm = basis_c.rolling(72).mean(); bs = basis_c.rolling(72).std()
        z = (basis_c - bm)/bs
        i = 75
        while i < len(m) - 5:
            zv = z.iloc[i]
            if np.isfinite(zv) and abs(zv) > 2.5:
                d = -1.0 if zv > 0 else 1.0
                bc = basis_c.iloc[i+2] - basis_c.iloc[i]
                bo = basis_o.iloc[i+3] - basis_o.iloc[i+1]
                cost_hedged = LT_SPREAD_BPS[s] + 9.6 # LT spread + ref spread (~0.6b) + ref 9b RT taker fee
                trs_c2c.append({"ts": m.index[i], "net": d*bc - cost_hedged, "gr": d*bc})
                trs_o2o.append({"ts": m.index[i], "net": d*bo - cost_hedged, "gr": d*bo})
                trs_o2o_0.append({"ts": m.index[i], "net": d*bo - LT_SPREAD_BPS[s], "gr": d*bo})
                i += 2
            else:
                i += 1
    for lbl, lst in [(f"LT-{ref_name} c2c (w/ 9.6b hedge)", trs_c2c), (f"LT-{ref_name} o2o (w/ 9.6b hedge)", trs_o2o), (f"LT-{ref_name} o2o (0b fee dream!)", trs_o2o_0)]:
        df = pd.DataFrame(lst)
        grp = df.groupby("ts")["net"].mean()
        t = grp.mean() / (grp.std(ddof=1)/np.sqrt(len(grp)))
        print(f"  {lbl:36s}: n={len(df):4d} | gr={df['gr'].mean():+6.2f}b net={df['net'].mean():+6.2f}b t={t:+6.2f} win={(df['net']>0).mean()*100:4.1f}%")

# 2. Check S4b o2o ONLY on coins where Lighter & BN/HL diverge persistently (e.g. BTC/ETH/SOL vs alts)
print("\n=== AUDIT 2b: S4b o2o GROSS CONVERGENCE BY COIN (LT-BN, |z|>2.5, H=2h) ===")
for s in SYMS:
    if s not in close_bn.columns: continue
    m = pd.DataFrame({"lt_c": close_lt[s], "lt_o": open_lt[s], "rf_c": close_bn[s], "rf_o": open_bn[s]}).dropna()
    basis_c = (m["lt_c"]/m["rf_c"] - 1)*1e4
    basis_o = (m["lt_o"]/m["rf_o"] - 1)*1e4
    z = (basis_c - basis_c.rolling(72).mean())/basis_c.rolling(72).std()
    grs = []; i = 75
    while i < len(m) - 5:
        if np.isfinite(z.iloc[i]) and abs(z.iloc[i]) > 2.5:
            d = -1.0 if z.iloc[i]>0 else 1.0
            grs.append(d*(basis_o.iloc[i+3]-basis_o.iloc[i+1])); i += 2
        else: i += 1
    if grs:
        ga = np.array(grs)
        print(f"  {s:5s}: n={len(ga):3d} gr_o2o={ga.mean():+6.2f}b med={np.median(ga):+5.2f}b sd={ga.std():.1f}b | LT_spr={LT_SPREAD_BPS[s]:.2f}b")

# 3. RUTHLESS AUDIT OF S1 TS-Rev H=4h (o2o) — IS IT REAL OR TAIL/NOISE?
print("\n=== AUDIT 3: S1 TS-Rev H=4h (|z|>2.0, o2o) DEEP BREAKDOWN ===")
trs = []
for s in SYMS:
    c = close_lt[s].dropna(); o = open_lt[s].reindex(c.index)
    ret_h = c.pct_change(4)
    z = (ret_h - ret_h.rolling(48).mean()) / ret_h.rolling(48).std()
    i = 50
    while i < len(c) - 6:
        zv = z.iloc[i]
        if np.isfinite(zv) and abs(zv) > 2.0:
            d = -1.0 if zv > 0 else 1.0
            r_f = (o.iloc[i+5]/o.iloc[i+1] - 1)*1e4
            if np.isfinite(r_f):
                trs.append({"ts": c.index[i], "sym": s, "dir": d, "z": zv, "gross": d*r_f, "net": d*r_f - LT_SPREAD_BPS[s], "spr": LT_SPREAD_BPS[s]})
            i += 4
        else:
            i += 1
df1 = pd.DataFrame(trs).sort_values("ts")
print(f"Total trades={len(df1)}, mean={df1['net'].mean():+.2f}b, MEDIAN={df1['net'].median():+.2f}b, sd={df1['net'].std():.1f}b, win={(df1['net']>0).mean()*100:.1f}%")
print(f"P10={df1['net'].quantile(0.1):+.0f}b P25={df1['net'].quantile(0.25):+.0f}b P75={df1['net'].quantile(0.75):+.0f}b P90={df1['net'].quantile(0.9):+.0f}b | min={df1['net'].min():+.0f}b max={df1['net'].max():+.0f}b")
# Winsorized / drop top 1% and 5% trades
df1_w = df1["net"].clip(df1["net"].quantile(0.01), df1["net"].quantile(0.99))
print(f"Winsorized 1%/99% mean={df1_w.mean():+.2f}b | Drop top 10 hours:")
grp = df1.groupby("ts")["net"].mean().sort_index()
top10_h = grp.abs().nlargest(10).index
grp_ex = grp.drop(top10_h)
print(f"  Full clustered (n={len(grp)}h): mean={grp.mean():+.2f}b t={grp.mean()/(grp.std(ddof=1)/np.sqrt(len(grp))):+.2f}")
print(f"  Excl 10 biggest |hr| (n={len(grp_ex)}h): mean={grp_ex.mean():+.2f}b t={grp_ex.mean()/(grp_ex.std(ddof=1)/np.sqrt(len(grp_ex))):+.2f}")
# By direction (long vs short)
for dv, dl in [(1.0, "LONG (dip-buy)"), (-1.0, "SHORT (rip-fade)")]:
    sub = df1[df1["dir"]==dv]
    sg = sub.groupby("ts")["net"].mean()
    print(f"  {dl:18s}: n={len(sub):4d} mean={sub['net'].mean():+6.2f}b med={sub['net'].median():+5.2f}b t={sg.mean()/(sg.std(ddof=1)/np.sqrt(len(sg))):+.2f} win={(sub['net']>0).mean()*100:.1f}%")
# Monthly breakdown
print("  Monthly net (bps, clustered t):")
df1["ym"] = df1["ts"].dt.strftime("%Y-%m")
for ym, g in df1.groupby("ym"):
    gg = g.groupby("ts")["net"].mean()
    t_m = gg.mean()/(gg.std(ddof=1)/np.sqrt(len(gg))) if len(gg)>2 else 0
    print(f"    {ym}: n={len(g):4d} ({len(gg):3d}h) mean={g['net'].mean():+6.2f}b med={g['net'].median():+5.2f}b t={t_m:+5.2f} win={(g['net']>0).mean()*100:4.1f}%")
# Per-coin breakdown
print("  Per-coin net (bps):")
for s, g in df1.groupby("sym"):
    t_s = g["net"].mean()/(g["net"].std(ddof=1)/np.sqrt(len(g))) if len(g)>2 else 0
    print(f"    {s:5s}: n={len(g):3d} mean={g['net'].mean():+6.2f}b med={g['net'].median():+5.2f}b t={t_s:+5.2f} win={(g['net']>0).mean()*100:4.1f}%")
# Adverse selection + HL comparison (9 bps RT fee)
print("  Sensitivity (S1 H=4h o2o, clustered t):")
for pen, lbl in [(0.0, "LT +0b advSel"), (2.0, "LT +2b advSel"), (5.0, "LT +5b advSel"), (9.0, "HL eq (+9b fee)")]:
    gg = df1.groupby("ts").apply(lambda x: (x["net"]-pen).mean())
    print(f"    {lbl:18s}: mean={(df1['net']-pen).mean():+6.2f}b t={gg.mean()/(gg.std(ddof=1)/np.sqrt(len(gg))):+.2f}")

# 4. Compare S1 H=4h on BINANCE & HL EXACT SAME DATES (is this a Lighter feature or general 2026 crypto noise/signal?)
print("\n=== AUDIT 4: SAME S1 H=4h (|z|>2.0, o2o) ON BINANCE & HYPERLIQUID (CROSS-CHECK!) ===")
for vn, vc, vo, extra_fee in [("Lighter (0b fee)", close_lt, open_lt, 0.0), ("Hyperliquid (9b fee)", close_hl, open_hl, 9.0), ("Binance (10b fee)", close_bn, open_bn, 10.0)]:
    trs_v = []
    for s in SYMS:
        if s not in vc.columns: continue
        c = vc[s].dropna(); o = vo[s].reindex(c.index)
        rh = c.pct_change(4)
        z = (rh - rh.rolling(48).mean()) / rh.rolling(48).std()
        i = 50
        while i < len(c) - 6:
            if np.isfinite(z.iloc[i]) and abs(z.iloc[i]) > 2.0:
                d = -1.0 if z.iloc[i] > 0 else 1.0
                r_f = (o.iloc[i+5]/o.iloc[i+1] - 1)*1e4
                if np.isfinite(r_f): trs_v.append({"ts": c.index[i], "gr": d*r_f, "net": d*r_f - LT_SPREAD_BPS[s] - extra_fee})
                i += 4
            else: i += 1
    dfv = pd.DataFrame(trs_v)
    gv = dfv.groupby("ts")["gr"].mean(); gn = dfv.groupby("ts")["net"].mean()
    print(f"  {vn:22s}: n={len(dfv):4d} | gr={dfv['gr'].mean():+6.2f}b (t={gv.mean()/(gv.std(ddof=1)/np.sqrt(len(gv))):+.2f}) | net={dfv['net'].mean():+6.2f}b (t={gn.mean()/(gn.std(ddof=1)/np.sqrt(len(gn))):+.2f}) | med_gr={dfv['gr'].median():+5.2f}b")
    # Also check same window starting June 7 for LT!
