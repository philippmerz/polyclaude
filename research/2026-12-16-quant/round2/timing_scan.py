"""Entry-timing scan: spec-v1 pair construction (band [.5,.7), shaded-fair gate 5c, best edge per side) formed at EVERY slot
(not just the first), pooled within event x tau-bucket, week-cluster CIs. Diagnostic for why the spec's first-slot pairs return
~+4% while the deep per-market average returned ~+31%. EXPLORATORY: 5 tau buckets x 2 periods are counted in the family."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
L = load(); E = L[(L.p >= 0.5) & (L.p < 0.7) & (L.edge >= 0.05)]
rows = []
for (ev, T), h in E.groupby(["event", "T"], sort=False):
    u = h[~h.down]; d = h[h.down]
    if len(u) and len(d):
        a, b = u.loc[u.edge.idxmax()], d.loc[d.edge.idxmax()]
        rows.append(dict(event=ev, wk=a.wk, period=a.period, coin=a.coin, half=a.half, T=T, tau_h=a.tau_h, age=max(a.age_s, b.age_s),
                         ret=0.5 * (a.pay / a.cost + b.pay / b.cost) - 1, both=a.yes + b.yes == 2, first=False))
A = pd.DataFrame(rows).sort_values(["event", "T"]); A["first"] = ~A.duplicated("event")
print("pair-slots", len(A), "events", A.event.nunique(), "first-slot pairs", A["first"].sum())
A["tb"] = pd.cut(A.tau_h, [0, 48, 96, 144, 200, 800])
def cl(df):  # equal weight per event within the bucket, then per week-cluster
    e = df.groupby(["wk", "event"]).ret.mean().groupby("wk").mean(); lo, hi = boot_ci(e.values)
    return e.mean(), lo, hi, len(e), df.event.nunique(), df.both.mean()
print("\nall pair-slots by entry tau bucket (hours to end); event-equal-weighted, week-cluster")
for per in ("weekly", "monthly", "all"):
    X = A if per == "all" else A[A.period == per]
    print(f" period={per}")
    for tb, g in X.groupby("tb", observed=True):
        m, lo, hi, nw, ne, bt = cl(g); print(f"   tau {str(tb):12s} pair-slots {len(g):5d} events {ne:4d} clusters {nw:3d} mean {m:+.3f} [{lo:+.3f},{hi:+.3f}] both-touch {bt:.3f}")
    m, lo, hi, nw, ne, bt = cl(X[X["first"]]); print(f"   first-slot (spec)  pairs {X['first'].sum():4d} clusters {nw:3d} mean {m:+.3f} [{lo:+.3f},{hi:+.3f}] both {bt:.3f}")
print("\nfirst-slot pairs: tau at entry (weekly)"); f = A[A["first"] & (A.period == "weekly")]; print(f.tau_h.describe().round(1).to_string())
A.to_pickle(D + "/r2_pairslots.pkl")
