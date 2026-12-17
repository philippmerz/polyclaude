"""PEAD events from XBRL frames (quarterly diluted EPS, basic fallback). Seasonal random-walk SUE.
Event date = filing date of the ORIGINAL 10-Q that first reported the quarter (frame accn must be filed <=100d after period end,
otherwise it is a later comparative restatement and is dropped -> no look-ahead)."""
import json, pandas as pd, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
idx = pd.read_parquet(D / "idx.parquet")
fd = idx[idx.form.isin(["10-Q","10-K"])].drop_duplicates("acc").set_index("acc")[["date","form"]]
rows = []
for tag in ["EarningsPerShareDiluted","EarningsPerShareBasic"]:
    for f in sorted((D / "raw" / "frames").glob(f"{tag}_*.json")):
        j = json.load(open(f))
        for d in j.get("data", []):
            rows.append((tag, f.stem.split("_")[1], str(d["cik"]).zfill(10), d["accn"], d["end"], d["val"]))
x = pd.DataFrame(rows, columns=["tag","q","cik","acc","end","eps"])
x["end"] = pd.to_datetime(x.end)
x = x.sort_values("tag", ascending=False).drop_duplicates(["cik","q"])  # Diluted preferred ('EarningsPerShareDiluted' > 'Basic')
x["y"] = x.q.str[:4].astype(int); x["qq"] = x.q.str[-1].astype(int); x["t"] = x.y * 4 + x.qq
x = x.join(fd, on="acc")
x = x.sort_values(["cik","t"])
x["eps_l4"] = x.groupby("cik").eps.shift(4); x["t_l4"] = x.groupby("cik").t.shift(4)
# fill by explicit lag match
key = x.set_index(["cik","t"]).eps
x["eps_l4"] = [key.get((c, t - 4), np.nan) for c, t in zip(x.cik, x.t)]
x["d"] = x.eps - x.eps_l4
dk = x.set_index(["cik","t"]).d
def sd(c, t):
    v = [dk.get((c, t - k), np.nan) for k in range(1, 9)]
    v = [a for a in v if a == a]
    return np.std(v, ddof=1) if len(v) >= 4 else np.nan
x["sd"] = [sd(c, t) for c, t in zip(x.cik, x.t)]
x["sue"] = x.d / x.sd.where(x.sd > 0.01)
x["lag"] = (x.date - x.end).dt.days
ev = x[(x.lag >= 0) & (x.lag <= 100) & x.sue.notna() & (x.form == "10-Q")].copy()
ev = ev.rename(columns={"date":"date_f"})
ev[["cik","q","end","date_f","eps","eps_l4","sue","acc"]].to_parquet(D / "events_pead_raw.parquet")
print(len(x), "with sue+orig filing:", len(ev), ev.date_f.min(), ev.date_f.max(), ev.cik.nunique())
print(ev.sue.describe())
