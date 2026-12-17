"""Download daily OHLCV (raw + adjusted close) from yfinance for every symbol seen in Form 4 data
plus current SEC tickers of those CIKs (+ extra symbol files given as args). Symbols with no data are recorded
in px_missing.txt (-> survivorship / delisting measurement). A batch returning zero symbols is treated as rate limiting
(back off and retry) so that throttling is never misrecorded as delisting."""
import yfinance as yf, pandas as pd, numpy as np, pathlib, json, time, sys, logging
logging.getLogger("yfinance").setLevel(logging.CRITICAL)
D = pathlib.Path(__file__).resolve().parent.parent / "data"
P = D / "px"; P.mkdir(exist_ok=True)
f4 = pd.read_parquet(D / "f4_purchases.parquet", columns=["ISSUERCIK","ISSUERTRADINGSYMBOL"])
f4["ISSUERTRADINGSYMBOL"] = f4.ISSUERTRADINGSYMBOL.str.upper().str.strip().str.replace(r"[^A-Z\.\-]", "", regex=True)
ct = json.load(open(D / "raw" / "company_tickers.json"))
cur = pd.DataFrame(ct.values()); cur["cik"] = cur.cik_str.astype(str).str.zfill(10)
ciks = set(f4.ISSUERCIK.str.zfill(10))
syms = set(f4.ISSUERTRADINGSYMBOL.dropna()) | set(cur[cur.cik.isin(ciks)].ticker.str.upper())
for e in sys.argv[1:]: syms |= set(open(e).read().split())
syms = ["IWM","IWC","SPY","^IRX"] + sorted(s for s in syms if 0 < len(s) <= 6 and s not in ("--",))
done = set()
for f in P.glob("b*.parquet"): done |= set(pd.read_parquet(f, columns=["sym"]).sym.unique())
missf = D / "px_missing.txt"; miss = set(missf.read_text().split()) if missf.exists() else set()
todo = [s for s in syms if s not in done and s not in miss]
print("total", len(syms), "todo", len(todo), flush=True)
B = 40; i = 0; back = 0
while i < len(todo):
    batch = todo[i:i+B]
    ybatch = [s.replace(".", "-") for s in batch]
    try:
        x = yf.download(ybatch, start="2011-12-01", end="2026-12-17", auto_adjust=False, actions=True, progress=False, threads=4, group_by="ticker")
    except Exception as e:
        print("err", e, flush=True); x = None
    rows = []; bmiss = []
    for s, ys in zip(batch, ybatch):
        try: d = x[ys].dropna(subset=["Close"])
        except Exception: d = pd.DataFrame()
        if len(d) == 0: bmiss.append(s); continue
        d = d.reset_index().rename(columns={"Date":"date","Adj Close":"adj"})
        d["sym"] = s
        if "Stock Splits" not in d: d["Stock Splits"] = 0.0
        rows.append(d[["sym","date","Open","High","Low","Close","adj","Volume","Stock Splits"]].rename(columns={"Stock Splits":"split"}))
    if not rows and len(batch) >= 10:
        back += 1; w = min(1800, 120 * back); print(f"zero-hit batch at {i}, backoff {w}s", flush=True); time.sleep(w); continue
    back = 0
    miss |= set(bmiss)
    if rows:
        out = pd.concat(rows)
        for c in ["Open","High","Low","Close","adj"]: out[c] = out[c].astype("float32")
        out.to_parquet(P / f"b{int(time.time()*1000)}.parquet")
    missf.write_text("\n".join(sorted(miss)))
    i += B
    print(i, "got", len(rows), "miss", len(miss), flush=True)
    time.sleep(6)
print("done")
