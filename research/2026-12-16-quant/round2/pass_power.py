"""Probability that the forward paper test meets the v1 pass bar (>=12 clusters, mean >= +10%, week-bootstrap CI90 LB > 0, touch rate <= 0.95 x entry YES,
<= 1 week at -100%) if the true expectancy were X. Cluster returns are drawn from the empirical complete-universe distribution of spec-v1
week-cluster returns, shifted to a target mean (floor -100%). The touch-rate condition is approximated by the mean-return condition (not simulated).
Also: expected dollars at our size."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
P = make_pairs(load()); w = week_ret(P).values; print("empirical cluster returns: n %d mean %+.3f sd %.3f; share -100%%: %.3f" % (len(w), w.mean(), w.std(ddof=1), (w <= -0.999).mean()))
rng = np.random.default_rng(5)
def passes(r):
    if len(r) < 12 or (r <= -0.999).sum() > 1: return False
    b = r[rng.integers(0, len(r), (2000, len(r)))].mean(1); return r.mean() >= 0.10 and np.quantile(b, 0.05) > 0
for mu in (0.0, 0.036, 0.10, 0.20, 0.306):
    row = []
    for n in (12, 26, 52):
        ok = 0; R = 300
        for _ in range(R):
            x = rng.choice(w, n); x = np.maximum(-1.0, x - x.mean() * 0 + (mu - w.mean()))   # shift empirical dist so that its mean is mu
            ok += passes(x)
        row.append(ok / R)
    print(f"true mean {mu:+.3f}: P(pass bar) at 12/26/52 clusters = {row[0]:.2f} / {row[1]:.2f} / {row[2]:.2f}")
print("\nexpected $/yr at our size: pairs per week %.2f (all-slot history), 5%% cap $6.25 of pairs per week -> at +3.6%%: $%.0f/yr; at +10%%: $%.0f/yr; at +30.6%%: $%.0f/yr" % (len(P) / 75, 6.25 * 52 * 0.036, 6.25 * 52 * .10, 6.25 * 52 * .306))
