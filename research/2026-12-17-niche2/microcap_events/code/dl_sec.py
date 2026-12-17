"""Download SEC raw data: Form 3/4/5 insider datasets, EDGAR full-index form.idx, XBRL frames.
User-Agent from env SEC_USER_AGENT (neutral fallback). Rate limited to ~5 req/s."""
import os, time, sys, re, requests, pathlib
UA = os.environ.get("SEC_USER_AGENT", "QuantResearch research-bot@example.com")
S = requests.Session(); S.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip, deflate"})
D = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"
def get(url, out, tries=4):
    out = pathlib.Path(out)
    if out.exists() and out.stat().st_size > 1000: return True
    for t in range(tries):
        try:
            r = S.get(url, timeout=120)
            if r.status_code == 200:
                out.write_bytes(r.content); time.sleep(0.25); return True
            if r.status_code == 404: print("404", url, flush=True); return False
            print(r.status_code, url, flush=True); time.sleep(5 * (t + 1))
        except Exception as e:
            print("err", url, e, flush=True); time.sleep(5)
    return False
what = sys.argv[1]
yrs = range(2012, 2027)
if what == "f345":
    page = S.get("https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets").text
    links = sorted(set(re.findall(r'href="(/files/[^"]*form345\.zip)"', page)))
    for l in links:
        name = l.split("/")[-1]
        if int(name[:4]) < 2012: continue
        get("https://www.sec.gov" + l, D / "f345" / name)
elif what == "idx":
    for y in yrs:
        for q in range(1, 5):
            get(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx", D / "idx" / f"{y}q{q}.idx")
elif what == "frames":
    for y in yrs:
        for q in range(1, 5):
            get(f"https://data.sec.gov/api/xbrl/frames/dei/EntityCommonStockSharesOutstanding/shares/CY{y}Q{q}I.json", D / "frames" / f"shares_{y}q{q}.json")
            for tag in ["EarningsPerShareDiluted", "EarningsPerShareBasic"]:
                get(f"https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD-per-shares/CY{y}Q{q}.json", D / "frames" / f"{tag}_{y}q{q}.json")
elif what == "tickers":
    get("https://www.sec.gov/files/company_tickers.json", D / "company_tickers.json")
    get("https://www.sec.gov/files/company_tickers_exchange.json", D / "company_tickers_exchange.json")
print("done", what, flush=True)
