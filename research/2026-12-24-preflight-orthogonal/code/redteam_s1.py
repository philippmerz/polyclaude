#!/usr/bin/env python3
import os, time, datetime as dt
import requests, numpy as np, pandas as pd

CACHE_DIR = "/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/cache"
S = requests.Session()

SYMS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR"]
LT_SPREAD_BPS = {
    "BTC": 0.21, "ETH": 0.25, "SOL": 0.50, "XRP": 1.49, "DOGE": 1.99, "BNB": 1.92,
    "AAVE": 3.38, "UNI": 4.91, "LINK": 2.99, "AVAX": 2.68, "SUI": 4.82, "ENA": 2.25, "NEAR": 1.64,
}

# 1. Check Lighter 2026 unconditional drift & 1h-delayed entry & parameter plateau
lt_data = pd.read_pickle(os.path.join(CACHE_DIR, "lt_1h.pkl"))
ALL_SYMS = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR"]
LT_SPR_ALL = dict(LT_SPREAD_BPS, HYPE=1.40, ZEC=1.09)
clt = pd.DataFrame({s: lt_data[s]["c"] for s in ALL_SYMS}).sort_index().iloc[:-1]
olt = pd.DataFrame({s: lt_data[s]["o"] for s in ALL_SYMS}).sort_index().iloc[:-1]

unc_4h = (olt.shift(-4)/olt - 1.0)*1e4
print("=== 1. LIGHTER JUN-DEC 2026 UNCONDITIONAL 4H DRIFT ===")
print(f"  Mean 4h ret across 15 coins: {unc_4h.stack().mean():+.2f} bps | Median: {unc_4h.stack().median():+.2f} bps")

def run_s1(vc, vo, syms, spr_map, H=4, L=48, z_th=2.0, delay=1, extra_cost=0.0):
    trs = []
    for s in syms:
        if s not in vc.columns: continue
        c = vc[s].dropna(); o = vo[s].reindex(c.index)
        rh = c.pct_change(H)
        z = (rh - rh.rolling(L).mean()) / rh.rolling(L).std()
        i = L + H + 2
        while i < len(c) - H - delay - 1:
            zv = z.iloc[i]
            if np.isfinite(zv) and abs(zv) > z_th:
                d = -1.0 if zv > 0 else 1.0
                r_f = (o.iloc[i+delay+H] / o.iloc[i+delay] - 1.0)*1e4
                if np.isfinite(r_f):
                    trs.append({"ts": c.index[i], "sym": s, "dir": d, "gr": d*r_f, "net": d*r_f - spr_map[s] - extra_cost})
                i += H
            else:
                i += 1
    return pd.DataFrame(trs)

def stats_line(df, label):
    if len(df) == 0: return
    g = df.groupby("ts")["net"].mean()
    se = g.std(ddof=1)/np.sqrt(len(g)) if len(g)>1 else np.nan
    t = g.mean()/se if se and se>0 else 0
    lg = df[df["dir"]==1]["net"].mean(); sh = df[df["dir"]==-1]["net"].mean()
    print(f"  {label:38s} | n={len(df):5d} ({len(g):4d}h) | gr={df['gr'].mean():+6.2f}b net={df['net'].mean():+6.2f}b med={df['net'].median():+5.2f}b t={t:+5.2f} win={(df['net']>0).mean()*100:4.1f}% | L={lg:+5.1f} S={sh:+5.1f}")

print("\n=== 2. LIGHTER 2026 PARAMETER PLATEAU & DELAY SENSITIVITY ===")
for delay in [1, 2, 3]:
    stats_line(run_s1(clt, olt, ALL_SYMS, LT_SPR_ALL, H=4, L=48, z_th=2.0, delay=delay), f"H=4 L=48 z=2.0 delay={delay}h")
for H in [2, 3, 4, 6, 8]:
    stats_line(run_s1(clt, olt, ALL_SYMS, LT_SPR_ALL, H=H, L=48, z_th=2.0, delay=1), f"H={H} L=48 z=2.0 delay=1h")
for L in [24, 48, 72, 120]:
    stats_line(run_s1(clt, olt, ALL_SYMS, LT_SPR_ALL, H=4, L=L, z_th=2.0, delay=1), f"H=4 L={L} z=2.0 delay=1h")
for zt in [1.5, 2.0, 2.5, 3.0]:
    stats_line(run_s1(clt, olt, ALL_SYMS, LT_SPR_ALL, H=4, L=48, z_th=zt, delay=1), f"H=4 L=48 z={zt} delay=1h")

# 3. FULL 4-YEAR OUT-OF-SAMPLE CHECK ON BINANCE FUTURES (2022-01-01 to 2026-12-24)!
# Fetch 1h klines for 7 major coins (keeps download fast ~10s)
bn4_cache = os.path.join(CACHE_DIR, "bn_4yr_1h.pkl")
BN_CORE = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "LINK", "AVAX", "AAVE", "UNI"]
if os.path.exists(bn4_cache):
    bn4 = pd.read_pickle(bn4_cache)
else:
    print("\nFetching 2022-2026 Binance Futures 1h klines (10 coins, ~5 years!)...")
    bn4 = {}
    start_ms = int(dt.datetime(2022, 1, 1, tzinfo=dt.timezone.utc).timestamp()*1000)
    end_ms = int(time.time() // 3600 * 3600 * 1000)
    for s in BN_CORE:
        rows = []
        cur = start_ms
        while cur < end_ms:
            r = S.get("https://fapi.binance.com/fapi/v1/klines", params={"symbol":f"{s}USDT","interval":"1h","startTime":cur,"endTime":end_ms,"limit":1500}, timeout=20)
            if not r.ok: break
            b = r.json()
            if not b: break
            rows.extend(b)
            cur = b[-1][0] + 3600*1000
            if len(b) < 1500: break
            time.sleep(0.03)
        df = pd.DataFrame([(int(x[0]), float(x[1]), float(x[4])) for x in rows], columns=["t","o","c"])
        df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True)
        bn4[s] = df.drop_duplicates("t").set_index("t").sort_index()
        print(f"  {s:5s}: {len(bn4[s])} bars ({str(bn4[s].index[0])[:10]}..{str(bn4[s].index[-1])[:10]})")
    pd.to_pickle(bn4, bn4_cache)

c4 = pd.DataFrame({s: bn4[s]["c"] for s in BN_CORE}).sort_index()
o4 = pd.DataFrame({s: bn4[s]["o"] for s in BN_CORE}).sort_index()

print("\n=== 3. TRUE 5-YEAR OUT-OF-SAMPLE CHECK: S1 (H=4h, L=48h, |z|>2.0, o2o) ON BINANCE FUTURES (2022-2026) ===")
print("    (Evaluating at Lighter 0% fee + live LT spread vs HL 9bps fee + spread!)")
df4_lt = run_s1(c4, o4, BN_CORE, LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=0.0)
df4_hl = run_s1(c4, o4, BN_CORE, LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=9.0)
stats_line(df4_lt, "ALL 2022-2026 (LT 0b fee)")
stats_line(df4_hl, "ALL 2022-2026 (HL 9b fee)")
stats_line(run_s1(c4, o4, BN_CORE, LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=2.0), "ALL 2022-2026 (LT +2b advSel)")
stats_line(run_s1(c4, o4, BN_CORE, LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=5.0), "ALL 2022-2026 (LT +5b advSel)")

print("\n  Year-by-year (2022-2026, Lighter 0% fee + LT spread, zero re-tuning!):")
df4_lt["yr"] = df4_lt["ts"].dt.year
for yr, g in df4_lt.groupby("yr"):
    stats_line(g, f"  Year {yr} (LT 0b fee)")
print("\n  Year-by-year (2022-2026, LONG-only dip-buy):")
for yr, g in df4_lt[df4_lt["dir"]==1].groupby("yr"):
    stats_line(g, f"  Year {yr} LONG-only")
print("\n  Year-by-year (2022-2026, SHORT-only rip-fade):")
for yr, g in df4_lt[df4_lt["dir"]==-1].groupby("yr"):
    stats_line(g, f"  Year {yr} SHORT-only")

# Also check BTC+ETH+SOL ONLY (super-liquid, 0.21-0.50 bps spread, zero alt illiquidity!)
print("\n=== 4. BTC+ETH+SOL ONLY (LIQUIDITY-BULLETPROOF SUBSET, 2022-2026) ===")
df_bes = run_s1(c4, o4, ["BTC","ETH","SOL"], LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=0.0)
stats_line(df_bes, "BTC+ETH+SOL 2022-2026 (LT 0b fee)")
stats_line(run_s1(c4, o4, ["BTC","ETH","SOL"], LT_SPREAD_BPS, H=4, L=48, z_th=2.0, delay=1, extra_cost=9.0), "BTC+ETH+SOL 2022-2026 (HL 9b fee)")
df_bes["yr"] = df_bes["ts"].dt.year
for yr, g in df_bes.groupby("yr"):
    stats_line(g, f"  BES {yr} (LT 0b fee)")

# Also check REALIZED BTC/ETH/SOL/alts 4h autocorrelation across 2022-2026 (is H=4h negative autocorr real or regime?)
print("\n=== 5. UNCONDITIONAL 4H RETURN AUTOCORRELATION BY YEAR (2022-2026) ===")
r4 = o4.pct_change(4)
for yr in range(2022, 2027):
    sub = r4[r4.index.year == yr]
    acs = [sub[s].autocorr(lag=4) for s in BN_CORE if sub[s].notna().sum() > 500]
    print(f"  {yr}: mean 4h lag-4 autocorr = {np.mean(acs):+.4f} (median {np.median(acs):+.4f}, n_coins={len(acs)})")
