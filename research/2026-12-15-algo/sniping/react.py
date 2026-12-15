"""Reaction-lag study: how fast Polymarket converges after a machine-readable source publishes.

For each (event slug, T0) we load every taker trade of every market in the event (data-api v2, block timestamps,
~2 s granularity), map each trade to the eventual WINNER's price w (p if it traded the winning token, else 1-p),
and measure:
  pre        VWAP of w over [T0-15min, T0-2s]
  t50/t90    seconds after T0 until a trade prints w >= pre + 0.5/0.9*(1-pre) (first crossing)
  stale$     gross profit (1-w)*size - taker fee of 'correct-direction' takers (BUY winner / SELL loser) after T0
             with w <= 0.97, bucketed by delay; this is the money a faster sniper could have taken instead
  wallets    distinct correct-direction taker wallets in the first 10 s / 60 s and the top wallet's share
Only markets whose prob moved (|1-pre| >= 0.05 for the winner) count as 'informative'.
Usage: react.py events.json out/react.json
"""
from __future__ import annotations
import json, sys, math, statistics as st, datetime as dt
from collections import defaultdict
import pmdata as P
BUCKETS = [(0, 2), (2, 5), (5, 10), (10, 30), (30, 60), (60, 300), (300, 1800), (1800, 7200)]

def fee(rate, p): return rate * p * (1 - p)

def winner_index(m):
    pr = [float(x) for x in P.jl(m.get("outcomePrices"))]
    if len(pr) != 2 or max(pr) < 0.99: return None
    return 0 if pr[0] > pr[1] else 1

def analyze_market(m, T0, horizon=7200):
    wi = winner_index(m)
    if wi is None: return None
    toks = P.jl(m.get("clobTokenIds")); win_tok = toks[wi]
    rate = float((m.get("feeSchedule") or {}).get("rate") or 0)
    tr = P.trades(m["conditionId"], stop_before=T0 - 1800, max_pages=150)
    rows = []
    for t in tr:
        ts = int(t["timestamp"]); p = float(t["price"]); sz = float(t["size"])
        w = p if t["token_id"] == win_tok else 1 - p
        correct = (t["side"] == "BUY") == (t["token_id"] == win_tok)
        rows.append((ts, w, sz, correct, t["proxy_wallet"], p))
    rows.sort()
    pre_rows = [r for r in rows if T0 - 900 <= r[0] <= T0 - 2]
    if not pre_rows:
        pre_rows = [r for r in rows if r[0] < T0][-5:]
    if not pre_rows: return None
    pre = sum(r[1] * r[2] for r in pre_rows) / sum(r[2] for r in pre_rows)
    post = [r for r in rows if T0 <= r[0] <= T0 + horizon]
    res = dict(q=m.get("question"), pre=round(pre, 4), n_post=len(post), rate=rate)
    gap = 1 - pre
    res["informative"] = gap >= 0.05
    for lab, frac in (("t50", 0.5), ("t90", 0.9)):
        thr = pre + frac * gap
        hit = next((r[0] - T0 for r in post if r[1] >= thr), None)
        res[lab] = hit
    bk = defaultdict(float); bk_sh = defaultdict(float); wallets10 = set(); wallets60 = set(); per_w = defaultdict(float)
    first_correct = None
    for ts, w, sz, cor, wal, p in post:
        d = ts - T0
        if not cor or w > 0.97: continue
        prof = (1 - w) * sz - fee(rate, p) * sz
        if prof <= 0: continue
        if first_correct is None: first_correct = d
        for a, b in BUCKETS:
            if a <= d < b: bk[f"{a}-{b}"] += prof; bk_sh[f"{a}-{b}"] += sz * w; break
        if d < 10: wallets10.add(wal)
        if d < 60: wallets60.add(wal)
        per_w[wal] += prof
    tot = sum(bk.values())
    res.update(first_correct=first_correct, stale_profit=round(tot, 2), stale_by_delay={k: round(v, 2) for k, v in bk.items()},
               stale_cost_by_delay={k: round(v, 2) for k, v in bk_sh.items()},
               wallets_10s=len(wallets10), wallets_60s=len(wallets60),
               top_wallet_share=round(max(per_w.values()) / tot, 3) if tot > 0 else None, n_wallets=len(per_w))
    return res

def main():
    evs = json.load(open(sys.argv[1])); out = []
    for e in evs:
        ev = P.event(e["slug"])
        if not ev: print("missing", e["slug"], file=sys.stderr); continue
        T0 = int(dt.datetime.fromisoformat(e["t0"].replace("Z", "+00:00")).timestamp())
        ms = []
        for m in ev["markets"]:
            try:
                r = analyze_market(m, T0, e.get("horizon", 7200))
            except Exception as ex:
                print("err", e["slug"], ex, file=sys.stderr); r = None
            if r: ms.append(r)
        out.append(dict(slug=e["slug"], kind=e.get("kind"), t0=e["t0"], markets=ms))
        inf = [m for m in ms if m["informative"]]
        print(e["slug"], "mk", len(ms), "inf", len(inf), "stale$", round(sum(m["stale_profit"] for m in ms), 1),
              "t50", [m["t50"] for m in inf][:6], flush=True)
        json.dump(out, open(sys.argv[2], "w"), indent=0)

if __name__ == "__main__":
    main()
