"""Quake-count markets (weekly M5.5+ and M6.5+ worldwide, USGS-resolved): (A) model-based fair value vs the market at
3h slots, (B) reaction of the killed bracket around each qualifying quake vs USGS first publication.
No look-ahead: at slot T the model uses only events published by T (first USGS origin product time, first magnitude),
a revision model and a remaining-count distribution fitted on data strictly before T.
Fill model: last YES print before T (<= 6h old) +/- 0.02 slippage (thin books), fee 0.01*v*(1-v)."""
import json, re, os, datetime as dt, numpy as np, pandas as pd, sys
import urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/data"
UTC = dt.timezone.utc
U = json.load(open(f"{D}/usgs.json"))
# long history of final magnitudes for the remaining-count distribution
if not os.path.exists(f"{D}/usgs_hist.json"):
    H = []
    for y in range(2005, 2025):
        j = json.load(urllib.request.urlopen("https://earthquake.usgs.gov/fdsnws/event/1/query?" + urllib.parse.urlencode(dict(format="geojson", starttime=f"{y}-01-01", endtime=f"{y+1}-01-01", minmagnitude=5.5)), timeout=120))
        H += [(f["properties"]["time"] / 1000, f["properties"]["mag"]) for f in j["features"]]
    json.dump(H, open(f"{D}/usgs_hist.json", "w"))
H = json.load(open(f"{D}/usgs_hist.json"))
allq = sorted([(t, m) for t, m in H] + [(u["time"], u["mag"]) for u in U if u["mag"] >= 5.5])
QT = np.array([t for t, m in allq]); QM = np.array([m for t, m in allq])
pub = [u for u in U if u.get("first_pub")]
E = json.load(open(f"{D}/quake_events.json"))
MON = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
def window(e):
    s = re.search(r"(january|february|march|april|may|june|july|august|september|october|november|december)-(\d+)-(january|february|march|april|may|june|july|august|september|october|november|december)-(\d+)", e["slug"])
    end = dt.datetime.fromisoformat(e["endDate"].replace("Z", "+00:00"))
    y = end.year
    a = dt.datetime(y if MON[s.group(1)] <= end.month else y - 1, MON[s.group(1)], int(s.group(2)), tzinfo=UTC)
    b = dt.datetime(y, MON[s.group(3)], int(s.group(4)), tzinfo=UTC) + dt.timedelta(days=1)
    return a.timestamp(), b.timestamp()
def bracket(g):
    g = g.replace("\u2264", "<=").replace("\u2265", ">=").lower().strip()
    m = re.match(r"(<=|less than|fewer than)\s*(\d+)", g)
    if m: return (0, int(m.group(2)) - (1 if m.group(1) != "<=" else 0))
    m = re.match(r"(>|more than)\s*(\d+)", g)
    if m: return (int(m.group(2)) + 1, 10**6)
    m = re.match(r"(>=)\s*(\d+)", g)
    if m: return (int(m.group(2)), 10**6)
    m = re.match(r"(\d+)\s*[-\u2013]\s*(\d+)", g)
    if m: return (int(m.group(1)), int(m.group(2)))
    m = re.match(r"(\d+)$", g)
    if m: return (int(m.group(1)), int(m.group(1)))
    return None
def revision_prob(first_mag, thr, T):
    """P(final >= thr | first_mag), from events published before T-14d (final mags settled)."""
    d = first_mag - thr
    X = [(u["first_mag"] - thr, u["mag"] >= thr) for u in pub if u["first_pub"] < T - 14 * 86400 and abs(u["first_mag"] - thr - d) <= 0.05 and u["first_mag"] == u["first_mag"]]
    if len(X) < 15: return 1.0 if d >= 0 else 0.0
    return (sum(x[1] for x in X) + 0.5) / (len(X) + 1)
def remaining_dist(thr, dur, T, nmax=60):
    """Empirical distribution of counts of M>=thr in windows of length dur, windows ending before T (10y)."""
    starts = np.arange(T - 10 * 365 * 86400, T - dur, 6 * 3600)
    sel = QM >= thr; t = QT[sel]
    cnt = np.searchsorted(t, starts + dur) - np.searchsorted(t, starts)
    return np.bincount(np.minimum(cnt, nmax), minlength=nmax + 1) / len(cnt)
rows = []; react = []
for e in E:
    thr = 5.5 if e["series"] == "5-5-earthquake" else 6.5
    try: ws, we = window(e)
    except Exception: continue
    mk = []
    for m in e["markets"]:
        b = bracket(m["groupItemTitle"] or "")
        try: op = [float(x) for x in json.loads(m["outcomePrices"])]
        except Exception: continue
        if b is None or sorted(op) != [0.0, 1.0]: continue
        fp = f"{D}/tapes/{m['conditionId']}.json"
        if not os.path.exists(fp): continue
        tr = sorted((int(a), float(p) if int(oi) == 0 else 1 - float(p)) for a, p, oi, *_ in json.load(open(fp)))
        mk.append(dict(b=b, yes=int(op[0] == 1.0), ta=np.array([x[0] for x in tr]), ya=np.array([x[1] for x in tr]), vol=float(m["volumeNum"] or 0)))
    if not mk: continue
    final = sum(1 for u in U if ws <= u["time"] < we and u["mag"] >= thr)
    T = (int(min(x["ta"].min() for x in mk if len(x["ta"])) // 10800) + 1) * 10800
    while T < we - 3600:
        known = [u for u in pub if ws <= u["time"] < T and u["first_pub"] <= T and u["first_mag"] >= thr - 0.3]
        probs = [revision_prob(u["first_mag"], thr, T) for u in known]
        kd = np.array([1.0])
        for p in probs: kd = np.convolve(kd, [1 - p, p])
        rd = remaining_dist(thr, we - T + 1200, T)   # +20 min for quakes not yet published
        tot = np.convolve(kd, rd)
        for x in mk:
            j = np.searchsorted(x["ta"], T) - 1
            if j < 0 or T - x["ta"][j] > 6 * 3600: continue
            lo, hi = x["b"]; fair = tot[lo:min(hi, len(tot) - 1) + 1].sum()
            lastpub = max([u["first_pub"] for u in known if u["first_mag"] >= thr - 0.3] or [0])
            rows.append(dict(event=e["slug"], thr=thr, T=T, lo=lo, hi=hi, p=x["ya"][j], fair=fair, yes=x["yes"], known=len(known), final=final, tau_h=(we - T) / 3600, print_t=x["ta"][j], lastpub=lastpub, nk=sum(probs)))
        T += 10800
    # (B) reactions: each final M>=thr quake in the window
    qs = sorted([u for u in pub if ws <= u["time"] < we and u["mag"] >= thr], key=lambda u: u["time"])
    for k, u in enumerate(qs):
        # bracket killed by this quake: the one whose upper bound == k (count before this quake)
        for x in mk:
            if x["b"][1] != k or not len(x["ta"]): continue
            ta, ya = x["ta"], x["ya"]
            j0 = np.searchsorted(ta, u["time"]) - 1
            if j0 < 0: continue
            pre = ya[j0]
            if pre < 0.05: continue
            after = [(t - u["time"], y) for t, y in zip(ta, ya) if t >= u["time"]]
            first_move = next((dt_ for dt_, y in after if y <= pre * 0.5 or y <= pre - 0.15), None)
            px = lambda s: next((y for d_, y in reversed(after) if d_ <= s), pre)
            react.append(dict(event=e["slug"], thr=thr, k=k, mag=u["mag"], first_mag=u["first_mag"], pub_delay=(u["first_pub"] - u["time"]) / 60,
                              pre=pre, move_min=None if first_move is None else first_move / 60,
                              p5=px(300), p10=px(600), p15=px(900), p20=px(1200), p30=px(1800), p60=px(3600), vol=x["vol"]))
R = pd.DataFrame(rows); Q = pd.DataFrame(react)
R.to_pickle(f"{D}/quake_rows.pkl"); Q.to_pickle(f"{D}/quake_react.pkl")
print("rows", len(R), "events", R.event.nunique() if len(R) else 0)
def ll(p, y): p = np.clip(p, 0.01, 0.99); return -(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()
for thr, g in R.groupby("thr"):
    print(f"\n== M{thr}: rows {len(g)} events {g.event.nunique()} | log-loss market {ll(g.p, g.yes):.4f} model {ll(g.fair, g.yes):.4f} blend {ll(0.5*g.p+0.5*g.fair, g.yes):.4f}")
    rng = np.random.default_rng(0)
    for gate in (0.04, 0.08, 0.12, 0.2):
        tr = []
        for _, r in g.iterrows():
            vy = min(0.99, r.p + 0.02); vn = min(0.99, 1 - r.p + 0.02)
            cy = vy + 0.01 * vy * (1 - vy); cn = vn + 0.01 * vn * (1 - vn)
            if r.fair - cy >= gate: tr.append((r.event, r.yes / cy - 1, r.fair - cy))
            elif (1 - r.fair) - cn >= gate: tr.append((r.event, (1 - r.yes) / cn - 1, (1 - r.fair) - cn))
        if not tr: print(f"  gate {gate}: no trades"); continue
        T_ = pd.DataFrame(tr, columns=["event", "ret", "edge"])
        ev = T_.groupby("event").ret.mean().values
        b = ev[rng.integers(0, len(ev), (10000, len(ev)))].mean(1)
        print(f"  gate {gate:.2f}: trades {len(T_)} events {len(ev)} mean ret/$ per trade {T_.ret.mean():+.3f} event-mean {ev.mean():+.3f} CI90 [{np.quantile(b,.05):+.3f},{np.quantile(b,.95):+.3f}] mean claimed edge {T_.edge.mean():.3f}")
if len(Q):
    print("\n== (B) killed-bracket reaction (YES price of the bracket a new quake kills)")
    for thr, g in Q.groupby("thr"):
        print(f"M{thr}: quakes {len(g)}, pre-price median {g.pre.median():.2f}; USGS first-pub median {g.pub_delay.median():.1f} min; "
              f"first big move median {g.move_min.median():.1f} min (n moved {g.move_min.notna().sum()}); moved before USGS pub: {(g.move_min < g.pub_delay).sum()}")
        print("   median YES of killed bracket at +5/10/15/20/30/60 min:", [round(g[c].median(), 3) for c in ("p5", "p10", "p15", "p20", "p30", "p60")])
        print(g[["event", "k", "mag", "first_mag", "pub_delay", "pre", "move_min", "p5", "p10", "p20", "p60"]].round(2).tail(12).to_string(index=False))
