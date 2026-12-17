"""Parse EDGAR full-index form.idx files into a compact table of relevant filings."""
import re, pandas as pd, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
KEEP = {"SC 13D","SCHEDULE 13D","10-Q","10-K","25-NSE","25","15-12B","15-12G","15-15D","DEFM14A","SC 14D9","SC TO-T","10-12B","SC 13E3","DEFA14A","PREM14A","S-4","SC TO-I"}
rows = []
pat = re.compile(r"^(.+?)\s{2,}(.+?)\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)")
for f in sorted((D / "raw" / "idx").glob("*.idx")):
    for line in open(f, encoding="latin-1"):
        m = pat.match(line)
        if not m: continue
        form = m.group(1).strip()
        if form not in KEEP: continue
        acc = m.group(5).rsplit("/", 1)[-1].replace(".txt", "")
        rows.append((form, m.group(2).strip(), m.group(3).zfill(10), m.group(4), acc))
df = pd.DataFrame(rows, columns=["form","name","cik","date","acc"]); df["date"] = pd.to_datetime(df.date)
df.to_parquet(D / "idx.parquet")
print(df.form.value_counts())
