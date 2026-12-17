"""Unify all event families into one table with point-in-time entry rule and symbol candidates."""
import pandas as pd, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
sm = pd.read_parquet(D / "symmap.parquet")
def resolve(cik, date):
    x = sm[sm.cik == cik]
    if len(x) == 0: return None
    # historical symbols seen within +-400d of the event; current ticker only if event within 18 months of today
    h = x[(x["count"] > 0) & (x["min"] <= date + pd.Timedelta(days=400)) & (x["max"] >= date - pd.Timedelta(days=400))]
    if len(h):
        h = h.assign(dist=[0 if a <= date <= b else min(abs((a - date).days), abs((b - date).days)) for a, b in zip(h["min"], h["max"])])
        return h.sort_values(["dist","count"], ascending=[True, False]).sym.iloc[0]
    c = x[x["count"] == 0]
    if len(c) and date >= pd.Timestamp("2025-06-01"): return c.sym.iloc[0]
    return None
out = []
f4 = pd.read_parquet(D / "events_f4.parquet")
f4["cik"] = f4.cik.str.zfill(10)
for r in f4.itertuples():
    out.append(dict(fam="f4_" + r.sig, cik=r.cik, sym=r.sym, edate=r.date, same_day_open=False, ref_px=r.px, x1=r.n_ins, x2=r.val))
e13 = pd.read_parquet(D / "events_13d.parquet")
smi = sm.set_index("cik")
for r in e13.itertuples():
    out.append(dict(fam="13d", cik=r.cik, sym=resolve(r.cik, r.date), edate=r.date, same_day_open=False, ref_px=np.nan, x1=np.nan, x2=np.nan))
pe = pd.read_parquet(D / "events_pead.parquet")
pe["edate"] = pe.accepted.dt.normalize()
pe["sdo"] = (pe.accepted.dt.hour * 60 + pe.accepted.dt.minute) < 9 * 60 + 25
for r in pe.itertuples():
    out.append(dict(fam="pead", cik=r.cik, sym=resolve(r.cik, r.edate), edate=r.edate, same_day_open=bool(r.sdo), ref_px=np.nan, x1=r.sue, x2=np.nan))
ev = pd.DataFrame(out)
ev = ev[(ev.edate >= "2013-01-01") & (ev.edate <= "2026-09-30")].reset_index(drop=True)
ev["eid"] = np.arange(len(ev))
ev.to_parquet(D / "events_all.parquet")
print(ev.groupby("fam").agg(n=("eid","size"), sym_resolved=("sym", lambda s: s.notna().mean())))
