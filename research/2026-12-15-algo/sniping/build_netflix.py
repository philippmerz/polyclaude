"""Build Netflix weekly Top-10 event list with T0 = the 'Tuesday ..., 3:00 PM ET' stated in the rules."""
import json, re, datetime as dt
from zoneinfo import ZoneInfo
import pmdata as P
ET = ZoneInfo("America/New_York"); evs = {}
for q in ["top us netflix show this week", "top us netflix movie this week", "top global netflix show this week", "top global netflix movie this week", "netflix this week"]:
    for e in P.search(q, status="closed", n=100):
        if e.get("endDate", "") < "2026-06" or "netflix" not in e["slug"]: continue
        full = P.event(e["slug"])
        if not full or not full.get("markets"): continue
        m = re.search(r"on (?:Tuesday, )?(\w+ \d+, \d{4}),? (\d+):(\d+) ([AP]M) ET", full["markets"][0]["description"])
        if not m: continue
        d = dt.datetime.strptime(m.group(1), "%B %d, %Y"); h = int(m.group(2)) % 12 + (12 if m.group(4) == "PM" else 0)
        t0 = d.replace(hour=h, minute=int(m.group(3)), tzinfo=ET).astimezone(dt.UTC)
        evs[e["slug"]] = {"slug": e["slug"], "t0": t0.isoformat().replace("+00:00", "Z"), "kind": "netflix", "horizon": 7200}
json.dump(list(evs.values()), open("events_netflix.json", "w"), indent=0)
print(len(evs))
