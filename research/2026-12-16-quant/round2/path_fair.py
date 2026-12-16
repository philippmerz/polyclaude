"""(a) Is the strangle's measured return just 'touch is overpriced on average'? Compare, on the 135 spec-v1 pairs and on all first-slot
in-band legs: market price p, empirical path-model touch probability P_emp (Binance 1m history before T only), realised touch rate, and
the expected pair return implied by each ((1-q)/cost - 1 with q = p or P_emp)."""
import sys; sys.path.insert(0, "round2")
from r2lib import *
X = pd.read_pickle(D + "/r2_pemp_legs.pkl"); L = load(); P = make_pairs(L)
pe = {(m, t): v for m, t, v in zip(X.mid, X["T"], X.pemp)}
P["pe_u"] = [pe[(m, t)] for m, t in zip(P.mu, P["T"])]; P["pe_d"] = [pe[(m, t)] for m, t in zip(P.md, P["T"])]
ll = lambda q, y: float(-(y * np.log(np.clip(q, .01, .99)) + (1 - y) * np.log(1 - np.clip(q, .01, .99))).mean())
print("== spec-v1 pairs (135): per-leg touch probability: market vs path model vs realised")
for lab, s in (("all", P), ("weekly", P[P.period == "weekly"]), ("monthly", P[P.period == "monthly"]), ("H1", P[P.half.str.startswith("H1")]), ("H2", P[P.half.str.startswith("H2")])):
    p_ = np.r_[s.pu, s.pd_]; q_ = np.r_[s.pe_u, s.pe_d]; y_ = np.r_[s.yu, s.yd]
    print(f"  {lab:8s} legs {len(p_):3d}: mean p {p_.mean():.3f} | P_emp {q_.mean():.3f} | realised {y_.mean():.3f} | up: p {s.pu.mean():.3f} P_emp {s.pe_u.mean():.3f} real {s.yu.mean():.3f} | down: p {s.pd_.mean():.3f} P_emp {s.pe_d.mean():.3f} real {s.yd.mean():.3f}")
# expected pair return under each belief, cost as paid
def exp_ret(s, q_u, q_d): return 0.5 * ((1 - q_u) / s.cu + (1 - q_d) / s.cd) - 1
for nm, qu, qd in (("market price p (zero-edge benchmark = -cost)", P.pu, P.pd_), ("path model P_emp", P.pe_u, P.pe_d), ("realised touches", P.yu, P.yd)):
    w = pd.Series(exp_ret(P, qu, qd).values, index=P.index).groupby(P.wk).mean(); lo, hi = boot_ci(w.values)
    print(f"  expected pair return if touch prob = {nm:46s}: week-cluster mean {w.mean():+.3f}  CI90 [{lo:+.3f},{hi:+.3f}]")
d = (exp_ret(P, P.yu, P.yd) - exp_ret(P, P.pe_u, P.pe_d)); w = d.groupby(P.wk).mean(); print(f"  realised minus path-model-expected: {w.mean():+.3f} CI90 [{boot_ci(w.values)[0]:+.3f},{boot_ci(w.values)[1]:+.3f}]  (0 = model explains the return; the model is not luck-neutral: sample is one regime)")
print("\n== all first in-band slot legs (p in [0.5,0.7), crypto, one row per market) - is touch overpriced on average, and in which direction")
F = X[(X.p >= .5) & (X.p < .7)].sort_values("T").groupby("mid").first()
for lab, g in (("all", F), ("up", F[~F.down]), ("down", F[F.down])):
    w = g.groupby(g.wk if "wk" in g else pd.to_datetime(g.end, unit="s").dt.strftime("%G-W%V")).apply(lambda x: (x.p - x.yes).mean(), include_groups=False); lo, hi = boot_ci(w.values)
    print(f"  {lab:5s} markets {len(g):4d}: p {g.p.mean():.3f} P_emp {g.pemp.mean():.3f} realised {g.yes.mean():.3f} | mean(p - touch) week-cluster {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] | LL mkt {ll(g.p,g.yes):.4f} model {ll(g.pemp,g.yes):.4f}")
print("\nbreak-even overpricing needed: cost of a NO fill ~ slip 1c + fee 1%*v(1-v)=0.25c => touch must be overpriced by >= ~1.3c per leg just to break even.")
