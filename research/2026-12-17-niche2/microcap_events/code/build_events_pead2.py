"""PEAD events from SEC Financial Statement Data Sets (values AS ORIGINALLY FILED, exact acceptance timestamp).
Event = original 10-Q for fiscal quarter q. SUE = (EPS_q - EPS_{q-4}) / sd(last 8 seasonal diffs), both EPS values taken from
the SAME filing (current + comparative column) => no restatement look-ahead. Requires >=4 prior diffs."""
import pandas as pd, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
x = pd.concat([pd.read_parquet(f) for f in sorted((D / "fsds").glob("*.parquet"))], ignore_index=True)
x = x[(x.qtrs == "1") & (x.form == "10-Q") & (x.uom == "USD")]
x["value"] = pd.to_numeric(x.value, errors="coerce")
pri = {"EarningsPerShareDiluted": 0, "EarningsPerShareBasicAndDiluted": 1, "EarningsPerShareBasic": 2}
x["pri"] = x.tag.map(pri)
x = x.sort_values("pri").drop_duplicates(["adsh","ddate"])
x["ddate"] = pd.to_datetime(x.ddate, format="%Y%m%d"); x["period"] = pd.to_datetime(x.period, format="%Y%m%d")
x["accepted"] = pd.to_datetime(x.accepted, errors="coerce")
cur = x[(x.ddate - x.period).abs() <= pd.Timedelta(days=5)][["adsh","cik","name","period","accepted","value","sic"]].rename(columns={"value":"eps"})
cmp_ = x[((x.period - x.ddate).dt.days).between(355, 375)][["adsh","value"]].rename(columns={"value":"eps_l4"})
e = cur.merge(cmp_, on="adsh")
# keep the first (original) filing per cik/period
e = e.sort_values("accepted").drop_duplicates(["cik","period"], keep="first")
e["d"] = e.eps - e.eps_l4
e = e.sort_values(["cik","period"])
e["sd"] = e.groupby("cik").d.transform(lambda s: s.shift(1).rolling(8, min_periods=4).std())
e["sue"] = e.d / e.sd.where(e.sd > 0.005)
e["cik"] = e.cik.astype(str).str.zfill(10)
e = e[e.sue.notna() & e.accepted.notna()]
e.to_parquet(D / "events_pead.parquet")
print(len(e), e.accepted.min(), e.accepted.max(), e.cik.nunique()); print(e.sue.describe().round(2))
print("acceptance hour dist:", e.accepted.dt.hour.value_counts().sort_index().to_dict())
