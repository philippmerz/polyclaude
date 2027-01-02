# HIP-4 cross-deployer binary-outcome basis — coordinator review (20270102T002002Z)

Status: independent review completed 2027-01-02 ~00:32 UTC. Hard Polymarket BUY halt
remains (`notes/entry_review_gate.json`); no orders, no wallet access, no treasury move,
no new daemon. Worker artifacts remain gitignored under
`logs/swarm/20270102T002002Z/open-wildcard/`; this folder holds the tracked review and
frozen spec.

Inputs:
- `logs/swarm/20270102T002002Z/open-wildcard/report.md` (PROMISING_LEAD; deepseek-v4.1-flash fallback)
- `logs/swarm/20270102T002002Z/meta.json`, `logs/swarm/latest_lead.json`
- `logs/swarm/20270102T002002Z/asymmetric/report.md` (HYPOTHESIS_WITH_PLAN FloatProof; not queued/not promoted)

Method: independent live public API pulls (`outcomeMeta`, `l2Book`, `settledOutcome`),
independent grouping of exact multi-venue descriptors, live 3-second monitor, fee and
settlement doc check, and separation of verified vs worker-only claims.

## Disposition
**VERIFIED LIVE EDGE for read-only forward paper only**, with a critical qualification:
this is **not a rule-identical riskless arbitrage**. Same underlying/strike/expiry but
different resolution price descriptions (`fox` 60s trade-second-vwap-v2 price grid vs
`out`/`skew` perp mark/trade sources), so mismatch near the strike can pay $0 or $2 per
pair instead of $1; expected payoff is near $1 only if source mismatch is symmetric.
Promoted to `DEC-0288` and `HIP4_SPEC.md` (sha256
`7ee225f9370e81ac393219e1de48a13b67d45cdf406aa731c00ae029a72f8070`). No trade order,
no writer, no account change.

## Independently verified
- **Universe and pairs:** `outcomeMeta` returned 483 outcomes, 37 questions, 5 deployers
  (`skew`, `out`, `fox`, `port`, `txyz`), global `feeScale` `"1.0"`; 17 exact
  multi-venue crypto-perp binary groups by parsed `(underlying, template:binaryPrice,
  threshold, expiry)`. Live `fox`/`out` pairs at `2027-01-02 21:00Z` include BTC
  47000/47500/48000/48500/49000/49500/50000/50500 and HYPE 69/70/71/72/73/74/75/76;
  `skew`/`fox` ETH 1600. Example IDs: BTC 47000 `fox#97792` vs `out#97835`; HYPE 71
  `out#97850` vs `fox#97783`.
- **Rule identity (qualified):** same underlying, template, threshold, seconds:60,
  expiry, USDC quoteToken, Yes/No sides; but descriptions differ in priceSource:
  `fox` uses `trade-second-vwap-v2 price grid https://outfox.trade/explorer/?perp=...`
  while `out` uses `<ASSET>-USDC perp mark`. Therefore the pair is cross-source basis
  convergence, not identical-rule arbitrage.
- **Live executable snapshot** (independent pull 2027-01-02T00:27:39Z; top-level ask
  only, whole shares, conservative 0.14% settlement fee on one winning $1 payout):
  - HYPE 71: YES `out#97850` ask 0.16841 x110 + NO `fox#97783` ask 0.80230 x50 ->
    top cost/share 0.97071; 50 shares cost $48.5355, net after $0.07 fee = $1.3945
    (+2.87%, +287 bp).
  - BTC 47000: YES `fox#97792` ask 0.41689 x35 + NO `out#97835` ask 0.56795 x261 ->
    top cost/share 0.98484; 35 shares cost $34.4694, net after $0.049 fee = $0.4816
    (+1.40%, +140 bp).
  - BTC 48500: YES `fox#97786` ask 0.10562 x35 + NO `out#97833` ask 0.88881 x117 ->
    top cost/share 0.99443; marginal before/after $50-budget book-walk (+56 bp gross
    top, ~+12 bp net on $50). BTC 49000 had already converged to 0.99839 at this pull
    (worker had 0.98545 at 00:21).
- **Persistence monitor** (independent 8 snapshots every 3s, 00:28:24–00:28:55Z,
  exchange timestamp delta ~0.55–0.61s): HYPE 71 top cost <1 in 8/8, range
  0.97199–0.97853, median 0.97199, last 0.97853 (net +205 bp at top 50sh); BTC 47000
  <1 in 8/8, range 0.97943–0.99059, median 0.98502, last 0.99059 (+81 bp at top 35sh);
  BTC 48500 <1 in 8/8, range 0.98943–0.99676, last 0.99676 (+18 bp). Confirms windows
  persist minutes, but spread/price moves close them.
- **Fees/settlement mechanics:** official Hyperliquid HIP-4 deployer-action docs and
  spot/outcome docs confirm opening buys pay no fee; fees apply to closing/settlement
  (winning side paid in USDC), per-outcome `deployerFeeScale` multiplies base outcome
  fee by `scale + max(scale,1)`, and settlement is automatic with no redeem call.
  `settledOutcome` public endpoint was tested successfully on historical IDs (returns
  spec, settleFraction, details). Worker's 0.14% winning-side settlement assumption
  is consistent with scale 1.0 and base spot taker 0.07%, but actual account
  `userFees`/order preview was not read (requires auth).
- **Metadata caveat:** `deployerFeeScale` is absent on 38/39 `fox` entries and 28/289
  `out` entries (mostly priceTouch) in `outcomeMeta`, despite docs saying template
  instances carry it. Global `feeScale=1.0`; third-party Liquary/Hyperodds lists
  Outfox fee scale 1. Spec treats 0.14% conservatively and requires resolving this
  before any live order.

## Worker-only / not independently verified
- Historical recurrence (41% BTC-47000 / 79% HYPE-71 5-minute candle closes below
  0.99) and the 0.1–0.5% resolution-mismatch probability are worker estimates; candle
  closes are trade prints, not executable quotes. No matching historical `fox`/`out`
  settled daily pair was recovered in sampled ID scans, so empirical settlement parity
  remains unmeasured. Forward audit is required.
- The worker's statement that buying YES one venue + NO the other "gives a ~$1 payout"
  is too strong: cross-source mismatch can yield $0 or $2 and source direction may be
  asymmetric; expected value ≈$1 only under symmetric mismatch. Not riskless.
- Batch order semantics, outcome asset encoding (`10*outcome+side`, `#<id><side>`),
  two-leg simultaneous IOC behavior and actual two-leg fill ratios were not tested;
  repo has no vetted Hyperliquid signed order writer. No authenticated fee tier read.
- Asymmetric-lane FloatProof report is HYPOTHESIS_WITH_PLAN only (not queued, not
  promoted); no spec/decision created.

## Risks and gates
Cross-source resolution mismatch near strike (variance plus possible directional
bias); deployer settlement delay/error; missing `fox` fee field; thin 35–50 share top
depth and minutes-long windows; leg/partial-fill and order-wrapper risk; legal/ToS
boundary (crypto-perp binaries only; NL access memo; no CEX/KYC); no live writer.
Frozen spec requires >=10 clean unique signals over >=14 days (fail-to-test at 21
days), mean net >=+50 bp after conservative fees/realized settlements, both halves
positive, median top depth >=$30, mismatch net-negative impact <=0.5% of deployed cost
(and pause on >1 mismatch in first 10), plus pre-live operator approval, `userFees`/
fee-scale resolution, batch/preview verification, and aUSDC withdrawal before any use.

## Queue and next actions
- `notes/research_queue.json` updated: open-wildcard follow-up seed for read-only
  48h+ HIP-4 parity scanner (live L2 signals, settledOutcome parity, fox fee metadata
  and order semantics verification); second-batch lead recorded in `lead_followups`.
- Frozen spec `HIP4_SPEC.md` requires implementation/logging; no daemon/cron added
  without minimal-runtime decision. Hard entry halt unchanged; no orders/funds moved.
