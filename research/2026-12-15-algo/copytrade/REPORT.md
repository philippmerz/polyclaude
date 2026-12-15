# Copy / follow trading on Polymarket: walk-forward study (2026-12-15)

**Verdict: DEAD at our latency and size.** Skilled wallets exist, and the skill holds out of sample *at their own fill price*. That edge is gone 5 seconds later. None of the selection rules has a positive per-share edge after latency, fees and spread in both folds. The one rule that looked positive per dollar (follow the top-PnL wallets) turned out to be a period-specific price-bucket effect, not skill.

No bot design is proposed, and no paper-trading loop was built, because nothing passed.

## Data
- **Universe:** every binary Polymarket market resolved 1 Sep–15 Dec 2026 with ≥$20k volume (Gamma API, 100k markets). The study kept **31,010** of them:
  - all politics, culture, tech, economics, finance, weather, mentions and geopolitics/zero-fee markets
  - all crypto level/ladder markets
  - sports markets with ≥$100k volume
  - a 3% sample of crypto up/down markets
- **Tapes:** the full taker-side tape from data-api /v2/trades (taker_only, fills ≥$1), pulled over the [redacted] [redacted]. That's **29.7M fills**, giving **19.1M taker orders ≥$5** from **~80k wallets** scored. Raw data is cached in data/ (gitignored, ~2.5 GB).
- **YES-space model:** each fill becomes (t, wallet, direction, YES-price, shares). Fees follow the official schedule, fee = shares·rate·p(1−p), with the rate set by category (core.FEE_RATE).

## Method (code: core.py, features.py, backtest.py, variants.py, dive.py)
- **Per-order features:**
  - resolution edge d·(Y−p)
  - CLV at 5 min, 1 h, 6 h and 24 h against a mid proxy (average of the last aggressor-buy and aggressor-sell prints)
  - **achievable copy fill**: the first same-direction taker print at ≥ t+L, for L = 5 s, 30 s, 2 min and 10 min, plus the depth printed in the following 10 min
- **Skill per wallet (formation window only):**
  - The unit is the (wallet, market) pair, cost-weighted.
  - Means and standard errors are **clustered by event**.
  - Empirical-Bayes normal–normal shrinkage (method-of-moments τ).
  - Benjamini–Hochberg FDR at 10%.
  - The same is done on CLV(1 h).
  - Wallets that trade both sides of more than half their markets (arb/MM-like) are excluded from the BH sets.
- **Walk-forward:**
  - Formation runs from 1 Aug to T0. It uses only markets *scheduled* to end before T0 and already closed before T0.
  - Test runs from T0 to T1, on markets scheduled to end before T1.
  - Filtering on scheduled end rather than close time matters. Filtering on close time creates an early-resolution bias: "by date X" markets close early only when YES happens. That bias produced fake profits in my first pass, and I removed it.
  - Folds: T0 = 15 Oct → 15 Nov and T0 = 15 Nov → 15 Dec. Rolling 2-week windows from 1 Oct to 15 Dec were used for the dive.
- **Copy signal:** the leader's first *buy* order per (wallet, market, side) in the test window. Stake is $5, held to resolution, entering at the achievable fill with the taker fee paid. Entry prices are limited to 3–97c.
- **Metrics:**
  - per-share edge (c/sh) with an event-clustered t
  - per-$ return with a cluster-bootstrap CI
  - **xs**: excess per-share edge over the copy-everyone baseline at the same price bucket. This isolates wallet skill from market-wide price-bucket effects.
  - hit rate, daily Sharpe, and $/month capped by our $77 sleeve turning over at the observed hold time

## Headline out-of-sample results (follow at +30 s; fold 1 / fold 2)
| rule (chosen on formation only) | wallets | signals | c/sh | xs vs baseline | per-$ r |
|---|---|---|---|---|---|
| copy everyone (baseline) | 50k / 78k | 1.06M / 0.88M | −0.98 / −1.71 | 0 | −1.1% / −1.5% |
| BH-significant resolution edge | 1850 / 2917 | 45.6k / 38.4k | −1.09 / −2.15 | +0.02 / −0.06 | −1.3% / −2.8% |
| BH-significant CLV | 211 / 392 | 13.5k / 19.5k | −1.32 / −2.06 | −0.26 / −0.05 | −2.7% / −2.4% |
| EB top-50 (shrunk edge) | 50 | 647 / 229 | −2.89 / −1.63 | −1.59 / +1.14 | −4.9% / −0.9% |
| EB top-50 by CLV | 50 | 3.3k / 1.8k | −1.39 / −2.56 | −0.25 / −0.27 | −2.2% / −1.1% |
| edge t>2 **and** CLV t>2 | 510 / 824 | 40.0k / 37.2k | −1.15 / −1.89 | −0.04 / +0.15 | −1.6% / −2.1% |
| top-50 by formation PnL ("leaderboard") | 50 | 28.8k / 12.6k | −0.77 / −0.84 | +0.19 / +0.82 | +1.0% / +3.2% |
| fade bottom-50 (shrunk edge) | 50 | 2.7k / 0.7k | −1.47 / +1.95 | −0.42 / +4.30 | +1.5% / +7.9% |
| consensus ≥2 selected wallets, same side, 48 h | | | −0.2 to −5.0 | | −11.6% to +3.1% |
| per-(wallet, category) skill | 1464 / 2440 pairs | 21k / 27k | −1.51 / −2.32 | | −2.7% / −2.8% |
| fresh wallet + big buy (≥$1k/5k/20k) | | | −4.7 to +1.4 | | −13% to +2% |
| fade fresh big buys | | | −4.4 to +2.1 | | −15% to +2% |
| any big taker buy (size-flow, by $ bucket) | | | −0.4 to −1.9 | | −1.3% to −2.5% |

**At the leader's own price, the skill is real and holds out of sample.** In the same test windows, xs at the leader's own fill was:
- BH-resolution: +0.64c (t=2.5)
- CLV-EB: +2.4c / +3.1c (t=4.6 / 3.5)
- edge+CLV: +0.87 / +0.77 (t=3.4 / 2.4)
- top-PnL: +0.76 / +1.78 (t=4.5 / 6.5)

**At +5 s, every xs is within ±0.2c of zero except top-PnL (+0.2 / +0.85) and the fold-2-only fade.** Raw c/sh is negative everywhere except that fade. The edge sits in the leader's own fill and the next print, which is the price impact of their order. A follower always pays for it.

### Why the two per-$ positives aren't real
- **Top-PnL (dive.py, results/dive.txt, 5 rolling 2-week windows, K = 10–200):**
  - Per-share edge after 30 s is negative in all 5 windows (−0.35 to −1.8c).
  - Per-$ return ranges from −4.5% to +3.2%, and no window's CI excludes 0.
  - The profit comes entirely from entries at ≤30c, with losses at ≥50c.
  - Positive windows depend on the top-3 wallets. Excluding them gives −$841, +$47, −$1992, −$491 and +$148 at $5 per signal.
  - longshot_check.py shows the cause. The copy-*everyone* baseline in sports earned +2.5–4.7%/$ on 10–30c entries in Oct15–Dec15, but −2.0% to +0.3% in Aug15–Oct15. Crypto ladder longshots were +18% to +72%/$ in Oct–Dec (crypto drawdown) and negative before.
  - So it's a regime-dependent price-bucket effect, not copyable skill. It belongs to the quant-pricing study, if anywhere.
- **Fade bottom-50:** fold 1 is negative (c/sh −1.47, xs −0.42) and fold 2 is positive. About 8 rules × 2 folds × 5 latencies were tested, so one fold at t≈2.6 is what multiple testing produces by chance.

### Copyability numbers
- **Fill rate:** a same-side print within 1 h at +30 s happens for 57–95% of signals. Median holds are 0.1–0.5 days, mostly sports and crypto.
- **Capacity isn't the binding constraint:** signals run to thousands a month and $5 fits the depth printed in the next 10 min.
- **Expected $/month at our $77 sleeve is negative for every stable rule**, roughly −$70 to −$240 a month at full turnover, i.e. the fee+spread drag.

## What would have to change for copy trading to work
1. **Being the maker, not the follower.** Copying can only work if we fill at or before the leader's price. That means resting quotes that the informed flow hits. That's market-making with adverse-selection filters, a different study (and our size is below rewards minimums).
2. **Sub-second signals from mempool/relayer data** rather than settled fills. Out of reach for this setup, and a latency race against professional bots.
3. **A price-bucket/regime model** (the sports-underdog and crypto-longshot effect seen here). Not wallet-based; handed to the quant sibling with the caveat that it flipped sign between halves.

## Caveats
- Only taker orders are seen. Maker skill is invisible, and so are wallets that trade only via limit orders.
- Fills use the next same-side print as the ask proxy. There's no historical book, so the true ask can differ by a tick.
- Test windows only include markets scheduled to end inside the window, which favours short-dated markets.
- Sports markets under $100k volume and 97% of crypto up/down markets were excluded.
- "Fresh wallet" means new *to this sample*. join_date wasn't checked, because the signal was dead regardless (validate.py has the helper).

## Files
- common.py, fetch_markets.py, fetch_tapes.py: data pull ([redacted], rate-limited, resumable)
- core.py, stats.py: YES-space model, fees, tape lookups, clustered t, EB, BH, cluster bootstrap. tests/ has 6 pytest tests.
- features.py, backtest.py, variants.py, dive.py, longshot_check.py: the analysis
- results/: full text outputs and dive_naive_pnl.csv
- Reproduce: \`python fetch_markets.py && python fetch_tapes.py data/cids.txt 12 && python -c "import features; features.build(None,'orders.parquet',nchunks=8)" && python backtest.py && python variants.py && python dive.py\`, using a venv with numpy, pandas, pyarrow, scipy and httpx[socks]. The study used /workspace/copytrade-venv, outside the repo. The selection of cids.txt is in the session log: categories as listed above.
