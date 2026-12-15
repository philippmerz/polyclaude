"""Numerical checks of the closed forms used in REPORT.md (run: python verify.py; all asserts must pass)."""
import math, numpy as np
rng = np.random.default_rng(7)
# 1) Growth decomposition: E[ln q_Y/p_Y] = I(Y;G|p) + E[KL(r(p)||p)], r(p)=P(Y=1|p).
n = 2_000_000
z = rng.normal(size=n)                          # latent truth driver
s = rng.normal(size=n)                          # private signal component
true = 1 / (1 + np.exp(-(z + 0.8 * s)))         # P(Y=1 | z, s)
Y = rng.random(n) < true
r = 1 / (1 + np.exp(-z / math.sqrt(1 + 0.8**2 * math.pi / 8)))  # approx P(Y=1|z) (probit-logit approx), calibrated public posterior
p = np.clip(0.5 + 0.8 * (r - 0.5), 1e-4, 1 - 1e-4)             # market shrinks toward 0.5 -> miscalibrated (longshot-style)
q = true                                                        # we know z and s
def lnp(x, y): return np.where(y, np.log(x), np.log(1 - x))
lhs = np.mean(lnp(q, Y) - lnp(p, Y))
# estimate terms by binning on z (p is a function of z)
bins = np.quantile(z, np.linspace(0, 1, 401)); b = np.clip(np.digitize(z, bins) - 1, 0, 399)
rb = np.bincount(b, weights=Y) / np.bincount(b); rr = rb[b]
I = np.mean(lnp(q, Y) - lnp(np.clip(rr, 1e-6, 1 - 1e-6), Y)); M = np.mean(lnp(np.clip(rr, 1e-6, 1 - 1e-6), Y) - lnp(p, Y))
print(f'decomposition: lhs={lhs:.4f} I={I:.4f} miscal={M:.4f} sum={I+M:.4f}')
assert abs(lhs - (I + M)) < 2e-3
# 2) Kelly growth of a binary at cost c, true pi: max_f E ln = KL(pi||c), f* = (pi-c)/(1-c)
for pi, c in [(0.55, 0.5), (0.614, 0.46), (0.3, 0.25)]:
    fs = np.linspace(0, 0.99, 9901)
    g = pi * np.log1p(fs * (1 - c) / c) + (1 - pi) * np.log1p(-fs)
    kl = pi * math.log(pi / c) + (1 - pi) * math.log((1 - pi) / (1 - c))
    print(f'kelly: pi={pi} c={c} max g={g.max():.5f} KL={kl:.5f} f*={fs[g.argmax()]:.3f} formula={(pi-c)/(1-c):.3f}')
    assert abs(g.max() - kl) < 1e-5 and abs(fs[g.argmax()] - (pi - c) / (1 - c)) < 2e-3
    sim = rng.random(400_000) < pi; f = (pi - c) / (1 - c)
    mc = np.mean(np.where(sim, np.log1p(f * (1 - c) / c), np.log1p(-f)))
    assert abs(mc - kl) < 3e-3
# 3) half Kelly gives 3/4 of the full-Kelly growth for small edges
pi, c = 0.52, 0.5; f = (pi - c) / (1 - c)
g = lambda f: pi * math.log1p(f * (1 - c) / c) + (1 - pi) * math.log1p(-f)
print(f'half-Kelly ratio {g(f/2)/g(f):.3f}'); assert abs(g(f / 2) / g(f) - 0.75) < 0.01
# 4) detectability: bets for t=2 at edge e, cost c: n=(2 sqrt(c(1-c))/e)^2 -> check by simulation that t~2 on average
c, e = 0.5, 0.04; nb = int((2 * math.sqrt(c * (1 - c)) / e) ** 2)
ts = []
for _ in range(2000):
    x = (rng.random(nb) < c + e).astype(float) - c; ts.append(x.mean() / (x.std(ddof=1) / math.sqrt(nb)))
print(f'detectability: n={nb} mean t={np.mean(ts):.2f}'); assert abs(np.mean(ts) - 2) < 0.1
print('ALL CHECKS PASSED')
