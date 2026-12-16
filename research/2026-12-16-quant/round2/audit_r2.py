"""Adversarial audit of the spec-v1 strangle result on the complete crypto universe: try to kill (or explain) +3.6% and the older +30.6%."""
import sys, json; sys.path.insert(0, "round2")
from r2lib import *
L = load(); P = make_pairs(L); w = week_ret(P)
print("1. OUTCOME CHECK Gamma vs Binance candles (legs of the 135 pairs): does the candle touch through event end match Gamma's yes?")
COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}
KL = {c: np.load(f"{D}/kl_{s}.npz") for c, s in COIN.items()}
bad = 0; n = 0
for _, r in P.iterrows():
    for mid, K, dn, yes in ((r.mu, r.Ku, False, r.yu), (r.md, r.Kd, True, r.yd)):
        k = KL[r.coin]; i0 = np.searchsorted(k["t"], r["T"]); i1 = np.searchsorted(k["t"], r["end"])
        hit = (k["l"][i0:i1] <= K).any() if dn else (k["h"][i0:i1] >= K).any(); n += 1; bad += int(hit != bool(yes))
print(f"   legs {n}, mismatches {bad} ({100*bad/n:.1f}%)  [candle touch from T to endDate vs Gamma resolution]")
print("\n2. UNIVERSE COVERAGE / SURVIVORSHIP")
EV = json.load(open(f"{D}/ladder_events.json")); tot = 0; res = 0; notape = 0; amb = 0
import os
for e in EV:
    if not any(c in e["series"] for c in COIN) or ("monthly" in e["series"] and "before" in e["slug"]): continue
    for m in e["markets"]:
        tot += 1
        try: op = sorted(float(x) for x in json.loads(m["outcomePrices"]))
        except Exception: amb += 1; continue
        if op != [0.0, 1.0]: amb += 1; continue
        if not os.path.exists(f"{D}/tapes/{m['conditionId']}.json"): notape += 1
print(f"   crypto weekly+monthly markets {tot}; non-0/1 or unparsable outcome (dropped; 50/50 or void) {amb}; no tape {notape}; kept events {L.event.nunique()}, markets with >=1 qualifying slot {L.mid.nunique()}")
print("   note: markets with no print in the 3h before every slot never produce a decision row (illiquid strikes excluded ex-ante, a causal filter).")
print("\n3. WEIGHTING: cluster-mean vs pooled pair mean vs leave-out")
print(f"   week-cluster mean {w.mean():+.3f} | pooled-by-pair mean {P.ret.mean():+.3f} | median cluster {w.median():+.3f} | share clusters>0 {np.mean(w>0):.2f}")
for c in ("bitcoin", "ethereum", "solana", "xrp"):
    print(f"   leave out {c:9s}: cluster mean {week_ret(P[P.coin!=c]).mean():+.3f}")
top = w.sort_values(ascending=False); print(f"   drop best 3 clusters: {top.iloc[3:].mean():+.3f} | drop worst 3 (the -100% weeks): {w.sort_values().iloc[3:].mean():+.3f}")
print("\n4. OVERLAP: moving-block bootstrap over consecutive ISO weeks (block 4) and by calendar month")
ww = w.reindex(sorted(w.index)).values; rng = np.random.default_rng(1)
def mbb(v, b, n=10000):
    k = int(np.ceil(len(v) / b)); st = rng.integers(0, len(v) - b + 1, (n, k)); return np.array([np.concatenate([v[s:s + b] for s in row])[:len(v)].mean() for row in st])
for b in (1, 4, 8):
    x = mbb(ww, b, 3000); print(f"   block {b}: mean {ww.mean():+.3f} CI90 [{np.quantile(x,.05):+.3f},{np.quantile(x,.95):+.3f}]")
mo = P.groupby(pd.to_datetime(P.end, unit="s").dt.strftime("%Y-%m")).ret.mean(); print(f"   month-cluster: {len(mo)} months mean {mo.mean():+.3f} CI90 [{boot_ci(mo.values)[0]:+.3f},{boot_ci(mo.values)[1]:+.3f}]")
print("\n5. REGIME: pair return vs direction of the BTC week (up/down), and by double-touch")
bt = KL["bitcoin"]; P["ew"] = P.end
def wret(r):
    i0 = np.searchsorted(bt["t"], r["T"]); i1 = np.searchsorted(bt["t"], r["end"]) - 1; return np.log(bt["c"][i1] / bt["c"][i0])
P["btc_ret"] = [wret(r) for _, r in P.iterrows()]; P["trend"] = np.where(P.btc_ret > 0.02, "up>2%", np.where(P.btc_ret < -0.02, "down<-2%", "flat"))
for t, g in P.groupby("trend"): print(f"   BTC {t:9s}: pairs {len(g):3d} mean {week_ret(g).mean():+.3f} double-touch {np.mean((g.yu+g.yd)==2):.2f}")
print("\n6. STALE PRINT DOSE-RESPONSE: pair return by the older leg's print age")
P["age"] = np.maximum(P.age_u, P.age_d) / 60
for lo, hi in ((0, 15), (15, 60), (60, 180)):
    g = P[(P.age >= lo) & (P.age < hi)]; print(f"   age {lo:3d}-{hi:3d} min: pairs {len(g):3d} mean {g.ret.mean():+.3f} (pair-weighted) both-touch {np.mean((g.yu+g.yd)==2):.2f}")
print("\n7. CAPACITY at $125: stake $2.50/leg (nominal pair $5); live recorded NO-ask depth in the primary arm (Dec-16 00:00 scan):")
rows = [json.loads(l) for l in open("touch_strangle/log/candidates.jsonl")]
pr = [r for r in rows if r["mode"] == "live" and r["arm"] == "primary" and 0.5 <= r.get("p", 0) < 0.7]
dep = [sum(px * sz for px, sz in r["book_no"]["asks"][:3]) for r in pr]
print(f"   in-band primary rows {len(pr)}; $ depth in the best 3 NO ask levels: min {min(dep):.0f} median {np.median(dep):.0f} -> $2.50 is <= {2.5/min(dep)*100:.1f}% of the top-3 depth; capacity does not bind at our size")
