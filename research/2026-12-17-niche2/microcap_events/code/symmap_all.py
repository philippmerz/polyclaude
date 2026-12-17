"""Point-in-time CIK->ticker map from ALL Form 3/4/5 SUBMISSION rows (ISSUERTRADINGSYMBOL as reported at filing time)."""
import zipfile, pandas as pd, pathlib, json
D = pathlib.Path(__file__).resolve().parent.parent / "data"
parts = []
for z in sorted((D / "raw" / "f345").glob("*.zip")):
    s = pd.read_csv(zipfile.ZipFile(z).open("SUBMISSION.tsv"), sep="\t", usecols=["ISSUERCIK","ISSUERTRADINGSYMBOL","FILING_DATE"], dtype=str, quoting=3, on_bad_lines="skip")
    parts.append(s)
s = pd.concat(parts)
s["sym"] = s.ISSUERTRADINGSYMBOL.str.upper().str.strip().str.replace(r"[^A-Z\.\-]", "", regex=True)
s = s[s.sym.str.len().between(1, 6) & ~s.sym.isin(["NONE","NA","N","A"]) | (s.sym == "A") & (s.ISSUERCIK.str.lstrip("0") == "1090872")]
s["cik"] = s.ISSUERCIK.str.zfill(10); s["FILING_DATE"] = pd.to_datetime(s.FILING_DATE, format="mixed", errors="coerce")
m = s.groupby(["cik","sym"]).FILING_DATE.agg(["min","max","count"]).reset_index()
m = m[m["count"] >= 2]
ct = pd.DataFrame(json.load(open(D / "raw" / "company_tickers.json")).values()); ct["cik"] = ct.cik_str.astype(str).str.zfill(10)
cur = ct[["cik","ticker"]].rename(columns={"ticker":"sym"}); cur["min"] = pd.Timestamp("2026-12-01"); cur["max"] = pd.Timestamp("2026-12-17"); cur["count"] = 0
m = pd.concat([m, cur]).drop_duplicates(["cik","sym"], keep="first")
m.to_parquet(D / "symmap.parquet")
print(len(m), m.cik.nunique(), m.sym.nunique())
old = set(pd.read_parquet(D / "f4_purchases.parquet", columns=["ISSUERTRADINGSYMBOL"]).ISSUERTRADINGSYMBOL.str.upper().str.strip().str.replace(r"[^A-Z\.\-]", "", regex=True))
extra = sorted(set(m[m["count"] >= 2].sym) - old)
(D / "extra_syms.txt").write_text("\n".join(extra)); print("extra syms", len(extra))
