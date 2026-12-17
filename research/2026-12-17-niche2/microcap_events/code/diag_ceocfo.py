"""Robustness of the only surviving cell: f4_ceocfo x micro x 5d. Day decomposition, outliers, sub-periods, gap missed."""
import pandas as pd, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
ev = pd.read_parquet(D / "ev_feat.parquet"); P = np.load(D / "paths.npy")
att = set((D / "px_missing.txt").read_text().split())
for f in (D / "px").glob("*.parquet"): att |= set(pd.read_parquet(f, columns=["sym"]).sym.unique())
px = pd.concat([pd.read_parquet(f) for f in sorted((D / "px").glob("*.parquet"))[:3]])
iwm = px[px.sym == "IWM"].set_index("date").adj.sort_index().pct_change()
for sig in ["f4_ceocfo", "f4_cluster2", "f4_cluster3"]:
    m = (ev.fam == sig) & ev.sym.isin(att) & (ev.mcap >= 20e6) & (ev.mcap < 300e6) & (ev.raw_px >= 1) & (ev.dv20 >= 25e3) & ev.entry.notna()
    i = np.where(m)[0]; p = P[i, :5].astype(float)
    cal = iwm.index
    mk = np.array([iwm.reindex(cal[cal.searchsorted(d):cal.searchsorted(d) + 5]).fillna(0).values for d in ev.entry.values[i]], dtype=object)
    mk = np.array([np.pad(x.astype(float), (0, 5 - len(x))) for x in mk])
    ab = np.nan_to_num(p) - mk
    car = np.prod(1 + np.nan_to_num(p), 1) - np.prod(1 + mk, 1)
    yrs = pd.DatetimeIndex(ev.entry.values[i]).year
    print(f"== {sig} micro 5d n={len(i)}")
    print(" mean abnormal by day (bp):", (ab.mean(0) * 1e4).round(1), " day0 open->close share of 5d:", round(ab[:, 0].mean() / ab.sum(1).mean(), 2))
    print(" CAR mean %.4f median %.4f 5%%-trimmed %.4f  drop top1%%: %.4f" % (car.mean(), np.median(car), pd.Series(car).clip(*np.percentile(car, [5, 95])).mean(), np.sort(car)[:int(len(car) * .99)].mean()))
    print(" missed overnight gap (prev close->entry open) mean %.4f; filing-day return mean %.4f" % (np.nanmean(ev.gap.values[i]), np.nanmean(ev.d0ret.values[i])))
    s = pd.Series(car, index=yrs); print(" CAR by period:", {"2013-19": round(s[s.index <= 2019].mean(), 4), "2020-22": round(s[(s.index >= 2020) & (s.index <= 2022)].mean(), 4), "2023-26": round(s[s.index >= 2023].mean(), 4)})
    print(" CS spread median %.4f p75 %.4f ; dv20 median $%.0f p25 $%.0f" % (np.nanmedian(ev.cs.values[i]), np.nanpercentile(ev.cs.values[i], 75), np.nanmedian(ev.dv20.values[i]), np.nanpercentile(ev.dv20.values[i], 25)))
    print(" events/yr %.0f" % (len(i) / 13.7 / (len(att) / 16000)))
