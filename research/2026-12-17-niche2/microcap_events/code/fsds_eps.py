"""Download SEC Financial Statement Data Sets (as-originally-filed XBRL), keep only quarterly EPS facts of 10-Q/10-K
with the exact EDGAR acceptance timestamp; delete zip after extraction (re-downloadable)."""
import os, io, zipfile, time, requests, pandas as pd, pathlib
UA = os.environ.get("SEC_USER_AGENT", "QuantResearch research-bot@example.com")
S = requests.Session(); S.headers.update({"User-Agent": UA})
D = pathlib.Path(__file__).resolve().parent.parent / "data"; O = D / "fsds"; O.mkdir(exist_ok=True)
TAGS = {"EarningsPerShareDiluted","EarningsPerShareBasic","EarningsPerShareBasicAndDiluted"}
for y in range(2012, 2027):
    for q in range(1, 5):
        out = O / f"{y}q{q}.parquet"
        if out.exists(): continue
        url = f"https://www.sec.gov/files/dera/data/financial-statement-data-sets/{y}q{q}.zip"
        r = S.get(url, timeout=600)
        if r.status_code != 200: print(r.status_code, url, flush=True); continue
        z = zipfile.ZipFile(io.BytesIO(r.content))
        sub = pd.read_csv(z.open("sub.txt"), sep="\t", dtype=str, usecols=["adsh","cik","name","form","period","fy","fp","filed","accepted","sic"])
        sub = sub[sub.form.isin(["10-Q","10-K","10-Q/A","10-K/A"])]
        parts = []
        for ch in pd.read_csv(z.open("num.txt"), sep="\t", dtype=str, usecols=["adsh","tag","version","ddate","qtrs","uom","coreg","value"], chunksize=2_000_000, on_bad_lines="skip", quoting=3):
            ch = ch[ch.tag.isin(TAGS) & ch.coreg.isna() & ch.qtrs.isin(["1","4"])]
            parts.append(ch)
        num = pd.concat(parts).merge(sub, on="adsh")
        num.to_parquet(out); print(y, q, len(num), flush=True); time.sleep(1)
print("done")
