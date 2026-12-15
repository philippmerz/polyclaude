# How much can a non-LLM automated strategy extract at polyclaude's scale? A bound, a feasibility map, and the frontier (16 Dec 2026)

Written 15–16 Dec 2026, 22:15–00:30 CET. Read-only: no orders were placed. Polymarket traffic went only over the [redacted] [redacted] (pm_net.py exit 0, NL).
All code is in `code/`, all outputs in `results/`. Every number below names its source file, a query in this folder, or a URL.

## 0. Verdict in one paragraph

At W ≈ $125, nothing that is (a) public-information, (b) slower than about 3 s and (c) priced off the market price alone can have positive expected log-growth after costs. That is a theorem plus measured inputs, not a hunch (§1.3–1.4). Only three things can break it: being faster than the incumbents on a public source (latency), holding information the price doesn't contain (I(Y;G|p) > 0), and a structural mispricing large enough to beat about 1–2c of round-trip cost per share. At our capital, every one of these is **capital-bound before it is edge-bound**. The best measured candidates top out at roughly $10–40/month even when everything goes right. The only regions where the math allows a meaningful edge are the touch-ladder NO (§4, region A), sub-second crypto-candle spot-lag (region B, server needed), and a sharp-book information edge on sports (region C, untested). I also killed one apparent new edge, weather "favourite overpricing" (+20–50%/$ in the first pass). It came from a look-ahead in how the shared copytrade dataset was selected (§2.1). That bias also contaminates parts of the earlier studies' bracket-market results.

## 1. The bound

### 1.1 Per-trade decomposition, measured
For a taker trade of one share at price p (the side bought):

```
E[pnl] = a − f(p) − s/2 − m(L)
  a      information value vs the efficient price (the true win prob minus p_mid)
  f(p)   taker fee = rate·p(1−p)  (rate 0–0.05 by category; docs.polymarket.com fees page)
  s/2    half-spread paid
  m(L)   further adverse move between the signal and our fill at latency L (markout / decay)
```

Calibration (19.1M taker orders ≥$5, 31,010 binary markets resolved 1 Sep–15 Dec 2026, copytrade tape; `results/empirics.txt` [A],[F], `results/bound.txt` §1):

| quantity | value | source |
|---|---|---|
| s/2, top-400 markets, mid in (0.1,0.9) | median 0.5c (p75 0.95c, p90 1.5c) | books_snapshot.txt (live, 15 Dec 22:37 CET) |
| depth within 1c of the best ask | median $1,497 (p10 $33, p90 $21k) | books_snapshot.txt |
| average fee paid by takers | 0.61c/share | empirics [A] |
| taker gross at own fill (a − s/2) | +0.09c/share (all), +0.24c sports, +0.44c politics | empirics [A],[F] |
| m(5 s) / m(30 s) / m(120 s) | 0.25 / 0.27 / 0.24c (all) | bound.txt §1 |
| taker net, all | **−0.52c/share; −$57.7M on $5.51B (−1.05%/$)** | empirics [A], top_wallets.txt |
| follower gross at +5 s | −0.13c (all); event-weighted net: sports −0.72c±0.09 | bound.txt §1, follower_check.txt |

Reading: the average taker has about 0.6c of information per share (0.09c gross after paying 0.5c spread). A follower 5 s later has already lost 0.25c of it, and fees take another 0.61c. **Copying flow fails structurally because m(5 s) > a − s/2.** This is the copytrade result, now decomposed. The top 1% of wallets earn 86% of all positive taker P&L (top_wallets.txt).

### 1.2 Zero-sum accounting
Before fees, taker P&L and maker P&L sum to zero per share: takers +0.09c, makers −0.09c (empirics [A]). After fees, takers lose 1.05%/$ in aggregate. Fees fund maker rebates, but those start at **$200k of 30-day maker volume** (docs.polymarket.com/programs/maker-rebates). Even turning $125 over 10× a day gives $37.5k/30d, so **our rebates are exactly 0**. Liquidity rewards pay nothing on any day below $1 (help.polymarket.com, Liquidity Rewards), and the median rewardsMinSize is 50 shares (books_snapshot.txt). The earlier quant sim measured passive farming at −$1.23/day/market (quant REPORT WS3).

### 1.3 Information-theoretic bound (the precise reason "a better model" fails)
**Theorem.** Let p be the market price, G our information with σ(p) ⊆ G, q = P(Y|G) and r(p) = P(Y|p). The best achievable expected log-growth from betting on Y at price p (full Kelly, no costs) is

```
E[ln q_Y / p_Y] = I(Y; G | p) + E[ KL( r(p) || p ) ]
               = (information the price lacks) + (market miscalibration)
```

*Proof.* Write ln(q_Y/p_Y) = ln(q_Y/r_Y) + ln(r_Y/p_Y). Because σ(p) ⊆ G, the first term's expectation is the conditional mutual information I(Y;G|p). The second term's expectation, conditional on p, is KL(r(p)||p). ∎ A simulation checks it: lhs 0.0612 = 0.0573 + 0.0039 (`results/verify.txt`). Executing at p + κ on the chosen side subtracts E[ln((p_side+κ)/p_side)] ≈ κ/p_side.

Plugged in:
- **Miscalibration, whole market:** 0.55 mnats per market-bet, with a bucket maximum of 2.9 mnats at p 0.90–0.95 (empirics [B]). Execution at s/2 = 0.5c plus a 1% fee costs 6–17 mnats per bet in the same buckets. **Net is negative in every one of 20 price buckets** (bound.txt §2). So a price-only longshot or favourite map can't pay us. The 0.55 is itself an upper estimate (§2.1).
- **Vol-surface models (quant WS1):** every model's log-loss is worse than PM's (0.2168–0.2318 vs 0.2134). The estimated I(Y;G|p) is ≤ 0, so growth is ≤ 0.
- **Touch ladders (quant WS6):** the empirical pricer beats PM by 9.2 mnats per market (13.8 blended). At prints in the 0.50–0.60 band, realised NO is 0.614 against an all-in NO cost of 0.460, giving **47 mnats per bet before clustering**. It is the only measured source where information plus miscalibration exceeds cost by an order of magnitude.

### 1.4 Latency and competition
Model: stale depth D₀ at edge e appears at T0. Bots with latencies l₁ < l₂ < … take sizes sᵢ. Our capture at latency L with ticket s is

```
Π(L) = e · min( s, (D₀ − Σ_{lᵢ<L} sᵢ)⁺ )
```

The sniping study's "USD left at real latency L" measures e·(D₀ − Σ)⁺ directly.

| source | USD left at L=0/2/3/5/10/30 s (median per release) | our Π at s = 15%·W = $19, e ≈ 30% |
|---|---|---|
| CPI | 1118/1118/1118/14/14/0 | $5.6 while L ≤ 10 s, 0 at 30 s |
| jobs | 473/473/473/25/6/0 | $5.6 (L ≤ 10 s) |
| PCE/GDP | 311/311/311/307/0/0 | $5.6 (L ≤ 5 s) |
| FOMC | 292/206/89/89/89/0 | $5.6 (L ≤ 10 s) |

Source: bound.txt §3 and the sniping REPORT table. **At W = $125, Π is capital-bound (s·e) and not edge-bound.** About 3 releases a month gives at most about $17/month even if we win every race, against an $8/month server. The incumbents are concentrated: the top wallet takes a median 78% per CPI page. An equal-latency entrant against n_eff incumbents wins with probability about 1/(n_eff+1). The other measured L* values (when the stale depth falls below our ticket) are: quakes about 10–15 min (sniping quake_kill), SCOTUS about 70–110 s, speech mentions about 2 s, copied flow < 5 s (§1.1), and crypto-candle spot-lag sub-second (PolyTest, §3).

### 1.5 Capacity
A ticket binds when 0.15·W exceeds the depth available at the edge price:
- top-400 markets: median depth within 1c is $1,497, so it binds at **W ≈ $10k** (p25 $236 means W ≈ $1.6k);
- event-stale liquidity: about $1k per CPI release at ≤ 2 s, about $100 per quake (sniping REPORT), so it binds at W ≈ $700–7k;
- spot-lag candles: $114 median within 1c (PolyTest), so it binds at W ≈ $760;
- weather brackets: $10 median printed in the 10 min after a fill (deepdive.txt), so it binds now.

### 1.6 Growth with fixed costs, and how long it takes to know
A binary bet at all-in cost c with win probability π = c + e has full-Kelly growth KL(π||c) ≈ e²/(2c(1−c)) per bet. Half Kelly keeps 3/4 of it (verify.txt). With N independent bets a month, a stake cap of f ≤ 15% and a fixed cost C, **the strategy grows the account only if N·g(e, c, f) > ln(1 + C/W)**. Separately, **proving the edge at t = 2 takes n = 4c(1−c)/e² bets** (verify.txt: n = 625 gives a mean t of 2.02).

Minimum net edge at c = 0.5, W = $125, C = $8 (server), half Kelly (bound.txt §4):

| N independent bets/month | 4 | 10 | 30 | 100 |
|---|---|---|---|---|
| minimum net edge e* | 10.2c | 6.5c | 3.8c | 2.1c |
| months to prove e* at t=2 | 24 | 24 | 23 | 23 |
| months to prove a 4c edge | 156 | 63 | 21 | 6.3 |

Note what the middle row says: **at the break-even edge, proving it takes about two years whatever the frequency**. The full grid (W ∈ {125, 1k, 10k}, C ∈ {0, 8}, e from 0.5 to 16c, N from 4 to 1000) is in bound.txt §4. **Feasible region at W = $125:** with a server, net e ≥ 4c needs N ≥ 30/month; at N ≤ 10 it needs e ≥ 6.5c. Without a server (box only), any e > 0 grows the account, but at our size every e ≤ 2c × N ≤ 100 cell is worth ≤ $8/month and can't be verified within six months.

Monte Carlo on the real touch-ladder weekly baskets (65 weeks, mean +0.405, sd 0.716, worst −100%; bound.txt §5):

| assumption on the true edge | f = 5% (first tranche) | f = 15% (cap) | weeks of live data to prove at t=2 |
|---|---|---|---|
| historical (+40.5%/week) | +1.9%/week, ≈ +$11/month | +5.4%/week, ≈ +$33/month | 12 |
| shrunk to +10% | +0.4%/week, ≈ +$2.4/month | +0.9%/week, P(halving in 1y) 6.4% | 205 |
| shrunk to OOS +3.4% | ≈ +$0.6/month | negative (−0.09%/week) | 1,772 |

### 1.7 Mechanics: negRisk, mint and merge
Live scan, 60 active negRisk events among the top 200 by 24h volume (negrisk_scan.txt, 22:41 CET):
- Median sum of best YES asks is 1.020; median sum of best bids is 0.977.
- Only 4 events had an ask-sum below 0.99, and none had a bid-sum above 1.01.
- The real gaps sit on very long-dated events. "Presidential election winner 2028" had an ask-sum of 0.952 with 20 shares at the thinnest leg, which is 5% over 2.9 years, about 1.7%/yr, below Aave. "Democratic nominee 2028" was 0.979.
- The one 0.016 ask-sum was an event resolving that day, most likely already decided (stale books).

Historic arbitrage (Saguillo et al. 2025, arXiv:2508.03474) extracted about $40M, almost all of it market-rebalancing; a public summary puts combinatorial arb at about 0.24% of it. Quant WS5 found mechanical ladder gaps ≤ 1.5c. **Bound: mechanics pay below the cost of capital unless you are the first taker within seconds of a book dislocation**, which is a latency strategy again.

### 1.8 The master inequality (all conditions must hold)
```
(I1) edge     a(L) − f(p) − s/2 − m(L) ≥ e*(N, W, C)                 [§1.1, §1.6 table]
     with a ≤ p_side·(I(Y;G|p) + KL(r||p)) in nats                    [§1.3]
(I2) growth   N · KL_half(e, c, f≤0.15) > ln(1 + C/W)                 C = 0 (box) or $8 (NL server)
(I3) latency  L < L*(source): macro 3–5 s, FOMC ~2 s, SCOTUS ~70 s, quakes ~10 min, copy < 5 s, candle spot-lag < 1 s
(I4) capacity 0.15·W ≤ D(e) → binding at W ≈ $10k (books), ~$1k (event-stale), ~$760 (candles), now (weather)
(I5) proof    4c(1−c)/e² / N ≤ horizon (6 months)
```

**Feasibility map at W = $125 (✓ = all of I1–I5 can hold, ✗ = measured to fail, ? = untested):**

| latency class  edge source | price-only bias | public model (vol, weather) | extra information | mechanics (negRisk, merge) | liquidity provision |
|---|---|---|---|---|---|
| < 1 s (NL server) | — | — | **? B: candle spot-lag** ($114 deep, 595 opp/31 d) | ✗ (gaps ≤ 1–2c) | ✗ (rebates 0, AS) |
| 1–10 s (NL server) | — | — | ✗/? macro: capital-bound ≤ $17/mo; SCOTUS rare | ✗ | ✗ |
| minutes (server) | — | — | ? quakes ≤ $10–40/mo | — | — |
| hours (box OK) | ✗ (KL < cost, §1.3) | ✗ (log-loss ≥ PM) | **? C: sharp-book sports**; **A: touch-ladder NO ✓ historically** | ✗ (long-dated only) | ✗ |

## 2. Self-audit

### 2.1 A look-ahead in the shared dataset, and the weather "edge" it created
The copytrade universe keeps markets with **≥ $20k FINAL volume**. In bracket families (weather, economics and finance ranges, culture counts, politics primaries) final volume is caused by the outcome: the bracket the temperature drifts into gets traded. My first pass on that tape found weather favourites overpriced by 11–20%/$ in every month from Sep to Dec, and an event-clustered walk-forward kept selecting weather cells (empirics2.txt, deepdive.txt). I re-tested on **every bracket of 280 city-days** (3,079 brackets, all exactly one winner; weather_full.py and weather_full.txt):
- Brackets with high volume within their event: mean price 0.444 at t0−24h, realised 0.710. Other brackets: price 0.041, realised 0.000. **That is the artefact.**
- On all brackets, the rules fail at t0−24h: buy YES on 0.15–0.40 returns −17.7% ± 9.8; NO on the favourite −26.7% ± 15.1.
- PolyTrading's independent test on 1,977 weather events found no edge for ECMWF, GFS or Open-Meteo rules (polytrading.app/research/weather-vs-forecast-models).

**Weather is dead.** The same filter explains the share-weighted "follow culture/tech flow" positives in empirics [F]. With equal weight per event they turn negative (culture −0.23c and −1.91c, tech −1.50c and −2.01c; follower_check.txt). Politics negRisk follow-flow (+0.69c ± 0.24) is the same family and should be presumed an artefact. **Implication for earlier studies:** bracket-category longshot results built on that universe are suspect (e.g. copytrade's "crypto ladder longshots +18–72%").

### 2.2 Touch-ladder robustness to the same bias
The touch universe was filtered at ≥ $5k final volume (2026-11-30-niche-hunt/touch_fetch.py ← closed_5k.json). The touch rate does not rise with volume: by volume quartile it is 0.503, 0.563, 0.542 and 0.378, against prices of 0.652, 0.658, 0.648 and 0.644. The NO return is positive in every quartile (+41%, +19%, +20%, +71%). The touch edge is **not** this artefact, and if anything the cut removes strikes that look like Q1, which also favour NO. What remains unresolved is regime: only 2 OOS weeks at +3.4%, and one live week at −71% (quant REPORT).

### 2.3 Other checks
- Walk-forward cell selection on the leader's price looked positive: taker +5.0% ± 0.9, maker +21% ± 5 (empirics [E]). With event clustering and **the follower's fill at +30 s**, taker drops to +1.7% ± 1.4. Maker drops to +1.3% ± 0.75, of which weather (artefact) and crypto candles are the only consistent parts (empirics2.txt).
- Per-$ means at extreme prices are dominated by lottery outcomes. All headline tests use winsorised per-$ returns and per-share values clustered by event.
- **Assumptions that could flip a conclusion:** (i) our latency to a source. Macro is worth testing only if bls.gov serves the release to an outside poller within about 1 s (unmeasured). (ii) The touch-ladder regime. (iii) We see taker prints only, so maker-specific skill is invisible to these data. (iv) Live books are one snapshot at 22:37 CET.
- **What would falsify the bound:** a strategy with net edge ≥ e*(N) (§1.6) at a latency we actually achieve, shown out of sample on all-markets data (no volume filter) at the follower's fill, clustered by event. Or a measured I(Y;G|p) > cost from a source not in p, such as a sharp book that leads PM.

## 3. The frontier: what the cutting edge actually does, and whether we can

| technique | state of the art (source) | feasible for us? | why, quantitatively |
|---|---|---|---|
| Favourite-longshot exploitation | Kalshi, 300k+ contracts: sub-10c contracts lose > 60% after fees, > 70c contracts earn small positive returns (Bürgi, Deng & Whelan 2026, CEPR VoxEU; SSRN 5502658). Snowberg & Wolfers 2010: misperception, not risk-love | **No** | On PM the miscalibration is 0.55 mnats against 6–17 mnats of execution cost (§1.3). WS2 decayed to +2.2–2.8% in H2 2026 (quant). |
| Weather-model trading | Bots run ECMWF/GFS ensembles (polbots.com, polybotrank.com) | **No** | No edge on 1,977 events (PolyTrading). Our all-bracket re-test is negative (§2.1). |
| Market making (Avellaneda-Stoikov or Glosten-Milgrom adapted to binaries) | Logit jump-diffusion "belief vol" kernel (arXiv:2510.15205). Optimal binary MM with settlement risk (Feil & Nendel, alphaXiv 2607.17991). Open-source poly-maker (warproxxx, maker-only, political markets, reward-ranked; README warns it "can lose money") | **No** at $125 | Rebates need $200k/30d, so 0. Rewards have a $1/day floor and 50-share minimums. Passive farming is −$1.23/day/market (quant WS3). The best candle MM bots earn 2.1–3.5% on $14–25M volume, and for 4 of 8 bots rebates paid more than trading (settled.report, 7 Nov 2026). |
| LMSR / AMM liquidity | Hanson's LMSR has loss bounded by b·ln(n) (Hanson, "Logarithmic market scoring rules") | n/a | PM is a CLOB. |
| Rebalancing / combinatorial arb | ~$40M extracted Apr 2024–Apr 2025, almost all single-market rebalancing (Saguillo et al., arXiv:2508.03474). NegRisk scanners on GitHub (matthewnyc2/arbitrage, pechasssmaxx/polymarket-arbitrage-bot) | **No** | Live gaps are ≤ 2c except on long-dated events (1.7%/yr). Fleeting gaps are latency races (§1.7). |
| Copy / insider screens | Insider-style screens: a tight screen of 1,316 bets underperforms matched bets by −5.4c (RePEc gve 2026-018). Leaderboard persistence is 59% (leaderboardcheck.com). arXiv:2605.00459: only 0.7% of markets are even scorable | **No** | m(5 s) > a (§1.1). |
| News and resolution-source sniping | Dedicated macro bots fill within 2–7 s (sniping REPORT) | **Marginal** | Capital-bound at ≤ $17/month (§1.4) and needs a server. |
| Crypto candle spot-lag | +17.5%/trade at T−30 s when spot moved ≥ 10 bp, z = 15, $114 median depth, 595 opportunities in 31 days, "~$10k/month hard ceiling" (polytest.io, Sep 2026) | **Untested: region B** | At our ticket, depth doesn't bind: 595 × $19 × 17% ≈ $1.9k/month only if we won every race. Our tape at the follower's +5 s fill shows ≈ 0 in the last 30–90 s (deepdive.txt), so the edge sits below 5 s. |
| In-play sports latency | Pro feeds (Sportradar, Opta) at 200–500 ms vs book repricing (PolyArbiter on X, 16 Apr 2026). Top wallets by P&L include in-play bots such as 0x821dab05 (406k orders, 68% within 5 min of end, ROI 1.0%) and 0xa38a455b (95% near/after start, ROI 7.7%) (top_wallets.txt) | **No** | The data feed costs far more than our P&L. Our latency is not competitive. |
| Sharp-book relative value (sports) | Pinnacle no-vig vs PM tools (Apify yakk000, oddspush.com). The top taker wallets are large sharp sports bettors: median orders $45–48k, ROI 13–32% (top_wallets.txt) | **Untested: region C** | It is an I(Y;G|p) > 0 source that works at hours-to-minutes latency (box-friendly). The sports fee of 0.05·p(1−p) is 1.25c at p = 0.5, plus 0.5c spread, so we need a gap of ≥ ~4–6c net (§1.6). |
| Microstructure facts | PM order book: longshot spread premium, depth flatter than top-of-book, median self-trade share 1% (Dubach 2026, alphaXiv 2604.24366) | info | Used for the s/2 and depth assumptions. |

## 4. Where the strategy hunt should look (the actual output)
**A. Touch-ladder NO (hours latency, box OK, no server).** This is the only source with a measured edge an order of magnitude above cost (47 mnats/bet vs about 10–20 mnats of cost) that survives the volume-artefact check (§2.2). The gap is regime risk, and proof takes 12 weeks if the edge is real at its historical size but 205 weeks at +10%. Action: keep the paper log, add equity ladders, and look for **pre-2026 ladders** (2024–25) to test whether the regime holds. Size at f = 5% while proving.

**B. Crypto 5/15-min candle spot-lag (latency < 1 s, NL server).** This is the largest theoretical pot at our size (≈ $1.9k/month if we won every race) and depth doesn't bind below W ≈ $760. Decisive test, read-only and no orders: a logger on an NL server that records the Binance tick, the PM best ask and the time to reprice, measuring how many stale asks of ≥ $19 survive ≥ 50/100/200 ms. **The bound says it is worth doing only if ≥ 10% of the PolyTest opportunities are still open at our measured reaction time.** It needs Philipp's server approval.

**C. Sharp-book vs PM on sports (minutes, box OK).** This is the one untested source of extra information I(Y;G|p) that fits our latency. Test: snapshot Pinnacle (or another sharp book) no-vig and PM books for N ≥ 300 events, then check whether gaps ≥ 4c net close toward the sharp price and whether outcomes follow the sharp side, clustered by event. Free odds-API tiers cap the request count, so check the cost before scaling.

**Not worth more time (with the reason):** price-only longshot or favourite maps (KL < cost), vol surfaces (log-loss ≥ PM), weather (artefact; PolyTrading null), copy trading (m(5 s) > a), passive MM and rewards (rebates 0, $1 floor, adverse selection), negRisk/merge (below cost of capital), HL carry (2–6% APR < Aave), macro sniping at $125 (capital-bound ≤ $17/month minus the server). Quakes stay a marginal add-on if a server exists for B anyway.

## 5. Files
- `code/empirics.py` A–F on the copytrade tape (zero-sum, calibration, price-bucket returns, walk-forward, decay); `code/empirics2.py` event-clustered follower-fill audit; `code/deepdive.py` weather and candle tables; `code/follower_check.py`
- `code/weather_full.py`, `code/weather_eval.py` all-bracket weather re-test ([redacted]; raw cache gitignored)
- `code/books_snapshot.py`, `code/negrisk_scan.py` live read-only snapshots; `code/top_wallets.py`
- `code/bound.py` bound tables and the touch Monte Carlo; `code/verify.py` asserts for the theorem, Kelly, half-Kelly and detectability (all pass)
- Reproduce: `/workspace/copytrade-venv/bin/python code/<script>.py` (the copytrade tape must exist at research/2026-12-15-algo/copytrade/data).
