"""Quake-count markets: closed events of the weekly M5.5+ / M6.5+ count series and their tapes (Polymarket via the
NL proxy only), plus the USGS catalog (M>=5.0, 2025-01..now) with each event's first-publication time and first
magnitude (ComCat detail with includesuperseded). Output in data/ (gitignored).
Usage: .venv/bin/python fetch_quake.py pm|usgs"""
import json, os, sys, time, asyncio, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import _paths  # noqa
import httpx
OUT = Path(__file__).resolve().parent / "data"; (OUT / "tapes").mkdir(parents=True, exist_ok=True)
P = os.environ["POLYCLAUDE_PROXY"]
SERIES = ["5-5-earthquake", "6pt5-earthquake-weekly"]
def pm():
    c = httpx.Client(proxy=P, timeout=60); ev = []
    for s in SERIES:
        off = 0
        while True:
            got = c.get("https://gamma-api.polymarket.com/events", params=dict(series_slug=s, closed="true", limit=100, offset=off)).json()
            for e in got:
                ev.append(dict(series=s, slug=e["slug"], startDate=e.get("startDate"), endDate=e.get("endDate"),
                               markets=[{k: m.get(k) for k in ("id", "conditionId", "groupItemTitle", "outcomePrices", "createdAt", "closedTime", "volumeNum", "feeSchedule", "description")} for m in e["markets"]]))
            off += 100
            if len(got) < 100: break
        print(s, sum(e["series"] == s for e in ev), flush=True)
    json.dump(ev, open(OUT / "quake_events.json", "w"))
    for e in ev:
        for m in e["markets"]:
            fp = OUT / "tapes" / f"{m['conditionId']}.json"
            if fp.exists(): continue
            rows = []; cur = None
            for _ in range(40):
                prm = dict(condition=m["conditionId"], limit=500)
                if cur: prm["cursor"] = cur
                for k in range(4):
                    try: b = c.get("https://data-api.polymarket.com/v2/trades", params=prm).json(); break
                    except Exception: time.sleep(2); b = None
                if not b or "data" not in b: break
                rows += [[x["timestamp"], x["price"], x["outcome_index"], x["size"], x.get("side")] for x in b["data"]]
                cur = (b.get("pagination") or {}).get("next_cursor")
                if not cur: break
            fp.write_text(json.dumps(rows))
    print("tapes done", flush=True)
def usgs():
    c = httpx.Client(timeout=60)
    evs = []
    for y0, y1 in [("2025-01-01", "2025-07-01"), ("2025-07-01", "2026-01-01"), ("2026-01-01", "2026-07-01"), ("2026-07-01", "2027-01-01")]:
        j = c.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params=dict(format="geojson", starttime=y0, endtime=y1, minmagnitude=5.0, orderby="time-asc")).json()
        evs += j["features"]
    print("usgs events", len(evs), flush=True)
    out = []
    for i, f in enumerate(evs):
        p = f["properties"]
        row = dict(id=f["id"], time=p["time"] / 1000, mag=p["mag"], place=p["place"], net=p["net"], updated=p["updated"] / 1000)
        if p["mag"] >= 5.3:
            for k in range(3):
                try:
                    d = c.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params=dict(eventid=f["id"], format="geojson", includesuperseded="true")).json(); break
                except Exception: time.sleep(3); d = None
            if d:
                ori = [(pr["updateTime"] / 1000, pr["source"], float(pr["properties"].get("magnitude") or "nan")) for pr in d["properties"]["products"].get("origin", [])]
                ori.sort()
                row.update(origins=ori[:12], first_pub=ori[0][0] if ori else None, first_mag=ori[0][2] if ori else None)
        out.append(row)
        if i % 200 == 0: print(i, flush=True)
    json.dump(out, open(OUT / "usgs.json", "w"))
if __name__ == "__main__":
    pm() if sys.argv[1] == "pm" else usgs()
