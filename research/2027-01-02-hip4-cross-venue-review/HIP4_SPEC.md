# HIP-4 cross-deployer binary-outcome basis — frozen read-only paper spec v1 (2027-01-02)

Status: PAPER / READ-ONLY ONLY. No orders, signatures, wallet access, deposits,
transfers, or new daemon/cron. Hard Polymarket BUY halt remains
(`notes/entry_review_gate.json`). No vetted Hyperliquid order writer exists; any future
live pilot requires separate operator approval. Any change to this file breaks
`HIP4_SPEC.sha256` and voids the forward record.

## Universe and definitions
- Public read-only Hyperliquid mainnet API: `POST https://api.hyperliquid.xyz/info`
  (`outcomeMeta`, `l2Book`, `settledOutcome`; optional `candleSnapshot`). No signed
  endpoints.
- Include only crypto-perp `template:binaryPrice` outcomes whose description parses as
  `perp:<asset>|priceDescription:<...>|seconds:60|threshold:<K>|time:<YYYYMMDD-HHMM>`
  and quoteToken `USDC`. Exclude `priceTouch`, `scalarPrice`, `binaryPriceExternal`,
  non-perp, equity/commodity, sports/politics/policy and any margin/leverage product.
- Pair candidate = same `(asset, template:binaryPrice, threshold, expiry)` quoted by
  >=2 distinct deployer venues (initial: `fox`/`out`/`skew`). Record exact
  descriptions, outcome IDs, venues, fee fields and side index (`0`=Yes, `1`=No).
  Price sources differ by design (e.g. `fox` `trade-second-vwap-v2 price grid` vs
  `out` perp mark); record this as cross-source resolution risk, not rule-identical.
- Skip pairs with missing side specs, non-USDC quote, or venue/meta inconsistencies.

## Frozen paper rule
1. Poll all qualifying pairs every 3s for >=48h, including the daily 21:00 UTC
   creation/expiry rollover. Fetch both `l2Book` sides per pair; reject a quote if
   either book side is empty or exchange timestamps differ by >2000 ms. Record
   exchange/local receipt times, top 5 levels, and raw responses/log references.
2. Compute both orientations each scan: `cost_per_share = ask(Yes on A, side 0) +
   ask(No on B, side 1)`. Candidate if whole-share `cost_per_share < 1.00` and both
   top levels display >=1 whole share. Opening buys are fee-free per official HIP-4
   docs; no maker rebates.
3. Paper entry: top-of-book level only on both legs; whole shares only;
   `shares = min(top_depth_A, top_depth_B, floor($50 / cost_per_share))`, require
   `shares >= 1`. Record one paper position per unique `(asset, threshold, expiry,
   orientation, venue pair)`; repeated snapshots of the same contract are duration
   observations, not new signals. Record duration while top cost stays <1 and
   min/max top cost. Limit $50 per pair and $150 aggregate deployed across open
   paper positions.
4. Fees: opening buys $0. Settlement fee applies to each winning share as
   `base_outcome_fee * (scale + max(scale, 1))`; until authenticated `userFees` and
   live preview verify otherwise, conservatively deduct 0.14% of $1 payout per
   winning share (scale=1, base=0.07%). Note `outcomeMeta` omits `deployerFeeScale`
   on most `fox` entries despite global `feeScale=1.0`; flag if scale is absent,
   unreadable, or >1.0 and do not count that signal as clean.
5. Hold to settlement; after expiry query `settledOutcome` for both outcome IDs and
   log `settleFraction` and details. For each leg: `payout =
   settleFraction * shares`, `fee = 0.0014 * payout` (winning side), `net =
   sum(payouts) - entry_cost - sum(fees)`. Record realized mismatch event when
   `settleFraction` differs between legs; never substitute mark price for settlement.
6. Storage: raw and derived logs under gitignored `logs/paper/hip4_basis/`; include
   outcome IDs, exact descriptors, quotes/depths, entry math, duration, settlement
   fractions/details, fee assumptions, net USD/bp, mismatch flags, and rejected
   snapshot summaries.

## Pass bar (all required before operator review; no live trading implied)
- Monitor >=14 days and collect >=10 clean unique signals; if <10 by 21 days mark
  FAIL-TO-TEST and stop.
- Mean net >= `+50 bp/pair` (equal-weight `net_usd / entry_cost` across clean
  signals), after conservative settlement fees and realized settled outcomes.
- Positive mean net in both calendar halves.
- Median top-level displayed depth >= `$30` per signal (report top-level and $50
  book-walk sensitivity separately).
- Resolution parity: report every mismatch and signed PnL impact. Mean net must
  remain >= `+50 bp` after including realized mismatches, and net-negative mismatch
  impact must be <= `0.5%` of total deployed cost; >1 mismatch in the first 10
  signals forces pause and review regardless of sign.
- Fee/metadata consistency on every counted signal (USDC, scale known <=1.0, opening
  fee free); otherwise signal is excluded/marked unclean.
- Secondary diagnostics (book-walk at $50, threshold variants, candle proxy,
  orientation/asset/venue frequency, time-to-expiry, duration) are reported but do
  not change the primary verdict.

## Boundaries and prerequisites
- Paper only; no order writer, signing, deposits, withdrawals, or treasury move.
  No local daemon/cron added unless a minimal-runtime decision is made first.
- Live pilot prerequisites (not implied by passing paper): vetted HL outcome order
  writer + batch/preview semantics and asset encoding verified; authenticated
  `userFees`; `fox` fee scale resolved; explicit Philipp approval; withdraw aUSDC
  Polygon before use per AGENTS; USDC spot balance route; crypto-perp-only legal
  check; initial cap $20–40/pair and $60–100 total; stop on fee/spread regime or
  resolution mismatch.
- Main risks: cross-source resolution mismatch (`fox` trade VWAP vs `out` mark; near
  strike can pay $0 or $2 instead of $1), deployer settlement delay/error, thin
  top depth (35–50 shares/level), windows lasting minutes and closing as price
  moves, leg/partial-fill risk, fee metadata omission, venue/legal boundaries.
- Review triggers: 21-day deadline, >=10 signals, any mismatch, fee/scale change,
  operator request. Independent review: `REPORT.md` in this directory.
