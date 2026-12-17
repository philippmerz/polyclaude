"""For every event: point-in-time entry (next open; same-day open only if accepted before 09:25 ET), 60-day daily return path
(adjusted; day0 = open->close), pre-event features (raw price, market cap, 20d median $ volume, Corwin-Schultz spread,
distance from 52w high), missing/truncated (delisting) flags. Streams price batches to stay within memory."""
import pandas as pd, numpy as np, pathlib, json, glob
D = pathlib.Path(__file__).resolve().parent.parent / "data"
H = 60
ev = pd.read_parquet(D / "events_all.parquet")
# shares outstanding frames (instantaneous, as-of quarter end)
sh = []
for f in sorted((D / "raw" / "frames").glob("shares_*.json")):
    q = f.stem.split("_")[1]; y, qq = int(q[:4]), int(q[-1])
    qend = pd.Timestamp(year=y, month=qq * 3, day=1) + pd.offsets.MonthEnd(0)
    for d in json.load(open(f)).get("data", []):
        sh.append((str(d["cik"]).zfill(10), qend, float(d["val"])))
sh = pd.DataFrame(sh, columns=["cik","qend","shares"]).sort_values("qend")
shd = {c: (g.qend.values, g.shares.values) for c, g in sh.groupby("cik")}
def shares_asof(cik, date):
    if cik not in shd: return np.nan
    q, v = shd[cik]; i = np.searchsorted(q, np.datetime64(date - pd.Timedelta(days=45)), side="right") - 1
    return v[i] if i >= 0 else np.nan
def cs_spread(h, l):
    # Corwin & Schultz (2012) two-day estimator, negative estimates set to 0, averaged
    if len(h) < 3: return np.nan
    lh = np.log(h / l) ** 2
    beta = lh[1:] + lh[:-1]
    hh = np.maximum(h[1:], h[:-1]); ll = np.minimum(l[1:], l[:-1])
    gamma = np.log(hh / ll) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    S = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
    S = np.where(np.isfinite(S), np.maximum(S, 0), np.nan)
    return np.nanmean(S)
by_sym = {s: g for s, g in ev[ev.sym.notna()].groupby("sym")}
paths = np.full((len(ev), H), np.nan, dtype=np.float32)
feat = {k: np.full(len(ev), np.nan) for k in ["mcap_ref","raw_px","mcap","dv20","cs","hi52","gap","d0ret","plen","delist_day","pre20"]}
entry = np.full(len(ev), np.datetime64("NaT"), dtype="datetime64[ns]")
DATA_END = np.datetime64("2026-12-10")
for r in ev[ev.ref_px.notna()].itertuples():
    feat["mcap_ref"][r.eid] = r.ref_px * shares_asof(r.cik, pd.Timestamp(r.edate))
for f in sorted(glob.glob(str(D / "px" / "*.parquet"))):
    px = pd.read_parquet(f)
    for s, g in px.groupby("sym"):
        if s not in by_sym: continue
        g = g.sort_values("date").drop_duplicates("date")
        g = g[(g.Close > 0) & (g.Open > 0)]
        if len(g) < 5: continue
        dt = g.date.values.astype("datetime64[ns]"); O = g.Open.values.astype(float); C = g.Close.values.astype(float)
        A = g.adj.values.astype(float); Hh = g.High.values.astype(float); L = g.Low.values.astype(float); V = g.Volume.values.astype(float)
        sp = g.split.values.astype(float); sp = np.where(sp > 0, sp, 1.0)
        fut = np.cumprod(sp[::-1])[::-1]; fut = np.append(fut[1:], 1.0)  # product of splits strictly after t
        raw = C * fut
        ar = np.empty_like(A); ar[0] = np.nan; ar[1:] = A[1:] / A[:-1] - 1
        for r in by_sym[s].itertuples():
            ed = np.datetime64(r.edate)
            e = np.searchsorted(dt, ed, side="left" if r.same_day_open else "right")
            if e >= len(dt) or e == 0: continue
            if (dt[e] - ed) > np.timedelta64(6, "D"): continue  # no bar shortly after event -> treat as missing
            i = r.eid
            entry[i] = dt[e]
            n = min(H, len(dt) - e)
            p = np.empty(n); p[0] = C[e] / O[e] - 1; p[1:] = ar[e + 1:e + n]
            paths[i, :n] = np.clip(p, -0.95, 5.0)
            feat["plen"][i] = n
            if n < H and dt[-1] < DATA_END: feat["delist_day"][i] = n
            feat["gap"][i] = (O[e] * A[e] / C[e]) / A[e - 1] - 1
            feat["raw_px"][i] = raw[e - 1]
            lo = max(0, e - 20)
            feat["dv20"][i] = np.median(C[lo:e] * V[lo:e])
            feat["cs"][i] = cs_spread(Hh[lo:e], L[lo:e])
            feat["hi52"][i] = A[e - 1] / np.max(A[max(0, e - 252):e])
            feat["pre20"][i] = A[e - 1] / A[lo] - 1 if e - lo >= 10 else np.nan
            d0 = np.searchsorted(dt, ed, side="left")
            if d0 < len(dt) and dt[d0] == ed and d0 > 0: feat["d0ret"][i] = A[d0] / A[d0 - 1] - 1
            feat["mcap"][i] = raw[e - 1] * shares_asof(r.cik, pd.Timestamp(r.edate))
    print(f.split("/")[-1], flush=True) if np.random.rand() < 0.02 else None
for k, v in feat.items(): ev[k] = v
ev["entry"] = entry
ev.to_parquet(D / "ev_feat.parquet"); np.save(D / "paths.npy", paths)
cov = ev.groupby("fam").agg(n=("eid","size"), priced=("entry", lambda s: s.notna().mean()), delist_in_win=("delist_day", lambda s: s.notna().mean()))
print(cov)
