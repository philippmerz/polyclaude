"""Aggregate react.py output by event kind. Prints a markdown table + latency curve."""
import json, sys, statistics as st
from collections import defaultdict
B = ["0-2","2-5","5-10","10-30","30-60","60-300","300-1800","1800-7200"]
START = {b: int(b.split("-")[0]) for b in B}
def med(x): x=[v for v in x if v is not None]; return st.median(x) if x else None
def q(x,p): x=sorted(v for v in x if v is not None); return x[int(p*(len(x)-1))] if x else None
data = []
for f in sys.argv[1:]: data += json.load(open(f))
by = defaultdict(list)
for e in data: by[e["kind"]].append(e)
print("| kind | events | inform. mkts | t50 med (s) | t90 med (s) | stale $ total | $/event | edge on cost | $ left after 2s | after 5s | after 10s | after 30s | wallets<10s med | top-wallet share med |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
curve = {}
for k, evs in by.items():
    ms = [m for e in evs for m in e["markets"]]
    inf = [m for m in ms if m["informative"]]
    prof = defaultdict(float); cost = defaultdict(float)
    for m in ms:
        for b, v in m["stale_by_delay"].items(): prof[b] += v
        for b, v in m["stale_cost_by_delay"].items(): cost[b] += v
    tot = sum(prof.values()); ctot = sum(cost.values())
    left = {L: sum(v for b, v in prof.items() if START[b] >= L) for L in (2, 5, 10, 30)}
    leftc = {L: sum(v for b, v in cost.items() if START[b] >= L) for L in (2, 5, 10, 30)}
    curve[k] = {"profit_by_delay": {b: round(prof[b]) for b in B}, "cost_by_delay": {b: round(cost[b]) for b in B}}
    per_ev_w = [max((m["wallets_10s"] for m in e["markets"] if m["informative"]), default=0) for e in evs]
    print(f"| {k} | {len(evs)} | {len(inf)} | {med([m['t50'] for m in inf])} | {med([m['t90'] for m in inf])} | {tot:,.0f} | {tot/len(evs):,.0f} | {tot/ctot*100 if ctot else 0:.0f}% | {left[2]:,.0f} | {left[5]:,.0f} ({leftc[5] and left[5]/leftc[5]*100:.0f}%) | {left[10]:,.0f} ({leftc[10] and left[10]/leftc[10]*100:.0f}%) | {left[30]:,.0f} | {med(per_ev_w)} | {med([m['top_wallet_share'] for m in inf])} |")
print()
print(json.dumps(curve, indent=0))
