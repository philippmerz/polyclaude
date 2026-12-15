"""Binance spot 1m klines (open time, high, low, close) from data.binance.vision -> data/kl_<SYM>.npz.
Monthly zips 2024-01..2026-11, daily zips for Dec 2026 up to yesterday. Public data, fetched directly (not Polymarket)."""
import io, zipfile, urllib.request, numpy as np, datetime as dt, sys, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"); os.makedirs(OUT, exist_ok=True)
YEARS = [int(x) for x in os.environ.get("KL_YEARS", "2024,2025,2026").split(",")]
SYMS = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
def get(url):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception: pass
    return None
def parse(b):
    z = zipfile.ZipFile(io.BytesIO(b)); raw = z.read(z.namelist()[0]).decode()
    rows = [l.split(",") for l in raw.splitlines() if l and l[0].isdigit()]
    t = np.array([int(r[0]) for r in rows], dtype=np.int64)
    t = np.where(t > 1e14, t // 1000, t) // 1000   # 2025+ files use microseconds
    return t, np.array([float(r[2]) for r in rows]), np.array([float(r[3]) for r in rows]), np.array([float(r[4]) for r in rows])
for s in SYMS:
    parts = []
    months = [(y, m) for y in YEARS for m in range(1, 13) if (y, m) <= (2026, 11)]
    for y, m in months:
        b = get(f"https://data.binance.vision/data/spot/monthly/klines/{s}/1m/{s}-1m-{y}-{m:02d}.zip")
        if b: parts.append(parse(b))
    d = dt.date(2026, 12, 1)
    while d < dt.date.today():
        b = get(f"https://data.binance.vision/data/spot/daily/klines/{s}/1m/{s}-1m-{d}.zip")
        if b: parts.append(parse(b))
        d += dt.timedelta(days=1)
    t = np.concatenate([p[0] for p in parts]); o = np.argsort(t)
    np.savez_compressed(f"{OUT}/{os.environ.get('KL_PREFIX', 'kl')}_{s}.npz", t=t[o], h=np.concatenate([p[1] for p in parts])[o], l=np.concatenate([p[2] for p in parts])[o], c=np.concatenate([p[3] for p in parts])[o])
    print(s, len(t), dt.datetime.utcfromtimestamp(t[o][0]), dt.datetime.utcfromtimestamp(t[o][-1]), flush=True)
