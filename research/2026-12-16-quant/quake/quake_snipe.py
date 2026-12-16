"""Quake sniping would-be-fill study (round 3, 16 Dec 2026). Reads only data/ (USGS catalog w/ first publication, closed
weekly M5.5+/M6.5+ count events and their trade tapes, ALL events of both series, no volume filter).
Strategy S: at t_d = origin + L (L = hypothetical source->decision latency), if the quake's FIRST magnitude >= thr+delta,
buy NO on the bracket whose upper bound == (number of qualifying quakes known at t_d earlier in the window), i.e. the
bracket this quake kills. Fill A (optimistic) = last print before t_d; fill B (primary) = first print at/after t_d
(<=10 min), both +1c haircut, fee = rate*c*(1-c) with the market's recorded feeSchedule rate (default 0.01; sens 0.05).
Gate fixed ex ante: trade only if NO cost <= 0.95. Outcome = the market's actual resolution. Variants: L x delta x thr.
Bootstrap by quake (cluster), Bonferroni over all variants."""
from zoneinfo import ZoneInfo
import json, re, os, sys, datetime as dt, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/data"; UTC = dt.timezone.utc
U = json.load(open(f"{D}/usgs.json")); E = json.load(open(f"{D}/quake_events.json"))
MON = {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
mre = "|".join(MON)
def window(e):
    s = re.search(rf"({mre})-(\d+)-({mre})-(\d+)", e["slug"]); end = dt.datetime.fromisoformat(e["endDate"].replace("Z", "+00:00")); y = end.year
    ET = ZoneInfo("America/New_York")   # market rules: 12:00 AM ET first day .. 11:59 PM ET last day (checked in a market description)
    a = dt.datetime(y if MON[s.group(1)] <= end.month else y - 1, MON[s.group(1)], int(s.group(2)), tzinfo=ET)
    b = dt.datetime(y, MON[s.group(3)], int(s.group(4)), tzinfo=ET) + dt.timedelta(days=1)
    return a.timestamp(), b.timestamp()
def bracket(g):
    g = (g or "").replace("\u2264", "<=").replace("\u2265", ">=").lower().strip()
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
pub = [u for u in U if u.get("first_pub") and u.get("first_mag") == u.get("first_mag")]
# ---------- 1. latency + revisions (USGS) ----------
print("== USGS first-publication delay and first->final magnitude revisions (catalog 2025-01..2026-12, M>=5.0 final)")
for thr in (5.5, 6.5):
    q = [u for u in pub if u["mag"] >= thr]
    d = np.array([(u["first_pub"] - u["time"]) / 60 for u in q])
    print(f"final M>={thr}: n={len(q)} pub delay min: p10 {np.percentile(d,10):.1f} p25 {np.percentile(d,25):.1f} median {np.median(d):.1f} p75 {np.percentile(d,75):.1f} p90 {np.percentile(d,90):.1f}; share <=3 min {np.mean(d<=3):.2f}, <=5 min {np.mean(d<=5):.2f}")
    for delta in (0.0, 0.1, 0.2, 0.3):
        trig = [u for u in pub if u["first_mag"] >= thr + delta and u["time"] >= 1735689600]
        fp = [u for u in trig if u["mag"] < thr]
        miss = [u for u in pub if u["mag"] >= thr and u["first_mag"] < thr + delta]
        print(f"  trigger first_mag>={thr+delta:.1f}: n={len(trig)}, false positives (final<{thr}): {len(fp)} ({len(fp)/max(1,len(trig)):.1%}); finals>={thr} missed by trigger: {len(miss)} of {len(q)} ({len(miss)/len(q):.1%})")
    allfirst = np.array([u["first_mag"] for u in pub if abs(u["first_mag"] - thr) <= 0.25]); fin = np.array([u["mag"] for u in pub if abs(u["first_mag"] - thr) <= 0.25])
    print(f"  |first-thr|<=0.25: n={len(allfirst)}; mean revision (final-first) {np.mean(fin-allfirst):+.3f}, sd {np.std(fin-allfirst):.3f}, share revised >=0.1 {np.mean(abs(fin-allfirst)>=0.095):.2f}")
# ---------- 2. would-be fills ----------
def yprice(tape):
    tr = sorted((int(a), float(p) if int(oi) == 0 else 1 - float(p), float(sz), int((int(oi) == 1 and sd == "BUY") or (int(oi) == 0 and sd == "SELL"))) for a, p, oi, sz, sd, *_ in tape)
    return np.array([x[0] for x in tr]), np.array([x[1] for x in tr]), np.array([x[2] for x in tr]), np.array([x[3] for x in tr])
mk_by_ev = []
for e in E:
    thr = 5.5 if e["series"] == "5-5-earthquake" else 6.5
    try: ws, we = window(e)
    except Exception: continue
    mk = []
    for m in e["markets"]:
        b = bracket(m["groupItemTitle"])
        try: op = [float(x) for x in json.loads(m["outcomePrices"])]
        except Exception: continue
        fp = f"{D}/tapes/{m['conditionId']}.json"
        if b is None or sorted(op) != [0.0, 1.0] or not os.path.exists(fp): continue
        ta, ya, sa, na = yprice(json.load(open(fp)))
        fs = m.get("feeSchedule") or {}
        mk.append(dict(b=b, yes=int(op[0] == 1.0), ta=ta, ya=ya, sa=sa, na=na, rate=fs.get("rate", 0.01) if fs else 0.01))
    mk_by_ev.append((e["slug"], thr, ws, we, mk))
LS = [60, 180, 300, 480, 720, "U"]; DEL = [0.0, 0.2]
def run(thr, L, delta, rate_override=None, fill="B", haircut=0.01, gate=0.95):
    out = []
    for slug, t_, ws, we, mk in mk_by_ev:
        if t_ != thr or not mk: continue
        qs = sorted([u for u in pub if ws <= u["time"] < we], key=lambda u: u["time"])
        for q in qs:
            if q["first_mag"] < thr + delta: continue
            tdf = (lambda u: max(u["first_pub"], u["time"]) + 30) if L == "U" else (lambda u: u["time"] + L)
            td = tdf(q)
            kprior = sum(1 for u in qs if u is not q and tdf(u) <= td and u["first_mag"] >= thr + delta)
            # prior quakes with first_mag>=thr that we know of (decision-time knowledge, same rule as trigger)
            x = next((x for x in mk if x["b"][1] == kprior and len(x["ta"])), None)
            if x is None: continue
            j = np.searchsorted(x["ta"], td, side="right") - 1
            if fill == "D":   # first print at/after td in which a taker BOUGHT NO (= real NO-buy fills; cost is that print's NO price)
                cand = np.where((x["ta"] >= td) & (x["ta"] <= td + 600) & (x["na"] == 1))[0]
                if not len(cand): continue
                j2 = cand[0]; y = x["ya"][j2]; age = x["ta"][j2] - td; psz = x["sa"][j2]
            elif fill == "A":
                if j < 0: continue
                y = x["ya"][j]; age = td - x["ta"][j]
            else:
                j2 = j + 1
                if j2 >= len(x["ta"]) or x["ta"][j2] - td > 600: continue
                y = x["ya"][j2]; age = x["ta"][j2] - td
            cost = 1 - y + haircut
            if cost > gate or cost >= 0.995: continue
            rate = rate_override if rate_override is not None else x["rate"]
            fee = rate * cost * (1 - cost)
            win = 1 - x["yes"]
            lo = np.searchsorted(x["ta"], td - 120); hi = np.searchsorted(x["ta"], td + 300)
            depth = x["sa"][lo:hi].sum()
            out.append(dict(event=slug, qid=q["id"], mag=q["first_mag"], final=q["mag"], k=kprior, cost=cost, win=win, net=win - cost - fee, age=age, depth=depth, pre=y, psz=psz if fill == 'D' else np.nan, t0=q['time']))
    return pd.DataFrame(out)
rng = np.random.default_rng(12345)
def boot(df, B=20000):
    g = df.groupby("qid").net.agg(["sum", "count"]); s, c = g["sum"].values, g["count"].values
    idx = rng.integers(0, len(s), (B, len(s)))
    m = s[idx].sum(1) / c[idx].sum(1)
    return m
print("\n== would-be fills: net c/share per trade (NO on killed bracket), clusters = quake; bar = +4c")
res = []
for thr in (6.5, 5.5):
    for fill in ("D", "B", "A"):
        for delta in DEL:
            for L in LS:
                df = run(thr, L, delta, fill=fill)
                if len(df) < 5: print(f"M{thr} fill{fill} d{delta} L{L}s: n={len(df)}"); continue
                m = boot(df); net = df.net.mean()
                p_le0 = np.mean(m <= 0); p_le4 = np.mean(m <= 0.04)
                res.append((thr, fill, delta, L, len(df), df.qid.nunique(), net, np.quantile(m, .05), np.quantile(m, .95), p_le0, p_le4, df.win.mean(), df.cost.mean()))
R = pd.DataFrame(res, columns="thr fill delta L n quakes net lo90 hi90 p_le0 p_le4 hit cost".split())
R["p_le0_bonf"] = np.minimum(1, R.p_le0 * len(R)); R["p_le4_bonf"] = np.minimum(1, R.p_le4 * len(R))
pd.set_option("display.width", 250); print(R.round(3).to_string(index=False)); print("variants:", len(R))
R.to_csv(f"{HERE}/snipe_results.csv", index=False)
# detail for primary-ish: thr 6.5 fill B
for (thr, fill, delta, L) in ((6.5, "D", 0.0, "U"), (6.5, "D", 0.0, 300), (6.5, "D", 0.0, 180)):
    df = run(thr, L, delta, fill=fill)
    print(f"\n-- detail M{thr} fill{fill} d{delta} L{L}: n {len(df)}, quakes {df.qid.nunique()}, hit {df.win.mean():.2f}, mean cost {df.cost.mean():.3f}, mean net {df.net.mean():+.3f}, median print age {df.age.median():.0f}s, depth(sh within -2/+5min) median {df.depth.median():.0f}")
    print("   false positives (final<thr) among trades:", int((df.final < thr).sum()), "losing trades:", int((df.win == 0).sum()), "mean net winners/losers", round(df[df.win==1].net.mean(),3), round(df[df.win==0].net.mean(),3) if (df.win==0).any() else None)
    print("   net by cost bucket:", df.groupby(pd.cut(df.cost, [0, .5, .8, .9, .95])).net.agg(["size", "mean"]).round(3).to_dict("index"))
# fee sensitivity
for r_ in (0.0, 0.05):
    df = run(6.5, "U", 0.0, rate_override=r_, fill="D"); print(f"fee rate {r_}: M6.5 D U net {df.net.mean():+.3f} n {len(df)}")
# ---------- 3. repricing speed from prints (all qualifying quakes, killed bracket), measured vs origin and vs USGS pub ----------
rows = []
for slug, thr, ws, we, mk in mk_by_ev:
    qs = sorted([u for u in pub if ws <= u["time"] < we and u["mag"] >= thr], key=lambda u: u["time"])
    for k, u in enumerate(qs):
        x = next((x for x in mk if x["b"][1] == k and len(x["ta"])), None)
        if x is None: continue
        j0 = np.searchsorted(x["ta"], u["time"], side="right") - 1
        if j0 < 0: continue
        pre = x["ya"][j0]
        if pre < 0.10: continue
        row = dict(thr=thr, pre=pre, pub=(u["first_pub"] - u["time"]) / 60)
        for s in (60, 120, 180, 300, 600):
            jj = np.searchsorted(x["ta"], u["time"] + s, side="right") - 1; row[f"y{s}"] = x["ya"][jj]
        h = [(t - u["time"]) / 60 for t, y in zip(x["ta"][j0 + 1:], x["ya"][j0 + 1:]) if y <= pre * 0.5]
        row["half"] = h[0] if h else np.nan
        rows.append(row)
Q = pd.DataFrame(rows)
print("\n== repricing of the killed bracket (pre-quake YES >= 0.10), n per thr:")
for thr, g in Q.groupby("thr"):
    print(f"M{thr}: n {len(g)} median pre {g.pre.median():.2f}; frac of pre-price already gone (1 - y/pre, median) at +1/2/3/5/10 min:",
          [round(float((1 - g[f'y{s}'] / g.pre).median()), 2) for s in (60, 120, 180, 300, 600)],
          f"| mean frac {[round(float((1 - g[f'y{s}'] / g.pre).mean()), 2) for s in (60,120,180,300,600)]}; time to half-price median {g.half.median():.1f} min, p25 {g.half.quantile(.25):.1f}; half-price before USGS pub: {(g.half < g.pub).mean():.2f}")
Q.to_csv(f"{HERE}/snipe_repricing.csv", index=False)

# ---------- 4. extra audit on the realistic variant (M6.5, delta 0, fill D, USGS-triggered) ----------
print("\n== AUDIT extras")
ok = tot = 0
for slug, thr, ws, we, mk in mk_by_ev:
    if not mk: continue
    cnt = sum(1 for u in U if ws <= u["time"] < we and u["mag"] >= thr)
    yes = [x for x in mk if x["yes"] == 1]
    if len(yes) == 1:
        tot += 1; ok += yes[0]["b"][0] <= cnt <= yes[0]["b"][1]
print(f"window/count check: USGS final count (ET windows) falls in the resolved-YES bracket for {ok}/{tot} events")
for (thr, L, dl) in ((6.5, "U", 0.0), (6.5, 300, 0.0)):
    df = run(thr, L, dl, fill="D"); df["week"] = df.event
    wk = df.groupby("week").net.agg(["sum", "count"]); s_, c_ = wk["sum"].values, wk["count"].values
    idx = rng.integers(0, len(s_), (20000, len(s_))); m = s_[idx].sum(1) / c_[idx].sum(1)
    print(f"M{thr} D L={L}: week-cluster bootstrap (n weeks {len(wk)}) mean {df.net.mean():+.3f} CI90 [{np.quantile(m,.05):+.3f},{np.quantile(m,.95):+.3f}]")
    df = df.sort_values("t0"); h = len(df) // 2
    print(f"   halves by time: first {df.net.iloc[:h].mean():+.3f} (n {h}), second {df.net.iloc[h:].mean():+.3f} (n {len(df)-h}); drop worst loser: {df.net.drop(df.net.idxmin()).mean():+.3f}; leave-top3-winners-out {df.net.sort_values().iloc[:-3].mean():+.3f}")
    print(f"   D-print size (shares) median {df.psz.median():.0f} p25 {df.psz.quantile(.25):.0f} p75 {df.psz.quantile(.75):.0f}; print age median {df.age.median():.0f}s")
    # dollars at account-sized bets: shares = min(print size, 19$/cost); trades per year ~ n over the ~51 weeks of data
    sh = np.minimum(df.psz, 19 / df.cost); usd = (sh * df.net).sum()
    span = (df.t0.max() - df.t0.min()) / 86400 / 365
    print(f"   would-be $ at <= $19/bet capped by that print's size: total ${usd:.0f} over {df.t0.min():.0f}..; per year ~${usd/span:.0f}; if only awake 25% of the time: ~${usd/span*0.25:.0f}/yr; server $96/yr")
