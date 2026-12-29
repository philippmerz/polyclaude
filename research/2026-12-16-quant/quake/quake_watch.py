#!/usr/bin/env python3
"""LOG-ONLY quake latency + book logger (no orders, no keys). Replaces sniping/quake_paper.py (which read Polymarket
without the [redacted] and died on suspend).
Every 15 s: EMSC FDSN, GFZ GEOFON FDSN and the USGS 2.5_hour feed (M>=5.3). Each source's first sighting of an event is
logged (source, id, origin, mag, sight delay). Events across sources are matched by |dt|<90 s and distance<400 km.
On the first sighting of an M>=5.4 event by any source, the books of the open weekly M5.5+ and M6.5+ count events are
snapshotted (via the [redacted]) at +0, +1, +3, +10, +30 min. All books are also snapshotted every 30 min.
Output: log/quake_watch.jsonl (gitignored). Usage: quake_watch.py start|once|status"""
import json, math, os, sys, time, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import _paths  # noqa
import httpx
PX = os.environ.get("[redacted]") or sys.exit("[redacted] unset: refusing")
LOG = Path(__file__).resolve().parent / "log"; LOG.mkdir(exist_ok=True); OUT = LOG / "quake_watch.jsonl"
SRC = httpx.Client(timeout=12, headers={"User-Agent": "polyclaude-research/1.0"})
PM = httpx.Client(proxy=PX, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
POLL = 15; MMIN = 5.3; TRIG = 5.4
def now(): return time.time()
def log(row):
    row["logged"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with OUT.open("a") as f: f.write(json.dumps(row, separators=(",", ":")) + "\n")
def ts(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=dt.timezone.utc if "+" not in s and not s.endswith("Z") else None or dt.timezone.utc).timestamp()
def emsc():
    st = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S")
    r = SRC.get("https://www.seismicportal.eu/fdsnws/event/1/query", params=dict(format="json", minmag=MMIN, starttime=st, limit=50))
    if r.status_code == 204 or not r.content.strip(): return []
    return [("emsc", f["id"], ts(f["properties"]["time"]), float(f["properties"]["mag"]), f["properties"]["lat"], f["properties"]["lon"]) for f in r.json().get("features", [])]
def gfz():
    st = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S")
    r = SRC.get("https://geofon.gfz-potsdam.de/fdsnws/event/1/query", params=dict(format="text", minmag=MMIN, starttime=st, limit=50))
    if r.status_code == 204 or not r.text.strip(): return []
    out = []
    for l in r.text.splitlines()[1:]:
        p = l.split("|")
        if len(p) > 10: out.append(("gfz", p[0], ts(p[1]), float(p[10]), float(p[2]), float(p[3])))
    return out
def usgs():
    j = SRC.get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_hour.geojson").json()
    return [("usgs", f["id"], f["properties"]["time"] / 1000, float(f["properties"]["mag"] or 0), f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0])
            for f in j["features"] if (f["properties"]["mag"] or 0) >= MMIN]
def books(reason):
    snap = []
    for q in ("5.5 or above earthquakes worldwide", "6.5 or above earthquakes worldwide"):
        try:
            evs = PM.get("https://gamma-api.polymarket.com/public-search", params=dict(q=q, limit_per_type=5, events_status="active")).json().get("events") or []
            for e in evs[:2]:
                if "how-many" not in e["slug"]: continue
                full = PM.get("https://gamma-api.polymarket.com/events", params=dict(slug=e["slug"])).json()
                for m in (full[0]["markets"] if full else []):
                    tok = json.loads(m["clobTokenIds"])[0]
                    b = PM.get("https://clob.polymarket.com/book", params=dict(token_id=tok)).json()
                    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids", [])), key=lambda x: -x[0])[:5]
                    asks = sorted(((float(x["price"]), float(x["size"])) for x in b.get("asks", [])), key=lambda x: x[0])[:5]
                    snap.append(dict(event=e["slug"], bracket=m.get("groupItemTitle"), bids=bids, asks=asks))
        except Exception as ex:
            snap.append(dict(err=str(ex)[:100]))
    log(dict(type="books", reason=reason, books=snap))
def dist(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))
seen = set(); clusters = []; followups = []; last_books = 0; seeded = False
def tick():
    global last_books
    t = now()
    for fn in (emsc, gfz, usgs):
        try: evs = fn()
        except Exception as ex: log(dict(type="source_error", src=fn.__name__, err=str(ex)[:120])); continue
        for s, i, ot, mag, la, lo in evs:
            if (s, i) in seen: continue
            seen.add((s, i))
            if not seeded: continue
            cl = next((c for c in clusters if abs(c["origin"] - ot) < 90 and dist((c["lat"], c["lon"]), (la, lo)) < 400), None)
            new = cl is None
            if new:
                cl = dict(cid=f"{s}:{i}", origin=ot, lat=la, lon=lo, first=t); clusters.append(cl)
            log(dict(type="sighting", cluster=cl["cid"], src=s, id=i, origin=ot, mag=mag, lat=la, lon=lo,
                     sight_delay_s=round(t - ot, 1), first_in_cluster=new))
            if new and mag >= TRIG:
                books(f"trigger {cl['cid']} M{mag}")
                followups.extend([(t + d, cl["cid"]) for d in (60, 180, 600, 1800)])
    for f in [f for f in followups if f[0] <= t]:
        followups.remove(f); books(f"followup {f[1]}")
    if t - last_books > 1800:
        last_books = t; books("periodic")
    del clusters[:-200]
def main():
    global seeded
    tick(); seeded = True   # first pass seeds events already known
    log(dict(type="start", seeded=len(seen)))
    if len(sys.argv) > 1 and sys.argv[1] == "once": return
    while True:
        try: tick()
        except Exception as ex: log(dict(type="tick_error", err=str(ex)[:150]))
        time.sleep(POLL)
def status():
    """Read-only: print the last log rows and whether a 'start' daemon holds the lock. Never polls sources."""
    import fcntl
    held = False
    try:
        with (LOG / "quake_watch.lock").open("a") as lf:
            try: fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(lf, fcntl.LOCK_UN)
            except OSError: held = True
    except OSError: pass
    rows = OUT.read_text().splitlines()[-3:] if OUT.exists() else []
    print(json.dumps(dict(daemon_running=held, log=str(OUT), lines=sum(1 for _ in OUT.open()) if OUT.exists() else 0,
                          last=[r[:200] for r in rows])))
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "status": status(); sys.exit(0)
    if cmd not in ("start", "once"): sys.exit("usage: quake_watch.py start|once|status")
    if cmd == "start":   # single instance: a 2nd 'start' (or an old unrecognised 'status') used to run a duplicate loop forever
        import fcntl
        _lock = (LOG / "quake_watch.lock").open("a")
        try: fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: sys.exit("quake_watch already running (lock held)")
    main()
