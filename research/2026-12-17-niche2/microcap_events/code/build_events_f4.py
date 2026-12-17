"""Build insider-purchase event candidates from Form 4 P-transactions.
Point-in-time only: event date = FILING_DATE (entry at next trading day's open, conservative even for pre-close filings)."""
import pandas as pd, numpy as np, pathlib, re
D = pathlib.Path(__file__).resolve().parent.parent / "data"
df = pd.read_parquet(D / "f4_purchases.parquet")
df = df[df.SECURITY_TITLE.str.contains("common|ordinary|class a|class b|shares", case=False, na=False) & ~df.SECURITY_TITLE.str.contains("prefer|warrant|note|debenture|unit", case=False, na=False)]
df = df[(df.TRANS_PRICEPERSHARE > 0) & (df.TRANS_SHARES > 0)]
df["val"] = df.TRANS_SHARES * df.TRANS_PRICEPERSHARE
df["REL"] = df.REL.fillna("")
df["is_dir"] = df.REL.str.contains("Director")
df["is_off"] = df.REL.str.contains("Officer")
df["is_10pct_only"] = df.REL.str.contains("TenPercent") & ~df.is_dir & ~df.is_off
t = df.TITLE.fillna("").str.upper()
df["is_ceo_cfo"] = t.str.contains(r"\bCEO\b|CHIEF EXECUTIVE|\bCFO\b|CHIEF FINANCIAL|PRESIDENT", regex=True)
# drop filings where trade is stale (>10 trading days before filing => late filing, still tradable at filing, keep but flag)
df["lag"] = (df.FILING_DATE - df.TRANS_DATE).dt.days
df = df[(df.lag >= 0) & (df.lag <= 30)]
df["ISSUERTRADINGSYMBOL"] = df.ISSUERTRADINGSYMBOL.str.upper().str.strip().str.replace(r"[^A-Z\.\-]", "", regex=True)
df = df[df.ISSUERTRADINGSYMBOL.str.len().between(1, 6)]
# insider-filing level (one owner on one filing date)
g = df[~df.is_10pct_only].groupby(["ISSUERCIK","RPTOWNERCIK","FILING_DATE"]).agg(
    sym=("ISSUERTRADINGSYMBOL","last"), val=("val","sum"), px=("TRANS_PRICEPERSHARE","median"), tdate=("TRANS_DATE","max"),
    ceo=("is_ceo_cfo","max"), name=("ISSUERNAME","last"), b5=("AFF10B5ONE", lambda s: (s.fillna("").str.lower().isin(["1","true"])).any())).reset_index()
g = g[g.val >= 1000]
g.to_parquet(D / "f4_owner_filings.parquet")
def events(g, k, window=30, cool=90, filt=None):
    out = []
    gg = g if filt is None else g[filt(g)]
    for cik, x in gg.sort_values("FILING_DATE").groupby("ISSUERCIK"):
        last_ev = None
        dates = x.FILING_DATE.values; owners = x.RPTOWNERCIK.values
        for i in range(len(x)):
            d = dates[i]
            if last_ev is not None and (d - last_ev) < np.timedelta64(cool, "D"): continue
            m = (dates <= d) & (dates > d - np.timedelta64(window, "D"))
            if len(set(owners[m])) >= k:
                r = x.iloc[i]
                out.append(dict(cik=cik, date=pd.Timestamp(d), sym=r.sym, px=r.px, n_ins=len(set(owners[m])), val=x.val.values[m].sum(), name=r["name"]))
                last_ev = d
    return pd.DataFrame(out)
E = {}
E["cluster2"] = events(g, 2)
E["cluster3"] = events(g, 3)
E["ceocfo"] = events(g, 1, filt=lambda z: z.ceo & (z.val >= 10000))
for k, v in E.items():
    v["sig"] = k
    print(k, len(v), v.date.min(), v.date.max(), v.sym.nunique())
ev = pd.concat(E.values(), ignore_index=True)
ev.to_parquet(D / "events_f4.parquet")
syms = sorted(set(df.ISSUERTRADINGSYMBOL))
print("all symbols in purchase data", len(syms), "event symbols", ev.sym.nunique())
