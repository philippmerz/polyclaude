"""Quake sniping: origin time vs USGS first publication vs first Polymarket reaction.
For each M6.5+ quake (USGS), find PM weekly 6.5+/5.5+ count events covering it and measure the first 60s bucket
where any bracket's YES price moves >= 0.08 vs the pre-quake 30-min VWAP, plus stale profit in 'killed' brackets
(brackets whose count range is now exceeded) traded after USGS publication."""
import json, re, datetime as dt, httpx
from collections import defaultdict
import pmdata as P
UT = dt.UTC
q = httpx.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params={"format":"geojson","starttime":"2026-06-01","endtime":"2026-12-15","minmagnitude":6.5}, timeout=60).json()["features"]
def first_pub(eid):
    d = P._get("https://earthquake.usgs.gov/fdsnws/event/1/query", {"eventid": eid, "format": "geojson", "includesuperseded": "true"})
    times = []
    for prods in (d.get("properties", {}).get("products") or {}).values():
        for pr in prods:
            if pr.get("type") in ("origin", "phase-data") and pr.get("updateTime"): times.append(pr["updateTime"])
    return min(times) / 1000 if times else None
evs = []
for e in P.search("6.5 or above earthquakes", status="closed", n=80) + P.search("5.5 or above earthquakes", status="closed", n=80):
    if e.get("endDate", "") >= "2026-06": evs.append(e["slug"])
evs = sorted(set(evs))
evd = {s: P.event(s) for s in evs}
out = []
for f in sorted(q, key=lambda f: f["properties"]["time"]):
    p = f["properties"]; T0 = p["time"] / 1000; pub = first_pub(f["id"])
    for s, ev in evd.items():
        if not ev: continue
        st_ = dt.datetime.fromisoformat(ev["startDate"].replace("Z", "+00:00")).timestamp() if ev.get("startDate") else 0
        m = re.search(r"(\w+)-(\d+)-(\w+)-(\d+)", s.split("earthquakes-")[-1].replace("worldwide-", ""))
        en = dt.datetime.fromisoformat(ev["endDate"].replace("Z", "+00:00")).timestamp()
        if not (en - 8 * 86400 < T0 < en): continue
        if "6pt5" not in s and "6-5" not in s and p["mag"] < 5.5: continue
        best = None; killed_profit = 0.0; firsts = []
        for mk in ev["markets"]:
            toks = P.jl(mk["clobTokenIds"]); pr = [float(x) for x in P.jl(mk["outcomePrices"])]
            if len(pr) != 2: continue
            tr = P.trades(mk["conditionId"], stop_before=T0 - 3600, max_pages=60)
            yes = toks[0]; b = defaultdict(lambda: [0.0, 0.0]); pre = [0.0, 0.0]
            for t in tr:
                ts = int(t["timestamp"]); y = float(t["price"]) if t["token_id"] == yes else 1 - float(t["price"])
                if T0 - 1800 <= ts < T0: pre[0] += y * float(t["size"]); pre[1] += float(t["size"])
                if T0 <= ts <= T0 + 4 * 3600: k = int((ts - T0) // 60); b[k][0] += y * float(t["size"]); b[k][1] += float(t["size"])
                # killed bracket: resolved NO, YES traded >=0.03 after publication by a correct taker (sold YES / bought NO)
                if pr[0] < 0.01 and pub and pub <= ts <= T0 + 6 * 3600 and y >= 0.03 and ((t["side"] == "SELL") == (t["token_id"] == yes)):
                    killed_profit += y * float(t["size"])
            if pre[1] == 0: continue
            pv = pre[0] / pre[1]
            for k in sorted(b):
                if abs(b[k][0] / b[k][1] - pv) >= 0.08: firsts.append(k); break
        out.append(dict(quake=p["place"], mag=p["mag"], origin=dt.datetime.fromtimestamp(T0, UT).isoformat()[:19],
                        usgs_pub_delay_min=round((pub - T0) / 60, 1) if pub else None, event=s,
                        first_move_min=min(firsts) if firsts else None, killed_bracket_profit_after_pub=round(killed_profit, 2)))
        print(json.dumps(out[-1]), flush=True)
json.dump(out, open("out/quake_lag.json", "w"), indent=0)
