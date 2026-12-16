"""Emulate the 16 Dec 'deep' A'' construction (59 pairs, +30.6%) on the COMPLETE universe to isolate what drove it.
Deep construction (hedge_sim.py / quant touch_prints): per market, every in-band print (YES 0.50-0.70 here), >= 6h apart,
untouched, >= 3 such prints; market return = sum(pay-cost)/sum(cost) at (1-p)+1c+fee; pair = up market and down market of
the same event. Here: all up x down market combinations per event averaged (no best-of selection), event = cluster unit.
Then the only change between rows is the final-volume filter (a post-decision variable) and the >=3-prints requirement
(also decided with future prints within the week)."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
L = load()
band = L[(L.p >= 0.5) & (L.p < 0.7)].sort_values("T")
keep = np.zeros(len(band), bool); lastm = None; last = -1e18
for i, (m, t) in enumerate(zip(band.mid.values, band["T"].values)):   # band is sorted by T; need per-market order
    pass
band = band.sort_values(["mid", "T"]); keep = np.zeros(len(band), bool); lastm = None; last = -1e18
for i, (m, t) in enumerate(zip(band.mid.values, band["T"].values)):
    if m != lastm: last = -1e18; lastm = m
    if t - last >= 6 * 3600: keep[i] = True; last = t
M = band[keep]
agg = M.groupby("mid").agg(event=("event", "first"), wk=("wk", "first"), down=("down", "first"), n=("p", "size"), pay=("pay", "sum"), cost=("cost", "sum"),
                           vol=("vol", "first"), coin=("coin", "first"), half=("half", "first"))
agg["r"] = agg.pay / agg.cost - 1
def pairs(a):
    out = []
    for ev, g in a.groupby("event"):
        u = g[~g.down]; d = g[g.down]
        if len(u) and len(d): out.append(dict(event=ev, wk=g.wk.iloc[0], ret=0.5 * (u.r.mean() + d.r.mean()), half=g.half.iloc[0]))
    return pd.DataFrame(out)
def show(a, label):
    P = pairs(a)
    w = P.groupby("wk").ret.mean().values; lo, hi = boot_ci(w)
    print(f"{label:48s} markets {len(a):4d} pairs {len(P):3d} clusters {len(w):3d} mean {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] worst {w.min():+.3f}")
for need in (1, 3):
    A = agg[agg.n >= need]
    show(A, f"all volumes, >= {need} prints")
    for lo_v in (5000, 20000, 100000): show(A[A.vol >= lo_v], f"final vol >= {lo_v}, >= {need} prints")
    show(A[A.vol < 5000], f"final vol < 5000, >= {need} prints")
print("\nfinal-volume vs outcome (market level, first in-band slot): touch rate by final-volume tercile")
F = band.sort_values("T").groupby("mid").first(); F["vq"] = pd.qcut(F.vol, 3, labels=["low", "mid", "high"])
print(F.groupby(["down", "vq"], observed=True).agg(n=("yes", "size"), touch=("yes", "mean"), p=("p", "mean")).round(3).to_string())
print("\n--- debug: market-level means")
agg["pairable"] = agg.event.map(agg.groupby("event").down.agg(lambda s: s.nunique() == 2))
print("all markets mean r %+.3f | up %+.3f down %+.3f" % (agg.r.mean(), agg[~agg.down].r.mean(), agg[agg.down].r.mean()))
print("pairable markets mean r %+.3f (n %d) vs non-pairable %+.3f (n %d)" % (agg[agg.pairable].r.mean(), agg.pairable.sum(), agg[~agg.pairable].r.mean(), (~agg.pairable).sum()))
P = pairs(agg); print("pair mean %+.3f; mean over events of event-level up/down market means" % P.ret.mean())
print("\n--- debug2: event-level")
g = agg.groupby("event").agg(n=("r", "size"), nu=("down", lambda s: (~s).sum()), nd=("down", "sum"), mean_r=("r", "mean"), wk=("wk", "first"))
P = pairs(agg).set_index("event"); g["pair_ret"] = P.ret
print(g.groupby(pd.cut(g.n, [0, 1, 2, 4, 8, 100])).agg(events=("n", "size"), mean_mkt_r=("mean_r", "mean"), pair_ret=("pair_ret", "mean")).round(3).to_string())
print("market r by (down): mean/median/min/max"); print(agg.groupby("down").r.describe().round(3).to_string())
print("weeks: pair mean by cluster size"); w = P.groupby("wk").ret.agg(["mean", "size"]); print(w.groupby(pd.cut(w["size"], [0, 1, 2, 4, 100])).agg(clusters=("mean", "size"), mean=("mean", "mean")).round(3).to_string())
agg["yes"] = (agg.pay == 0).astype(int)
g2 = agg.groupby("event").agg(n=("r", "size"), touch=("yes", "mean"), wk=("wk", "first")); g2["nb"] = pd.cut(g2.n, [0, 1, 2, 4, 8, 100])
print("\n--- event-level: the number of markets that EVER enter the band (known only at week end) vs share of them touched")
print(g2.groupby("nb", observed=True).agg(events=("n", "size"), touch_share=("touch", "mean")).round(3).to_string())
print("=> equal-weighting events (or sides) by 1/n_ever puts the most weight on calm weeks (few strikes ever in band, few touched): the weight is a function of the future path.")
