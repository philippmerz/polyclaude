"""Daily max-temperature events: T0 = station-local midnight ending the date (outcome fully determined by then;
the last routine METAR of the day is usually ~23:51-23:53 local). Measures residual stale profit at/after day end."""
import json, datetime as dt
from zoneinfo import ZoneInfo
import pmdata as P
cities = {"nyc": "America/New_York", "london": "Europe/London", "chicago": "America/Chicago", "seoul": "Asia/Seoul", "miami": "America/New_York",
          "paris": "Europe/Paris", "toronto": "America/Toronto", "atlanta": "America/New_York", "dallas": "America/Chicago", "seattle": "America/Los_Angeles"}
evs = []
for c, tz in cities.items():
    for d in range(16, 45):
        day = dt.date(2026, 11, 1) + dt.timedelta(days=d)
        if day > dt.date(2026, 12, 14): continue
        slug = f"highest-temperature-in-{c}-on-{day.strftime('%B').lower()}-{day.day}-2026"
        t0 = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(0, 0), ZoneInfo(tz)).astimezone(dt.UTC)
        evs.append({"slug": slug, "t0": t0.isoformat().replace("+00:00", "Z"), "kind": "weather_dayend", "horizon": 7200})
json.dump(evs, open("events_weather.json", "w")); print(len(evs))
