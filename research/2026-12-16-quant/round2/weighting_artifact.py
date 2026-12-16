"""Why does the deep-style per-market aggregate give +34% while any causally implementable entry rule gives ~+4-11%?
Hypothesis: market-level return = pay / mean(cost) averaged over ALL in-band slots of that market (>=6h apart). Weighting
each slot by 1/n_m, where n_m = number of in-band untouched slots the market ever has, uses the future path (markets that
resolve NO drift out of the band sooner, so n_m is correlated with the outcome). Compare implementable estimators on the
same in-band, untouched, 6h-thinned slots (crypto, p in [0.5,0.7), slip 1c, fee 0.01):
  A  slot-weighted (take every in-band slot; causal)           B  first in-band slot per market (causal)
  C  market-weighted mean over slots (deep construction; needs n_m, i.e. the future)
  D  C but weights 1/n_m randomised away: correlation of n_m with outcome."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
L = load(); band = L[(L.p >= 0.5) & (L.p < 0.7)].sort_values(["mid", "T"])
keep = np.zeros(len(band), bool); lastm = None; last = -1e18
for i, (m, t) in enumerate(zip(band.mid.values, band["T"].values)):
    if m != lastm: last = -1e18; lastm = m
    if t - last >= 6 * 3600: keep[i] = True; last = t
M = band[keep].copy(); M["ret"] = M.pay / M.cost - 1
M["n_m"] = M.groupby("mid").mid.transform("size")
M["first"] = ~M.duplicated("mid")
def wk_mean(df, w=None):
    if w is None: g = df.groupby("wk").apply(lambda x: x.pay.sum() / x.cost.sum() - 1, include_groups=False)
    else:
        g = df.groupby("wk").apply(lambda x: np.average(x.pay / x.cost - 1, weights=x[w]), include_groups=False)
    lo, hi = boot_ci(g.values); return g.mean(), lo, hi, len(g)
print("single-leg NO returns, crypto in-band untouched 6h-thinned slots; week-cluster mean CI90")
for lab, df, w in (("A slot-weighted (all slots)", M, None), ("B first in-band slot per market", M[M["first"]], None)):
    m, lo, hi, n = wk_mean(df, w); print(f"  {lab:40s} legs {len(df):5d} markets {df.mid.nunique():4d} clusters {n} mean {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
M["w"] = 1.0 / M.n_m
m, lo, hi, n = wk_mean(M, "w"); print(f"  {'C market-weighted (weights 1/n_m, future)':40s} legs {len(M):5d} markets {M.mid.nunique():4d} clusters {n} mean {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
mk = M.groupby("mid").agg(n=("n_m", "first"), yes=("yes", "first"), down=("down", "first"))
print("\nn_m (number of in-band 6h slots a market ever has) vs outcome:")
print(mk.groupby(["down", "yes"]).n.agg(["mean", "median", "size"]).round(2).to_string())
print("  (yes=1: touched; yes=0: NO wins)")
print("\ncorr(n_m, NO wins) = %.3f" % np.corrcoef(mk.n, 1 - mk.yes)[0, 1])
