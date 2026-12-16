"""(e) Is the double-touch (both legs of a pair touched => -100%) week predictable at ENTRY?
Sample: the 135 spec-v1 crypto pairs (complete universe, 2025-07..2026-12) [+ the 19-pair 2024-25 pre-sample as a tiny OOS check].
Features are computed from information strictly before pair time T only: Binance 1m candles (kllong), Deribit DVOL (hourly close
at or before T), Binance funding (last settled before T), a hard-coded FOMC decision-day calendar and 'first Friday' NFP proxy.
Pre-declared feature list (9). Test: AUC of each feature for double-touch, two-sided permutation p, Holm over 9; plus a leave-one-week-out
ridge-logistic AUC. Every feature is counted in the multiple-testing family."""
import sys, datetime as dt; sys.path.insert(0, "round2")
from r2lib import *
from scipy.stats import rankdata
rng = np.random.default_rng(7)
COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}
KL = {}
for c, s in COIN.items():
    z = np.load(f"{D}/kllong_{s}.npz"); t = z["t"]; lc = np.log(z["c"]); r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(t) > 300] = 0
    KL[c] = dict(t=t, c=z["c"], h=z["h"], l=z["l"], cs=np.concatenate([[0], np.cumsum(r2)]))
AUX = np.load(f"{D}/r2_aux.npz")
FOMC = ["2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
        "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"]
FOMC_TS = [dt.datetime.fromisoformat(d).replace(hour=19, tzinfo=dt.timezone.utc).timestamp() for d in FOMC]   # 14:00 ET ~ 19:00 UTC
def nfp_days(t0, t1):   # first Friday of each month 13:30 UTC (proxy; shutdown-shifted releases are not captured)
    out = []; d = dt.datetime.fromtimestamp(t0, dt.timezone.utc).replace(day=1, hour=13, minute=30, second=0, microsecond=0)
    while d.timestamp() < t1 + 40 * 86400:
        f = d + dt.timedelta(days=(4 - d.weekday()) % 7); out.append(f.timestamp())
        d = (d.replace(day=28) + dt.timedelta(days=5)).replace(day=1)
    return out
NFP = nfp_days(1.7e9, 1.8e9)
def feats(r):
    k = KL[r.coin]; T = r["T"]; i = np.searchsorted(k["t"], T) - 1
    def rv(w): return (k["cs"][i] - k["cs"][i - w]) / w
    f = {}
    f["vol_regime_7d_over_90d"] = rv(7 * 1440) / rv(90 * 1440)
    f["vol_spike_1d_over_7d"] = rv(1440) / rv(7 * 1440)
    f["rv7_level_ann"] = np.sqrt(rv(7 * 1440) * 525600)
    j = np.searchsorted(AUX["dvol_BTC"][:, 0], T * 1000) - 1; dv = AUX["dvol_BTC"][:, 1]
    f["dvol_btc_level"] = dv[j]
    f["dvol_pct_90d"] = (dv[max(0, j - 90 * 24):j] < dv[j]).mean()
    f["dvol_minus_rv7"] = dv[j] / 100 - np.sqrt(rv(7 * 1440) * 525600) if r.coin == "bitcoin" else np.nan
    fa = AUX["fund_" + COIN[r.coin]]; q = np.searchsorted(fa[:, 0], T * 1000) - 1
    f["abs_funding_3d"] = np.abs(fa[max(0, q - 8):q + 1, 1]).mean()
    end = r["end"]; f["macro_events_in_window"] = sum(T < x < end for x in FOMC_TS) + sum(T < x < end for x in NFP)
    f["strike_width_sigma"] = (r.xu + r.xd) / 2          # mean normalised distance of the two strikes (closer = more double-touch prone)
    f["trail_24h_abs_ret"] = abs(np.log(k["c"][i] / k["c"][i - 1440]))
    f["entry_tau_h"] = r.tau_h
    return f
P = make_pairs(load()); P["both"] = ((P.yu + P.yd) == 2).astype(int)
F = pd.DataFrame([feats(r) for _, r in P.iterrows()], index=P.index); F["dvol_minus_rv7"] = F["dvol_minus_rv7"]; X = pd.concat([P, F], axis=1)
print("pairs", len(X), "double-touch", X.both.sum(), f"rate {X.both.mean():.3f}", "| by period:", X.groupby("period").both.agg(["mean", "size"]).round(3).to_dict("index"))
print("by coin:", X.groupby("coin").both.agg(["mean", "size"]).round(3).to_dict("index"), "| by half:", X.groupby("half").both.agg(["mean", "size"]).round(3).to_dict("index"))
def auc(x, y):
    m = ~np.isnan(x); x, y = x[m], y[m]; r = rankdata(x); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0), m.sum()
feat = list(F.columns); y = X.both.values; out = []
for f in feat:
    a, n = auc(X[f].values.astype(float), y); m = ~np.isnan(X[f].values.astype(float)); ys = y[m]; xv = X[f].values.astype(float)[m]
    perm = np.array([auc(xv, rng.permutation(ys))[0] for _ in range(4000)]); p = (np.abs(perm - 0.5) >= abs(a - 0.5)).mean()
    wks = X.wk.values[m]; uw = np.unique(wks); bs = []
    for _ in range(500):   # week-cluster bootstrap of the AUC
        pick = rng.choice(uw, len(uw)); ii = np.concatenate([np.where(wks == w)[0] for w in pick])
        if ys[ii].sum() in (0, len(ii)): continue
        bs.append(auc(xv[ii], ys[ii])[0])
    out.append(dict(feature=f, n=n, auc=a, p_perm=p, auc_lo90=np.quantile(bs, .05), auc_hi90=np.quantile(bs, .95)))
R = pd.DataFrame(out).sort_values("p_perm"); m = len(R); R["p_holm"] = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * R.p_perm.values))
print("\nAUC for predicting a double-touch pair (0.5 = no information), Holm over", m, "features"); print(R.round(3).to_string(index=False))
# leave-one-week-out ridge logistic on standardised features (NaN -> column median)
Z = X[feat].astype(float); Z = Z.fillna(Z.median()); Z = (Z - Z.mean()) / Z.std(); Zv = Z.values
def fit(Xt, yt, lam=5.0):
    w = np.zeros(Xt.shape[1] + 1); A = np.c_[np.ones(len(Xt)), Xt]
    for _ in range(100):
        pr = 1 / (1 + np.exp(-A @ w)); g = A.T @ (pr - yt) + lam * np.r_[0, w[1:]]; H = A.T @ (A * (pr * (1 - pr))[:, None]) + lam * np.diag(np.r_[0, np.ones(len(w) - 1)])
        w -= np.linalg.solve(H + 1e-6 * np.eye(len(w)), g)
    return w
pred = np.zeros(len(X))
for w_ in X.wk.unique():
    te = (X.wk == w_).values; wv = fit(Zv[~te], y[~te]); pred[te] = 1 / (1 + np.exp(-np.c_[np.ones(te.sum()), Zv[te]] @ wv))
a = auc(pred, y)[0]; perm = [auc(pred, rng.permutation(y))[0] for _ in range(2000)]
print(f"\nleave-one-week-out ridge-logistic (all 11 features): CV AUC {a:.3f}, permutation p(>=) {np.mean(np.array(perm) >= a):.3f}")
# Would a filter help? in-sample tercile rule for the best single feature, reported with the selection caveat
b = R.iloc[0].feature; thr = X[b].quantile(2 / 3)
keep = X[b] <= thr if R.iloc[0].auc > .5 else X[b] >= X[b].quantile(1 / 3)
print(f"\nin-sample illustration only (selected after looking, NOT evidence): skip top tercile of {b}: kept {keep.sum()} pairs")
print(desc(X, "all  "), "\n" + desc(X[keep], "kept "), "\n" + desc(X[~keep], "skipped"))
X.to_pickle(D + "/r2_pair_feats.pkl"); R.to_csv("round2/results/double_touch_features.csv", index=False)
