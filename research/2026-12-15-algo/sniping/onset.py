"""Find when the decisive move actually happened: for each market in an event, the largest |delta w| between
consecutive 60s-bucket VWAPs of the winner price inside [T0-3d, T0+3d]. Used to sanity-check assumed T0s."""
import sys, json, datetime as dt
from collections import defaultdict
import pmdata as P
from react import winner_index
def onset(slug, t0):
    ev = P.event(slug); T0 = int(dt.datetime.fromisoformat(t0.replace("Z","+00:00")).timestamp()); res = []
    for m in ev["markets"]:
        wi = winner_index(m)
        if wi is None: continue
        win = P.jl(m["clobTokenIds"])[wi]
        tr = P.trades(m["conditionId"], stop_before=T0 - 3*86400, max_pages=200)
        b = defaultdict(lambda: [0.0, 0.0])
        for t in tr:
            ts = int(t["timestamp"])
            if abs(ts - T0) > 3*86400: continue
            w = float(t["price"]) if t["token_id"] == win else 1 - float(t["price"])
            k = ts // 60; b[k][0] += w * float(t["size"]); b[k][1] += float(t["size"])
        ks = sorted(b)
        best = None
        for a, c in zip(ks, ks[1:]):
            d = b[c][0]/b[c][1] - b[a][0]/b[a][1]
            if best is None or d > best[0]: best = (d, c*60)
        if best and best[0] > 0.10:
            res.append((round(best[0], 2), dt.datetime.fromtimestamp(best[1], dt.UTC).isoformat()[:16], round((best[1]-T0)/60)))
    return res
if __name__ == "__main__":
    for s, t in json.loads(sys.argv[1]):
        print(s, t, onset(s, t), flush=True)
