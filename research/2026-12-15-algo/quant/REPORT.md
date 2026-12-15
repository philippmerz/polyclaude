# Quant pricing models for polyclaude: can math replace the LLM edge? (15 Dec 2026, 20:20–21:25 CET)

Scope: workstreams 1–5 from the brief (vol-surface pricing, calibration/FLB, market making, Hyperliquid, cross-market consistency), plus a rebuild of the one recurring structure we already had: the touch ladder (H5). No orders were placed. Raw data lives in `data_local/` (gitignored). The code is in `pricers/` (tested) and `scripts/`.

## Verdicts and headline out-of-sample numbers

| # | Workstream | Verdict | Headline OOS evidence |
|---|---|---|---|
| 1 | Vol-surface / RV pricers vs PM daily crypto "above K" and range buckets (BTC/ETH/SOL/XRP) | **DEAD** | 114,290 walk-forward rows over 14,810 markets (Nov 2025–Nov 2026). Log-loss: PM **0.2134**; DVOL BS 0.2318; DVOL with variance clock 0.2273; EWMA-RV clock 0.2274; Student-t MLE 0.2244; PM+model blend 0.2168. PM is best at every horizon from 3h to 72h. The apparent snapshot "edges" (+27…+34%/$) disappear on real prints. At those times the snapshot was a median 399 min stale, and executable prints cost 15.5c more. Print-executed return was +5% [−14%, +28%] for one rule and −6% [−48%, +50%] for the other. |
| 2 | Calibration / favourite-longshot (logistic, LightGBM, walk-forward by resolution month) | **MARGINAL (decayed)** | 38,551 OOS snapshots, 13,752 markets. Buying the NO side when model edge > 4c (after a 1.5c half-spread plus fee) returned **+11.5%/$ [CI90 +7.8, +15.1]** over the full window. It still holds at a 3.5c half-spread: +8.5% [+4.0, +13.4]. But Jun–Nov 2026 alone gives **+2.8% [−2.6, +9.0]**, and Aug–Nov +2.2% [−6.4, +10.7]. On real prints (n=279) it was +10.9% [−6.5, +32.3]. 60% of signals had no print on our side within 6h. Median lock-up is 15 days. |
| 3 | Market making plus liquidity rewards | **DEAD as passive farming**; marginal only if gated by a reliable fair | Average maker P&L to resolution is **+0.51c/share [0.20, 1.15]** (816k prints, 639 markets), and the 1h markout is +0.10c. The rewards pool is $77.4k/day over 8,225 markets. A 14-day sim on 178 rewarded markets gave rewards of $1.71/day/market against adverse-selection fill P&L of **−$2.94/day**: net −$1.23 mean and −$0.10 median, with 48% of markets net positive. With a 50% haircut on rewards the net is −$2.09/day. |
| 4 | Hyperliquid funding carry and funding factor | **DEAD** | Delta-neutral spot/perp carry after fees, on capital, works out to BTC 3.9%, ETH 3.4%, HYPE 5.9% and SOL 1.7% APR (May–Dec 2026), below the Aave hurdle. A cross-sectional funding long/short (top-40 perps) has a Sharpe of −1.06 to +0.69 and flips sign between halves. HIP-4 vs vol fair was already killed on 8 Dec (C4, within 1–3c) and was not re-run. |
| 5 | No-arbitrage consistency (ladder monotonicity, buckets vs above) | **DEAD** | 0.13% of 81,983 adjacent-strike pairs violate monotonicity by >3c. Cross-family gaps above 3c show up in 3.7% of pairs, all on stale snapshots. This matches the earlier "mechanical gaps ≤1.5c" result. |
| 6 | **Touch ladders, rebuilt** (NO on untouched strikes with YES at 0.50–0.90, taker only) | **MARGINAL→VIABLE: paper first, then a ≤5% tranche** | Print-level test with the touch-time look-ahead removed: **+37.9%/$ [CI90 +29.6, +46.3]**, 570 markets over 65 weeks. Crypto with an exact Binance-1m cut: +34.4% [+23.7, +46.2]. DOWN strikes: +28.7% [+13.2, +46.5]. The weekly basket is positive in 80% of weeks, but its worst and 5th-percentile weeks are **−100%**. True OOS after the data dump (2 weeks, 54 markets) is only **+3.4%** (−5%, +25%). The one live week (maker fills) lost 71%. |

The short version: **pure option-style pricing does not beat Polymarket's liquid crypto price markets.** The market is at least as good as any surface or realized-vol model I could build, and every apparent gap was a stale print. The two structural biases that survive are both "the YES side is overpaid": deadline/longshot YES (WS2) and near-strike touch YES (WS6). The first has decayed to noise in H2 2026. The second is still large historically and has a mathematical story (below), but it carries a crash-week tail and only weak recent OOS evidence.

## Methods

**Pricers** (`pricers/digital.py`, `pricers/volclock.py`, `pricers/empirical_touch.py`, 11 pytest tests):
- Digital: P(S_T>K) = N(d2), with d2 = [ln(S/K) − σ²T/2]/(σ√T). Under a smile, the digital is −∂C/∂K = N(d2) − S φ(d1) √T ∂σ/∂K. It is computed both analytically and as a numerical call-spread limit, and a test checks the two agree. Buckets are D(lo) − D(hi), and a test checks the ladder sums to 1.
- Touch: the reflection principle with log-drift ν = μ − σ²/2: P(max ≥ B) = N((−b+νT)/σ√T) + e^{2νb/σ²} N((−b−νT)/σ√T), with b = ln(B/S). A Broadie–Glasserman–Kou shift B·e^{±0.5826σ√Δt} handles discrete monitoring. A Monte Carlo test with drift agrees to ±1.5pp.
- Variance clock: Var = L·Σ_{m∈(t,T]} w(minute-of-week). The weights w come only from trailing 120 days of Binance 1m returns. L is an EWMA (half-life 1 day) of deseasonalised squared returns.
- Student-t (model D): the vol multiplier k and tail ν are fitted each month by maximum likelihood on outcomes of markets that **ended before** that month. Fitted ν ran 4–8 until Aug 2026.
- Empirical touch pricer: P(touch) = share of historical windows (completed before t, trailing 365 days) whose vol-normalised running extreme, max ln(S_u/S_s)/(σ_s√H), exceeds ln(K/S_t)/(σ_t√H). It uses hourly extremes of the 1m series. It matches reflection on simulated GBM (test) and adds fat tails and intraday mean reversion without parameters.

**Data:** 18,847 resolved daily crypto markets (Jun 2025–Nov 2026). 3h/12h price history comes from data-api v2 (finer buckets are only kept for 30 days; the CLOB price history endpoint has been retired). Spot is Binance 1m (the resolution source, 3.4M minutes). Implied vol is Deribit DVOL hourly. The calibration set is 15,920 one-off markets. Executable prices come from data-api v2 /trades, paginated and filtered locally. Liquidity rewards come from /rewards/markets/current plus live books. Hyperliquid data comes from the public info API (5,000 h of funding and candles, top 60 perps).

**No-look-ahead rules:**
- A model trained for month m only sees markets resolved before m.
- Snapshots must sit before closedTime−6h, and before end−bucket for the crypto set, because the final bucket carries the settlement value.
- Final volume is never used as a feature, since it is look-ahead.
- Every trading claim is re-checked on taker prints after the decision time.
- Bootstraps are clustered by event, by resolution day (crypto) or by end-week (touch).

## Evidence notes

**WS1, why it is dead.** The blend weights (logit PM, logit model) settle around (0.55, 0.45) in training, so the model looks informative in-sample. Out of sample, though, it never beats PM log-loss. In Sep–Nov 2026 the fitted ν collapses to about 2.1 with k≈2–3.5, which points to a regime break (or a data quirk) in that period's RV level. The tradable-looking slices (weekday, SOL/XRP, h≥24h) are exactly where markets are thinly traded and the snapshot is stale. The print check kills them. This repeats the 21 Nov and 8 Dec results, now over 14k markets instead of one ladder.

**WS2.** The edge is NO-only. YES-side model trades return about 0. It is strongest at p 0.35–0.7 and at long horizons (30–60d: +13–14%). It is also the same "nothing ever happens" effect H4 found. Walk-forward with features improves on H4 (+11.5% vs +0.5–5%), but the monthly series runs +3.0, 3.7, 9.2, 11.7, 5.7, 11.0, 15.2, 15.2, 4.4, 10.0, 3.6, 4.5, 2.1, 1.4% (Oct 2025→Nov 2026). The decay looks real. Population full Kelly per independent bet is 0.17. That doesn't hold up when signals cluster by event and the recent edge is near zero.

**WS6, the mathematical story.** On 4,415 crypto prints with YES at 0.50–0.90, the market price averaged 0.552, 0.653, 0.752 and 0.850 by band. The Gaussian reflection price from DVOL gave 0.580, 0.673, 0.765 and 0.855, and from trailing RV 0.564, 0.656, 0.753 and 0.847. Realised touch rates were **0.386, 0.500, 0.638 and 0.787**. So the market prices near barriers like a Gaussian-diffusion trader does, and the overpricing is a property of the diffusion assumption, not just of implied vol. At equal variance, leptokurtic, mean-reverting paths make fewer moderate excursions. The empirical-path pricer, which knows nothing about PM prices, lowers the forecast and beats PM on log-loss: 0.6787 vs 0.6879, and a 50/50 blend gives 0.6741. It closes about a quarter of the gap. The rest is unexplained (regime or drift), which is why the live fair keeps a 50% haircut.

The Nov-30 trade-level test cut prints at the *start* of the touching Yahoo hour. That drops the losing prints just before a touch, a look-ahead bias toward NO. After fixing it (Binance 1m exact for crypto, end-of-hour for equities), the result hardly moved (+37.9% vs +32%). Results by subgroup:
- weekly: +41%
- monthly: +35%
- crypto DOWN: +34% [+9, +58]
- equity DOWN: +23% [+2, +48]

So this is not simply a 2026 bear tape.

Walk-forward on 12h snapshots, with the fair refitted weekly on markets that had already ended, gives +42–48%/$ over 48 weeks. Snapshots overstate the edge (see WS1), so the print-level number is the anchor.

**Fractional Kelly.** Weekly basket mean is +0.405 with sd 0.716, so full Kelly is 0.79 and quarter-Kelly 0.20 of bankroll per weekly basket. Those numbers come from a sample with heavy selection and a −100% tail, and the 2-week OOS was +3%. I would not exceed 5% until 8 more weeks of paper or live tracking agree.

## Bot design (WS6 only; the rest gets no bot)

- **Universe:** PM "What price will X hit" weekly and monthly ladders for BTC, ETH, SOL and XRP to start; equities later, once a 1m RTH source is wired in. Only strikes that are untouched since the market's own start date, with YES mid in [0.50, 0.90).
- **Inputs (no LLM):**
  - Gamma events by series_slug
  - CLOB /book
  - Binance 1m klines (touch check, spot, history for the empirical pricer)
  - data-api v2 /trades for monitoring
  - `pm_net.require_nl()` before any order
- **Fair:** fair_YES = 0.5·p + 0.5·r(p)·p, where r = 0.70, 0.77, 0.845 and 0.925 for the bands [.5,.6), [.6,.7), [.7,.8) and [.8,.9) (the print-level calibration map). This needs the empirical pricer to agree, i.e. P_emp ≤ p. Recalibrate r every 4 weeks on resolved markets only.
- **Entry:** taker FAK BUY NO at the NO ask, only if (1 − fair_YES) − NO_ask − fee ≥ 0.05. **No resting maker bids**: the 4 Dec loss came from fills that happen only when spot moves toward the strike. Scan every 3h. Fill-time check: re-read the book and spot right before submission. Never cancel FAK/FOK orders after submission.
- **Exit:** hold to resolution. A touch is terminal, so there is no stop. Optional take-profit: SELL NO if the NO bid reaches ≥ 0.9 × max payoff.
- **Sizing:** each week is one cluster.
  - First tranche: whole weekly basket ≤ 5% of the account (≈ $6.40 at $128).
  - Per leg ≤ $2.50, with the 5-share minimum respected.
  - Mix UP and DOWN legs where available.
  - Monthly ladders count against the same cap as that week's legs.
  - After 8 tracked weeks, if realised ≥ +10%/$ and the week-clustered CI is above 0, step up toward ¼-Kelly with a hard cap of 15% per week.
- **Risk limits and kill switch:**
  - Stop if strategy P&L reaches −50% of cumulative allocation after ≥ 4 live weeks.
  - Stop after two consecutive −100% weeks.
  - Stop if the rolling 8-week realised YES rate exceeds 0.95 × the average entry YES price (bias gone).
  - Stop on any data fault: Binance or book stale > 10 min, or a strike already touched per 1m data.
  - The kill switch writes a flag file that the order path checks.
- **Monitoring without an LLM:** cron-style loop plus a weekly scorecard, kept in `results/` (paper log) and the journal.
- **Paper logger:** `scripts/touch_oos_live.py` already appends candidates to `results/paper_touch_log.jsonl` (log-only). Tonight's run (21:22 CET) found 2 untouched in-band BTC strikes (dip $44k at YES .69/.70, reach $46k at .86/.87) and **0 signals**. On dip-44k the population map says +6.4c, but the empirical pricer (.735) sits above the market, so the gate blocks it.

## Null results worth remembering
- DVOL/variance-clock/Student-t pricers lose to PM on daily crypto markets at every horizon. Do not run "Deribit vs PM" again without print-level data.
- Snapshot price histories create fake edges wherever markets trade rarely. **Always re-test on prints.**
- Passive reward farming loses to adverse selection on average, even under a generous fill model.
- HL carry is about 2–6% APR on capital, and the funding factor is not persistent.
- Mechanical ladder no-arb gaps essentially don't exist.

## Open questions
1. How much of the touch-ladder gap is leptokurtosis versus the 2026 regime? A longer history (2024 ladders, if data-api still serves trades) would answer it.
2. Equities need a 1m RTH source (Pyth now needs auth) before live use.
3. The WS2 decay: is it fees (2026 fee schedules) or smarter flow? Re-test in Feb 2027 with fresh resolutions.
4. The Sep 2026 RV level break in model D (k jumped to 3.6): a data quirk in the Binance dump or a real regime change? It doesn't change the verdict, since PM won before it too.
