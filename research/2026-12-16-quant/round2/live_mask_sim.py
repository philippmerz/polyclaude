"""How much does the box-suspend live/backfill mix slow or bias the forward test? Replay the complete historical crypto sample, but only let the
v1 rule see 'live' slots: the realised live/backfill sequence from logs/box_supervisor.log (343 slots, 3-hourly, 56% live) is circularly shifted
by a random offset per replicate (blocks of consecutive backfill slots kept). Compare: pairs per event, share of weeks with a pair, mean return."""
import sys, re, datetime as dt; sys.path.insert(0, "round2")
from r2lib import *
UTC = dt.timezone.utc; ev = []
for l in open("../../logs/box_supervisor.log"):
    m = re.match(r"(\S+Z) resume detected: gap=(\d+)s", l)
    if m: ev.append((dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp(), int(m.group(2))))
ev = sorted(set(ev)); asleep = [(t - g, t) for t, g in ev]; t0, t1 = ev[0][0], ev[-1][0]
def awake(a, b): return sum(min(b, e) - max(a, s) for s, e in asleep if min(b, e) > max(a, s)) < (b - a) - 1
slots = np.arange(np.ceil(t0 / 10800) * 10800, t1 - 4500, 10800); live = np.array([awake(T, T + 4500) for T in slots]); n = len(live)
print("observed live share %.3f over %d slots" % (live.mean(), n))
L = load(); allT = np.sort(L["T"].unique()); idx = ((allT // 10800) - (allT[0] // 10800)).astype(int)
base = make_pairs(L); print("all-slots: pairs", len(base), "clusters", base.wk.nunique(), "mean %+.3f" % week_ret(base).mean())
rng = np.random.default_rng(3); res = []
for rep in range(100):
    sh = rng.integers(0, n); mask = np.roll(live, sh); ok = {T: mask[(i) % n] for T, i in zip(allT, idx)}
    Lm = L[L["T"].map(ok).values]; P = make_pairs(Lm)
    res.append((len(P), P.wk.nunique(), week_ret(P).mean() if len(P) else np.nan, P.event.nunique() / L.event.nunique()))
r = np.array(res); print("live-masked replicates (n=100): pairs %.0f (sd %.0f) vs %d | clusters %.0f vs %d | event coverage %.2f vs %.2f | mean cluster return %+.3f (sd across reps %.3f) vs %+.3f" % (
    r[:, 0].mean(), r[:, 0].std(), len(base), r[:, 1].mean(), base.wk.nunique(), r[:, 3].mean(), base.event.nunique() / L.event.nunique(), np.nanmean(r[:, 2]), np.nanstd(r[:, 2]), week_ret(base).mean()))
wk_total = L.wk.nunique(); print("weeks with >=1 live pair: %.0f%% vs %.0f%% with all slots; => 12 clusters take ~%.0f weeks live-only vs ~%.0f all-slots" % (100 * r[:, 1].mean() / wk_total, 100 * base.wk.nunique() / wk_total, 12 / (r[:, 1].mean() / wk_total), 12 / (base.wk.nunique() / wk_total)))
