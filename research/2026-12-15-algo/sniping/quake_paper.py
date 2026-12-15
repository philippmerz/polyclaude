"""LOG-ONLY quake watcher (no orders, no keys). Measures, live, the lag between EMSC / USGS publication of an
M>=6.3 quake and the Polymarket weekly 'how many M6.5+' bracket books, which history can't give us exactly.
Every POLL seconds: EMSC FDSN + USGS 'all_hour' feed. On first sight of a new qualifying event (keyed by
source+id) it logs: source, origin time, magnitude, seconds from origin to our first sight, and a book snapshot
(best bid/ask + size) for every bracket in the open weekly event. Re-snapshots books at +1,+3,+10,+30 min.
Output: out/quake_paper.jsonl.  Usage: quake_paper.py [--once]"""
raise SystemExit("retired 16 Dec 2026: it read Polymarket without the [redacted]; use research/2026-12-16-quant/quake/quake_watch.py")
import json, sys, time, datetime as dt, httpx
from pathlib import Path
OUT = Path(__file__).resolve().parent / "out" / "quake_paper.jsonl"; POLL = 20; MMIN = 6.3
C = httpx.Client(mounts=[redacted], timeout=15, headers={"User-Agent": "polyclaude-quake-paper/1.0"})
seen = set(); followups = []
def log(row):
    row["logged"] = dt.datetime.now(dt.UTC).isoformat()
    with OUT.open("a") as f: f.write(json.dumps(row) + "\n")
def emsc():
    start = (dt.datetime.now(dt.UTC) - dt.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S")
    r = C.get("https://www.seismicportal.eu/fdsnws/event/1/query", params={"format": "json", "minmag": MMIN, "starttime": start, "limit": 20})
    if r.status_code == 204: return []
    return [("emsc", f["id"], f["properties"]["time"], float(f["properties"]["mag"]), f["properties"].get("flynn_region")) for f in r.json().get("features", [])]
def usgs():
    j = C.get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_hour.geojson").json()
    return [("usgs", f["id"], dt.datetime.fromtimestamp(f["properties"]["time"] / 1000, dt.UTC).isoformat(), float(f["properties"]["mag"]), f["properties"]["place"])
            for f in j["features"] if (f["properties"]["mag"] or 0) >= MMIN]
def books():
    evs = C.get("https://gamma-api.polymarket.com/public-search", params={"q": "6.5 or above earthquakes", "limit_per_type": 10, "events_status": "active"}).json().get("events") or []
    snap = []
    for e in evs[:2]:
        full = C.get("https://gamma-api.polymarket.com/events", params={"slug": e["slug"]}).json()
        for m in (full[0]["markets"] if full else []):
            tok = json.loads(m["clobTokenIds"])[0]
            b = C.get("https://clob.polymarket.com/book", params={"token_id": tok}).json()
            bid = max(((float(x["price"]), float(x["size"])) for x in b.get("bids", [])), default=None)
            ask = min(((float(x["price"]), float(x["size"])) for x in b.get("asks", [])), default=None)
            snap.append({"event": e["slug"], "bracket": m.get("groupItemTitle"), "bid": bid, "ask": ask})
    return snap
def tick():
    now = time.time()
    for src in (emsc, usgs):
        try: evs = src()
        except Exception as ex: log({"type": "source_error", "src": src.__name__, "err": str(ex)[:120]}); continue
        for s, i, t, mag, place in evs:
            if (s, i) in seen: continue
            seen.add((s, i)); ot = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
            first = len(seen) > 0 and FIRST_DONE
            row = {"type": "quake", "src": s, "id": i, "origin": t, "mag": mag, "place": place, "sight_delay_s": round(now - ot, 1), "live": first}
            if first:
                row["books"] = books(); followups.extend([(now + d, s, i) for d in (60, 180, 600, 1800)])
            log(row)
    for f in [f for f in followups if f[0] <= now]:
        followups.remove(f); log({"type": "followup", "src": f[1], "id": f[2], "books": books()})
FIRST_DONE = False
if __name__ == "__main__":
    tick(); FIRST_DONE = True   # first pass only seeds 'seen' (events already known before we started)
    if "--once" in sys.argv: print("seeded", len(seen)); sys.exit()
    while True:
        try: tick()
        except Exception as ex: log({"type": "tick_error", "err": str(ex)[:120]})
        time.sleep(POLL)
