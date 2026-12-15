"""Live-speech 'mention' markets (e.g. 'What will Warsh say during the press conference'). No exact utterance time
exists in history, so we anchor on the FIRST informed trade: tj = first trade after the speech start where the
eventual-YES price prints >= 0.85 having been < 0.6 in the prior 10 min. Then we measure stale profit (correct
takers buying YES < 0.97 / selling NO) by delay after tj and wallet competition. If quotes stay stale for
tens of seconds after tj, a speech-to-text keyword spotter (~2-5 s audio->text) could compete."""
import json, sys, datetime as dt
from collections import defaultdict
import pmdata as P
from react import fee
B = [(0,2),(2,5),(5,10),(10,30),(30,60),(60,300)]
out = []; agg = defaultdict(float); n = 0; tj_list = []; wallets_first10 = []
for slug, start_iso, dur_h in json.load(open(sys.argv[1])):
    ev = P.event(slug)
    if not ev: print("missing", slug); continue
    S = dt.datetime.fromisoformat(start_iso.replace("Z", "+00:00")).timestamp(); Eend = S + dur_h * 3600
    for m in ev["markets"]:
        pr = [float(x) for x in P.jl(m.get("outcomePrices"))]
        if len(pr) != 2 or pr[0] < 0.99: continue  # only YES-resolved words
        yes = P.jl(m["clobTokenIds"])[0]; rate = float((m.get("feeSchedule") or {}).get("rate") or 0)
        tr = sorted(P.trades(m["conditionId"], stop_before=S - 3600, max_pages=40), key=lambda t: int(t["timestamp"]))
        rows = [(int(t["timestamp"]), float(t["price"]) if t["token_id"] == yes else 1 - float(t["price"]), float(t["size"]),
                 (t["side"] == "BUY") == (t["token_id"] == yes), t["proxy_wallet"], float(t["price"])) for t in tr]
        tj = None
        for i, r in enumerate(rows):
            if S <= r[0] <= Eend and r[1] >= 0.85:
                prior = [x[1] for x in rows if r[0] - 600 <= x[0] < r[0]]
                if prior and min(prior) < 0.6: tj = r[0]; break
        if tj is None: continue
        n += 1; tj_list.append(tj - S); w10 = set(); prof = defaultdict(float)
        for ts, y, sz, cor, wal, p in rows:
            d = ts - tj
            if d < 0 or d >= 300 or not cor or y > 0.97: continue
            pf = (1 - y) * sz - fee(rate, p) * sz
            for lo, hi in B:
                if lo <= d < hi: prof[f"{lo}-{hi}"] += pf; agg[f"{lo}-{hi}"] += pf; break
            if d < 10: w10.add(wal)
        wallets_first10.append(len(w10))
        out.append(dict(event=slug, word=m.get("groupItemTitle"), tj_min_after_start=round((tj - S) / 60, 1), stale=dict(prof)))
json.dump(out, open("out/mentions.json", "w"), indent=0)
print("YES words with a detectable jump:", n)
print("stale profit after first informed trade, by delay (s):", {k: round(v) for k, v in agg.items()})
tot = sum(agg.values()); print("total", round(tot), "share after 10s", round(sum(v for k, v in agg.items() if int(k.split('-')[0]) >= 10) / tot, 3) if tot else None)
print("wallets in first 10s median", sorted(wallets_first10)[len(wallets_first10)//2] if wallets_first10 else None)
