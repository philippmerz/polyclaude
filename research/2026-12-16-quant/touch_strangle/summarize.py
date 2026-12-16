#!/usr/bin/env python3
"""Summary of the touch-strangle forward paper log (spec v1). Read-only; no network.
Usage: summarize.py [--json]"""
import json, sys, datetime as dt, hashlib
from pathlib import Path
import random, statistics
HERE = Path(__file__).resolve().parent; LOG = HERE / "log"
SPEC = hashlib.sha256((HERE / "SPEC.md").read_bytes()).hexdigest()
def read(n):
    p = LOG / n
    if not p.exists(): return []
    out = []
    for l in p.read_text().splitlines():
        try: out.append(json.loads(l))
        except json.JSONDecodeError: pass
    return out
def wk(s):
    d = dt.datetime.fromisoformat(s.replace("Z", "+00:00")); y, w, _ = d.isocalendar(); return f"{y}-W{w:02d}"
slots, pairs, outs = read("slots.jsonl"), read("pairs.jsonl"), read("outcomes.jsonl")
O = {(o["event"], o["market_id"], o["series_mode"]): o for o in outs}
res = {"spec": SPEC[:12], "spec_ok": all(p.get("spec") == SPEC for p in pairs),
       "slots": {"live": sum(s["mode"] == "live" for s in slots), "backfill": sum(s["mode"] == "backfill" for s in slots),
                 "with_faults": sum(bool(s.get("faults")) for s in slots),
                 "last": slots[-1]["slot"] if slots else None}, "series": {}}
for mode in ("live", "backfill"):
    for arm in ("primary", "secondary"):
        P = [p for p in pairs if p["series_mode"] == mode and p["arm"] == arm]
        settled, open_ = [], 0
        for p in P:
            legs = [O.get((p["event"], l["market_id"], mode)) for l in p["legs"]]
            if all(legs): settled.append((p, legs))
            else: open_ += 1
        clusters = {}
        for p, legs in settled:
            c = clusters.setdefault(wk(p["end"]), [0.0, 0.0]); c[0] += sum(o["payout"] for o in legs); c[1] += sum(o["cost"] for o in legs)
        R = [v[0] / v[1] - 1 for v in clusters.values()]
        entry_yes = [l["p"] for p, _ in settled for l in p["legs"]]
        touch = [o["yes"] for _, legs in settled for o in legs]
        row = {"pairs": len(P), "open": open_, "settled": len(settled), "clusters": len(R)}
        if len(R):
            rng = random.Random(0)
            b = sorted(statistics.fmean(rng.choices(R, k=len(R))) for _ in range(10000))
            row.update(mean=round(statistics.fmean(R), 4), ci90=[round(b[500], 4), round(b[9499], 4)],
                       worst=round(min(R), 4), n_minus100=sum(r <= -0.999 for r in R),
                       touch_rate=round(statistics.fmean(touch), 3), mean_entry_yes=round(statistics.fmean(entry_yes), 3),
                       pnl_per_2x2_50=round(float(sum(sum(o["payout"] - o["cost"] for o in legs) for _, legs in settled)), 2))
            kill = []
            if row["n_minus100"] >= 2: kill.append("two -100% weeks")
            if len(R) >= 6 and (sum(v[0] for v in clusters.values()) / sum(v[1] for v in clusters.values()) - 1) <= -0.5: kill.append("cum <= -50%")
            if len(touch) >= 8 and statistics.fmean(touch) >= 0.95 * statistics.fmean(entry_yes): kill.append("touch rate >= 0.95 x entry")
            row["kill"] = kill
            row["pass_bar"] = bool(len(R) >= 12 and statistics.fmean(R) >= 0.10 and row["ci90"][0] > 0 and row["touch_rate"] <= 0.95 * row["mean_entry_yes"] and row["n_minus100"] <= 1)
        res["series"][f"{mode}/{arm}"] = row
from candidates_dedup import load_dedup
_c, _d = load_dedup(); res["candidates"] = {"unique": len(_c), "duplicates_dropped": _d}
if "--json" in sys.argv: print(json.dumps(res, indent=1))
else:
    print(f"touch strangle paper, spec {res['spec']} (hash ok: {res['spec_ok']}); slots live {res['slots']['live']} backfill {res['slots']['backfill']} (faults {res['slots']['with_faults']}), last {res['slots']['last']}")
    for k, v in res["series"].items(): print(f"  {k}: {v}")
    print(f"  candidates (first row per slot/market/mode): {res['candidates']}")
