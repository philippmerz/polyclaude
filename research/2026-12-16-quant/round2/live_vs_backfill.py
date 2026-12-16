"""(f) Live book fills vs the backfill proxy on the SAME markets and slot (the 2026-12-16 00:00 UTC live scan, first scan per market).
For each live row we (1) rebuild the backfill rule (last data-api print strictly before the slot, within 3h; fill = (1-p_print)+0.01),
fetched now via the paper trader's own [redacted] helper (read-only), and (2) compare with the recorded live book: NO VWAP for $2.50 walked on
the recorded asks, YES mid, and spec eligibility. Also measures the 3-minute price drift between the two scans of that slot (latency proxy)."""
import sys, json, collections, datetime as dt, statistics as st
class _NP:   # tiny numpy shim: the repo venv has no numpy
    @staticmethod
    def median(x): return st.median(list(x))
    @staticmethod
    def mean(x): x = list(x); return sum(x) / len(x)
    @staticmethod
    def percentile(x, q): x = sorted(x); return x[min(len(x) - 1, int(round(q / 100 * (len(x) - 1))))]
    @staticmethod
    def abs(x): return [abs(v) for v in x]
    @staticmethod
    def max(x): return max(x)
    @staticmethod
    def nanmean(x): x = [v for v in x if v == v]; return sum(x) / len(x)
    @staticmethod
    def array(x): return list(x)
np = _NP()
sys.path.insert(0, "research/2026-12-16-quant/touch_strangle"); sys.argv = ["x"]
import importlib.util
spec = importlib.util.spec_from_file_location("ps", "research/2026-12-16-quant/touch_strangle/paper_strangle.py"); ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
rows = [json.loads(l) for l in open("research/2026-12-16-quant/touch_strangle/log/candidates.jsonl")]
live = [r for r in rows if r["mode"] == "live" and r["slot"] == "2026-12-16T00:00:00+00:00"]
first = {}; second = {}
for r in live:
    (second if r["market_id"] in first else first)[r["market_id"]] = r
T = dt.datetime(2026, 12, 16, 0, 0, tzinfo=dt.timezone.utc).timestamp()
out = []
for mid, r in first.items():
    lp = ps.last_print_before(r["cid"], int(T))
    rec = dict(mid=mid, arm=r["arm"], kind="eq" if r["arm"] == "secondary" and r["series"].split("-")[0] not in ("hyperliquid", "dogecoin", "bnb") else "crypto",
               yes_bid=r["yes_bid"], yes_ask=r["yes_ask"], p_mid=r["p"], v_live=r.get("vwap_no"), elig_live=r.get("eligible"), why=r.get("why"), fee_rate=r["fee_rate"],
               ask_no=r["book_no"]["asks"][0][0], print_p=lp[1] if lp else None, print_age=(T - lp[0]) if lp else None)
    if mid in second: rec["mid2"] = second[mid]["p"]
    out.append(rec)
json.dump(out, open("research/2026-12-16-quant/round2/results/live_vs_backfill_rows.json", "w"))
def shaded(p): return 0.5 * p + 0.5 * (0.70 if p < 0.60 else 0.77) * p
n = len(out); hasp = [o for o in out if o["print_p"] is not None]
print("live markets (first scan of slot 00:00Z)", n, "| with a print in the 3h before the slot:", len(hasp), f"({100*len(hasp)/n:.0f}%)  => backfill can see only this share of the universe")
inb = [o for o in out if 0.40 <= o["p_mid"] < 0.90]; print("live in 0.40-0.90 band:", len(inb), "| of which with a print:", sum(o["print_p"] is not None and 0.40 <= o["print_p"] < 0.90 for o in inb))
sp = [o["yes_ask"] - o["yes_bid"] for o in out]; print("YES spread: median %.3f p75 %.3f max %.3f" % (np.median(sp), np.percentile(sp, 75), max(sp)))
d = [o["v_live"] - (1 - o["p_mid"]) for o in out if o["v_live"]]; print("live NO VWAP($2.50) - (1 - YES mid): median %.4f mean %.4f p90 %.4f  (proxy assumes +0.0100)" % (np.median(d), np.mean(d), np.percentile(d, 90)))
print("\nPaired on markets with a print in 0.40-0.90 (proxy computed exactly like the backfill code):")
rows_ = []
for o in hasp:
    p = o["print_p"]
    if not (0.40 <= p < 0.90) or not o["v_live"]: continue
    vproxy = min(.999, 1 - p + .01); feeb = o["fee_rate"] * vproxy * (1 - vproxy)
    fair = shaded(p) if 0.5 <= p < 0.7 else None
    el_b = fair is not None and (1 - fair) - (vproxy + feeb) >= 0.05 and 2.5 / vproxy >= 5
    rows_.append((o["v_live"] - vproxy, p - o["p_mid"], o["print_age"] / 60, el_b, bool(o["elig_live"]), o["kind"]))
c0 = [r[0] for r in rows_]; c1 = [r[1] for r in rows_]; c2 = [r[2] for r in rows_]; print("  n", len(rows_))
print("  live VWAP - proxy fill: mean %+.4f median %+.4f  (positive = proxy too optimistic)  |  print minus live mid: mean %+.4f sd %.4f | print age min: median %.0f p90 %.0f" % (np.mean(c0), np.median(c0), np.mean(c1), st.pstdev(c1), np.median(c2), np.percentile(c2, 90)))
print("  eligible under backfill rule: %d  | eligible live: %d  | both: %d | backfill-only (would be a false entry): %d | live-only: %d" % (
    sum(r[3] for r in rows_), sum(r[4] for r in rows_), sum(r[3] and r[4] for r in rows_), sum(r[3] and not r[4] for r in rows_), sum(r[4] and not r[3] for r in rows_)))
print("  by kind: " + "; ".join(f"{k}: n {sum(r[5]==k for r in rows_)}, mean(live-proxy) {np.mean([r[0] for r in rows_ if r[5]==k]):+.4f}, backfill-elig {sum(r[3] for r in rows_ if r[5]==k)}, live-elig {sum(r[4] for r in rows_ if r[5]==k)}" for k in ("crypto", "eq") if any(r[5] == k for r in rows_)))
# worst/best-case print side: print at YES bid or YES ask -> proxy fill
for lab, key in (("print at YES bid", "yes_bid"), ("print at YES ask", "yes_ask"), ("print at YES mid", "p_mid")):
    e = 0; dd = []
    for o in inb:
        p = o[key]; v = min(.999, 1 - p + .01); fe = o["fee_rate"] * v * (1 - v); fair = shaded(p) if .5 <= p < .7 else None
        e += bool(fair is not None and (1 - fair) - (v + fe) >= .05 and 2.5 / v >= 5); dd.append(o["v_live"] - v if o["v_live"] else np.nan)
    print(f"  if every print were {lab}: backfill-rule eligible {e} of {len(inb)} in-band live markets (live-eligible {sum(bool(o['elig_live']) for o in inb)}); mean(live - proxy fill) {np.nanmean(dd):+.4f}")
m2 = [(o["mid2"] - o["p_mid"]) for o in out if "mid2" in o]
print("\n3-minute drift between the two scans of the slot (all 54 markets): mean |d mid| %.4f, p90 %.4f, max %.4f  (n %d)" % (np.mean(np.abs(m2)), np.percentile(np.abs(m2), 90), max(np.abs(m2)), len(m2)))
print("\n--- primary arm only (BTC/ETH/SOL/XRP weekly + monthly; the only arm H1 is tested on)")
pr = [o for o in out if o["arm"] == "primary"]
print("n", len(pr), "| YES spread median %.3f p75 %.3f p90 %.3f" % (np.median([o["yes_ask"] - o["yes_bid"] for o in pr]), np.percentile([o["yes_ask"] - o["yes_bid"] for o in pr], 75), np.percentile([o["yes_ask"] - o["yes_bid"] for o in pr], 90)))
dd = [o["v_live"] - (1 - o["p_mid"]) for o in pr if o["v_live"]]; print("live NO VWAP - (1 - YES mid): median %.4f mean %.4f p90 %.4f (n %d)" % (np.median(dd), np.mean(dd), np.percentile(dd, 90), len(dd)))
inp = [o for o in pr if 0.5 <= o["p_mid"] < 0.7]; print("primary in spec band [0.5,0.7): %d markets; live-eligible %d; no-depth/other why: %s" % (len(inp), sum(bool(o["elig_live"]) for o in inp), dict(collections.Counter(o["why"] for o in inp))))
print("spread of the in-band primary legs: " + str(sorted(round(o["yes_ask"] - o["yes_bid"], 3) for o in inp)))
