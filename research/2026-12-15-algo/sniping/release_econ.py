"""Per-release economics of macro sniping at 1-second resolution.
One release = all events of a kind sharing T0. Block-ts delays are converted to real (match) time with the
measured offset block_ts - match_time (median 3 s, 1-5 s; blockts_calib.py). For real latency L we count profit
from correct-direction taker fills whose block delay >= L + 3 s: liquidity that was still stale when a pipeline
with latency L would have arrived (an upper bound for us: the incumbent bots are still sweeping it)."""
import json, statistics as st, datetime as dt
from collections import defaultdict
import pmdata as P
from react import winner_index, fee
OFF = 3; LS = (0, 1, 2, 3, 5, 10, 30)
evs = json.load(open("events_macro.json"))
rel = defaultdict(lambda: defaultdict(float)); relcost = defaultdict(lambda: defaultdict(float))
for e in evs:
    ev = P.event(e["slug"]); T0 = int(dt.datetime.fromisoformat(e["t0"].replace("Z", "+00:00")).timestamp())
    for m in ev["markets"]:
        wi = winner_index(m)
        if wi is None: continue
        win = P.jl(m["clobTokenIds"])[wi]; rate = float((m.get("feeSchedule") or {}).get("rate") or 0)
        for t in P.trades(m["conditionId"], stop_before=T0 - 1800, max_pages=150):
            dd = int(t["timestamp"]) - T0
            if not (0 <= dd <= 600): continue
            p = float(t["price"]); sz = float(t["size"]); w = p if t["token_id"] == win else 1 - p
            if (t["side"] == "BUY") != (t["token_id"] == win) or w > 0.97: continue
            pr = (1 - w) * sz - fee(rate, p) * sz
            if pr > 0: rel[(e["kind"], T0)][dd] += pr; relcost[(e["kind"], T0)][dd] += w * sz
by = defaultdict(list)
for (k, T0), s in rel.items(): by[k].append((T0, s, relcost[(k, T0)]))
print("| kind | releases | median $/release | mean $/release | " + " | ".join(f"median $ left, L={L}s" for L in LS) + " |")
print("|---|---|---|---|" + "---|" * len(LS))
res = {}
for k, lst in sorted(by.items()):
    tot = [sum(s.values()) for _, s, _ in lst]
    left = {L: [sum(v for d_, v in s.items() if d_ >= L + OFF) for _, s, _ in lst] for L in LS}
    leftc = {L: [sum(v for d_, v in c.items() if d_ >= L + OFF) for _, _, c in lst] for L in LS}
    res[k] = dict(releases=len(lst), median=st.median(tot), mean=st.mean(tot), left_median={L: st.median(v) for L, v in left.items()},
                  left_cost_median={L: st.median(v) for L, v in leftc.items()})
    print(f"| {k} | {len(lst)} | {st.median(tot):,.0f} | {st.mean(tot):,.0f} | " + " | ".join(f"{st.median(left[L]):,.0f}" for L in LS) + " |")
json.dump(res, open("out/release_econ.json", "w"), indent=1)
