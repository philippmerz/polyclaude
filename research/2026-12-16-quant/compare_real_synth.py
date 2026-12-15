"""Real Polymarket weekly crypto legs vs the synthetic reflection-at-RV7 model, same weeks and tau buckets.
If PM ~= reflection(x / r) the realised-touch gap should match. Also: sensitivity of the synthetic pair edge to r."""
import numpy as np, pandas as pd, os
from scipy.stats import norm
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
L = pd.read_pickle(f"{D}/legs.pkl")
L = L[(L.kind == "crypto") & (L.period == "weekly") & (L.K > 0) & np.isfinite(L.x) & (L.x > 0)].copy()
L = L[(L.p >= 0.5) & (L.p < 0.7)]
L["taub"] = pd.cut(L.tau_h, [0, 48, 96, 144, 200])
L["refl"] = 2 * (1 - norm.cdf(L.x / 0.98))
L["yr"] = pd.to_datetime(L.end, unit="s").dt.year
print("Real PM weekly crypto legs, p in [0.5,0.7): mean p, synthetic model price, realised touch")
print(L.groupby(["down", "taub"], observed=True).agg(n=("yes", "size"), markets=("mid", "nunique"), p=("p", "mean"), model=("refl", "mean"), touch=("yes", "mean")).round(3).to_string())
print(L.groupby(["yr", "down"]).agg(n=("yes", "size"), p=("p", "mean"), model=("refl", "mean"), touch=("yes", "mean")).round(3).to_string())
# implied ratio distribution, weekly only
xi = norm.ppf(1 - L.p / 2); r = L.x / xi
print("sigma_imp/sigma_rv7 weekly: quantiles", np.round(np.quantile(r, [.1, .25, .5, .75, .9]), 3), "by year", L.assign(r=r).groupby("yr").r.median().round(3).to_dict())
