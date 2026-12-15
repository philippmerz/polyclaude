"""Build the decision table for touch-ladder backtests: one row per (market, 3h UTC slot T) where the strike is
untouched before T and a trade print exists in the 3h before T. No final-volume filter; every market of every closed
ladder event in data/ladder_events.json (crypto + equity). Nothing at or after T is used except the outcome column.
Columns: series, kind, coin, period, event, end, mid (market id), K, down, T, p (last YES print < T), age_s (T - print),
spot (crypto: 1m close before T), tau_h, rv7 (crypto: trailing 7d per-minute variance from 1m returns), x (normalised
distance |ln K/S| / sqrt(rv7 * tau_min)), yes (outcome), fee_rate.
Crypto touch state: Binance 1m highs/lows from the period start to T (exact). Equity: touched if any YES print >= 0.97
before T (approximation; exact RTH 1m history isn't available)."""
import json, os, glob, datetime as dt, re, sys
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/data"
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}
def pts(s):
    if not s: return None
    s = s.replace("Z", "+00:00").replace(" ", "T")
    if re.search(r"[+-]\d\d$", s): s += ":00"
    d = dt.datetime.fromisoformat(s); return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)
KL = {}
for c, s in COIN.items():
    z = np.load(f"{D}/kl_{s}.npz"); t = z["t"]; lc = np.log(z["c"])
    r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2
    cs = np.concatenate([[0], np.cumsum(r2)])
    KL[c] = dict(t=t, h=z["h"], l=z["l"], c=z["c"], cs=cs)
def rv7(k, i):   # per-minute variance over the 7d before index i
    W = 7 * 1440
    return (k["cs"][i] - k["cs"][max(0, i - W)]) / max(1, min(W, i))
def strike(m):
    g = (m.get("groupItemTitle") or "")
    q = (m.get("question") or "").lower()
    down = ("\u2193" in g) or ("dip" in q) or ("(low)" in q) or ("below" in q and "reach" not in q)
    num = re.search(r"([\d,]+(?:\.\d+)?)\s*(k)?", g.replace("$", ""))
    if not num: return None, down
    return float(num.group(1).replace(",", "")) * (1000 if num.group(2) else 1), down
def wstart(e, m, kind, period):
    end = pts(e["endDate"])
    if kind == "crypto" and period == "weekly": return end - dt.timedelta(days=7)
    if period == "monthly":
        x = (end - dt.timedelta(hours=12)).astimezone(ET); ws = dt.datetime(x.year, x.month, 1, tzinfo=ET).astimezone(UTC)
    else:
        x = end.astimezone(ET); mon = (x - dt.timedelta(days=x.weekday())).date()
        ws = dt.datetime(mon.year, mon.month, mon.day, tzinfo=ET).astimezone(UTC)
    if kind == "equity":
        c = pts(m.get("createdAt") or m.get("startDate"))
        if c and c > ws: ws = c
    return ws
EV = json.load(open(f"{D}/ladder_events.json"))
rows = []; miss = 0; capped = 0
for e in EV:
    s = e["series"]; base = s.split("-hit")[0]
    kind = "crypto" if base in COIN else "equity"
    period = "weekly" if "weekly" in s else "monthly"
    if period == "monthly" and "before" in e["slug"]: continue
    end = pts(e["endDate"])
    if not end: continue
    for m in e["markets"]:
        K, down = strike(m)
        if K is None: continue
        try: op = [float(x) for x in json.loads(m["outcomePrices"])]
        except Exception: continue
        if sorted(op) != [0.0, 1.0]: continue
        yes = int(op[0] == 1.0)
        fp = f"{D}/tapes/{m['conditionId']}.json"
        if not os.path.exists(fp): miss += 1; continue
        tp = json.load(open(fp)); capped += tp.get("capped", False)
        tr = sorted((int(a), (float(p) if int(oi) == 0 else 1 - float(p))) for a, p, oi, sz in tp["t"])
        if not tr: continue
        ta = np.array([a for a, _ in tr]); ya = np.array([y for _, y in tr])
        ws = wstart(e, m, kind, period); created = pts(m.get("createdAt") or m.get("startDate")) or ws
        fee = (m.get("feeSchedule") or {}).get("rate")
        fee = float(fee) if fee is not None else (0.01 if kind == "crypto" else 0.05)
        T0 = max(ws, created); T0 = T0.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=(3 - T0.hour % 3))
        if kind == "crypto":
            k = KL[base]; i0 = np.searchsorted(k["t"], ws.timestamp())
            hit_idx = np.where(k["l"][i0:] <= K)[0] if down else np.where(k["h"][i0:] >= K)[0]
            touch_t = k["t"][i0 + hit_idx[0]] if len(hit_idx) else 4e9
        else:
            hi = np.where(ya >= 0.97)[0]; touch_t = ta[hi[0]] + 1 if len(hi) else 4e9
        T = T0
        while T <= end - dt.timedelta(hours=6):
            Tt = T.timestamp()
            if Tt >= touch_t + (60 if kind == "crypto" else 0): break   # touched before T (crypto: candle closed)
            j = np.searchsorted(ta, Tt) - 1
            if j >= 0 and Tt - ta[j] <= 3 * 3600:
                r = dict(series=s, kind=kind, coin=base, period=period, event=e["slug"], end=end.timestamp(), mid=m["id"],
                         K=K, down=down, T=Tt, p=ya[j], age_s=Tt - ta[j], yes=yes, fee_rate=fee, tau_h=(end.timestamp() - Tt) / 3600)
                if kind == "crypto":
                    k = KL[base]; i = np.searchsorted(k["t"], Tt) - 1
                    S = k["c"][i]; v = rv7(k, i); r.update(spot=S, rv7=v, x=abs(np.log(K / S)) / np.sqrt(v * r["tau_h"] * 60),
                                                         wrong_side=(K < S) if not down else (K > S))
                rows.append(r)
            T += dt.timedelta(hours=3)
df = pd.DataFrame(rows)
df.to_pickle(f"{D}/legs.pkl")
print("rows", len(df), "markets", df.mid.nunique(), "events", df.event.nunique(), "missing tapes", miss, "capped tapes", capped)
print(df.groupby(["kind", "period"]).agg(rows=("mid", "size"), markets=("mid", "nunique"), events=("event", "nunique")))
