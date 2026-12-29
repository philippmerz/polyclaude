#!/usr/bin/env python3
"""Forward re-score of the frozen SPEC_v2_pathmodel.md (hash b793af3c) on the live rows of the v1 candidate log, up to now.
Logic copied verbatim from research/2026-12-23-hl-trend/code/audit_loggers.py::audit_touch_strangle_v2 (23 Dec score);
only changes: Binance window end and settlement 'now' are the run time; results returned for the week-bootstrap below.
Read-only: does not modify any spec, logger or log."""
import hashlib, json, time
from pathlib import Path
import numpy as np, pandas as pd, requests
REPO = Path("/workspace/polyclaude-live")
RESULT = {}
def audit_touch_strangle_v2():
    print("=" * 72)
    print("AUDIT 2(a): Touch-strangle SPEC_v2_pathmodel.md offline score")
    print("=" * 72)
    emp_path = REPO / "research/2026-12-16-quant/empirical_fair.py"
    cand_path = REPO / "research/2026-12-16-quant/touch_strangle/log/candidates.jsonl"
    out_path = REPO / "research/2026-12-16-quant/touch_strangle/log/outcomes.jsonl"
    data_dir = REPO / "research/2026-12-16-quant/data"

    emp_sha = hashlib.sha256(emp_path.read_bytes()).hexdigest()
    print("empirical_fair.py sha256:", emp_sha[:16], "(spec expects d40e74c3a83903b1 -> MATCH=" + str(emp_sha.startswith("d40e74c3a83903b1")) + ")")

    rows = [json.loads(l) for l in cand_path.read_text().splitlines() if l.strip()]
    outcomes = [json.loads(l) for l in out_path.read_text().splitlines() if l.strip()] if out_path.exists() else []
    print("candidates.jsonl total rows:", len(rows), "| outcomes.jsonl rows:", len(outcomes))
    print("Modes:", pd.Series([r.get("mode") for r in rows]).value_counts().to_dict(),
          "| Arms:", pd.Series([r.get("arm") for r in rows]).value_counts().to_dict())

    df = pd.DataFrame([r for r in rows if r.get("mode") == "live"])
    df = df.sort_values("logged_at").drop_duplicates(subset=["slot", "market_id", "mode"], keep="first").copy()
    print("Live deduped (slot, market_id, mode):", len(df), "rows |", df["slot"].nunique(), "slots |", df["market_id"].nunique(), "markets")
    print("Date range:", df["slot"].min(), "..", df["slot"].max())
    print("Series:", df["series"].value_counts().to_dict())

    SERIES_MAP = {
        "bitcoin-hit-price-weekly": ("bitcoin", "BTCUSDT", "weekly"),
        "bitcoin-hit-price-monthly": ("bitcoin", "BTCUSDT", "monthly"),
        "ethereum-hit-price-weekly": ("ethereum", "ETHUSDT", "weekly"),
        "ethereum-hit-price-monthly": ("ethereum", "ETHUSDT", "monthly"),
        "solana-hit-price-weekly": ("solana", "SOLUSDT", "weekly"),
        "solana-hit-price-monthly": ("solana", "SOLUSDT", "monthly"),
        "xrp-hit-price-weekly": ("xrp", "XRPUSDT", "weekly"),
        "xrp-hit-price-monthly": ("xrp", "XRPUSDT", "monthly"),
    }
    df = df[df["series"].isin(SERIES_MAP.keys())].copy()
    df["coin"] = df["series"].map(lambda s: SERIES_MAP[s][0])
    df["sym"] = df["series"].map(lambda s: SERIES_MAP[s][1])
    df["period"] = df["series"].map(lambda s: SERIES_MAP[s][2])
    df["T_ts"] = (pd.to_datetime(df["slot"], utc=True) - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().astype("int64")
    df["end_ts"] = (pd.to_datetime(df["end"], utc=True) - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().astype("int64")
    df["tau_h"] = (df["end_ts"] - df["T_ts"]) / 3600.0
    print("After primary 4-coin series filter:", len(df), "rows")

    df_filt = df[(df["p"] >= 0.40) & (df["p"] < 0.90) & (df["coarse_touch"] == False) & (df["tau_h"] >= 6.0)].copy()
    print("After SPEC_v2 filters (0.40<=p<0.90, untouched, tau>=6h):", len(df_filt), "rows |", df_filt["market_id"].nunique(), "markets")

    HD = np.arange(1, 32)
    TAB = {}
    for name, sym in [("bitcoin", "BTCUSDT"), ("ethereum", "ETHUSDT"), ("solana", "SOLUSDT"), ("xrp", "XRPUSDT")]:
        z = np.load(data_dir / ("kllong_" + sym + ".npz"))
        t = z["t"]; lc = np.log(z["c"])
        r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(t) > 300] = 0
        cs = np.concatenate([[0], np.cumsum(r2)])
        h0 = (t[0] // 3600 + 1) * 3600; grid = np.arange(h0, t[-1] - 3600, 3600)
        hi_idx = np.searchsorted(t, grid)
        hh = np.maximum.reduceat(z["h"], hi_idx); ll = np.minimum.reduceat(z["l"], hi_idx)
        cl = z["c"][np.maximum(hi_idx - 1, 0)]
        lhh, lll, lcl = np.log(hh), np.log(ll), np.log(cl)
        starts = np.arange(7 * 24, len(grid) - 24, 3)
        var = np.array([(cs[hi_idx[i]] - cs[max(0, hi_idx[i] - 10080)]) / 10080 for i in starts])
        Hmax = 31 * 24
        U = np.full((len(starts), len(HD)), np.nan); V = np.full((len(starts), len(HD)), np.nan)
        for k, i in enumerate(starts):
            seg_h = lhh[i:i + Hmax] - lcl[i]; seg_l = lcl[i] - lll[i:i + Hmax]
            cmx = np.maximum.accumulate(seg_h); cmn = np.maximum.accumulate(seg_l); n = len(seg_h)
            for j, d in enumerate(HD):
                H = d * 24
                if H <= n:
                    sd = np.sqrt(var[k] * H * 60)
                    if sd > 0:
                        U[k, j] = cmx[H - 1] / sd; V[k, j] = cmn[H - 1] / sd
        TAB[name] = dict(st=grid[starts], U=U, V=V)
        print("  TAB[" + name + "]:", len(starts), "windows, kllong ends", pd.to_datetime(t[-1], unit="s", utc=True))

    rv_map = {}
    print("  Fetching Dec 8-23 Binance 1m klines (read-only) for live RV & touch verification...")
    for name, sym in [("bitcoin", "BTCUSDT"), ("ethereum", "ETHUSDT"), ("solana", "SOLUSDT"), ("xrp", "XRPUSDT")]:
        t0 = int(pd.Timestamp("2026-12-08 00:00:00Z").timestamp() * 1000)
        t1 = int(time.time() * 1000)
        all_k = []; cur = t0
        while cur < t1:
            r = requests.get("https://api.binance.com/api/v3/klines",
                             params={"symbol": sym, "interval": "1m", "startTime": cur, "endTime": t1, "limit": 1000}, timeout=15)
            r.raise_for_status()
            batch = r.json()
            if not batch: break
            all_k.extend(batch); cur = int(batch[-1][0]) + 60_000
            if len(batch) < 1000: break
        ts_s = np.array([int(b[0]) // 1000 for b in all_k], dtype=np.int64)
        hi = np.array([float(b[2]) for b in all_k]); lo = np.array([float(b[3]) for b in all_k]); cl = np.array([float(b[4]) for b in all_k])
        lc = np.log(cl); r2 = np.zeros(len(ts_s)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(ts_s) > 300] = 0
        cs = np.concatenate([[0], np.cumsum(r2)])
        rv_map[name] = (ts_s, hi, lo, cl, cs)
        print("    Binance 1m " + sym + ":", len(ts_s), "bars", pd.to_datetime(ts_s[0], unit="s", utc=True), "..", pd.to_datetime(ts_s[-1], unit="s", utc=True))

    def walk_no_vwap_then_fee(row, stake=10.0):
        asks = (row.get("book_no") or {}).get("asks") or []
        if not asks: return np.nan, False
        fee_rate = float(row.get("fee_rate") if row.get("fee_rate") is not None else 0.01)
        asks = sorted([(float(p), float(q)) for p, q in asks], key=lambda x: x[0])
        rem, sh_tot, paid_tot = stake, 0.0, 0.0
        for px, sz in asks:
            lvl_cost = sz * px
            if lvl_cost >= rem:
                sh_tot += rem / px; paid_tot += rem; rem = 0.0; break
            sh_tot += sz; paid_tot += lvl_cost; rem -= lvl_cost
        if rem > 1e-6 or sh_tot <= 0: return np.nan, False
        vwap = paid_tot / sh_tot
        return vwap + fee_rate * vwap * (1.0 - vwap), True

    def walk_no_cost_inside(row, stake=10.0):
        asks = (row.get("book_no") or {}).get("asks") or []
        if not asks: return np.nan, False
        fee_rate = float(row.get("fee_rate") if row.get("fee_rate") is not None else 0.01)
        asks = sorted([(float(p), float(q)) for p, q in asks], key=lambda x: x[0])
        rem, sh_tot, paid_tot = stake, 0.0, 0.0
        for px, sz in asks:
            eff_px = px + fee_rate * px * (1.0 - px)
            lvl_cost = sz * eff_px
            if lvl_cost >= rem:
                sh_tot += rem / eff_px; paid_tot += rem; rem = 0.0; break
            sh_tot += sz; paid_tot += lvl_cost; rem -= lvl_cost
        if rem > 1e-6 or sh_tot <= 0: return np.nan, False
        return paid_tot / sh_tot, True

    records = []
    for _, r in df_filt.iterrows():
        coin = r["coin"]; T_ts = int(r["T_ts"]); tau_h = float(r["tau_h"])
        K = float(r["K"]); down = bool(r["down"]); S = float(r["spot"])
        if (down and K >= S) or ((not down) and K <= S): continue
        ts_s, hi, lo, cl, cs = rv_map[coin]
        i = int(np.searchsorted(ts_s, T_ts)) - 1
        if i < 1000: continue
        rv = (cs[i + 1] - cs[max(0, i + 1 - 10080)]) / min(i + 1, 10080)
        if rv <= 0 or K <= 0 or S <= 0: continue
        x = abs(np.log(K / S)) / np.sqrt(rv * tau_h * 60.0)
        d = int(min(31, max(1, round(tau_h / 24.0)))); j = d - 1
        tb = TAB[coin]; ok = tb["st"] + d * 86400 <= T_ts
        col = (tb["V"] if down else tb["U"])[ok, j]; col = col[~np.isnan(col)]
        x_scaled = x * np.sqrt(tau_h / (d * 24.0))
        p_emp = float((col >= x_scaled).mean()) if len(col) > 200 else np.nan
        if np.isnan(p_emp): continue
        c1, ok1 = walk_no_vwap_then_fee(r, 10.0)
        c2, ok2 = walk_no_cost_inside(r, 10.0)
        p = float(r["p"])
        g = (p - p_emp) - (c1 - (1.0 - p)) if ok1 else np.nan
        g2 = (p - p_emp) - (c2 - (1.0 - p)) if ok2 else np.nan
        records.append(dict(
            slot=r["slot"], T_ts=T_ts, market_id=r["market_id"], event=r["event"],
            coin=coin, period=r["period"], down=down, K=K, spot=S, tau_h=tau_h,
            end=r["end"], end_ts=int(r["end_ts"]), p=p, p_emp=p_emp, c=c1, g=g, g_alt=g2, book_ok=ok1,
            wk=pd.to_datetime(r["slot"], utc=True).strftime("%G-W%V"),
            end_wk=pd.to_datetime(r["end"], utc=True).strftime("%G-W%V"),
            rv_ann=float(np.sqrt(rv * 525600)), q=r["q"]
        ))

    S_df = pd.DataFrame(records)
    print("Scored rows:", len(S_df), "| fillable $10 NO book:", int(S_df["book_ok"].sum()), "| unfillable:", int((~S_df["book_ok"]).sum()))
    print("g dist: min=%+.4f p25=%+.4f med=%+.4f p75=%+.4f p95=%+.4f max=%+.4f" % (
        S_df["g"].min(), S_df["g"].quantile(0.25), S_df["g"].median(), S_df["g"].quantile(0.75), S_df["g"].quantile(0.95), S_df["g"].max()))
    print("Mean p=%.4f vs mean p_emp=%.4f (diff=%+.4f)" % (S_df["p"].mean(), S_df["p_emp"].mean(), (S_df["p"] - S_df["p_emp"]).mean()))

    now_ts = int(time.time())
    for gate in [0.10, 0.06, 0.03]:
        q = S_df[S_df["g"] >= gate].sort_values("T_ts").groupby("market_id", as_index=False).first()
        if len(q) == 0:
            print("GATE %.2f: 0 qualifying legs, 0 weeks" % gate)
            continue
        settled_mask, touches, rets, expired_only = [], [], [], []
        for _, lr in q.iterrows():
            ts_s, hi, lo, cl, cs = rv_map[lr["coin"]]
            seg = (ts_s >= lr["T_ts"]) & (ts_s <= lr["end_ts"])
            touched = bool((lo[seg] <= lr["K"]).any() if lr["down"] else (hi[seg] >= lr["K"]).any()) if seg.any() else False
            is_expired = lr["end_ts"] <= now_ts
            is_settled = is_expired or touched
            settled_mask.append(is_settled); expired_only.append(is_expired); touches.append(touched)
            rets.append(((0.0 if touched else 1.0) / lr["c"] - 1.0) if is_settled else np.nan)
        q["settled"] = settled_mask; q["expired"] = expired_only; q["touched"] = touches; q["ret"] = rets
        print("GATE %.2f: %d legs | %d entry-wks | %d end-wks | settled=%d (expired=%d, early_touch=%d) | open=%d" % (
            gate, len(q), q["wk"].nunique(), q["end_wk"].nunique(),
            int(q["settled"].sum()), int(q["expired"].sum()), int((q["touched"] & ~q["expired"]).sum()),
            int((~q["settled"]).sum())))
        if gate in (0.10, 0.06):
            cols = ["slot", "coin", "period", "down", "K", "spot", "tau_h", "p", "p_emp", "c", "g", "settled", "expired", "touched", "ret", "end"]
            print(q[cols].to_string(index=False))
            if q["settled"].any():
                print("  Settled mean ret/$: %+.4f" % q.loc[q["settled"], "ret"].mean())
            RESULT[gate] = q.copy()

    q10_alt = S_df[S_df["g_alt"] >= 0.10].sort_values("T_ts").groupby("market_id", as_index=False).first()
    RESULT["S_df"] = S_df
    print("Fee-inside-walk sensitivity gate>=0.10:", len(q10_alt), "legs")
    print("")
    print("Top 10 candidate rows by g:")
    print(S_df.sort_values("g", ascending=False).head(10)[["slot", "coin", "period", "down", "K", "spot", "tau_h", "p", "p_emp", "c", "g"]].to_string(index=False))


if __name__ == "__main__":
    audit_touch_strangle_v2()
    q = RESULT.get(0.10)
    if q is not None and len(q):
        s = q[q["settled"]].copy()
        wk = s.groupby("wk")["ret"].mean()
        print("GATE 0.10 settled week-cluster means:", wk.round(4).to_dict())
        if len(wk):
            rng = np.random.default_rng(0); v = wk.values
            bs = np.array([rng.choice(v, len(v)).mean() for _ in range(10000)])
            print("week-mean %+.4f  CI90 [%+.4f, %+.4f]  n_weeks=%d  touch_rate=%.3f vs mean p=%.3f" % (v.mean(), np.quantile(bs,.05), np.quantile(bs,.95), len(v), s["touched"].mean(), s["p"].mean()))
        q.drop(columns=[c for c in q.columns if c=="q"]).to_csv(Path(__file__).parent / "v2_legs_gate010.csv", index=False)
