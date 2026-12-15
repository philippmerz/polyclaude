"""Touch-ladder / strangle analysis on data/legs.pkl (built by build_legs.py, no final-volume filter).
Fill model: NO at (1 - p_lastprint) + 0.01 slippage, fee = rate * v * (1 - v). Clustered by ISO week of event end.
Prints: (1) calibration by band; (2) the pre-registered spec rule (shaded fair, 5c gate, first slot with both sides);
(3) a variant grid with the count of variants and Holm-adjusted p-values; (4) splits by period/coin/year/direction."""
import numpy as np, pandas as pd, datetime as dt, sys, os, itertools
from scipy.stats import norm
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
L = pd.read_pickle(f"{D}/legs.pkl")
L = L[(L.K > 0) & ~L.event.str.contains("may-1-june-7")].copy()
L["wk"] = pd.to_datetime(L.end, unit="s").dt.strftime("%G-W%V")
L["yr"] = pd.to_datetime(L.end, unit="s").dt.strftime("%Y-%m").str[:7]
L["half"] = np.where(L.end < pd.Timestamp("2026-06-01", tz="UTC").timestamp(), "H<2026-06", "H>=2026-06")
L["v"] = np.minimum(0.999, (1 - L.p) + 0.01)
L["cost"] = L.v + L.fee_rate * L.v * (1 - L.v)
L["pay"] = 1 - L.yes
L["ret"] = L.pay / L.cost - 1
def shaded(p): return 0.5 * p + 0.5 * np.where(p < 0.6, 0.70, np.where(p < 0.7, 0.77, np.where(p < 0.8, 0.845, 0.925))) * p
L["edge"] = (1 - shaded(L.p)) - L.cost
rng = np.random.default_rng(0)
def boot(vals, n=10000):
    v = np.asarray(vals); 
    if len(v) < 2: return (np.nan, np.nan)
    b = v[rng.integers(0, len(v), (n, len(v)))].mean(1); return np.quantile(b, .05), np.quantile(b, .95)
def pval(vals, n=20000):   # one-sided bootstrap p for mean <= 0 (centred)
    v = np.asarray(vals); c = v - v.mean(); b = c[rng.integers(0, len(v), (n, len(v)))].mean(1)
    return float((b >= v.mean()).mean())
def summarize(pairs, label):
    if len(pairs) == 0: print(f"{label}: no pairs"); return None
    g = pairs.groupby("wk").agg(pay=("pay", "sum"), cost=("cost", "sum"), n=("pay", "size"))
    R = (g.pay / g.cost - 1).values
    lo, hi = boot(R)
    print(f"{label}: pairs {len(pairs)//2 if 'leg' in pairs else len(pairs)} clusters {len(R)} mean {R.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] "
          f"worst {R.min():+.3f} share>0 {(R>0).mean():.2f} n(-100%) {(R<=-0.999).sum()}")
    return R
# ---------- (1) calibration: first in-band observation per market (one row per market) ----------
print("== (1) calibration, one row per market (first slot with p in band), realised touch vs price")
for kind in ("crypto", "equity"):
    X = L[L.kind == kind].sort_values("T").groupby("mid").first().reset_index()
    X["band"] = pd.cut(X.p, [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    t = X.groupby("band", observed=True).agg(n=("yes", "size"), price=("p", "mean"), touch=("yes", "mean"))
    t["ratio"] = t.touch / t.price
    print(kind); print(t.round(3).to_string())
# ---------- pair construction ----------
def make_pairs(df, lo=0.5, hi=0.7, gate=0.05, pick="edge", when="first", per="event"):
    E = df[(df.p >= lo) & (df.p < hi) & (df.edge >= gate) & (df.cost * 0 == 0)]
    out = []
    for ev, g in E.groupby("event"):
        slots = sorted(g["T"].unique())
        if when == "early": slots = [s for s in slots if g[g["T"] == s].tau_h.iloc[0] >= 96]
        if when == "late": slots = [s for s in slots if g[g["T"] == s].tau_h.iloc[0] < 96]
        for s in slots:
            h = g[g["T"] == s]; u = h[~h.down]; d = h[h.down]
            if len(u) and len(d):
                if pick == "edge": a, b = u.loc[u.edge.idxmax()], d.loc[d.edge.idxmax()]
                else: a, b = u.loc[(u.p - 0.6).abs().idxmin()], d.loc[(d.p - 0.6).abs().idxmin()]
                for x, side in ((a, "up"), (b, "down")):
                    r = x.copy(); r["leg"] = side; r["pair_T"] = s
                    # equal $ per side: normalise to $1 per leg
                    r["pay"] = x.pay / x.cost; r["cost"] = 1.0
                    out.append(r)
                break
    return pd.DataFrame(out)
print()
print("== (2) pre-registered spec rule (band [.5,.7), shaded fair, gate 5c, first slot with both sides, best edge)")
res = {}
for kind in ("crypto", "equity"):
    for period in ("weekly", "monthly", "all"):
        df = L[(L.kind == kind) & ((L.period == period) | (period == "all"))]
        P = make_pairs(df)
        res[(kind, period)] = P
        summarize(P, f"  {kind:6s} {period:7s}")
P = res[("crypto", "all")]
if len(P):
    for half in ("H<2026-06", "H>=2026-06"): summarize(P[P.half == half], f"  crypto all {half}")
    for c in sorted(P.coin.unique()): summarize(P[P.coin == c], f"  crypto all {c}")
    print("  legs: touch rate %.3f vs mean entry p %.3f; up legs touch %.3f (p %.3f), down legs touch %.3f (p %.3f)" % (
        P.yes.mean(), P.p.mean(), P[P.leg=="up"].yes.mean(), P[P.leg=="up"].p.mean(), P[P.leg=="down"].yes.mean(), P[P.leg=="down"].p.mean()))
    both = P.groupby("event").yes.sum(); print("  pairs with both legs touched: %d of %d (%.1f%%)" % ((both == 2).sum(), len(both), 100 * (both == 2).mean()))
P.to_pickle(f"{D}/spec_pairs_crypto.pkl"); res[("equity", "all")].to_pickle(f"{D}/spec_pairs_equity.pkl")
print()
print("== (3) variant grid (crypto, all periods) and multiple-testing accounting")
grid = list(itertools.product([(0.4, 0.6), (0.5, 0.7), (0.6, 0.8), (0.5, 0.9)], [0.0, 0.05], ["edge", "mid"], ["first", "early", "late"]))
rows = []
Lc = L[L.kind == "crypto"]
for (lo, hi), gate, pick, when in grid:
    Pv = make_pairs(Lc, lo, hi, gate, pick, when)
    if len(Pv) == 0: continue
    g = Pv.groupby("wk").agg(pay=("pay", "sum"), cost=("cost", "sum")); R = (g.pay / g.cost - 1).values
    rows.append(dict(band=f"[{lo},{hi})", gate=gate, pick=pick, when=when, pairs=len(Pv)//2, clusters=len(R), mean=R.mean(), lo90=boot(R)[0], worst=R.min(), p=pval(R)))
V = pd.DataFrame(rows).sort_values("p")
m = len(V); V["holm"] = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * V.p.values))
print(f"variants tested: {m}"); print(V.round(3).to_string(index=False))

print()
print("== (4) all-slot single legs (one per market per 6h, like the earlier print study), crypto, by tau bucket and band")
Lc = L[(L.kind == "crypto")].copy()
Lc = Lc[(Lc["T"] // 3600) % 6 == 0]
Lc["taub"] = pd.cut(Lc.tau_h, [0, 24, 72, 120, 800])
for band in [(0.5, 0.7), (0.7, 0.9)]:
    X = Lc[(Lc.p >= band[0]) & (Lc.p < band[1])]
    for tb, g in X.groupby("taub", observed=True):
        w = g.groupby("wk").agg(pay=("pay", "sum"), cost=("cost", "sum")); R = (w.pay / w.cost - 1).values
        lo, hi = boot(R)
        print(f"  band {band} tau {str(tb):12s} legs {len(g):5d} markets {g.mid.nunique():4d} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f}  ret/$ week-mean {R.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}]")
    for d, g in X.groupby("down"):
        w = g.groupby("wk").agg(pay=("pay", "sum"), cost=("cost", "sum")); R = (w.pay / w.cost - 1).values
        print(f"  band {band} {'down' if d else 'up  '} legs {len(g)} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f} week-mean {R.mean():+.3f} CI90 {tuple(round(x,3) for x in boot(R))}")
print()
print("== (5) decomposition, crypto in-band legs: implied sigma (reflection) vs trailing and realised sigma")
X = Lc[(Lc.p >= 0.5) & (Lc.p < 0.7) & np.isfinite(Lc.x) & (Lc.x > 0)].copy()
X["x_imp"] = norm.ppf(1 - X.p / 2)
X["ratio_imp_rv7"] = X.x / X.x_imp     # sigma_imp / sigma_rv7
print("  sigma_imp / sigma_rv7 median %.3f mean %.3f (n=%d)" % (X.ratio_imp_rv7.median(), X.ratio_imp_rv7.mean(), len(X)))
X["refl_rv7"] = 2 * (1 - norm.cdf(X.x))
print("  mean p %.3f | reflection at trailing RV %.3f | realised touch %.3f" % (X.p.mean(), X.refl_rv7.mean(), X.yes.mean()))
for d, g in X.groupby("down"):
    print("   %s: p %.3f refl@rv7 %.3f touch %.3f n %d" % ("down" if d else "up", g.p.mean(), g.refl_rv7.mean(), g.yes.mean(), len(g)))
print()
print("== (6) implied/trailing sigma by direction and tau (crypto, p in [0.3,0.9))")
X = L[(L.kind == "crypto") & (L.p >= 0.3) & (L.p < 0.9) & np.isfinite(L.x) & (L.x > 0)].copy()
X["x_imp"] = norm.ppf(1 - X.p / 2); X["r"] = X.x / X.x_imp
X["taub"] = pd.cut(X.tau_h, [0, 24, 72, 120, 800])
print(X.groupby(["down", "taub"], observed=True).r.agg(["median", "mean", "size"]).round(3).to_string())
