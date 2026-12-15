"""Audit of the complete-universe touch result.
(a) Outcome vs Binance: for every crypto market in legs.pkl, recompute touch over [window start, end] from 1m highs/lows
    and compare with the Gamma outcome (catches window/strike/direction parsing errors).
(b) Reconciliation with the earlier +30%/week pair result: restrict to the 600 markets the Nov-30 study sampled
    (>= $5k final volume, random 600 with a snapshot in [0.45,0.92)) and see whether that subset alone produces it.
(c) Final-volume dependence: leg returns by final-volume tercile (shows the look-ahead channel)."""
import json, os, numpy as np, pandas as pd, datetime as dt
from build_legs import KL, COIN, pts, wstart, strike, EV  # reuses the exact same parsing
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
L = pd.read_pickle(f"{D}/legs.pkl"); L = L[L.K > 0]
ev_by = {e["slug"]: e for e in EV}
mk = {}
for e in EV:
    for m in e["markets"]: mk[m["id"]] = (e, m)
bad = []; n = 0
for mid, g in L[L.kind == "crypto"].groupby("mid"):
    e, m = mk[mid]; base = e["series"].split("-hit")[0]; period = "weekly" if "weekly" in e["series"] else "monthly"
    ws = wstart(e, m, "crypto", period); end = pts(e["endDate"]); k = KL[base]
    i0, i1 = np.searchsorted(k["t"], [ws.timestamp(), end.timestamp()])
    K = g.K.iloc[0]; down = g.down.iloc[0]
    touched = (k["l"][i0:i1].min() <= K) if down else (k["h"][i0:i1].max() >= K)
    n += 1
    if int(touched) != int(g.yes.iloc[0]): bad.append((e["slug"], m["question"], K, down, int(touched), int(g.yes.iloc[0])))
print(f"(a) crypto markets checked {n}, outcome != Binance touch: {len(bad)}")
for b in bad[:10]: print("   ", b)
old = {json.loads(l)["id"] for l in open(os.path.join(os.path.dirname(D), "..", "2026-11-30-niche-hunt", "touch_trades.jsonl"))}
L["old600"] = L.mid.isin(old)
vol = {m["id"]: float(m.get("volumeNum") or 0) for e in EV for m in e["markets"]}
L["vol"] = L.mid.map(vol)
L["v"] = np.minimum(0.999, (1 - L.p) + 0.01); L["cost"] = L.v + L.fee_rate * L.v * (1 - L.v); L["pay"] = 1 - L.yes
X = L[(L.kind == "crypto") & (L.p >= 0.5) & (L.p < 0.9) & ((L["T"] // 3600) % 6 == 0)]
for lab, g in [("old600 subset", X[X.old600]), ("not in old600", X[~X.old600]), ("vol>=5k", X[X.vol >= 5000]), ("vol<5k", X[X.vol < 5000])]:
    print(f"(b) {lab:14s} legs {len(g):5d} markets {g.mid.nunique():4d} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f}  pooled ret/$ {g.pay.sum()/g.cost.sum()-1:+.3f}")
X = X.assign(vt=pd.qcut(X.vol.rank(method="first"), 3, labels=["low", "mid", "high"]))
for t, g in X.groupby("vt", observed=True):
    print(f"(c) final-volume tercile {t}: legs {len(g)} touch {g.yes.mean():.3f} vs p {g.p.mean():.3f} ret/$ {g.pay.sum()/g.cost.sum()-1:+.3f}")
