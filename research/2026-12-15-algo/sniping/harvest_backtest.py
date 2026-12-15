"""Near-certain harvesting backtest (rule-based, no LLM).

Universe: binary markets closed with endDate in [START, END], volume >= VMIN (gamma).
Rule H(delay, lo, hi): at the first taker BUY that prints for some outcome X at price p in [lo, hi] at least
'delay' seconds after the market's endDate (the scheduled event is over), buy X at p (we assume we could have
lifted the same ask; capacity = printed size). Outcome: payout 1 if X won.
Per trade: gross edge = 1-p, fee = rate*p*(1-p), net = (1-p-fee)/p on capital, lockup = closedTime - t.
Reports by category (slug heuristics) and price band, plus every loss for tail inspection.
Usage: harvest_backtest.py START END VMIN -> out/harvest_trades.jsonl, prints summary"""
import sys, json, re, datetime as dt, concurrent.futures as cf
import pmdata as P
START, END, VMIN = sys.argv[1], sys.argv[2], float(sys.argv[3])
DELAYS = [1800, 6*3600]; LO, HI = 0.90, 0.995
def ts(s):
    if not s: return None
    s = s.replace(" ", "T").replace("+00", "+00:00") if "+00" in s and "+00:00" not in s else s.replace(" ", "T")
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
def category(m):
    s = (m.get("slug") or "") + " " + (m.get("question") or "").lower()
    pats = [("crypto_px", r"bitcoin|ethereum|solana|xrp|btc|eth |crypto|dogecoin|up-or-down"), ("weather", r"temperature|rain|snow|hurricane|precip"),
            ("sports", r"\bvs\b|-vs-|nba|nfl|nhl|mlb|ufc|epl|premier|la liga|serie a|bundesliga|champions|match|game|fc |win on 20|spread|o/u|total|counter-strike|lol-|dota|valorant|tennis|atp|wta|f1|grand prix|cricket"),
            ("macro", r"cpi|inflation|fed |fomc|jobs|unemployment|gdp|pce|rate|ecb|boe|boj"), ("mentions", r"say|mention|said"),
            ("politics", r"election|president|senate|governor|mayor|trump|vote|parliament|minister|seats"), ("tech_ai", r"openai|gpt|gemini|claude|ai |model|arena|apple|tesla|google")]
    for c, p in pats:
        if re.search(p, s, re.I): return c
    return "other"
def get_markets():
    out = {}; d0 = dt.date.fromisoformat(START); d1 = dt.date.fromisoformat(END)
    while d0 < d1:
        a = d0.isoformat(); b_ = (d0 + dt.timedelta(days=1)).isoformat(); off = 0
        while off < 2000:
            try:
                b = P.markets(closed="true", end_date_min=a, end_date_max=b_, volume_num_min=VMIN, limit=100, offset=off)
            except Exception:
                break
            if not b: break
            for m in b: out[m["conditionId"]] = m
            off += 100
            if len(b) < 100: break
        d0 += dt.timedelta(days=1)
    return list(out.values())
def run(m):
    try:
        toks = P.jl(m.get("clobTokenIds")); pr = [float(x) for x in P.jl(m.get("outcomePrices"))]
        if len(toks) != 2 or len(pr) != 2 or max(pr) < 0.99: return []
        win = toks[0] if pr[0] > pr[1] else toks[1]
        E = ts(m.get("endDate")); C = ts(m.get("closedTime")) or ts(m.get("umaEndDate"))
        if not E or not C or C <= E: return []
        tr = P.trades(m["conditionId"], stop_before=E, max_pages=25)
        if tr and int(tr[-1]["timestamp"]) >= E and len(tr) >= 25000: return [{"slug": m["slug"], "truncated": True}]
        rate = float((m.get("feeSchedule") or {}).get("rate") or 0)
        tr = sorted((t for t in tr if int(t["timestamp"]) >= E), key=lambda t: int(t["timestamp"]))
        res = []
        for d in DELAYS:
            for t in tr:
                tt = int(t["timestamp"]); p = float(t["price"])
                if tt < E + d or t["side"] != "BUY" or not (LO <= p <= HI): continue
                won = t["token_id"] == win; fee = rate * p * (1 - p)
                ret = ((1 - p - fee) / p) if won else -(p + fee) / p
                res.append(dict(slug=m["slug"], q=m.get("question"), cat=category(m), delay=d, p=p, won=won, ret=ret,
                                lock_h=(C - tt) / 3600, cap_usd=float(t["size"]) * p, end=m.get("endDate"), uma=m.get("umaResolutionStatus"), vol=float(m.get("volumeNum") or 0)))
                break
        return res
    except Exception as ex:
        return [{"slug": m.get("slug"), "error": str(ex)[:200]}]
ms = get_markets(); print("markets", len(ms), flush=True)
import random, collections
print("universe by category", collections.Counter(category(m) for m in ms), flush=True)
random.Random(15).shuffle(ms); N = int(sys.argv[4]) if len(sys.argv) > 4 else 9000
ms = ms[:N]; print("sampled", len(ms), flush=True)
rows = []
with cf.ThreadPoolExecutor(4) as ex:
    for i, r in enumerate(ex.map(run, ms)):
        rows += r
        if i % 200 == 0: print(i, len(rows), flush=True)
with open("out/harvest_trades.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
print("done", len(rows))
