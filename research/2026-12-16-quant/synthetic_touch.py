"""Long-history test of touch-ladder NO legs using a validated pricing model instead of Polymarket prints.
Polymarket prices weekly crypto touch strikes like a driftless Gaussian reflection at trailing 7-day realised vol
(analyze_strangle.py section 5/6: sigma_imp / sigma_rv7 median 0.97-0.99 for tau > 72h). So a synthetic market price
p = 2*(1 - Phi(x / r)), r = 0.98, x = |ln K/S| / (sigma_rv7 sqrt(tau)), lets us test 2018-2026 (bull, bear, chop),
not just the 2025-26 Polymarket sample. Entries: Monday 05:00 UTC (tau 168h) and Wednesday 05:00 UTC (tau 120h);
strikes placed so p = 0.55 and 0.65, up and down. NO cost = (1-p) + 0.01 + 0.01*v*(1-v). Outcome from 1m highs/lows.
Week-clustered bootstrap."""
import numpy as np, pandas as pd, os, sys, datetime as dt
from scipy.stats import norm
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
r_ratio = 0.98
rng = np.random.default_rng(0)
rows = []
for s in sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]:
    fp = f"{D}/kllong_{s}.npz"
    if not os.path.exists(fp): continue
    z = np.load(fp); t = z["t"]; h = z["h"]; l = z["l"]; c = z["c"]
    lc = np.log(c); r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2
    # guard gaps: zero out returns across gaps > 5 min
    gap = np.zeros(len(t), bool); gap[1:] = np.diff(t) > 300; r2[gap] = 0
    cs = np.concatenate([[0], np.cumsum(r2)])
    first = dt.datetime.fromtimestamp(t[0], dt.timezone.utc)
    mon = first + dt.timedelta(days=(7 - first.weekday()) % 7 + 14)
    mon = mon.replace(hour=5, minute=0, second=0, microsecond=0)
    while mon.timestamp() + 7 * 86400 < t[-1]:
        end = mon.timestamp() + 7 * 86400
        for off_h in (0, 48):
            T = mon.timestamp() + off_h * 3600; tau = end - T
            i = np.searchsorted(t, T) - 1; j = np.searchsorted(t, end)
            if i < 10080 or t[i] < T - 600: continue
            v = (cs[i + 1] - cs[i + 1 - 10080]) / 10080          # per-minute variance, trailing 7d
            S = c[i]; sd = np.sqrt(v * tau / 60)
            hmax = h[i + 1:j].max(); lmin = l[i + 1:j].min()
            for p in (0.55, 0.65):
                x = r_ratio * norm.ppf(1 - p / 2)
                for down in (False, True):
                    K = S * np.exp(-x * sd) if down else S * np.exp(x * sd)
                    yes = int(lmin <= K) if down else int(hmax >= K)
                    vno = (1 - p) + 0.01; cost = vno + 0.01 * vno * (1 - vno)
                    rows.append(dict(coin=s[:-4], wk=mon.strftime("%Y-%m-%d"), yr=mon.year, entry="mon" if off_h == 0 else "wed", p=p, down=down, yes=yes, ret=(1 - yes) / cost - 1))
        mon += dt.timedelta(days=7)
Rr = pd.DataFrame(rows); Rr.to_pickle(f"{D}/synthetic_touch.pkl")
def ci(vals):
    v = np.asarray(vals); b = v[rng.integers(0, len(v), (5000, len(v)))].mean(1); return np.quantile(b, .05), np.quantile(b, .95)
print("weeks", Rr.wk.nunique(), "coins", Rr.coin.unique().tolist())
for (entry, p), g in Rr.groupby(["entry", "p"]):
    print(f"\n== entry {entry}, synthetic price p={p}")
    for down in (False, True):
        x = g[g.down == down]; w = x.groupby("wk").ret.mean()
        lo, hi = ci(w.values)
        print(f"  {'DOWN' if down else 'UP  '} NO: touch {x.yes.mean():.3f} vs p {p} | mean ret/$ {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] | by year " +
              " ".join(f"{y}:{x[x.yr==y].ret.mean():+.2f}" for y in sorted(x.yr.unique())))
    # pairs: same coin, same week, up+down, equal $
    pr = g.groupby(["coin", "wk"]).agg(ret=("ret", "mean"), both=("yes", "sum"), yr=("yr", "first")).reset_index()
    w = pr.groupby("wk").ret.mean(); lo, hi = ci(w.values)
    print(f"  PAIR: mean ret/$ {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] both-touched {np.mean(pr.both==2):.3f} | by year " +
          " ".join(f"{y}:{pr[pr.yr==y].ret.mean():+.2f}" for y in sorted(pr.yr.unique())))
