"""Equity/commodity ladders (spec secondary arm) under the frozen v1 rule: second out-of-universe test. Touch state for equities is an
APPROXIMATION in this backtest (touched = any YES print >= 0.97 before T; exact RTH 1m history unavailable), so this is weaker than crypto."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
E_ = load("equity")
print("equity legs", len(E_), "markets", E_.mid.nunique(), "events", E_.event.nunique())
for per in ("weekly", "monthly", "all"):
    P = make_pairs(E_[(E_.period == per) | (per == "all")]); print(desc(P, f"equity {per}"))
P = make_pairs(E_); print(P.groupby("coin").ret.agg(["mean", "size"]).round(3).T.to_string())
for slip in (0.02, 0.03): print(desc(make_pairs(price(E_, slip)), f"equity all slip {slip}"))
print(desc(make_pairs(E_, max_age=3600), "equity all, print age <= 60 min"))
print("equity touch rate in-band (first slot):"); F = E_[(E_.p >= .5) & (E_.p < .7)].sort_values("T").groupby("mid").first(); print(f"  n {len(F)} p {F.p.mean():.3f} touch {F.yes.mean():.3f}")
