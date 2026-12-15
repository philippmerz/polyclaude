# Pre-registered forward paper test: balanced touch strangle (spec v1)

Frozen 16 Dec 2026 before any forward logging. The SHA-256 of this file is in `SPEC.sha256` and is recorded in every log row. Any change to this file is a new spec version with a new hash, and forward results under v1 are evaluated only under v1. Log-only: this spec never places orders.

## Hypothesis
Polymarket "what price will X hit" ladders overprice moderate one-touch excursions (YES priced like a Gaussian-diffusion barrier; realised paths are fat-tailed and mean-revert intraday). Buying NO on an untouched up strike and an untouched down strike of the same underlying and period harvests the overpricing while cancelling most trend exposure.
H1: mean week-cluster return of the primary arm > 0. Pass bar (all required, see notes/quant_research.md): ≥ 12 week-clusters; mean ≥ +10%/$; week-bootstrap CI90 lower bound > 0; realised touch rate of entered legs ≤ 0.95 × mean entry YES mid; ≤ 1 week-cluster at −100%.

## Universe
- **Primary arm (the only one H1 is tested on):** Gamma events in series `bitcoin-hit-price-weekly`, `ethereum-hit-price-weekly`, `solana-hit-price-weekly`, `xrp-hit-price-weekly`, and the calendar-month events ("…-in-<month>-<year>") of `bitcoin-hit-price-monthly`, `ethereum-hit-price-monthly`, `solana-hit-price-monthly`, `xrp-hit-price-monthly`. Annual "before <year>" events are excluded. Underlying: Binance spot BTCUSDT/ETHUSDT/SOLUSDT/XRPUSDT 1m candles (the resolution source).
- **Secondary arm (exploratory, reported separately, never pooled into H1):** the same rule on (a) other crypto monthly ladders (hyperliquid, dogecoin, bnb; Binance 1m where a USDT pair exists) and (b) US equity weekly/monthly ladders (NVDA, TSLA, SPY, META, GOOGL, AMZN, MSFT, AAPL, PLTR, NFLX), touch checked on Yahoo 1m regular-hours candles from market creation.

## Observation window (touch state)
- Crypto weekly: from event endDate − 7 days. Crypto monthly: from 00:00 America/New_York on the 1st of the month. Equity: from the later of market createdAt and the period start, regular hours only.
- A strike is **untouched** at decision time T if no 1m candle with open time in [window start, T) has High ≥ K (up) / Low ≤ K (down), and the partial candle containing T also hasn't crossed K.

## Decision schedule
- Scan slots every 3 hours on the UTC grid (00:00, 03:00, …, 21:00). A slot is **live** if the scan runs within 90 minutes after the slot time. A slot missed by more than 90 minutes is **backfilled** (below).
- Data-fault rule: if the latest Binance 1m candle is older than 10 minutes, or a book fetch fails, that leg is skipped and the fault is logged.

## Leg eligibility (per market, at a slot)
1. Market accepting orders, untouched (above), not resolved, more than 6 hours before endDate.
2. CLOB book of the YES token has a best bid and a best ask; YES mid p = (best bid + best ask)/2 in [0.50, 0.70).
3. Shaded fair (quant study, fixed): fair_YES = 0.5·p + 0.5·r(p)·p, with r = 0.70 for p in [0.50, 0.60) and r = 0.77 for p in [0.60, 0.70).
4. Would-be fill: taker BUY of the NO token for a nominal stake of **$2.50 per leg**, walking the recorded NO-token ask levels (VWAP v). If the depth can't fill $2.50 or fewer than 5 shares result, the leg is ineligible.
5. Fee per share = rate·v·(1−v), rate from the market's Gamma `feeSchedule.rate` (0.01 crypto, 0.05 equity at registration).
6. Net edge e = (1 − fair_YES) − (v + fee) ≥ **0.05**.

## Pair rule
- For each (underlying, event) with no paper pair yet: if at least one eligible up leg and at least one eligible down leg exist at the same slot, enter a **pair**: the up leg and the down leg with the highest net edge on each side, equal $2.50 nominal per side.
- One pair per (underlying, event); held to resolution; no exits.
- **Portfolio view (5% cap):** per ISO week of slot time, at most $6.25 (5% of $125) of new pairs: the first pairs in slot order (ties: higher summed edge) until the next pair would exceed the cap. Reported alongside the all-pairs view.

## Backfill (missed slots, survives box suspends)
- No historical order books exist, so a backfilled slot uses the last trade print strictly before T (data-api trades, within 3 hours before T) as p, and fills at NO price (1 − p) + 0.01 slippage. Touch state from Binance 1m candles before T. No information at or after T is used.
- Backfilled pairs are flagged `source=backfill` and evaluated as a separate series; H1 uses live-book entries only.

## Outcome and scoring
- Resolution from Gamma outcomePrices after the market closes; cross-checked against the Binance/Yahoo touch computed from 1m candles (mismatches are logged and investigated, Gamma wins).
- Leg P&L per $ = (payout − cost)/cost, payout = shares·1{NO wins}, cost = shares·(v + fee).
- Pair return = Σ payout / Σ cost − 1. **Week-cluster** = ISO week of the event endDate; cluster return = Σ payout / Σ cost − 1 over its pairs.
- Primary statistic: mean of week-cluster returns, CI90 from 10,000 bootstrap resamples of clusters.

## Paper kill switches (as live would apply them)
- Two week-clusters at −100%; or cumulative return ≤ −50% after ≥ 6 week-clusters; or rolling 8-week realised touch rate of entered legs ≥ 0.95 × their mean entry YES mid. A triggered switch is recorded; logging continues for research.
