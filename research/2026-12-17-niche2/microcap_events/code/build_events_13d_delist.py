"""(a) Schedule 13D original filings -> subject-company events (first 13D on a subject in 365d).
(b) Per-CIK delisting/deregistration table from EDGAR forms 25/25-NSE/15-* with acquired-vs-other classification
(acquired if DEFM14A/PREM14A/SC TO-T/SC 14D9/SC 13E3/S-4 by or about the company within 540d before the delisting).
(c) CIK->symbol point-in-time map from Form 4 ISSUERTRADINGSYMBOL history."""
import pandas as pd, numpy as np, pathlib, json
D = pathlib.Path(__file__).resolve().parent.parent / "data"
idx = pd.read_parquet(D / "idx.parquet")
f4 = pd.read_parquet(D / "f4_purchases.parquet", columns=["ISSUERCIK","ISSUERTRADINGSYMBOL","FILING_DATE"])
f4["sym"] = f4.ISSUERTRADINGSYMBOL.str.upper().str.strip().str.replace(r"[^A-Z\.\-]", "", regex=True)
f4["cik"] = f4.ISSUERCIK.str.zfill(10)
# All Form 4 filings (not just purchases) would be better for the symbol map; purchases cover issuers with insider buying.
ct = pd.DataFrame(json.load(open(D / "raw" / "company_tickers.json")).values()); ct["cik"] = ct.cik_str.astype(str).str.zfill(10)
symmap = f4.dropna(subset=["sym"]).groupby(["cik","sym"]).FILING_DATE.agg(["min","max"]).reset_index()
cur = ct[["cik","ticker"]].rename(columns={"ticker":"sym"}); cur["min"] = pd.Timestamp("2026-12-01"); cur["max"] = pd.Timestamp("2026-12-17")
symmap = pd.concat([symmap, cur]).drop_duplicates(["cik","sym"])
symmap.to_parquet(D / "symmap.parquet")
issuers = set(symmap.cik)
# (a) 13D
t = idx[idx.form.isin(["SC 13D","SCHEDULE 13D"])]
t = t[t.cik.isin(issuers)].sort_values("date").drop_duplicates("acc")
t = t.sort_values(["cik","date"])
keep = []; last = {}
for r in t.itertuples():
    if r.cik in last and (r.date - last[r.cik]).days < 365: continue
    last[r.cik] = r.date; keep.append(r)
e13 = pd.DataFrame(keep)[["cik","date","acc","name","form"]]
e13.to_parquet(D / "events_13d.parquet"); print("13D events", len(e13), e13.date.min(), e13.date.max())
# (b) delist table
dl = idx[idx.form.isin(["25-NSE","25","15-12B","15-12G","15-15D"])].groupby("cik").date.min().rename("delist_date")
ma = idx[idx.form.isin(["DEFM14A","PREM14A","SC TO-T","SC 14D9","SC 13E3","S-4"])][["cik","date"]]
dd = dl.reset_index().merge(ma, on="cik", how="left")
dd["acq"] = (dd.date <= dd.delist_date) & (dd.date >= dd.delist_date - pd.Timedelta(days=540))
dd = dd.groupby(["cik","delist_date"]).acq.any().reset_index()
dd.to_parquet(D / "delist.parquet"); print("delist ciks", len(dd), "acq share", dd.acq.mean().round(3))
