"""Fine-grained race profile: per-second histogram of profitable correct-direction taker fills after T0,
and who wins (wallet concentration across events). Reuses cached trades."""
import json, sys, datetime as dt
from collections import defaultdict, Counter
import pmdata as P
from react import winner_index, fee
evs = json.load(open(sys.argv[1])); kinds = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
sec = defaultdict(lambda: defaultdict(float)); wallet_ev = defaultdict(Counter); wallet_prof = defaultdict(lambda: defaultdict(float))
first_fill = defaultdict(list); sizes = defaultdict(list)
for e in evs:
    if kinds and e["kind"] not in kinds: continue
    ev = P.event(e["slug"]); T0 = int(dt.datetime.fromisoformat(e["t0"].replace("Z","+00:00")).timestamp())
    ev_first = None; evw = defaultdict(float)
    for m in ev["markets"]:
        wi = winner_index(m)
        if wi is None: continue
        win = P.jl(m["clobTokenIds"])[wi]; rate = float((m.get("feeSchedule") or {}).get("rate") or 0)
        for t in P.trades(m["conditionId"], stop_before=T0 - 1800, max_pages=150):
            ts = int(t["timestamp"]); d = ts - T0
            if not (0 <= d <= 120): continue
            p = float(t["price"]); sz = float(t["size"]); w = p if t["token_id"] == win else 1 - p
            if (t["side"] == "BUY") != (t["token_id"] == win) or w > 0.97: continue
            pr = (1 - w) * sz - fee(rate, p) * sz
            if pr <= 0: continue
            sec[e["kind"]][d] += pr; evw[t["proxy_wallet"]] += pr; sizes[e["kind"]].append(w * sz)
            ev_first = d if ev_first is None else min(ev_first, d)
    if ev_first is not None: first_fill[e["kind"]].append(ev_first)
    for w_, v in evw.items():
        wallet_ev[e["kind"]][w_] += 1; wallet_prof[e["kind"]][w_] += v
out = {}
for k in sec:
    tot = sum(sec[k].values())
    cum = 0; prof_sec = []
    for d in range(0, 61):
        cum += sec[k].get(d, 0); prof_sec.append(round(cum / tot, 3))
    top = sorted(wallet_prof[k].items(), key=lambda x: -x[1])[:5]
    s = sorted(sizes[k])
    out[k] = dict(total=round(tot), first_fill_s=sorted(first_fill[k]), cum_share_by_sec=prof_sec,
                  top_wallets=[(w[:10], round(v), wallet_ev[k][w]) for w, v in top], n_wallets=len(wallet_prof[k]),
                  fill_cost_median=round(s[len(s)//2], 1) if s else None, fill_cost_p90=round(s[int(.9*(len(s)-1))], 1) if s else None)
    print(k, json.dumps(out[k]))
json.dump(out, open("out/race_" + sys.argv[1].split("/")[-1], "w"), indent=0)
