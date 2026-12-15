"""Quake bracket-kill study (cleaner). Weekly 'how many M6.5+' events: the k-th qualifying quake of the week
kills bracket str(k-1) for sure. Track that bracket's YES after origin: minutes until trades print YES<=0.03,
and stale profit taken by correct takers (sell YES / buy NO) bucketed by minutes after origin."""
import json, re, datetime as dt, httpx
from zoneinfo import ZoneInfo
from collections import defaultdict
import pmdata as P
ET = ZoneInfo("America/New_York"); UT = dt.UTC
Q = httpx.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params={"format":"geojson","starttime":"2026-05-25","endtime":"2026-12-15","minmagnitude":6.5}, timeout=60).json()["features"]
Q = sorted([(f["properties"]["time"]/1000, f["properties"]["mag"], f["properties"]["place"]) for f in Q])
slugs = sorted({e["slug"] for e in P.search("6.5 or above earthquakes", status="closed", n=80) if e.get("endDate","") >= "2026-06" and ("6pt5" in e["slug"] or "6-5" in e["slug"])})
B = [(0,2),(2,5),(5,10),(10,15),(15,30),(30,60),(60,240)]
rows = []
for s in slugs:
    ev = P.event(s)
    if not ev: continue
    m = re.search(r"between (\w+ \d+, \d{4}), 12:00 AM ET and (\w+ \d+, \d{4}), 11:59 PM ET", ev["markets"][0]["description"])
    if not m: continue
    a = dt.datetime.strptime(m.group(1), "%B %d, %Y").replace(tzinfo=ET).timestamp()
    b = (dt.datetime.strptime(m.group(2), "%B %d, %Y").replace(tzinfo=ET) + dt.timedelta(days=1)).timestamp()
    wq = [q for q in Q if a <= q[0] < b]
    mk = {mm["groupItemTitle"].strip(): mm for mm in ev["markets"]}
    for k, (T0, mag, place) in enumerate(wq, 1):
        kb = mk.get(str(k - 1))
        if not kb: continue
        yes = P.jl(kb["clobTokenIds"])[0]; rate = float((kb.get("feeSchedule") or {}).get("rate") or 0)
        tr = P.trades(kb["conditionId"], stop_before=T0 - 3600, max_pages=60)
        pre = [0.0, 0.0]; dead_at = None; prof = defaultdict(float); post = []
        for t in tr:
            ts = int(t["timestamp"]); y = float(t["price"]) if t["token_id"] == yes else 1 - float(t["price"]); sz = float(t["size"])
            if T0 - 1800 <= ts < T0: pre[0] += y*sz; pre[1] += sz
            if T0 <= ts <= T0 + 4*3600: post.append((ts, y, sz, (t["side"] == "SELL") == (t["token_id"] == yes), float(t["price"])))
        post.sort()
        for ts, y, sz, cor, p in post:
            dmin = (ts - T0) / 60
            if cor and y >= 0.03:
                for lo, hi in B:
                    if lo <= dmin < hi: prof[f"{lo}-{hi}"] += y*sz - rate*p*(1-p)*sz; break
        # dead_at: first time after which no trade prints YES > 0.05
        for i, (ts, y, *_r) in enumerate(post):
            if all(yy <= 0.05 for _, yy, *_ in post[i:]): dead_at = (ts - T0) / 60; break
        rows.append(dict(event=s, k=k, mag=mag, place=place, origin=dt.datetime.fromtimestamp(T0, UT).isoformat()[:16],
                         pre_yes=round(pre[0]/pre[1], 3) if pre[1] else None, dead_after_min=round(dead_at, 1) if dead_at is not None else None,
                         stale_profit_by_min={k_: round(v, 1) for k_, v in prof.items()}, total=round(sum(prof.values()), 1)))
        print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open("out/quake_kill.json", "w"), indent=0)
tot = defaultdict(float)
for r in rows:
    for k_, v in r["stale_profit_by_min"].items(): tot[k_] += v
print("TOTAL by minute bucket", {f"{lo}-{hi}": round(tot[f'{lo}-{hi}']) for lo, hi in B}, "n", len(rows))
ds = sorted(r["dead_after_min"] for r in rows if r["dead_after_min"] is not None and r["pre_yes"] and r["pre_yes"] > 0.1)
print("dead_after_min (pre_yes>0.1):", ds)
