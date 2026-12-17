"""Calendar-time portfolio evaluation of every signal x hold x size bucket, with cost sensitivity,
delisting/missing-data bounds, IWM-beta-adjusted alpha, month-block bootstrap CI90, Newey-West t, Holm correction."""
import pandas as pd, numpy as np, pathlib, json, sys
from statsmodels.stats.multitest import multipletests
import statsmodels.api as sm_
D = pathlib.Path(__file__).resolve().parent.parent / "data"; R = D.parent / "results"
ev = pd.read_parquet(D / "ev_feat.parquet"); P = np.load(D / "paths.npy")
# Only symbols whose download was ATTEMPTED (priced or confirmed missing) enter the sample. The download runs alphabetically,
# so a partial run is an alphabetical subsample of tickers: unrelated to returns, hence unbiased for both return and missing-rate estimates.
att = set((D / "px_missing.txt").read_text().split())
for f in (D / "px").glob("*.parquet"): att |= set(pd.read_parquet(f, columns=["sym"]).sym.unique())
ev["att"] = ev.sym.isin(att)
print("attempted symbols", len(att), "events in attempted sample", int(ev.att.sum()), flush=True)
px = pd.concat([pd.read_parquet(f) for f in sorted((D / "px").glob("*.parquet"))[:3]])
iwm = px[px.sym == "IWM"].set_index("date").adj.sort_index(); irx = px[px.sym == "^IRX"].set_index("date").Close.sort_index()
cal = iwm.index[(iwm.index >= "2013-01-01")]
mret = iwm.pct_change().reindex(cal).fillna(0).values
rf = (irx.reindex(cal).ffill().bfill() / 100 / 252).values
cidx = {d: i for i, d in enumerate(cal)}
idx = pd.read_parquet(D / "idx.parquet")
dereg_all = idx[idx.form.isin(["15-12B","15-12G","15-15D","25-NSE","25"])][["cik","date"]]
mna_all = idx[idx.form.isin(["DEFM14A","PREM14A","SC TO-T","SC 14D9","SC 13E3"])][["cik","date"]]
lastfile = idx[idx.form.isin(["10-Q","10-K"])].groupby("cik").date.max()
# --- signal selections ---
ev["mcap_est"] = ev.mcap
# for missing f4 events estimate size from insider trade price x shares
sh_missing = ev.mcap.isna() & ev.ref_px.notna()
# PEAD trailing threshold (90th pct of SUE over previous 4 calendar quarters, all filers, priced or not)
pe = ev.fam == "pead"
q = ev.edate.dt.to_period("Q")
thr = {}
for qq in sorted(q[pe].unique()):
    w = ev.loc[pe & (q < qq) & (q >= qq - 4), "x1"]
    thr[qq] = np.nanpercentile(w, 90) if len(w) > 1000 else np.nan
ev["pead_top"] = pe & (ev.x1 >= q.map(thr))
SIGS = {"f4_cluster2": ev.att & (ev.fam == "f4_cluster2"), "f4_cluster3": ev.att & (ev.fam == "f4_cluster3"), "f4_ceocfo": ev.att & (ev.fam == "f4_ceocfo"),
        "pead_top10": ev.att & ev.pead_top, "13d": ev.att & (ev.fam == "13d")}
SIZES = {"micro": (20e6, 300e6), "small": (300e6, 2e9)}
HOLDS = [5, 20, 60]
DG = {c: np.sort(g.date.values) for c, g in dereg_all.groupby("cik")}
MG = {c: np.sort(g.date.values) for c, g in mna_all.groupby("cik")}
def dereg_within(cik, d0, days):
    x = DG.get(cik)
    if x is None: return None
    d0 = np.datetime64(d0); w = x[(x >= d0) & (x <= d0 + np.timedelta64(days, "D"))]
    if len(w) == 0: return None
    m = MG.get(cik)
    acq = m is not None and ((m <= w[0]) & (m >= w[0] - np.timedelta64(540, "D"))).any()
    return "acq" if acq else "other"
def portfolio(sel_idx, hold, cost, delist_ret=0.0, inject=None):
    """sel_idx: event row indices with paths. inject: list of (entry_cal_index, abnormal_total) synthetic positions."""
    T = len(cal); s = np.zeros(T); n = np.zeros(T)
    for i in sel_idx:
        e0 = cidx.get(ev.entry.iat[i]);
        if e0 is None: continue
        p = P[i, :hold].astype(float); L = int(np.sum(~np.isnan(p))); p = p[:L]
        if L == 0: continue
        p = p.copy(); p[0] -= cost / 2; p[-1] -= cost / 2
        if L < hold and not np.isnan(ev.delist_day.iat[i]): p[-1] += delist_ret[i] if isinstance(delist_ret, dict) else delist_ret
        k = min(L, T - e0); s[e0:e0 + k] += p[:k]; n[e0:e0 + k] += 1
    if inject:
        for e0, ab in inject:
            k = min(hold, T - e0); d = (1 + ab) ** (1 / hold) - 1
            seg = mret[e0:e0 + k] + d; seg = seg.copy(); seg[0] -= cost / 2; seg[-1] -= cost / 2
            s[e0:e0 + k] += seg; n[e0:e0 + k] += 1
    port = np.where(n > 0, s / np.maximum(n, 1), rf)
    return port, n
def stats(port, n, boot=1000, seed=0):
    ex = port - rf; mx = mret - rf
    X = sm_.add_constant(mx); m = sm_.OLS(ex, X).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
    a, b = m.params; t = m.tvalues[0]
    months = pd.PeriodIndex(cal, freq="M"); um = months.unique(); groups = [np.where(months == u)[0] for u in um]
    rng = np.random.default_rng(seed); bs = []; bm = []
    for _ in range(boot):
        ii = np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
        y = ex[ii]; xx = mx[ii]; bb = np.cov(xx, y)[0, 1] / np.var(xx, ddof=1); bs.append((y.mean() - bb * xx.mean()) * 252); bm.append(y.mean() * 252)
    bs = np.array(bs); bm = np.array(bm)
    return dict(alpha_ann=a * 252, beta=b, nw_t=t, p_nw=1 - __import__("scipy").stats.norm.cdf(t), ci90_lo=np.percentile(bs, 5), ci90_hi=np.percentile(bs, 95),
                p_boot=(bs <= 0).mean(), exret_ann=ex.mean() * 252, exret_lo=np.percentile(bm, 5), exret_hi=np.percentile(bm, 95),
                days_invested=(n > 0).mean(), avg_pos=n[n > 0].mean() if (n > 0).any() else 0)
rows = []; diag = []
COSTS = [0.0, 0.005, 0.01, 0.02]
for sg, smask in SIGS.items():
    for sz, (lo, hi) in SIZES.items():
        base = smask & (ev.mcap >= lo) & (ev.mcap < hi) & (ev.raw_px >= 1) & (ev.dv20 >= 25e3) & ev.entry.notna()
        sel = np.where(base)[0]
        # missing events (no price path) attributable to this bucket
        miss = smask & ev.entry.isna()
        if sg.startswith("f4"):
            msize = ev.ref_px * ev.x2 * 0  # placeholder (not used)
        nm_total = int(miss.sum()); n_tot = int(smask.sum())
        for hold in HOLDS:
            # per-event net CAR (vs IWM) for diagnostics
            cars = []
            for i in sel:
                e0 = cidx.get(ev.entry.iat[i]);
                if e0 is None: continue
                p = P[i, :hold]; p = p[~np.isnan(p)]
                cars.append(np.prod(1 + p) - np.prod(1 + mret[e0:e0 + len(p)]))
            cars = np.array(cars)
            for c in COSTS:
                port, n = portfolio(sel, hold, c)
                st = stats(port, n, boot=400 if c not in (0.0, 0.01) else 1000)
                rows.append(dict(sig=sg, size=sz, hold=hold, cost_rt=c, scen="observed", n_ev=len(sel), car_mean=cars.mean() - c if len(cars) else np.nan,
                                 car_med=np.median(cars) - c if len(cars) else np.nan, hit=(cars - c > 0).mean() if len(cars) else np.nan,
                                 cs_med=np.nanmedian(ev.cs.values[sel]), dv20_med=np.nanmedian(ev.dv20.values[sel]), **st))
            # delisting / missing bounds at 1% cost
            dl = {}
            for i in sel:
                if not np.isnan(ev.delist_day.iat[i]) and ev.delist_day.iat[i] < hold:
                    k = dereg_within(ev.cik.iat[i], ev.edate.iat[i], 120)
                    dl[i] = 0.0 if k == "acq" else -0.30
            port, n = portfolio(sel, hold, 0.01, delist_ret=dl)
            rows.append(dict(sig=sg, size=sz, hold=hold, cost_rt=0.01, scen="shumway_delist", n_ev=len(sel), **stats(port, n, boot=400)))
            # inject missing events: frac of missing attributable ~ share of priced events in this size bucket among priced events of signal
            priced = smask & ev.entry.notna(); share = base.sum() / max(priced.sum(), 1)
            if sg.startswith("f4"):  # size of missing insider events known from insider trade price x shares outstanding
                mi = np.where(miss & (ev.mcap_ref >= lo) & (ev.mcap_ref < hi) & (ev.ref_px >= 1))[0]
            else:  # size unknown: allocate missing events at 1.5x the priced share of this bucket (missing skews small)
                mi = np.where(miss)[0]; rng = np.random.default_rng(1); mi = mi[rng.random(len(mi)) < min(1.0, share * 1.5)]
            q25 = np.percentile(cars, 25) if len(cars) > 20 else -0.1
            inj_bad = []; inj_ext = []
            for i in mi:
                d0 = ev.edate.iat[i]; j = cal.searchsorted(d0, side="right")
                if j >= len(cal): continue
                k = dereg_within(ev.cik.iat[i], d0, int(hold * 1.5))
                inj_bad.append((j, -0.30 if k == "other" else q25)); inj_ext.append((j, -0.30))
            for nm, inj in [("missing_q25_plus_shumway", inj_bad), ("missing_all_minus30", inj_ext)]:
                port, n = portfolio(sel, hold, 0.01, delist_ret=dl, inject=inj)
                rows.append(dict(sig=sg, size=sz, hold=hold, cost_rt=0.01, scen=nm, n_ev=len(sel), n_inj=len(inj), **stats(port, n, boot=400)))
            print(sg, sz, hold, len(sel), "miss", nm_total, "/", n_tot, "inj", len(inj_bad), flush=True)
res = pd.DataFrame(rows)
for c in [0.0, 0.01]:
    m = (res.scen == "observed") & (res.cost_rt == c)
    res.loc[m, "holm_p"] = multipletests(res.loc[m, "p_nw"], method="holm")[1]
    res.loc[m, "bonf_p"] = np.minimum(res.loc[m, "p_nw"] * m.sum(), 1)
res.to_csv(R / "calendar_time_results.csv", index=False)
cov = ev.groupby("fam").agg(n=("eid","size"), sym_resolved=("sym", lambda s: s.notna().mean()))
cov["n_attempted"] = ev[ev.att].groupby("fam").size(); cov["priced_of_attempted"] = ev[ev.att].groupby("fam").entry.apply(lambda s: s.notna().mean())
cov["delist_in_60d_window_priced"] = ev[ev.att & ev.entry.notna()].groupby("fam").delist_day.apply(lambda s: s.notna().mean())
# missing events: did the company deregister (15/25) within 90d (i.e. inside a 60-trading-day hold)?
m = ev[ev.att & ev.entry.isna()]
cov["missing_dereg_90d"] = m.groupby("fam").apply(lambda g: np.mean([dereg_within(c, d, 90) is not None for c, d in zip(g.cik, g.edate)]))
cov["missing_dereg_90d_nonacq"] = m.groupby("fam").apply(lambda g: np.mean([dereg_within(c, d, 90) == "other" for c, d in zip(g.cik, g.edate)]))
cov.to_csv(R / "coverage.csv"); print(cov)
