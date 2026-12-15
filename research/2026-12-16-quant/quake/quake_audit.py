"""Adversarial audit of quake_model.py's M6.5 positive result (reads data/quake_rows.pkl).
1) Stale-print artefact: drop rows whose last print predates the latest USGS publication of a near-threshold quake.
2) Slippage 2c vs 4c. 3) One position per (event, bracket, side): first qualifying slot only. 4) Breakdown by side/bracket."""
import numpy as np, pandas as pd, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = pd.read_pickle(f"{D}/quake_rows.pkl")
rng = np.random.default_rng(0)
def run(g, gate, slip, first_only, label):
    tr = []
    for _, r in g.sort_values("T").iterrows():
        vy = min(0.99, r.p + slip); vn = min(0.99, 1 - r.p + slip)
        cy = vy + 0.01 * vy * (1 - vy); cn = vn + 0.01 * vn * (1 - vn)
        if r.fair - cy >= gate: tr.append((r.event, r.lo, "YES", r.yes / cy - 1, r.p))
        elif (1 - r.fair) - cn >= gate: tr.append((r.event, r.lo, "NO", (1 - r.yes) / cn - 1, r.p))
    T = pd.DataFrame(tr, columns=["event", "lo", "side", "ret", "p"])
    if first_only and len(T): T = T.groupby(["event", "lo", "side"]).first().reset_index()
    if not len(T): print(f"  {label}: none"); return T
    ev = T.groupby("event").ret.mean().values; b = ev[rng.integers(0, len(ev), (10000, len(ev)))].mean(1)
    print(f"  {label}: trades {len(T)} events {len(ev)} per-trade {T.ret.mean():+.3f} event-mean {ev.mean():+.3f} CI90 [{np.quantile(b,.05):+.3f},{np.quantile(b,.95):+.3f}]")
    return T
for thr in (6.5, 5.5):
    g = R[R.thr == thr]
    fresh = g[g.print_t >= g.lastpub]
    print(f"M{thr}: rows {len(g)}, rows with print after latest publication {len(fresh)}")
    for gate in (0.08, 0.12):
        run(g, gate, 0.02, False, f"all rows      gate {gate} slip .02")
        run(fresh, gate, 0.02, False, f"fresh prints  gate {gate} slip .02")
        run(fresh, gate, 0.04, False, f"fresh prints  gate {gate} slip .04")
        T = run(fresh, gate, 0.04, True, f"fresh, first-per-position gate {gate} slip .04")
        if len(T):
            print("    by side:", T.groupby("side").ret.agg(["size", "mean"]).round(3).to_dict())
