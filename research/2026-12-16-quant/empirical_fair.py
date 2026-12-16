"""Path-model fair price for touch strikes, fitted only on Binance history strictly before the decision time, then
applied to the complete Polymarket crypto ladder sample (data/legs.pkl).
Model: for every 3h start s since 2018 (SOL 2020), horizon H days (1..31), the vol-normalised running extremes
U = max ln(High/S_s) / (sigma_s sqrt(H)), V = max ln(S_s/Low) / (...), sigma_s = trailing 7d per-minute RV from 1m
returns (the same input Polymarket's price is consistent with). P_emp(touch | x, H, dir, T) = share of windows with
s + H <= T (all history before T) whose extreme >= x. Captures fat tails, intraday mean reversion and the RV
measurement bias without parameters; the up/down asymmetry is kept separate.
Evaluation: log-loss (market vs model vs blend), and NO legs bought when p - P_emp >= gate (first qualifying 6h slot
per market), plus pairs (first slot where an up and a down leg of the same event both qualify). Week-cluster CIs."""
import numpy as np, pandas as pd, os, datetime as dt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}
HD = np.arange(1, 32)
TAB = {}
for name, s in COIN.items():
    z = np.load(f"{D}/kllong_{s}.npz"); t = z["t"]; lc = np.log(z["c"])
    r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(t) > 300] = 0
    cs = np.concatenate([[0], np.cumsum(r2)])
    h0 = (t[0] // 3600 + 1) * 3600; grid = np.arange(h0, t[-1] - 3600, 3600)
    hi_idx = np.searchsorted(t, grid)
    # hourly high/low of 1m highs/lows, hourly close
    hh = np.maximum.reduceat(z["h"], hi_idx); ll = np.minimum.reduceat(z["l"], hi_idx)
    cl = z["c"][np.maximum(hi_idx - 1, 0)]                    # price at the start of each hour
    lhh, lll, lcl = np.log(hh), np.log(ll), np.log(cl)
    starts = np.arange(7 * 24, len(grid) - 24, 3)
    var = np.array([(cs[hi_idx[i]] - cs[max(0, hi_idx[i] - 10080)]) / 10080 for i in starts])
    Hmax = 31 * 24
    U = np.full((len(starts), len(HD)), np.nan); V = np.full((len(starts), len(HD)), np.nan)
    for k, i in enumerate(starts):
        seg_h = lhh[i:i + Hmax] - lcl[i]; seg_l = lcl[i] - lll[i:i + Hmax]
        cmx = np.maximum.accumulate(seg_h); cmn = np.maximum.accumulate(seg_l)
        n = len(seg_h)
        for j, d in enumerate(HD):
            H = d * 24
            if H <= n:
                sd = np.sqrt(var[k] * H * 60)
                if sd > 0: U[k, j] = cmx[H - 1] / sd; V[k, j] = cmn[H - 1] / sd
    TAB[name] = dict(st=grid[starts], U=U, V=V)
    print(name, "windows", len(starts), flush=True)
L = pd.read_pickle(f"{D}/legs.pkl")
L = L[(L.kind == "crypto") & (L.K > 0) & np.isfinite(L.x) & (L.x > 0) & ((L["T"] // 3600) % 6 == 0) & ~L.event.str.contains("may-1-june-7")].copy()
L = L[(L.p >= 0.3) & (L.p < 0.9)]
def pemp(row):
    tb = TAB[row.coin]; d = int(min(31, max(1, round(row.tau_h / 24)))); j = d - 1
    ok = tb["st"] + d * 86400 <= row["T"]
    col = (tb["V"] if row.down else tb["U"])[ok, j]; col = col[~np.isnan(col)]
    # x uses the exact tau; rescale to the bucket horizon so the normalisation matches
    x = row.x * np.sqrt(row.tau_h / (d * 24))
    return (col >= x).mean() if len(col) > 200 else np.nan
L["pemp"] = [pemp(r) for _, r in L.iterrows()]
L.to_pickle(f"{D}/legs_pemp.pkl")
L = L[L.pemp.notna()]
def ll(p, y): p = np.clip(p, .01, .99); return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())
print(f"rows {len(L)} | log-loss market {ll(L.p, L.yes):.4f} model {ll(L.pemp, L.yes):.4f} blend {ll(.5*L.p+.5*L.pemp, L.yes):.4f}")
for d, g in L.groupby("down"): print(f"  {'down' if d else 'up'}: p {g.p.mean():.3f} model {g.pemp.mean():.3f} touch {g.yes.mean():.3f}  LL mkt {ll(g.p,g.yes):.4f} model {ll(g.pemp,g.yes):.4f}")
L["v"] = np.minimum(.999, 1 - L.p + .01); L["cost"] = L.v + .01 * L.v * (1 - L.v); L["ret"] = (1 - L.yes) / L.cost - 1
L["wk"] = pd.to_datetime(L.end, unit="s").dt.strftime("%G-W%V"); L["yr"] = pd.to_datetime(L.end, unit="s").dt.year
rng = np.random.default_rng(0)
def ci(v):
    v = np.asarray(v); b = v[rng.integers(0, len(v), (10000, len(v)))].mean(1); return np.quantile(b, .05), np.quantile(b, .95)
print("\nNO legs, first qualifying slot per market (gate = p - P_emp - (cost - (1-p)))")
for gate in (0.03, 0.06, 0.10):
    q = L[(L.p - L.pemp) - (L.cost - (1 - L.p)) >= gate].sort_values("T").groupby("mid").first().reset_index()
    for lab, g in [("all", q), ("up", q[~q.down]), ("down", q[q.down]), ("weekly", q[q.period == "weekly"]), ("monthly", q[q.period == "monthly"])]:
        if len(g) < 5: continue
        w = g.groupby("wk").apply(lambda x: (1 - x.yes).sum() / x.cost.sum() - 1, include_groups=False); lo, hi = ci(w.values)
        print(f"  gate {gate:.2f} {lab:7s}: legs {len(g):4d} weeks {len(w):3d} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f} model {g.pemp.mean():.3f} | week-mean ret/$ {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] | by yr " + " ".join(f"{y}:{g[g.yr==y].ret.mean():+.2f}" for y in sorted(g.yr.unique())))
print("\nPairs: first slot where an up and a down leg of the same event both clear the gate (best gap each side)")
for gate in (0.03, 0.06):
    E = L[(L.p - L.pemp) - (L.cost - (1 - L.p)) >= gate]; out = []
    for ev, g in E.groupby("event"):
        for T in sorted(g["T"].unique()):
            h = g[g["T"] == T]; u = h[~h.down]; d = h[h.down]
            if len(u) and len(d):
                a = u.loc[(u.p - u.pemp).idxmax()]; b = d.loc[(d.p - d.pemp).idxmax()]
                out.append(dict(event=ev, wk=a.wk, yr=a.yr, ret=0.5 * (a.ret + b.ret), both=a.yes + b.yes)); break
    P = pd.DataFrame(out)
    if len(P) < 5: print(f"  gate {gate}: {len(P)} pairs"); continue
    w = P.groupby("wk").ret.mean(); lo, hi = ci(w.values)
    print(f"  gate {gate:.2f}: pairs {len(P)} weeks {len(w)} mean {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] worst week {w.min():+.3f} both-touched {np.mean(P.both==2):.3f} | by yr " + " ".join(f"{y}:{P[P.yr==y].ret.mean():+.2f}" for y in sorted(P.yr.unique())))

print("\n== AUDIT: decision at the print time (spot, RV, tau and model all at the moment of the print; no stale-print gap)")
KL = {}
for name, s in COIN.items():
    z = np.load(f"{D}/kllong_{s}.npz"); t = z["t"]; lc = np.log(z["c"])
    r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(t) > 300] = 0
    KL[name] = (t, z["c"], np.concatenate([[0], np.cumsum(r2)]))
L["pt"] = L["T"] - L.age_s
def at_print(r):
    t, c, cs = KL[r.coin]; i = np.searchsorted(t, r.pt) - 1
    S = c[i]; v = (cs[i + 1] - cs[max(0, i + 1 - 10080)]) / 10080; tau = r.tau_h + r.age_s / 3600
    return S, v, tau, abs(np.log(r.K / S)) / np.sqrt(v * tau * 60)
vals = [at_print(r) for _, r in L.iterrows()]
L["S2"], L["v2"], L["tau2"], L["x2"] = zip(*vals)
L["wrong"] = np.where(L.down, L.K > L.S2, L.K < L.S2)
def pemp2(row):
    tb = TAB[row.coin]; d = int(min(31, max(1, round(row.tau2 / 24)))); j = d - 1
    ok = tb["st"] + d * 86400 <= row.pt
    col = (tb["V"] if row.down else tb["U"])[ok, j]; col = col[~np.isnan(col)]
    x = row.x2 * np.sqrt(row.tau2 / (d * 24))
    return (col >= x).mean() if len(col) > 200 else np.nan
L["pemp2"] = [pemp2(r) for _, r in L.iterrows()]
L = L[~L.wrong & L.pemp2.notna()]
L.to_pickle(f"{D}/legs_pemp2.pkl")
print(f"rows {len(L)} | log-loss market {ll(L.p, L.yes):.4f} model {ll(L.pemp2, L.yes):.4f} blend {ll(.5*L.p+.5*L.pemp2, L.yes):.4f}")
for gate in (0.03, 0.06, 0.10):
    q = L[(L.p - L.pemp2) - (L.cost - (1 - L.p)) >= gate].sort_values("pt").groupby("mid").first().reset_index()
    for lab, g in [("all", q), ("up", q[~q.down]), ("down", q[q.down]), ("age<=15m", q[q.age_s <= 900]), ("age>15m", q[q.age_s > 900])]:
        if len(g) < 5: continue
        w = g.groupby("wk").apply(lambda x: (1 - x.yes).sum() / x.cost.sum() - 1, include_groups=False); lo, hi = ci(w.values)
        print(f"  gate {gate:.2f} {lab:8s}: legs {len(g):4d} weeks {len(w):3d} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f} model {g.pemp2.mean():.3f} | week-mean ret/$ {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] | per-leg by yr " + " ".join(f"{y}:{g[g.yr==y].ret.mean():+.2f}" for y in sorted(g.yr.unique())))
