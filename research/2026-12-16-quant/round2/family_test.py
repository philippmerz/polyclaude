"""Round-2 core: (a) fill/fee/latency sensitivity of the spec rule on the complete crypto universe, (b) coins/periods/halves,
(c) strike-selection rules, multiple-testing accounting: Westfall-Young max-t over week-cluster bootstrap (jointly resampling
weeks across variants) + Bonferroni over the total number of variants ever tried for this claim.
Every variant's cluster return = mean over pairs of the ISO week of event end of (0.5*(pay_u/cost_u + pay_d/cost_d) - 1)."""
import sys, itertools; sys.path.insert(0, "round2")
from r2lib import *
rng = np.random.default_rng(12345)
L = load()
print("=== SPEC v1 RULE on the complete crypto universe (band [.5,.7), shaded-fair 5c gate, first slot, best edge)")
P0 = make_pairs(L); print(desc(P0, "baseline slip 1c fee 1%"))
print("\n=== (a1) fill-cost sensitivity (decision unchanged = gate evaluated with the same cost; pairs re-formed)")
for slip in (0.0, 0.01, 0.02, 0.03, 0.05):
    print(desc(make_pairs(price(L, slip)), f"slip {slip:.2f}"))
print(desc(make_pairs(price(L, 0.01, fee_rate=0.0)), "fee 0, slip 0.01"), "\n" + desc(make_pairs(price(L, 0.01, fee_rate=0.02)), "fee 2%, slip 0.01"))
print("\n=== (a2) print staleness: pairs whose both legs' decision print is fresh (age <= X)")
for age in (900, 3600, 10800):
    print(desc(make_pairs(L, max_age=age), f"max print age {age//60} min"))
print("\n=== (b) subsets of the spec rule: coin / period / half (each is a variant in the family)")
subs = {}
for c in ("bitcoin", "ethereum", "solana", "xrp"): subs["coin=" + c] = make_pairs(L[L.coin == c])
for p in ("weekly", "monthly"): subs["period=" + p] = make_pairs(L[L.period == p])
for h in sorted(L.half.unique()): subs["half=" + h] = make_pairs(L[L.half == h])
for k, v in subs.items(): print(desc(v, k))
# ---------------- family ----------------
fam = {}
for (lo, hi), gate, pick in itertools.product([(0.4, 0.6), (0.5, 0.7), (0.6, 0.8), (0.5, 0.9)], [0.0, 0.05], ["edge", "mid", "lowp", "highp"]):
    fam[f"band[{lo},{hi}) gate{gate} pick={pick}"] = make_pairs(L, lo, hi, gate, pick)
for k, v in subs.items(): fam["spec " + k] = v
print("\n=== (c) strike-selection and band grid, crypto all periods, slip 1c (first slot with both sides eligible)")
rows = []
W = sorted(L.wk.unique()); widx = {w: i for i, w in enumerate(W)}
M = np.full((len(fam), len(W)), np.nan)
for i, (k, P) in enumerate(fam.items()):
    if len(P) == 0: continue
    w = week_ret(P)
    for wk, r in w.items(): M[i, widx[wk]] = r
names = list(fam)
def tstat(Mx):
    n = np.sum(~np.isnan(Mx), 1); mu = np.nanmean(Mx, 1); sd = np.nanstd(Mx, 1, ddof=1)
    with np.errstate(all="ignore"): return np.where(n >= 8, mu / (sd / np.sqrt(n)), -np.inf)
t_obs = tstat(M); Mc = M - np.nanmean(M, 1, keepdims=True)    # null: each variant mean 0, same week structure
B = 5000; mx = np.empty(B)
for b in range(B):
    idx = rng.integers(0, len(W), len(W)); mx[b] = np.nanmax(tstat(Mc[:, idx]))
p_wy = np.array([(mx >= t).mean() for t in t_obs])
res = pd.DataFrame(dict(variant=names, pairs=[len(fam[k]) for k in names], clusters=np.sum(~np.isnan(M), 1), mean=np.nanmean(M, 1), t=t_obs, p_wy=p_wy,
                        lo90=[boot_ci(M[i][~np.isnan(M[i])])[0] if (~np.isnan(M[i])).sum() > 1 else np.nan for i in range(len(names))])).sort_values("t", ascending=False)
print(res.round(3).to_string(index=False))
NT = 99
print(f"\nfamily jointly bootstrapped: {len(fam)} variants. Total variants ever evaluated for the 'strangle has positive expectancy' claim: "
      f"{NT} upper bound (44 round-1 grid + 4 deep + {len(fam)} here + equity 3 + pre-sample 1 + timing 7, overlaps NOT removed) -> Bonferroni alpha(one-sided 5%) = {0.05/NT:.4f}")
print("best variant: t=%.2f, Westfall-Young FWER p=%.3f; Bonferroni-%d p=%.3f (normal approx)" % (res.t.iloc[0], res.p_wy.iloc[0], NT, min(1, NT * (1 - __import__('scipy.stats').stats.norm.cdf(res.t.iloc[0])))))
print("variants with FWER p < 0.10:", int((res.p_wy < 0.10).sum()))
res.to_csv("round2/results/family_variants.csv", index=False)
