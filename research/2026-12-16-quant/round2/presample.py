"""2024-09 .. 2025-05 crypto monthly ladders as an out-of-sample test of the frozen v1 rule (never used to design it).
Source: deep/data/old_ladders.json (gamma public-search closed events + taker-only data-api trades; NOT filtered on volume,
but search coverage is incomplete: 37 events), Binance 1m zips (high/low exact). Same decision table as build_legs.py:
slots on the 3h UTC grid, last (taker) print < T within 3h, untouched strictly before T, >= 6h to end, window = ET calendar month.
Fee: crypto ladders were fee-free in 2024-25; the 2026 rate 0.01 is applied anyway (conservative)."""
import sys, json, glob, zipfile, io, re, datetime as dt; sys.path.insert(0, "round2")
from r2lib import *
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
B = "../2026-12-16-deep/data/binance/"
KL = {}
for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"):
    a = []
    for f in sorted(glob.glob(B + f"{sym}-1m-*.zip")):
        z = zipfile.ZipFile(f); df = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 2, 3, 4])
        t = df[0].values; t = np.where(t > 4e12, t // 1000, t) // 1000; a.append(np.c_[t, df[2], df[3], df[4]])
    a = np.concatenate(a); a = a[np.argsort(a[:, 0])]
    lc = np.log(a[:, 3]); r2 = np.zeros(len(a)); r2[1:] = np.diff(lc) ** 2; cs = np.concatenate([[0], np.cumsum(r2)])
    KL[sym] = dict(t=a[:, 0], h=a[:, 1], l=a[:, 2], c=a[:, 3], cs=cs)
COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT", "ripple": "XRPUSDT"}
def pts(s):
    s = s.replace("Z", "+00:00").replace(" ", "T")
    if re.search(r"[+-]\d\d$", s): s += ":00"
    d = dt.datetime.fromisoformat(s); return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)
rows = []; skipped = dict(not_monthly=0, nostrike=0, notape=0)
for m in json.load(open("../2026-12-16-deep/data/old_ladders.json")):
    ev = m["ev"]
    mm = re.match(r"what-price-will-(\w+)-hit-in-(\w+)$", ev)
    if not mm or mm.group(1) not in COIN: skipped["not_monthly"] += 1; continue
    sym = COIN[mm.group(1)]; q = (m["q"] or "").lower(); down = ("dip" in q) or ("(low)" in q)
    g = (m["git"] or "").replace("$", "").replace(",", "").replace("\u2191", "").replace("\u2193", "").strip().lower()
    try: K = float(g.rstrip("k")) * (1000 if g.endswith("k") else 1)
    except Exception: skipped["nostrike"] += 1; continue
    if not m["t"]: skipped["notape"] += 1; continue
    end = pts(m["end"]); x = (end - dt.timedelta(hours=12)).astimezone(ET); ws = dt.datetime(x.year, x.month, 1, tzinfo=ET).astimezone(UTC)
    tr = sorted((a, (p if oi == 0 else 1 - p)) for a, p, oi, sz in m["t"]); ta = np.array([a for a, _ in tr]); ya = np.array([y for _, y in tr])
    k = KL[sym]; i0 = np.searchsorted(k["t"], ws.timestamp())
    hit = np.where(k["l"][i0:] <= K)[0] if down else np.where(k["h"][i0:] >= K)[0]
    touch_t = k["t"][i0 + hit[0]] if len(hit) else 4e9
    T = ws.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=3 - ws.hour % 3)
    while T <= end - dt.timedelta(hours=6):
        Tt = T.timestamp()
        if Tt >= touch_t + 60: break
        j = np.searchsorted(ta, Tt) - 1
        if j >= 0 and Tt - ta[j] <= 3 * 3600 and Tt > k["t"][0] + 7 * 86400:
            i = np.searchsorted(k["t"], Tt) - 1; S = k["c"][i]; W = 7 * 1440; v = (k["cs"][i] - k["cs"][max(0, i - W)]) / W; tau = (end.timestamp() - Tt) / 3600
            rows.append(dict(series="old-monthly", kind="crypto", coin=[c for c, s in COIN.items() if s == sym][0].replace("ripple", "xrp"), period="monthly",
                             event=ev, end=end.timestamp(), mid=m["cid"], K=K, down=down, T=Tt, p=ya[j], age_s=Tt - ta[j], yes=m["yes"], fee_rate=0.01,
                             tau_h=tau, spot=S, rv7=v, x=abs(np.log(K / S)) / np.sqrt(v * tau * 60), wrong_side=(K < S) if not down else (K > S), vol=m["vol"] or 0.0))
        T += dt.timedelta(hours=3)
O = pd.DataFrame(rows); print("skipped", skipped, "rows", len(O), "markets", O.mid.nunique(), "events", O.event.nunique())
# event label should be unique per (coin, month): the slug has no year; make it so
O["event"] = O.event + "|" + pd.to_datetime(O.end, unit="s").dt.strftime("%Y")
O["wk"] = pd.to_datetime(O.end, unit="s").dt.strftime("%G-W%V"); O["half"] = "pre"
O = price(O, 0.01); O.to_pickle(D + "/r2_presample_legs.pkl")
P = make_pairs(O); print(desc(P, "PRE-SAMPLE spec v1 rule (crypto monthly, 2024-10..2025-05)")); P.to_pickle(D + "/r2_presample_pairs.pkl")
print(P.groupby("coin").ret.agg(["mean", "size"]).round(3).to_string()); print(P[["event", "ret", "yu", "yd"]].round(2).to_string())
# calibration: first in-band slot per market
F = O[(O.p >= .5) & (O.p < .7)].sort_values("T").groupby("mid").first()
print("pre-sample in-band legs (first slot): n %d touch %.3f vs p %.3f; up touch %.3f (n %d) down touch %.3f (n %d)" % (len(F), F.yes.mean(), F.p.mean(), F[~F.down].yes.mean(), (~F.down).sum(), F[F.down].yes.mean(), F.down.sum()))
