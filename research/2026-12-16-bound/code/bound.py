"""The bound: closed-form conditions + numerical verification (Monte Carlo) for polyclaude's scale.
Every input is read from a measured file or quoted with its source in PARAMS. Writes results/bound.txt/.json."""
import os, json, math, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, '..', 'results')
Q = os.path.join(HERE, '..', '..', '2026-12-15-algo', 'quant', 'data_local')
rng = np.random.default_rng(20261216)
T = []; J = {}
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); T.append(s)
emp = json.load(open(os.path.join(RES, 'empirics.json')))
books = open(os.path.join(RES, 'books_snapshot.txt')).read()
PARAMS = dict(
    W=125.0,                 # trading value, brief / bankroll.py
    C_server=8.0,            # USD/month, EUR 5-10 VPS (sniping REPORT 'Hosting'); 8 USD midpoint
    cap_trade=0.15, first_tranche=0.05,   # Philipp's sizing rules
    half_spread=0.005,       # median quoted half-spread, top-400 markets, books_snapshot.txt
    depth_1c_median=1497.0,  # median USD within 1c of best ask, books_snapshot.txt
    fee_rates=dict(sports=.05, crypto_other=.01, crypto_5m15m=.05, politics=.01, elections=.05, economics=.01, weather=.01, finance=.05, tech=.05, geopolitics=0.0),  # docs.polymarket.com fees
    rebate_threshold_30d=200000.0,  # docs.polymarket.com/programs/maker-rebates: standard rebates start at $200k 30-day maker volume
    reward_payout_floor=1.0, reward_min_size_median=50,   # help.polymarket.com liquidity rewards; books_snapshot.txt
)
J['params'] = PARAMS
W = PARAMS['W']; C = PARAMS['C_server']
def fee(rate, p): return rate * p * (1 - p)
def kl(pi, c):
    pi = min(max(pi, 1e-12), 1 - 1e-12); c = min(max(c, 1e-12), 1 - 1e-12)
    return pi * math.log(pi / c) + (1 - pi) * math.log((1 - pi) / (1 - c))
def g_bin(pi, c, f):     # expected log growth of staking fraction f on a binary that pays 1 at all-in cost c
    return pi * math.log(1 + f * (1 - c) / c) + (1 - pi) * math.log(1 - f)
def f_kelly(pi, c): return max(0.0, (pi - c) / (1 - c))

say('=== 1. per-trade decomposition: E[pnl/share] = alpha - fee(p) - s/2 - m(L)  (all USD/share)')
F = emp['F']
for name in ['ALL', 'size <50', 'size 50-500', 'size 500-5k', 'size >5k', 'cat sports', 'cat politics', 'cat crypto_level', 'cat culture', 'cat tech']:
    r = F[name]
    say(f"{name:14s} alpha_at_own_fill={r['own_sub5']:+.2f}c  m(5s)={r['own_sub5']-r['fol5']:.2f}c m(30s)={r['own_sub30']-r['fol30']:.2f}c m(120s)={r['own_sub120']-r['fol120']:.2f}c m(600s)={r['own_sub600']-r['fol600']:.2f}c  follower_gross@5s={r['fol5']:+.2f}c")
say('Reading: the average taker order >= $5 has alpha ~ +0.1c/share at its own fill (empirics F); a follower 5 s later')
say('has already lost 0.2-0.3c of it to impact, i.e. m(5s) > alpha. Fees average 0.61c/share (empirics A) and s/2 = 0.5c.')
A = emp['A']['ALL']
say(f"Zero-sum check (empirics A, ALL): taker gross {A['taker_gross_c']:+.2f}c, fee {A['fee_c']:.2f}c, taker net {A['taker_net_c']:+.2f}c/share; maker gross {A['maker_gross_c']:+.2f}c before rebates.")

say('\n=== 2. information-theoretic bound (nats per bet)')
say('Theorem: with market price p, our information G (containing p) and q = P(Y|G), the best achievable expected log-growth')
say('of a bet on Y at price p is E[ln q_Y/p_Y] = I(Y;G|p) + E[KL(P(Y|p) || p)]  (extra information + market miscalibration).')
say('Executing at p+k on the chosen side subtracts about E[k/p_side] (exactly E[ln p_side/(p_side+k)]).')
B = emp['B']
say(f"Miscalibration term measured on the copytrade universe (market-weighted): {B['kl_avg_nats']*1000:.2f} mnats/bet (bucket max {max(b['kl'] for b in B['bins'])*1000:.2f}).")
say('  NOTE: the universe keeps markets with >= $20k FINAL volume; in bracket families that filter is correlated with the outcome,')
say('  so this KL is an UPPER estimate of true miscalibration (section 7 audit).')
rows = []
for b in B['bins']:
    p = b['p']; side = p if b['y'] > p else 1 - p          # buy the side the bucket says is cheap
    k = PARAMS['half_spread'] + fee(0.01, p)
    cost_nats = math.log((side + k) / side)
    rows.append((p, b['kl'] * 1000, cost_nats * 1000))
say('  bucket p | KL (mnats) | execution cost at s/2=0.5c + 1% fee rate (mnats) | net')
for p, k1, k2 in rows:
    say(f'   {p:.3f}   {k1:6.2f}   {k2:6.2f}   {k1-k2:+7.2f}')
say('  => in every bucket the pure calibration map earns less than its execution cost: the "behavioural bias on price alone" source is <= 0 for us.')
say('Touch ladders (quant REPORT WS6): empirical pricer log-loss 0.6787 vs PM 0.6879 -> >= 9.2 mnats/bet of I+miscal, blend 0.6741 -> 13.8 mnats.')
pi_no, c_no = 1 - 0.386, (1 - 0.552) + PARAMS['half_spread'] * 2 + fee(0.01, 0.448)
say(f"  band 0.50-0.60 at prints: realised NO {pi_no:.3f} vs all-in NO cost {c_no:.3f} -> KL = {kl(pi_no, c_no)*1000:.1f} mnats/bet at full Kelly (but bets cluster by week)")
say('Vol-surface pricers (quant WS1): every model log-loss > PM (0.2168..0.2318 vs 0.2134) -> I(Y;G|p) estimate < 0: no information.')

say('\n=== 3. latency and competition')
say('Model: stale depth D_0 at edge e appears at T0; bots with latencies l_1<l_2<... take sizes s_i. Our capture at latency L, ticket s:')
say('   Pi(L) = e * min(s, (D_0 - sum_{l_i<L} s_i)^+).  The measured "USD left at real latency L" (sniping REPORT table) IS e*(D_0 - sum)^+.')
LEFT = dict(CPI=[1118, 1118, 1118, 14, 14, 0], jobs=[473, 473, 473, 25, 6, 0], PCEGDP=[311, 311, 311, 307, 0, 0], FOMC=[292, 206, 89, 89, 89, 0])
Ls = [0, 2, 3, 5, 10, 30]
s_t = PARAMS['cap_trade'] * W; e_stale = 0.3
for k, v in LEFT.items():
    cap = [min(s_t * e_stale, x) for x in v]
    say(f"  {k:7s} USD left by L {dict(zip(Ls, v))} -> our capture with s={s_t:.0f} USD at ~30% edge: {dict(zip(Ls, [round(c,1) for c in cap]))}")
say(f'  => at W={W:.0f}, Pi(L<=3s) = s*e = {s_t*e_stale:.1f} USD/release whenever we win (capital-bound, not edge-bound); Pi(L>=10s) ~ 0.')
say('  Releases/month ~3 (CPI, jobs, PCE/GDP; sniping REPORT) -> max ~' + f'{3*s_t*e_stale:.0f} USD/month before the {C:.0f} USD server.')
say('  Top wallet takes a median 78% of each CPI page (sniping REPORT): with n_eff competitors, P(first) for an equal-latency entrant ~ 1/(n_eff+1).')

say('\n=== 4. growth with fixed cost: minimum (edge, frequency, capital)')
say('Binary bet at all-in cost c with win prob pi=c+e: full-Kelly growth/bet = KL(pi||c) ~ e^2/(2c(1-c)); we use half Kelly (3/4 of it)')
say('capped at f<=15%. Monthly USD = W*(exp(N*g)-1) - C_fix. Detectability: n = (2*sqrt(c(1-c))/e)^2 bets for t=2.')
grid = []
for Wx in (125, 1000, 10000):
    for Cfix in (0.0, C):
        say(f'  -- W={Wx} USD, fixed cost {Cfix:.0f} USD/month: monthly net USD (x = infeasible <=0; * = edge not provable within 6 months)')
        hdr = '   e(c)\\N ' + ''.join(f'{n:>8d}' for n in (4, 10, 30, 100, 300, 1000)); say(hdr)
        for e in (0.005, 0.01, 0.02, 0.04, 0.08, 0.16):
            c0 = 0.5; pi = c0 + e; line = f'   {e*100:5.1f}   '
            for n in (4, 10, 30, 100, 300, 1000):
                f = min(0.5 * f_kelly(pi, c0), PARAMS['cap_trade'])
                f = min(f, 1.0 / max(n / 30.0, 1e-9))       # concurrency: 1-day holds, sum of open stakes <= W
                gm = n * g_bin(pi, c0, f)
                usd = Wx * (math.exp(gm) - 1)
                usd = min(usd, n * PARAMS['depth_1c_median'] * e / c0)   # capacity: per bet stake <= median 1c depth
                net = usd - Cfix
                nbets = (2 * math.sqrt(c0 * (1 - c0)) / e) ** 2
                prov = nbets / n <= 6
                grid.append(dict(W=Wx, C=Cfix, e=e, N=n, net=net, months_to_prove=nbets / n))
                line += f"{('%.0f' % net) if net > 0 else 'x':>7s}{'' if prov else '*'}"
            say(line)
J['grid'] = grid
say('  Break-even edge at W=125 with server (C=8): need N*KL >= ln(1+8/125)=0.062 nats/month.')
for n in (4, 10, 30, 100):
    e = next((x / 1000 for x in range(1, 500) if n * g_bin(0.5 + x / 1000, 0.5, min(0.5 * f_kelly(0.5 + x / 1000, 0.5), 0.15)) >= math.log(1 + C / W)), None)
    say(f'    N={n:4d}/month -> minimum net edge e* = {e*100 if e else float("nan"):.1f}c at c=0.5 (half Kelly, f<=15%)')

say('\n=== 5. Monte Carlo verification on the touch-ladder weekly baskets (quant data_local/touch_prints_market.pkl)')
tp = pd.read_pickle(os.path.join(Q, 'touch_prints_market.pkl'))
wk = tp.groupby('wk')['tk'].mean().sort_index()
mu, sd = wk.mean(), wk.std(ddof=1)
say(f'  weeks={len(wk)} mean={mu:+.3f} sd={sd:.3f} share>0={(wk>0).mean():.2f} worst={wk.min():+.3f}')
def sim(rets, f, weeks=52, n=20000):
    x = rng.choice(rets, size=(n, weeks), replace=True)
    lw = np.log1p(np.clip(f * x, -0.999999, None)).sum(1)
    return np.exp(np.median(lw)), np.mean(np.exp(lw) < 0.5), np.mean(lw) / weeks
for lab, shift in [('historical', 0.0), ('shrunk to OOS +3.4%', mu - 0.034), ('shrunk to +10%', mu - 0.10)]:
    r = (wk - shift).to_numpy()
    fs = np.linspace(0.01, 0.95, 95); gs = [np.mean(np.log1p(np.clip(f * r, -0.999999, None))) for f in fs]
    fstar = fs[int(np.argmax(gs))]
    for f in (0.05, 0.15, fstar):
        med, p50dd, g = sim(r, f)
        say(f'  {lab:22s} f={f:.2f}: E[log growth]/week={g*100:+.2f}%  1y median wealth x{med:.2f}  P(1y wealth<0.5)={p50dd:.3f}  USD/month at W=125 ~ {W*(math.exp(g*52/12)-1):+.1f}')
    nweeks = (2 * sd / max(mu - shift, 1e-9)) ** 2
    say(f'    weeks of live data to show mean>0 at t=2: {nweeks:.0f}')

say('\n=== 6. market making bound')
say('Maker USD/day <= theta*V*(s/2 - AS) + rewards + rebates.  Rebates: need 200k USD 30-day maker volume (docs); our W=125 turned 10x/day')
say(f'   = {125*10*30:,.0f} USD/30d < 200k -> rebates = 0.  Rewards: daily payout floor 1 USD; median rewardsMinSize 50 shares (books_snapshot);')
say('   quant WS3 sim: rewards 1.71 USD/day/market vs adverse-selection -2.94 USD/day -> -1.23 USD/day mean at their size.')
say('   Our max quotable notional ~ W split two-sided -> at 50-share minimum and p~0.5 that is ~5 markets; even at break-even AS the')
say('   reward share needed to clear the 1 USD/day floor per market is unattainable in pools of 77.4k USD/day over 8,225 markets (9.4 USD/market/day mean).')
say('\n' + books)
json.dump(J, open(os.path.join(RES, 'bound.json'), 'w'), indent=1, default=float)
open(os.path.join(RES, 'bound.txt'), 'w').write('\n'.join(T))
