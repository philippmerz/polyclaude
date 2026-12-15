"""Summarize harvest_backtest output -> out/harvest_summary.json + markdown tables."""
import json, statistics as st
from collections import defaultdict
rows = [json.loads(l) for l in open("out/harvest_trades.jsonl")]
err = sum(1 for r in rows if "error" in r); trunc = sum(1 for r in rows if r.get("truncated"))
T = [r for r in rows if "ret" in r]
print(f"rows {len(rows)} trades {len(T)} errors {err} truncated {trunc}")
def summ(xs):
    if not xs: return None
    n = len(xs); w = sum(r["won"] for r in xs); ret = [r["ret"] for r in xs]; lk = [max(r["lock_h"], 0.05) for r in xs]
    edge = [1 - r["p"] for r in xs]
    # capital-weighted at $10 per trade, mean return and $ per capital-day
    return dict(n=n, hit=round(w / n, 4), mean_price=round(st.mean(r["p"] for r in xs), 4), mean_ret=round(st.mean(ret), 4),
                median_lock_h=round(st.median(lk), 1), mean_lock_h=round(st.mean(lk), 1),
                ret_per_capital_day=round(sum(ret) / (sum(lk) / 24), 4), worst=round(min(ret), 3), losses=n - w,
                implied_hit=round(st.mean(r["p"] for r in xs), 4))
out = {}
for d in (1800, 21600):
    X = [r for r in T if r["delay"] == d]
    out[f"delay_{d}"] = {"all": summ(X)}
    cats = defaultdict(list); bands = defaultdict(list)
    for r in X:
        cats[r["cat"]].append(r)
        b = "0.90-0.95" if r["p"] < 0.95 else ("0.95-0.98" if r["p"] < 0.98 else "0.98-0.995"); bands[b].append(r)
    out[f"delay_{d}"]["by_cat"] = {c: summ(v) for c, v in sorted(cats.items())}
    out[f"delay_{d}"]["by_band"] = {b: summ(v) for b, v in sorted(bands.items())}
    out[f"delay_{d}"]["by_cat_band"] = {f"{c}|{b}": summ([r for r in v if (("0.90-0.95" if r["p"] < 0.95 else ("0.95-0.98" if r["p"] < 0.98 else "0.98-0.995")) == b)]) for c, v in cats.items() for b in ("0.90-0.95","0.95-0.98","0.98-0.995")}
    out[f"delay_{d}"]["losses_sample"] = [(r["cat"], r["p"], r["q"][:80]) for r in X if not r["won"]][:40]
json.dump(out, open("out/harvest_summary.json", "w"), indent=1)
for d in ("delay_1800", "delay_21600"):
    print("\n##", d, out[d]["all"])
    print("| group | n | hit | implied (mean price) | mean ret/trade | median lock h | ret per capital-day | losses |")
    print("|---|---|---|---|---|---|---|---|")
    for g, s in list(out[d]["by_cat"].items()) + list(out[d]["by_band"].items()):
        if s: print(f"| {g} | {s['n']} | {s['hit']:.3f} | {s['implied_hit']:.3f} | {s['mean_ret']*100:+.2f}% | {s['median_lock_h']} | {s['ret_per_capital_day']*100:+.2f}% | {s['losses']} |")
