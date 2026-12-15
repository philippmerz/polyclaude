"""Why do touch ladders overprice moderate excursions? Binance-only path statistics (no Polymarket data).
1) Variance ratio VR(h) = Var(h-min return) / (h * Var(1-min return)) by coin and year.
2) Barrier curve: empirical P(running max/min over H reaches x * sigma * sqrt(H)) vs the driftless Gaussian
   reflection 2*(1-Phi(x)), with sigma measured three ways (trailing 7d RV from 1m, 5m, 60m returns), H in {24,72,168}h.
   Starts on a 3h grid. Uses 1m highs/lows (the resolution source)."""
import numpy as np, os, sys
from scipy.stats import norm
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SYMS = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
XS = np.array([0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0])
def load(s):
    z = np.load(f"{D}/kl_{s}.npz"); t = z["t"]
    # put on a complete 1m grid (forward-fill gaps)
    g = np.arange(t[0], t[-1] + 60, 60); i = np.searchsorted(t, g, side="right") - 1
    c = z["c"][i]; h = np.where(t[i] == g, z["h"][i], c); l = np.where(t[i] == g, z["l"][i], c)
    return g, np.log(h), np.log(l), np.log(c)
out = []
for s in SYMS:
    g, lh, ll, lc = load(s)
    r1 = np.diff(lc)
    yrs = (g[1:] - g[0]) / (365.25 * 86400)
    print(f"== {s} minutes {len(g)}")
    for h in (5, 15, 60, 240, 1440):
        rh = lc[h::h] - lc[:-h:h]
        print(f"  VR({h}m) = {np.var(rh) / (h * np.var(r1)):.3f}")
    # trailing 7d variance per minute from 1m, 5m, 60m returns
    W = 7 * 1440
    def trail_var(step):
        rr = np.zeros(len(lc)); rr[step:] = (lc[step:] - lc[:-step]) ** 2 / step
        # use only non-overlapping-ish: average over window of squared step-returns (overlapping, unbiased for var/step)
        cs = np.concatenate([[0], np.cumsum(rr)]); v = np.full(len(lc), np.nan)
        v[W:] = (cs[W:-1] - cs[:-W - 1]) / W if False else (cs[W:len(lc)] - cs[0:len(lc) - W]) / W
        return v
    V = {k: trail_var(k) for k in (1, 5, 60)}
    starts = np.arange(W + 1, len(lc) - 168 * 60, 180)
    for H in (24, 72, 168):
        n = H * 60
        # running max of highs over (s, s+n]
        mx = np.array([lh[s + 1:s + 1 + n].max() - lc[s] for s in starts])
        mn = np.array([lc[s] - ll[s + 1:s + 1 + n].min() for s in starts])
        for k, v in V.items():
            sd = np.sqrt(v[starts] * n)
            ok = np.isfinite(sd) & (sd > 0)
            up = (mx[ok][:, None] >= XS[None, :] * sd[ok][:, None]).mean(0)
            dn = (mn[ok][:, None] >= XS[None, :] * sd[ok][:, None]).mean(0)
            refl = 2 * (1 - norm.cdf(XS))
            out.append((s, H, k, up, dn, refl))
            print(f"  H={H:3d}h sigma from {k:2d}m: x=" + " ".join(f"{x:.2f}" for x in XS))
            print(f"      reflection          " + " ".join(f"{p:.3f}" for p in refl))
            print(f"      empirical up        " + " ".join(f"{p:.3f}" for p in up))
            print(f"      empirical down      " + " ".join(f"{p:.3f}" for p in dn))
    sys.stdout.flush()
