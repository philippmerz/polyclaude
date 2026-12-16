"""(f) Expected live/backfill mix of 3-hourly slots from the box suspend history.
Source: logs/box_supervisor.log 'resume detected: gap=Ns' lines (supervisor loop gap > 120 s = box was suspended).
Asleep interval = [t-gap, t]. A slot T is 'live' iff the box is awake for some instant in [T, T+LIVE_GRACE-SCAN] where the
daemon then scans (keepalive revives within <=10 min of a resume, scan takes ~5 min => use awake window must start by
T+90min-15min). Otherwise 'backfill'. Also reports what share of slots are covered by awake time at all."""
import re, datetime as dt, numpy as np, sys, os
LOG = os.path.join(os.path.dirname(__file__), "../../../logs/box_supervisor.log")
UTC = dt.timezone.utc
ev = []
for l in open(LOG):
    m = re.match(r"(\S+Z) resume detected: gap=(\d+)s", l)
    if m: ev.append((dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp(), int(m.group(2))))
ev = sorted(set(ev)); 
asleep = [(t - g, t) for t, g in ev]
t0, t1 = ev[0][0], ev[-1][0]
print("resume events", len(ev), "span", dt.datetime.fromtimestamp(t0, UTC), "->", dt.datetime.fromtimestamp(t1, UTC))
tot = t1 - t0; sl = sum(b - a for a, b in asleep)
print("asleep share of span: %.1f%%  total asleep %.1f h of %.1f h" % (100 * sl / tot, sl / 3600, tot / 3600))
g = np.array([g for _, g in ev]); print("gap quantiles (min): median %.0f p75 %.0f p90 %.0f max %.0f; gaps>1h: %d, >3h: %d" % tuple(list(np.percentile(g, [50, 75, 90]) / 60) + [g.max() / 60]) + (int((g > 3600).sum()), int((g > 10800).sum())) if False else
      "gap quantiles (min): median %.0f p75 %.0f p90 %.0f max %.0f; gaps>1h: %d, >3h: %d" % (np.median(g)/60, np.percentile(g,75)/60, np.percentile(g,90)/60, g.max()/60, (g > 3600).sum(), (g > 10800).sum()))
def awake_in(a, b):  # any awake instant in [a,b]?  awake = not covered by asleep union
    cov = 0.0
    for s, e in asleep:
        lo, hi = max(a, s), min(b, e)
        if hi > lo: cov += hi - lo
    return cov < (b - a) - 1.0
def awake_secs(a, b):
    cov = 0.0
    for s, e in asleep:
        lo, hi = max(a, s), min(b, e)
        if hi > lo: cov += hi - lo
    return (b - a) - cov
T = int(np.ceil(t0 / 10800) * 10800); slots = []
while T + 5400 <= t1:
    slots.append(T); T += 10800
res = {}
for name, win in (("optimistic (scan any time <=90 min)", 5400), ("realistic (needs awake start <=75 min)", 4500), ("strict (<=60 min)", 3600)):
    live = np.array([awake_in(T, T + win) for T in slots]); res[name] = live
    print(f"{name}: slots {len(slots)} live {live.sum()} ({100*live.mean():.1f}%) backfill {100*(1-live.mean()):.1f}%")
# by day-of-week / recent weeks
live = res["realistic (needs awake start <=75 min)"]
wk = np.array([dt.datetime.fromtimestamp(T, UTC).strftime("%G-W%V") for T in slots])
for w in sorted(set(wk)):
    m = wk == w; print("  ", w, "live %.0f%% of %d" % (100 * live[m].mean(), m.sum()))
# runs of consecutive backfill slots (length of blind stretch)
run = 0; runs = []
for x in live:
    if not x: run += 1
    elif run: runs.append(run); run = 0
if run: runs.append(run)
print("consecutive backfill-slot runs: n %d, mean %.1f max %d" % (len(runs), np.mean(runs), max(runs)))
# probability a given event-week (7d = 56 slots) has >=1 live slot, and live slots count distribution
W = 56; cnt = [live[i:i + W].sum() for i in range(0, len(live) - W, 8)]
print("live slots per 7-day window: min %d p10 %.0f median %.0f" % (min(cnt), np.percentile(cnt, 10), np.median(cnt)))
