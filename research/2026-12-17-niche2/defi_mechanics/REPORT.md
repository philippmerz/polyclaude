# Small-capacity DeFi mechanics: Pendle, lending rotation, L2 liquidations, LST peg arb

Run: 17 Dec 2026 (Europe/Amsterdam). Pure research. Nothing was executed on-chain, no keys were touched, nothing was committed.
Scripts and raw data are in this folder (`data/` holds the raw API pulls). Benchmark: 3M T-bill (FRED DTB3, realized daily over each holding window; currently 4.28%).
Cost model: current gas (L1 0.15 gwei ≈ $0.07–0.20 per swap at ETH $1,440, L2 ≈ $0.01–0.05). Historical 2024 L1 gas was 10–100x higher, so the L1 results here are on the optimistic side.

## Verdicts

| # | Sub-strategy | Verdict | Decisive number |
|---|---|---|---|
| 1a | Buy USD-stable Pendle PT, hold to maturity, all pools with TVL ≥ $1M | **PAPER-TEST (a risk premium, not an arbitrage)** | +5.3%/yr over T-bills at $1.3k, CI90 [+0.9, +11.0], 345 markets / 35 expiry-month clusters, Bonferroni p 0.07 *after* adding back delisted blow-ups. By expiry year: 2024 +13.4% [+7.2, +21.8], 2025 +2.2% [−1.9, +5.9], 2026 +6.8% [−1.0, +17.5] |
| 1b | Same, top quintile of implied APY on each date ("chase") | **PAPER-TEST, highest tail risk** | +10.6%/yr [+3.7, +19.9], Bonf p 0.003 (159 markets). The top-implied names today (apyUSD, sUSDx, sUSDfr, reUSDe) belong to the same families that took −5% to −99% losses before |
| 1c | YT buying (excluding points) | **KILL** | −44.5% per hold [−48.9, −40.3]; points markets −59%; no-points −3% [−9, +4]. The YT side pays the points premium to PT holders |
| 1d | Late-life roll (τ 7–14 d, small pools) | **KILL** | −1.6%/yr [−7.7, +5.4] at $1.3k; −29% at $13k (impact) |
| 1e | Small pools ($0.1–5M) vs large | **KILL as a separate edge** | same as 1a at $1.3k; 0.3% [−4, +6] at $13k; −23% at $100k |
| 2 | Morpho USDC vault rotation (top-1 by trailing 7-day realized APY, weekly) | **PAPER-TEST only with an ex-ante APY cap; KILL without one** | With "skip vaults with trailing 7d or 30d APY > cap": excess over the largest vault on Base +1.3–1.8%/yr [+1.0, +2.3] at $13k (TVL ≥ $1M), Ethereum +2.1–3.8%, Arbitrum +0.8%. Stable for caps of 15–100%. **Without the cap: Ethereum −45% to −82%/yr, Base −28%** (walks into Relend −98%, Re7 −80%). At $130: −0.4 to −1.3%/yr on Base (gas), up to −20% on L1 |
| 3 | L2 liquidations / backruns from an $8 NL VM | **KILL** | Arbitrum Aave V3: 6,586 liquidations in 45 d, 142 liquidator contracts. 46% land within 1 block (≤250 ms) of a Chainlink update and 76% within 4 blocks (≤1 s); 23% sit in the *same* block as the update (random-block base rate 12%). Even <$10 positions get cleared (1,887 of them, median bonus $0.008). Base Morpho: median priority fee $3.10 per liquidation (p90 $61): a priority-gas auction. No uncontested long tail |
| 4 | LST DEX-vs-NAV peg arb on L2 (wstETH, weETH, rETH) | **KILL** | Median deviation −2 to −8 bp. >15 bp only 1–16% of hours, median run 1–4 h. The exit (canonical 7 d bridge or a 5–10 bp fast bridge, then 1–5+ d Lido/EtherFi queue at ~2–3% ETH carry) costs ≥ the gross gap. rETH/WETH Arbitrum pool ($31k) quotes −35 bp but has no depth |

**Bottom line:** there is no arbitrage here at our latency. The only things that show a statistically positive net excess are two **carry/risk-premium** trades: (1) diversified stablecoin PTs and (2) capped Morpho-vault rotation. Both earn money for bearing depeg or bad-debt tail risk, and the backtest has already lived through several −30% to −99% single-name events. Neither is a "free" niche.

## 1. Pendle PT/YT (`fetch_pendle.py`, `pendle_entries.py`, `pendle_stats.py`, `pendle_missing.py`, `pendle_delisted.py`)

**Data:** `api-v2.pendle.finance/core`, 13 chains. Market lists `/v1/{chain}/markets/{active,inactive}` returned 870 markets (778 expired). Daily history for each came from `/v2/{chain}/markets/{addr}/historical-data` (implied APY, underlying APY, PT/SY USD price, TVL). Entries are weekly per market with τ 30–180 d and TVL measured *at entry*. The return is PT USD price at entry → median PT USD price in the 4 days before expiry. Costs: Pendle fee (feeRate·τ) + 0.10% route impact + 0.5·size/TVL + 2×gas. The 0.10% and slope come from `pendle_impact.json` (live `/v2/sdk/{chain}/convert` quotes: 0.06–0.10% at $130–13k; 0.15–0.76% at $100k in $0.5–5M pools). Clustered bootstrap by expiry month; Bonferroni over 5 variants.

**Survivorship bias found and corrected.** The market endpoints *drop delisted markets*. Assets endpoint `/v1/{chain}/assets/all` lists 220 PTs with no market entry. Among them are PT-xUSD-18DEC2025 (Stream collapse), PT-USDX-26MAR2026 (Base), PT-sUSDX-26MAR2026 (BSC) and PT-sdeUSD-11DEC2025 (Elixir). Pendle's own price feed marks PT-xUSD and PT-USDX at **$0.999 at maturity**, but DefiLlama prices xUSD at $0.101 and USDX at $0.012 on those dates. I added the 32 delisted USD markets back, with terminal values corrected to DefiLlama, plus a synthetic sdeUSD stress entry (no price data; assumed 5% recovery). That correction moved V1 at $130 from +4.25% [+1.6, +7.6] to +4.19% [+0.0, +9.8]: the lower bound fell to zero.

| Variant (survivorship-corrected) | $130 | $1.3k | $13k | $100k (uncorrected) |
|---|---|---|---|---|
| V1 all USD PT, TVL ≥ $1M | +4.2 [0.0, 9.8] | +5.3 [0.9, 11.0] | +4.4 [0.1, 9.8] | −2.3 [−5.0, +0.9] |
| V2 pools $0.1–5M | +4.5 [−0.0, 10.2] | +5.1 [0.6, 10.8] | +0.3 [−4.1, 6.1] | −22.6 |
| V3 top-quintile implied | +9.4 [2.6, 18.4] | +10.6 [3.7, 19.9] | +9.8 [2.9, 18.7] | +3.7 [0.5, 7.8] |
| V4 "blue-chip" tag (look-ahead: the tag is current) | +4.7 [2.4, 7.9] | +5.9 [3.6, 9.2] | +5.6 [3.2, 9.2] | +2.6 |
| V5 late-life 7–14 d | −4.5 [−10.7, 3.0] | −1.6 [−7.7, 5.4] | −29.1 | −76.6 |

(%/yr excess over T-bills, CI90.) The $130 column assumes a single position. Holding a diversified book at $130 means ~$6 per market, and L1 gas then costs ~3%/position.

**Implied vs realized underlying yield (b):** implied minus realized is +5.9% on USD markets, +8.2% ETH [+4.8, +13.0], +3.9% BTC [+2.3, +5.7]. On points markets it is +8.1% [+6.2, +10.3]; with no points it is +1.5%. That spread is the price YT buyers pay for points: a structural transfer to PT holders, largest in 2024. The 2025 cohort is no longer significant.

**Tail inventory (USD markets ≥ $1M TVL):** 24 of 336 listed markets ended < $0.99, 12 < $0.95 and 4 < $0.50 (YU ×2 → $0.285, msUSD → $0.33, jrUSDat → $0.46). Add the delisted xUSD → $0.10, USDX → $0.01, sUSDX → $0.01 and sdeUSD. Roughly **2% of USD markets lose 50–99%**, so a position in one carries about a 1-in-50 chance of near-total loss per cycle.

**Current set (17 Dec 2026):** 67 active USD markets, 20 with ≥ $1M liquidity, $81M in total. Median implied 8.8%, top quintile ≥ 13.1%. Capacity at ≤ 0.1% impact is about $13k per market, so ~$100–250k across a diversified book.

## 2. Lending-rate rotation (`fetch_morpho_vaults.py`, `morpho_vaults_prep.py`, `morpho_rotation_stats.py`, `morpho_rotation_capsens.py`)

**Data:** Morpho GraphQL `blue-api.morpho.org` returned all 713 USDC MetaMorpho vaults *including dead ones*, with daily sharePrice and TVL from Jan 2024. Realized returns come from share price, so bad debt is included. The rotation holds the top-k vaults by trailing 7-day realized APY among vaults with TVL ≥ floor and age ≥ 30 d, rebalanced every h days, on one chain (no bridging). Each switch costs 2× gas ($0.05 L2, $0.30 L1). Deposits and withdrawals are ERC-4626, so there is no slippage. Benchmark: the largest eligible vault, re-checked every 30 d. Month-block bootstrap, Holm over 144 variants (`out_morpho_rotation*.csv`).

- **Tail events, daily share-price drops at TVL ≥ $100k (none recovered):** Relend USDC −98.4% (19 Nov 2025, $4.3M), Re7 USDC Base −80.3% (6 May 2026), Clearstar Yield −29.9% and −6.7% (Jun 2026), **Gauntlet USDC Core −29.5% (1 Apr 2026, $16.9M, a *listed* vault)**, Usual Boosted −3.5%. Some vaults show fake share-price growth (178x/yr) and have to be filtered.
- **No cap (pure yield chase):** Ethereum −45 to −82%/yr, Base −28 to −46% at a $0.5M floor. Chasing yield buys the blow-ups.
- **With the cap (k = 1, h = 7, $13k), excess vs the largest vault, CI90:**

| Chain / TVL floor | cap 15% | 25% | 40% | 60% | 100% |
|---|---|---|---|---|---|
| Ethereum ≥ $1M | +2.7 [2.2, 3.3] | +2.7 | +3.3 [2.3, 4.4] | +3.8 | +3.7 [2.3, 5.3] |
| Base ≥ $1M | +1.3 [1.0, 1.7] | +1.3 | +1.4 [1.0, 1.8] | +1.5 | +1.5 [1.0, 2.1] |
| Base ≥ $5M | +0.5 [0.3, 0.7] | +0.5 | +0.5 | +0.5 | +0.5 |
| Arbitrum ≥ $1M | +0.8 [0.4, 1.1] | +0.8 | — | +0.8 | +0.8 |

The benchmark vault itself earned 3.9–6.0%/yr (Base ≈ T-bill, Ethereum ≈ T-bill + 1.7). The rotation adds 0.5–3.8%/yr on top, robustly across caps. But it never had to *exit* a vault at 100% utilization: withdrawal liquidity history isn't available, and that is exactly the failure mode in a blow-up. At $130 the Base version is −0.4 to −1.3%/yr after gas. At $13k it is worth ~$70–400/yr.

## 3. Liquidations (`fetch_aave_liqs.py`, `fetch_morpho_liqs.py`, `liq_latency.py`, `analyze_*.py`)

- **Aave V3 LiquidationCall logs, 45 d** (public RPC): Arbitrum 6,586 (gross bonus ≈ $1.24M at current prices; 142 liquidator contracts; top-5 take 51% of count). Base 42 (12 liquidators; one contract took 75% of bonus $).
- **Morpho Blue liquidations, 6 months** (API): Base 951 (130 liquidators; median repaid $169), Ethereum 2,889 (420), HyperEVM 1,448 (141), Arbitrum 455 (77). Sub-$500 liquidations are not deserted either: 92 distinct liquidators on Base, 120 on HyperEVM.
- **Latency (300 random Arbitrum liquidations vs Chainlink AnswerUpdated logs):** 22.7% land in the same block as the price update, after it (random blocks: 11.7%). 46% land within 1 block (250 ms), 76% within 4 blocks (1 s), 92% within 10. Arbitrum ordering is FCFS plus the Timeboost express lane, so a VM ~10–30 ms from the sequencer, polling, loses nearly every race. On Base, liquidators pay priority fees: median $3.10 per Morpho liquidation and 14% of the Aave bonus.
- **Conclusion:** the long tail is contested down to cents. Our expected win rate is ≈ 0, and capital is not the bottleneck: latency is.

## 4. Peg / redemption arb (`fetch_peg.py`, `fetch_peg_gt.py`, `analyze_peg.py`)

GeckoTerminal hourly closes (up to 3,000 h) for 7 L2 LST/ETH pools, against L1 NAV from `stEthPerToken()`, `getExchangeRate()` and `getRate()` (daily archive `eth_call`, interpolated). wstETH Arbitrum: median −2.9 bp, p5 −16.7 bp, >30 bp 2.5% of hours. Base wstETH: median −1.8 bp. weETH Arbitrum: −7.5 bp. The DEX consistently prices the ~1–7 d redemption delay plus the bridge. Net after pool fee (1 bp), bridging (5–10 bp fast or 7 d canonical) and queue carry (≈ 6–8 bp per 10 days at 2.5%) is ≤ 0. Atomic DEX↔DEX gaps belong to the same latency game as section 3. Pendle PT near maturity (V5) is also negative.

## Scaling summary

| Size | PT carry (V1/V3) | Morpho rotation (capped) | Liquidations / peg |
|---|---|---|---|
| $130 | +4% / +9%/yr on one position ≈ $5–12/yr with a ~2% chance of −70…−99% per cycle; can't diversify | −0.4…−1.3%/yr on Base after gas | 0 |
| $1.3k | +5% / +10% ≈ $70–140/yr; diversifiable over ~5–10 markets on L2s | +1.7–1.8% (Base, $1M floor) ≈ $25/yr | 0 |
| $13k | same %, ~$600–1,300/yr | +1.3–3.8% ≈ $170–490/yr | 0 |
| $100k | V1 −2.3%, V3 +3.7% (impact; $13k per pool is the limit) | ~same %, but exits in a crunch get queued | 0 |

## Caveats / what was not tested
- Pendle `underlyingApy` is a daily snapshot. Points and airdrops are excluded everywhere. The 'blue-chips' tag is today's label (look-ahead), so V4 is illustrative only.
- The sdeUSD terminal value is assumed (5%) because neither Pendle nor DefiLlama has prices for it.
- Morpho history starts Jan 2024 (30 monthly clusters). Euler/Fluid/Aave rate chasing was not simulated separately: DefiLlama only has snapshot APYs, and those pools are now small (Aave V3 USDC Base $26M, Arbitrum $18M).
- Base latency to the oracle could not be measured: public Base RPCs refuse address-less getLogs.
- Pendle API quotes (`convert`) hit HTTP 429 limits, so the impact model rests on 33 quotes.

## Suggested paper spec (if pursued)
"Every Monday, buy equal-$ PT in every USD Pendle market with liquidity ≥ $1M and τ 30–180 d (optionally only the top quintile of implied APY), max 10% per issuer family, hold to maturity, redeem." Log intended entries and realized terminal values (marked to DefiLlama, not Pendle). Pass bar: ≥ 26 weekly cohorts matured, excess over T-bill with CI90 lower > 0. Live money only with Philipp's go, ≤ 5% first tranche.
