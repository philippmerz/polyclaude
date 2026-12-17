"""Extract open-market purchases (TRANS_CODE=P, acquired) from SEC Form 3/4/5 quarterly datasets -> parquet."""
import zipfile, pandas as pd, pathlib, io
D = pathlib.Path(__file__).resolve().parent.parent / "data"
rows = []
for z in sorted((D / "raw" / "f345").glob("*.zip")):
    zf = zipfile.ZipFile(z)
    rd = lambda n, cols: pd.read_csv(zf.open(n), sep="\t", usecols=lambda c: c in cols, dtype=str, quoting=3, on_bad_lines="skip")
    sub = rd("SUBMISSION.tsv", {"ACCESSION_NUMBER","FILING_DATE","PERIOD_OF_REPORT","DOCUMENT_TYPE","ISSUERCIK","ISSUERNAME","ISSUERTRADINGSYMBOL","AFF10B5ONE"})
    nt = rd("NONDERIV_TRANS.tsv", {"ACCESSION_NUMBER","SECURITY_TITLE","TRANS_DATE","TRANS_CODE","TRANS_SHARES","TRANS_PRICEPERSHARE","TRANS_ACQUIRED_DISP_CD","SHRS_OWND_FOLWNG_TRANS","DIRECT_INDIRECT_OWNERSHIP"})
    ro = rd("REPORTINGOWNER.tsv", {"ACCESSION_NUMBER","RPTOWNERCIK","RPTOWNER_RELATIONSHIP","RPTOWNER_TITLE"})
    nt = nt[(nt.TRANS_CODE == "P") & (nt.TRANS_ACQUIRED_DISP_CD == "A")]
    sub = sub[sub.DOCUMENT_TYPE == "4"]
    ro = ro.groupby("ACCESSION_NUMBER").agg(RPTOWNERCIK=("RPTOWNERCIK","first"), REL=("RPTOWNER_RELATIONSHIP", lambda s: ",".join(sorted(set(",".join(s.fillna("")).split(","))))), TITLE=("RPTOWNER_TITLE","first"), NOWN=("RPTOWNERCIK","nunique")).reset_index()
    m = nt.merge(sub, on="ACCESSION_NUMBER").merge(ro, on="ACCESSION_NUMBER", how="left")
    m["src"] = z.name[:6]
    rows.append(m); print(z.name, len(m), flush=True)
df = pd.concat(rows, ignore_index=True)
for c in ["TRANS_SHARES","TRANS_PRICEPERSHARE","SHRS_OWND_FOLWNG_TRANS"]: df[c] = pd.to_numeric(df[c], errors="coerce")
for c in ["FILING_DATE","TRANS_DATE","PERIOD_OF_REPORT"]: df[c] = pd.to_datetime(df[c], format="mixed", errors="coerce", dayfirst=False)
df = df.drop_duplicates()
df.to_parquet(D / "f4_purchases.parquet")
print(len(df), df.FILING_DATE.min(), df.FILING_DATE.max(), df.ISSUERCIK.nunique())
print(df.head(3).T)
