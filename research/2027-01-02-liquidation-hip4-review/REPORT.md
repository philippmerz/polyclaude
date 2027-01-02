# Swarm batch 20270102T092001Z coordinator review — liquidation fade + HIP-4 parity/event-window

Status: independent review completed 2027-01-02 ~09:57 UTC. Paper / read-only only; no
orders, wallet access, signing, deposits, treasury move, or new daemon/cron. Hard
Polymarket BUY halt remains (`notes/entry_review_gate.json`). Worker artifacts remain
gitignored under `logs/swarm/20270102T092001Z/`; this folder holds the tracked review and
the new frozen liquidation-fade spec. Existing HIP-4 spec is unchanged.

Inputs:
- `logs/swarm/20270102T092001Z/crypto-flow/report.md` (PROMISING_LEAD; deepseek-v4.1-flash)
- `logs/swarm/20270102T092001Z/open-wildcard/report.md` (PROMISING_LEAD; deepseek-v4.1-flash)
- `logs/swarm/20270102T092001Z/meta.json` and `logs/swarm/latest_digest.md`
- Worker artifacts under `logs/swarm/20270102T092001Z/crypto-flow/` and
  `logs/swarm/20270102T092001Z/open-wildcard/work/`

Method: independently re-fetched the full 14-day liquidation dataset and reconstructed
the burst/event grid from raw rows plus cached Lighter candles; checked live Lighter
metadata, L2 book-walk costs, official fee docs, and funding; independently queried
Hyperliquid `outcomeMeta`, `settledOutcome` for every pair leg, and live `l2Book`; and
separated verified facts from worker-only or forward hypotheses.

## Disposition
1. **Liquidation-cascade overshoot fade on Lighter — VERIFIED LEAD for a read-only
   forward paper spec only.** The reported headline grid reproduces exactly, but the
   edge is tail-concentrated, weaker in the second half and on the forced-buy side, and
   was measured on 5-minute candle opens rather than live event-time L2. The worker's
   own `paper_spec.md` is stale and contradicts the report (30-minute continuation / 1%
   stop instead of the fixed 5-minute fade), so it was not promoted. Froze a corrected
   `LIQFADE_SPEC.md` (sha256
   `239bc822e6a857ed98bcfa8518943eb514605102550f0558e20360381ea98fc6`) and **DEC-0290**.
2. **HIP-4 settlement-parity + event-window audit — VERIFIED EVIDENCE; existing
   `HIP4_SPEC.md` remains frozen unchanged** (sha256
   `7ee225f9370e81ac393219e1de48a13b67d45cdf406aa731c00ae029a72f8070`) with **DEC-0291**.
   Independently confirmed 58/58 exact-pair settlement parity and zero off-peak live
   crossings; corrected the active exact-pair count to 16 (BTC/HYPE 60-second pairs;
   ETH skew/fox differ in seconds and are excluded). Event-window concentration remains
   a forward hypothesis, not proven. No new spec needed; queue follow-up updated.
No trade order, writer, account/treasury change, or runtime addition. Hard halt unchanged.

## Independently verified — liquidation-cascade overshoot fade
- **Data re-fetch:** 198 ascending pages from public `test.hypurrscan.io/liquidations`
  over requested 2026-12-19T09:15Z..2027-01-02T09:15Z window returned **197,028**
  liquidation legs, min/max timestamps `1797671713751`/`1798880093030`, matching the
  worker's row count and window. Worker did not retain its raw liquidation file; the
  coordinator independently re-fetched and processed it. (Worker audit noted 3 duplicate
  `tid,user` rows; clean re-fetch found none; immaterial to the event grid.)
- **Reproduced headline grid** (native 12-coin map, same-side gap >120s, >=3 users,
  >=$100k burst, first 5m boundary after 120s silence, fade from candle open to next 5m
  open, static live $100 round-trip book cost):
  - Base primary `$100k / <=-75 bp / 5m`: **n=127, mean +9.28 bp, median +7.51 bp,
    57.5% win, 6h-cluster bootstrap CI90 [+2.65, +15.97], worst -189.7 bp, p10 -58.2 bp,
    first half +16.2 bp vs second half +2.47 bp, 35 blocks** — exact match to worker.
  - Neighbor grids reproduced: 100k/-30 n=261 mean +5.54; 100k/-50 n=181 +6.29;
    100k/-100 n=86 +11.49; 250k/-100 n=62 +13.14; 50k/-60 n=212 +3.98; 10m hold at
    100k/-75 n=117 -0.82; 30m n=96 -18.34.
  - **Caveats found:** top 5 winners contribute 939.3 of 1178.7 sum-net bp; excluding
    best 5 mean is **+1.96 bp**, excluding best 10 is **-3.10 bp**. One-concurrent-slot
    replay is only **+3.32 bp (n=96)**; 3-slot cap is +9.80 bp (n=122). Forced-sell
    side A n=60 mean +13.82 bp (CI90 [+5.19,+21.29]); forced-buy side B n=67 mean
    +5.22 bp (CI90 [-6.03,+15.26]). BTC-adjusted overshoot 100k/-75 n=62 mean +9.62 bp
    (CI90 [-2.56,+24.10]): part of the edge is market/liquidation beta, not purely
    idiosyncratic. Funding across the 5m holds is negligible (6 hour-boundary crossings,
    mean -0.0019 bp; mean net 9.279 bp).
- **Execution / fees:** live Lighter `orderBookDetails` at 09:55Z shows all 12 mapped
  markets active, taker and maker fee fields `0.0000` with fee enabling true, min quote
  $10. Official Lighter docs (2026-10-22/current) confirm Standard accounts pay 0 maker /
  0 taker on regular perp/spot orders, 1 bp on TWAP/advanced/RFQ, and ~300 ms taker
  latency. Live independent $100 round-trip book costs: BTC 0.23 bp, ETH 0.59, XRP 0.70,
  SOL 0.87, ZEC 1.22, HYPE 1.23, NEAR 1.28, ENA 1.78, ONDO 2.18, PUMP 2.77, STRK 3.23,
  1000PEPE 4.40 bp — all under the 5 bp gate, though higher than the worker's earlier
  0.35-2.9 bp snapshot. No historical event-time L2 was available; entry/exit still need
  live forward book-walk validation.
- **Worker spec inconsistency:** worker `paper_spec.md` specifies 30-minute hold, 1%
  stop, and one-slot selection, conflicting with the report's fixed 5-minute fade and
  measured 10m+ negative holds. Frozen `LIQFADE_SPEC.md` instead specifies $100/signal
  (max 3 concurrent), live L2 entry/exit VWAP, fixed 5-minute exit, no primary stop,
  funding, feed/book integrity, >=28 days / >=100 signals, mean >=+5 bp, cluster CI90
  >0, both 14-day halves positive, median >0, ex-best-5 mean >=0, and +2 bp friction
  stress >=+3 bp. No orders or runtime changes.

## Independently verified — HIP-4 settlement parity and live scan
- **Settlement parity:** re-queried `settledOutcome` directly for all **116 legs** of the
  worker's **58 exact fox/out pairs** (56 daily pairs across Dec 29, Dec 30, Dec 31,
  Jan 1 plus 2 intraday xyz:CL pairs): **0 missing, 0 mismatches, 58/58 identical
  `settleFraction`** (33 pairs both legs 1.0, 25 pairs both 0.0). The 11 near-key pairs
  differing only in `seconds` (22 legs) also matched 11/11.
- **Important cluster caveat:** the 58 pair observations come from only **4 daily expiry
  events + 2 intraday events**, not 58 independent draws; near-strike settlement
  mismatch remains unmeasured at scale, and exact pairs are still cross-source (`fox`
  60s trade-second-VWAP grid vs `out` perp mark), so a mismatch can pay $0 or $2.
- **Universe / fee metadata:** current `outcomeMeta` returns **537 outcomes**, global
  `feeScale=1.0`. Grouping by strict key `(underlying, template:binaryPrice, seconds,
  expiry, threshold, USDC quote)` gives **16 exact active multi-venue groups** (BTC 8 +
  HYPE 8, all seconds:60, fox/out). Today's ETH 1600 fox (seconds:60) vs skew
  (seconds:90) pair is near-key only, so the prior "17 exact" count is corrected to 16
  under strict seconds matching. Fee metadata: `fox` missing `deployerFeeScale` on
  36/36 binary-perp entries (38/39 all fox outcomes); `out` 62/62 =1.0; `skew` 98/98
  =1.0. Conservative 0.14% winning-side settlement fee remains the right placeholder
  until authenticated `userFees`/fee-scale resolution.
- **Live off-peak scan:** independent `l2Book` scan at **2027-01-02T09:55:44Z** over
  all 32 pair orientations: **0 crossings**, minimum cost **1.00277** (BTC near pair,
  only 2-share top depth), next **1.00956** (HYPE 73, 301 shares). This extends the
  worker's zero-crossing window past 09:24-09:32 by another ~30 minutes and supports the
  report's claim that continuous 24/7 availability is not observed off-peak. It does not
  prove the 21:00 UTC rollover concentration; that needs a forward event-window logger.
- Existing `HIP4_SPEC.md` requires strict `seconds:60` parsing, 3s polling for >=48h
  including the 21:00 UTC rollover, fee/metadata gates and settlement logging, so it
  remains valid unchanged. Queue `open-wildcard` follow-up now targets the read-only
  20:55-01:00 UTC event-window scanner and extending settlement parity to 10+ daily
  expiries. No daemon/cron added; no orders/writer exists.

## Risks, gates and next actions
- **Liquidation fade:** tail/concentration and 14-day in-sample flow selection, weak
  forced-buy/alpha-adjusted sub-samples, 5m candle-open optimism, Standard 300ms latency,
  feed/API gaps, event-time depth and operational/bridge costs; pass bar sits above the
  historical average after friction. Any live step requires explicit Philipp approval,
  a vetted Lighter writer/deposit-withdraw route, fresh fee/market checks and legal/tax
  review; paper logger is not built or scheduled.
- **HIP-4:** cluster-limited settlement evidence, near-strike cross-source mismatch,
  episodic thin-depth windows, missing `fox` fee scale/authenticated `userFees`, batch
  encoding/preview and legal gates; no logger/daemon scheduled.
- `notes/research_queue.json` updated with the liquidation-fade follow-up seed and
  refined HIP-4 event-window seed; `lead_followups` batch entry added with DEC-0290/
  DEC-0291. Backlog/journal/context updated; hard entry halt unchanged; no account,
  order, or treasury action.
