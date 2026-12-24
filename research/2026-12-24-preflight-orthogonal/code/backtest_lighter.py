#!/usr/bin/env python3
import os, json, time, datetime as dt
import requests, numpy as np, pandas as pd

CACHE_DIR = "/workspace/polyclaude-live/research/2026-12-24-preflight-orthogonal/code/cache"
os.makedirs(CACHE_DIR, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-preflight/1.0"})

SYMS = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "XRP", "DOGE", "BNB", "AAVE", "UNI", "LINK", "AVAX", "SUI", "ENA", "NEAR"]
DAYS = 200 # ~6.5 months: ~Jun 7 2026 -> Dec 24 2026 (matches HL 5000h limit!)
END_MS = int(time.time() // 3600 * 3600 * 1000) # align to full UTC hour
START_MS = END_MS - DAYS * 86400 * 1000

# Live measured RT L2 spread at $100 (bps) from our live snapshot earlier (conservative max of the two snapshots!)
LT_SPREAD_BPS = {
    "BTC": 0.21, "ETH": 0.25, "SOL": 0.50, "HYPE": 1.40, "ZEC": 1.09,
    "XRP": 1.49, "DOGE": 1.99, "BNB": 1.92, "AAVE": 3.38, "UNI": 4.91,
    "LINK": 2.99, "AVAX": 2.68, "SUI": 4.82, "ENA": 2.25, "NEAR": 1.64,
}

# Fetch Lighter market IDs
lt_meta = {x["symbol"]: x["market_id"] for x in S.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails", timeout=15).json()["order_book_details"] if x.get("market_type")=="perp" and x.get("status")=="active"}

def fetch_lighter_1h(sym):
    mid = lt_meta[sym]
    rows = {}
    cur_end = END_MS
    while cur_end > START_MS:
        cur_start = max(START_MS, cur_end - 490*3600*1000)
        for attempt in range(4):
            try:
                r = S.get("https://mainnet.zklighter.elliot.ai/api/v1/candles",
                          params={"market_id": mid, "resolution": "1h", "start_timestamp": cur_start, "end_timestamp": cur_end, "count_back": 500},
                          timeout=15)
                if r.status_code == 429:
                    time.sleep(1.5*(attempt+1)); continue
                r.raise_for_status()
                cs = r.json().get("c", [])
                break
            except Exception:
                time.sleep(1.0*(attempt+1)); cs = []
        if not cs:
            break
        for x in cs:
            rows[int(x["t"])] = (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("V", 0)))
        earliest = min(int(x["t"]) for x in cs)
        if earliest >= cur_end:
            break
        cur_end = earliest - 3600*1000
        time.sleep(0.08)
    if not rows:
        return None
    df = pd.DataFrame.from_dict(rows, orient="index", columns=["o","h","l","c","v"])
    df.index = pd.to_datetime(df.index, unit="ms", utc=True)
    return df.sort_index()

def fetch_hl_1h(sym):
    for attempt in range(4):
        try:
            r = S.post("https://api.hyperliquid.xyz/info",
                       json={"type":"candleSnapshot","req":{"coin":sym,"interval":"1h","startTime":START_MS,"endTime":END_MS}},
                       timeout=20)
            if r.status_code == 429:
                time.sleep(1.5*(attempt+1)); continue
            r.raise_for_status()
            cs = r.json()
            break
        except Exception:
            time.sleep(1.0*(attempt+1)); cs = []
    if not cs:
        return None
    df = pd.DataFrame([(int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in cs], columns=["t","o","h","l","c"])
    df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df.drop_duplicates("t").set_index("t").sort_index()

def fetch_bn_1h(sym):
    if sym == "HYPE":
        return None # check if HYPEUSDT exists on Binance fapi; handle gracefully
    rows = []
    cur = START_MS
    while cur < END_MS:
        r = S.get("https://fapi.binance.com/fapi/v1/klines", params={"symbol":f"{sym}USDT","interval":"1h","startTime":cur,"endTime":END_MS,"limit":1000}, timeout=15)
        if not r.ok:
            return None
        b = r.json()
        if not b: break
        rows.extend(b)
        cur = b[-1][0] + 3600*1000
        if len(b) < 1000: break
        time.sleep(0.04)
    if not rows:
        return None
    df = pd.DataFrame([(int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in rows], columns=["t","o","h","l","c"])
    df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df.drop_duplicates("t").set_index("t").sort_index()

cache_lt = os.path.join(CACHE_DIR, "lt_1h.pkl")
cache_hl = os.path.join(CACHE_DIR, "hl_1h.pkl")
cache_bn = os.path.join(CACHE_DIR, "bn_1h.pkl")

if os.path.exists(cache_lt) and os.path.exists(cache_hl) and os.path.exists(cache_bn):
    lt_data = pd.read_pickle(cache_lt)
    hl_data = pd.read_pickle(cache_hl)
    bn_data = pd.read_pickle(cache_bn)
    print("Loaded cached 1h panels.")
else:
    print(f"Fetching {DAYS}d of 1h candles for {len(SYMS)} coins across Lighter, HL, Binance...")
    lt_data, hl_data, bn_data = {}, {}, {}
    for sym in SYMS:
        lt_data[sym] = fetch_lighter_1h(sym)
        hl_data[sym] = fetch_hl_1h(sym)
        bn_data[sym] = fetch_bn_1h(sym)
        n_lt = len(lt_data[sym]) if lt_data[sym] is not None else 0
        n_hl = len(hl_data[sym]) if hl_data[sym] is not None else 0
        n_bn = len(bn_data[sym]) if bn_data[sym] is not None else 0
        t0 = str(lt_data[sym].index[0])[:10] if n_lt else "—"
        print(f"  {sym:5s}: LT={n_lt:4d} (from {t0}) | HL={n_hl:4d} | BN={n_bn:4d}")
        time.sleep(0.1)
    pd.to_pickle(lt_data, cache_lt)
    pd.to_pickle(hl_data, cache_hl)
    pd.to_pickle(bn_data, cache_bn)

# Quick data quality check: verify median absolute diff of LT vs HL closes
print("\n=== DATA ALIGNMENT CHECK (LT vs HL vs BN 1h closes) ===")
for sym in ["BTC", "ETH", "SOL", "DOGE", "LINK"]:
    if lt_data.get(sym) is None or hl_data.get(sym) is None: continue
    m = lt_data[sym][["c"]].join(hl_data[sym][["c"]], lsuffix="_lt", rsuffix="_hl", how="inner")
    diff = (m["c_lt"] - m["c_hl"]) / m["c_hl"] * 1e4
    bn_s = ""
    if bn_data.get(sym) is not None:
        m2 = m.join(bn_data[sym][["c"]].rename(columns={"c":"c_bn"}), how="inner")
        d_bn = (m2["c_lt"] - m2["c_bn"]) / m2["c_bn"] * 1e4
        bn_s = f"| LT-BN med={d_bn.median():+.2f}b sd={d_bn.std():.2f}b p95|d|={d_bn.abs().quantile(0.95):.1f}b"
    print(f"  {sym:5s} (n={len(m)}h): LT-HL med={diff.median():+.2f}b sd={diff.std():.2f}b p95|d|={diff.abs().quantile(0.95):.1f}b {bn_s}")

# Helper to compute clustered stats & IS/OOS split
def summarize(trades_df, label, extra_cost_bps=0.0):
    if trades_df is None or len(trades_df) == 0:
        print(f"  {label:42s}: 0 trades"); return None
    df = trades_df.copy()
    df["net"] = df["gross"] - df["spr"] - extra_cost_bps
    # Cluster by timestamp (average concurrent trades at same hour to get honest t-stat!)
    ts_grp = df.groupby("ts")["net"].mean().sort_index()
    n_t = len(df)
    n_ts = len(ts_grp)
    mean_g = df["gross"].mean()
    mean_n = df["net"].mean()
    # Honest clustered t-stat on per-period portfolio return
    se = ts_grp.std(ddof=1) / np.sqrt(n_ts) if n_ts > 1 else np.nan
    tstat = ts_grp.mean() / se if (se and se > 0) else 0.0
    win = (df["net"] > 0).mean() * 100
    # Split 50/50 chronological by timestamp
    mid_ts = ts_grp.index[n_ts // 2]
    is_n = df[df["ts"] < mid_ts]["net"].mean()
    oos_n = df[df["ts"] >= mid_ts]["net"].mean()
    oos_grp = df[df["ts"] >= mid_ts].groupby("ts")["net"].mean()
    oos_t = oos_grp.mean() / (oos_grp.std(ddof=1)/np.sqrt(len(oos_grp))) if len(oos_grp) > 2 else 0.0
    # Span in days
    span_d = max(1.0, (ts_grp.index[-1] - ts_grp.index[0]).total_seconds() / 86400.0)
    # Approximate annualized APR on $1k bankroll if each trade is $100 leg (10% of bankroll), non-overlapping by symbol
    # Total sum of net_bps * ($100/$1000) / (span_d/365) / 100 -> wait: * 0.1 / 1e4 * 100% = * 0.001%
    ann_apr_100 = df["net"].sum() * 0.10 / 100.0 * (365.0 / span_d) # in %
    print(f"  {label:42s} | n={n_t:5d} ({n_ts:4d}h) | gr={mean_g:+6.2f}b net={mean_n:+6.2f}b t={tstat:+5.2f} win={win:4.1f}% | IS={is_n:+5.2f}b OOS={oos_n:+5.2f}b (t={oos_t:+5.2f}) | APR@100={ann_apr_100:+6.1f}%")
    return {"label": label, "n": n_t, "gr": mean_g, "net": mean_n, "t": tstat, "is": is_n, "oos": oos_n, "oos_t": oos_t, "apr": ann_apr_100, "win": win}

# Drop any missing coin
coins = [s for s in SYMS if lt_data.get(s) is not None and len(lt_data[s]) > 1500]
print(f"\nValid Lighter universe: {len(coins)} coins")

# Build aligned 1h close and open panels
close_lt = pd.DataFrame({s: lt_data[s]["c"] for s in coins}).sort_index()
open_lt = pd.DataFrame({s: lt_data[s]["o"] for s in coins}).sort_index()
close_hl = pd.DataFrame({s: hl_data[s]["c"] for s in coins if hl_data.get(s) is not None}).sort_index()
close_bn = pd.DataFrame({s: bn_data[s]["c"] for s in coins if bn_data.get(s) is not None}).sort_index()
# Drop partial final hour
close_lt = close_lt.iloc[:-1]; open_lt = open_lt.iloc[:-1]

# ==========================================================
# S1: SHORT-HORIZON TIME-SERIES MEAN REVERSION (Z-score fade)
# Signal: trailing H-hour return z-score vs trailing 48h std (strictly causal!)
# Fill: BOTH close(t)->close(t+H) AND open(t+1)->open(t+1+H) (to strip bid-ask bounce!)
# ==========================================================
print("\n=== S1: LIGHTER TIME-SERIES MEAN REVERSION (|z|>2.0, non-overlapping per coin, advSel=0bps) ===")
s1_best = None
for H in [1, 4, 8, 24]:
    for mode in ["c2c", "o2o"]:
        trs = []
        for s in coins:
            c = close_lt[s].dropna()
            o = open_lt[s].reindex(c.index)
            ret_h = c.pct_change(H)
            mu = ret_h.rolling(48).mean()
            sd = ret_h.rolling(48).std()
            z = (ret_h - mu) / sd
            # Non-overlapping step
            i = 50
            while i < len(c) - H - 2:
                zv = z.iloc[i]
                if np.isfinite(zv) and abs(zv) > 2.0:
                    d = -1.0 if zv > 0 else 1.0 # fade move
                    if mode == "c2c":
                        r_fwd = (c.iloc[i+H] / c.iloc[i] - 1.0) * 1e4
                    else:
                        r_fwd = (o.iloc[i+H+1] / o.iloc[i+1] - 1.0) * 1e4
                    if np.isfinite(r_fwd):
                        trs.append({"ts": c.index[i], "sym": s, "gross": d * r_fwd, "spr": LT_SPREAD_BPS[s]})
                    i += H
                else:
                    i += 1
        df_tr = pd.DataFrame(trs)
        res = summarize(df_tr, f"S1 TS-Rev H={H:2d}h {mode} (|z|>2.0)")
        if res and (s1_best is None or res["t"] > s1_best[0]["t"]):
            s1_best = (res, df_tr)

# ==========================================================
# S2: CROSS-SECTIONAL SHORT-HORIZON REVERSAL (dollar-neutral top3 vs bot3)
# ==========================================================
print("\n=== S2: LIGHTER CROSS-SECTIONAL REVERSAL (long 3 worst, short 3 best, non-overlapping, advSel=0bps) ===")
for H in [1, 4, 8, 24]:
    for mode in ["c2c", "o2o"]:
        trs = []
        idx = close_lt.index
        i = 25
        while i < len(idx) - H - 2:
            ts = idx[i]
            tr_ret = (close_lt.iloc[i] / close_lt.iloc[i-H] - 1.0).dropna()
            if len(tr_ret) >= 10:
                ranks = tr_ret.sort_values()
                longs = ranks.index[:3]
                shorts = ranks.index[-3:]
                for s in longs:
                    r_f = (close_lt[s].iloc[i+H]/close_lt[s].iloc[i]-1)*1e4 if mode=="c2c" else (open_lt[s].iloc[i+H+1]/open_lt[s].iloc[i+1]-1)*1e4
                    if np.isfinite(r_f): trs.append({"ts": ts, "sym": s, "gross": r_f, "spr": LT_SPREAD_BPS[s]})
                for s in shorts:
                    r_f = (close_lt[s].iloc[i+H]/close_lt[s].iloc[i]-1)*1e4 if mode=="c2c" else (open_lt[s].iloc[i+H+1]/open_lt[s].iloc[i+1]-1)*1e4
                    if np.isfinite(r_f): trs.append({"ts": ts, "sym": s, "gross": -r_f, "spr": LT_SPREAD_BPS[s]})
            i += H
        summarize(pd.DataFrame(trs), f"S2 XS-Rev H={H:2d}h {mode} (L3/S3)")

# ==========================================================
# S3: SHORT-HORIZON MOMENTUM / TSMOM (4h, 12h, 24h)
# ==========================================================
print("\n=== S3: LIGHTER SHORT-HORIZON MOMENTUM (sign of trailing L return, advSel=0bps) ===")
for L, H in [(4, 4), (12, 12), (24, 24), (48, 24)]:
    trs = []
    for s in coins:
        c = close_lt[s].dropna()
        o = open_lt[s].reindex(c.index)
        sig = (c / c.shift(L) - 1.0)
        i = L + 2
        while i < len(c) - H - 2:
            sv = sig.iloc[i]
            if np.isfinite(sv) and sv != 0:
                d = 1.0 if sv > 0 else -1.0
                r_f = (o.iloc[i+H+1]/o.iloc[i+1] - 1.0)*1e4
                if np.isfinite(r_f):
                    trs.append({"ts": c.index[i], "sym": s, "gross": d*r_f, "spr": LT_SPREAD_BPS[s]})
            i += H
    summarize(pd.DataFrame(trs), f"S3 TSMOM L={L:2d}h H={H:2d}h o2o")

# ==========================================================
# S4: CROSS-VENUE BASIS SNAPBACK (LIGHTER SINGLE-LEG, 0% FEE!)
# Buy LT when LT is cheap vs reference venue (BN or HL), sell when rich.
# Test BOTH close(t)->close(t+H) AND open(t+1)->open(t+1+H) (strips bar-end quote noise!)
# ==========================================================
s4_saved = {}
for ref_name, ref_df in [("BN", close_bn), ("HL", close_hl)]:
    print(f"\n=== S4 ({ref_name}): LIGHTER-ONLY BASIS SNAPBACK (z=LT-{ref_name} vs 72h causal mean/std, |z|>2.0) ===")
    for H in [1, 2, 4]:
        for mode in ["c2c", "o2o"]:
            trs = []
            for s in coins:
                if s not in ref_df.columns: continue
                m = pd.DataFrame({"lt_c": close_lt[s], "lt_o": open_lt[s], "ref_c": ref_df[s]}).dropna()
                if len(m) < 500: continue
                basis = (m["lt_c"] / m["ref_c"] - 1.0) * 1e4
                z = (basis - basis.rolling(72).mean()) / basis.rolling(72).std()
                i = 75
                while i < len(m) - H - 2:
                    zv = z.iloc[i]
                    if np.isfinite(zv) and abs(zv) > 2.0:
                        d = -1.0 if zv > 0 else 1.0 # LT rich -> short LT; LT cheap -> long LT
                        if mode == "c2c":
                            r_f = (m["lt_c"].iloc[i+H] / m["lt_c"].iloc[i] - 1.0) * 1e4
                        else:
                            r_f = (m["lt_o"].iloc[i+H+1] / m["lt_o"].iloc[i+1] - 1.0) * 1e4
                        if np.isfinite(r_f):
                            trs.append({"ts": m.index[i], "sym": s, "gross": d*r_f, "spr": LT_SPREAD_BPS[s], "basis_dev": (basis.iloc[i] - basis.rolling(72).mean().iloc[i])})
                        i += H
                    else:
                        i += 1
            df_tr = pd.DataFrame(trs)
            res = summarize(df_tr, f"S4 LT-vs-{ref_name} 1-leg H={H}h {mode}")
            if res:
                s4_saved[f"{ref_name}_{H}_{mode}"] = df_tr

# Also test S4b: HEDGED 2-leg convergence (Lighter - BN/HL basis mean reversion itself, paying 9 bps HL/BN RT hedge fee!)
for ref_name, ref_df in [("BN", close_bn), ("HL", close_hl)]:
    print(f"\n=== S4b ({ref_name}): HEDGED 2-LEG BASIS CONVERGENCE (LT 0% + {ref_name} 9bps RT fee!) ===")
    trs = []
    for s in coins:
        if s not in ref_df.columns: continue
        m = pd.DataFrame({"lt_c": close_lt[s], "ref_c": ref_df[s]}).dropna()
        if len(m) < 500: continue
        basis = (m["lt_c"] / m["ref_c"] - 1.0) * 1e4
        bm = basis.rolling(72).mean(); bs = basis.rolling(72).std()
        z = (basis - bm) / bs
        i = 75
        while i < len(m) - 4:
            zv = z.iloc[i]
            if np.isfinite(zv) and abs(zv) > 2.5:
                d = -1.0 if zv > 0 else 1.0
                b_chg = basis.iloc[i+2] - basis.iloc[i]
                # Hedged leg cost: LT spread + ref spread (est 0.6b) + ref 9b RT taker fee
                trs.append({"ts": m.index[i], "sym": s, "gross": d*b_chg, "spr": LT_SPREAD_BPS[s] + 9.6})
                i += 2
            else:
                i += 1
    summarize(pd.DataFrame(trs), f"S4b Hedged LT-{ref_name} (|z|>2.5, H=2h)")

# Save top candidate stress test for adverse selection (0, 1, 2, 3, 5 bps)
print("\n=== ADVERSE-SELECTION STRESS SWEEP (300ms taker speed bump penalty, RT bps) ===")
for k, df_tr in [("S4_BN_1_c2c", s4_saved.get("BN_1_c2c")), ("S4_BN_1_o2o", s4_saved.get("BN_1_o2o")),
                 ("S4_HL_1_c2c", s4_saved.get("HL_1_c2c")), ("S4_HL_1_o2o", s4_saved.get("HL_1_o2o"))]:
    if df_tr is None or len(df_tr) == 0: continue
    for pen in [0.0, 1.0, 2.0, 3.0, 5.0]:
        summarize(df_tr, f"{k} +advSel={pen:.0f}bps", extra_cost_bps=pen)
