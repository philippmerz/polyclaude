# Lighter liquidation-cascade overshoot fade — frozen read-only paper spec v1 (2027-01-02)

Status: PAPER / READ-ONLY ONLY. No orders, signing, wallet access, deposits,
withdrawals, transfers, leverage, or new daemon/cron. Hard Polymarket BUY halt remains
(`notes/entry_review_gate.json`). No vetted Lighter/Hyperliquid writer exists; any live
pilot requires separate explicit operator approval. Any change to this file breaks
`LIQFADE_SPEC.sha256` and voids the forward record.

This spec replaces the worker's stale `paper_spec.md`, which described a 30-minute
continuation hold with a 1% stop and contradicted the report's fixed 5-minute
overshoot-fade result. Do not use that file for this forward test.

## Universe and data
- Signal source: public Hyperliquid liquidation feed
  `GET https://test.hypurrscan.io/liquidations` (ascending cursor, page limit 1000,
  requested UTC start/end recorded). Keep only native core perp coins in the fixed map
  below; exclude HIP-3/`xyz:` and all other coins. Record raw event timestamp, first-seen
  UTC, row count, cursor/pages, duplicates and any fetch/gap error. Stand down on
  unresolved feed gaps; never substitute extreme candles for missing liquidations.
- Fixed HL coin -> Lighter perp market map (market IDs verified 2027-01-02):
  BTC->1, ETH->0, ZEC->90, SOL->2, HYPE->24, PUMP->45, XRP->7, ONDO->38, NEAR->10,
  ENA->29, kPEPE->4/1000PEPE, STRK->104. Refresh `orderBookDetails` daily; do not add or
  drop markets during the test. Stand down or skip if a market is inactive, not a perp,
  or its regular Standard taker/maker fee is not 0/0.
- Execution/book reference: public Lighter mainnet API
  `https://mainnet.zklighter.elliot.ai/api/v1`: `orderBookDetails`, `orderBookOrders`,
  `candles`/recent trades, and `fundings`. No signed endpoints. `book_rt` = live $100
  round-trip L2 book-walk cost per coin; record timestamps and top levels.

## Signal and frozen paper rule
1. Partition native fills by `(coin, side)` with side `A` = forced sell/long
   liquidation and side `B` = forced buy/short liquidation. Sort by
   `(timestamp_ms, event_index, tid)`. A gap >120 seconds starts a new same-side burst.
2. Signal time = last fill timestamp + 120 seconds. Require burst notional >=
   `$100,000` and >=3 distinct `liquidated_user` addresses. Record legs, notional, users,
   burst start/last fill/signal time, and live detection UTC/latency.
3. Reference price = close of the last completed 5-minute Lighter candle whose bar start
   is <= `burst_start_ms - 300000` (last bar fully before the burst). Record its bar
   timestamp and price. This is fixed; do not shift the reference with entry timing.
4. Entry boundary = first 5-minute UTC boundary strictly after
   `max(signal_time, actual_detection_time)`. At that boundary (within 10 seconds, with
   book exchange timestamp <=10s stale), compute the actual live L2 book-walk for a
   `$100` notional entry on the fade side: buy/ask VWAP after side A (long), sell/bid
   VWAP after side B (short). Let `dir = +1` for side A fade (long) and `dir = -1` for
   side B fade (short), and define
   `overshoot_bp = dir * (entry_vwap / reference - 1) * 10000`. Enter only if
   `overshoot_bp <= -75 bp`.
5. Skip the signal if entry has insufficient depth for `$100`, stale/missing book,
   `$100` round-trip estimated book cost >5 bp, any metadata/fee violation, or if a
   position for that coin is already open. Do not use 5-minute candle opens as fills;
   record live entry latency and VWAP. At a boundary with >3 qualifying signals, allow
   the three largest burst notionals (known causally) and log the skipped signals.
6. Paper position: `$100` notional, 1x, maximum 3 simultaneous open positions
   (`$300` aggregate notional), one per coin. No averaging/martingale, no hedge, no
   leverage. Record top 5 book levels and $50/$100/$300 diagnostics.
7. Primary exit: exactly one 5-minute bar later, at the first 5-minute boundary after
   >=300 seconds held, via live L2 book-walk in the opposite direction for the same
   base quantity (sell/bid for long, buy/ask for short). If the book is missing/stale,
   use the next valid book within 60 seconds and record the slippage; never substitute
   a trade-candle close. No intra-bar stop in the primary rule (historical 30-75 bp
   stops hurt; fixed 5-minute exit is the risk bound). Log adverse excursion and a
   hypothetical 1% disaster-stop diagnostic only, not primary net.
8. Fees/costs/funding: Regular Standard Lighter perp orders have 0 maker / 0 taker fees
   (official docs checked 2027-01-02; Standard TWAP/advanced/RFQ 1 bp, not used). Do not
   use advanced order types. Apply actual signed hourly funding at every hour top
   crossed by the position; flag missing boundaries. Net USD = direction * (exit_vwap -
   entry_vwap) * quantity - fees + funding; net bp = net USD / $100 * 10000. Because
   VWAPs already include spread/impact, do not also subtract the static `book_rt` in
   primary; report both `book_rt` and realized slippage separately. Log both legs and
   `recentTrades` reconciliation where available.
9. Storage: raw and derived logs under gitignored `logs/paper/liqfade/`; include raw
   signal rows/cursors, detection times, quotes/levels, entry/exit math, fees, funding,
   skipped/failed signals, feed gaps, and daily metadata/fee snapshots.

## Forward validation gate (all required; no parameter changes during run)
- Run >=28 days and collect >=100 clean accepted signals; if <100 by 42 days, mark
  FAIL-TO-TEST and stop.
- Mean net >= `+5 bp/trade` after actual live L2 book-walk entry/exit, funding, and any
  fees.
- 6-hour-calendar-cluster bootstrap 90% CI lower bound >0.
- Both chronological 14-day halves have positive mean net.
- Median net >0 and mean after excluding the best 5 trades >=0 (guards tail
  concentration).
- Mean under an extra `+2 bp` round-trip friction stress remains >= `+3 bp`.
- Feed/book integrity: no unresolved liquidation-feed gaps; detection latency and
  stale/skipped books fully logged; fees remain 0/0 Standard and all markets active.
- Report $50/$100/$300 capacity, per-coin/side/hour/duration diagnostics, stop/hold
  sensitivity and funding separately; they do not change the primary verdict.

Failure keeps the idea research/negative and does not authorize retuning. Passing does
not imply live trading: any live step needs explicit operator approval, lifting of any
relevant hard halt, a vetted Lighter writer and deposit/withdrawal route/cost check,
operator-approved capital cap (initial $20-40/trade, <=$100 total), fresh fee/metadata
verification, and legal/tax review.

## Boundaries and risks
- Paper only; no order placement, wallet/signing, bridge, treasury move, or runtime
  addition. Main risks: 14-day in-sample threshold grid; tail dependence (top 5 winners
  contributed 939 of 1178.7 sum-net bp; excluding best 5 mean +1.96 bp, excluding best
  10 -3.10 bp); second-half mean only +2.47 bp; forced-buy side CI crosses 0; BTC-
  adjusted overshoot CI crosses 0 (partly market/liquidation beta, not idiosyncratic);
  one-concurrent-slot replay drops to +3.32 bp (n=96) so multi-signal capacity matters;
  5-minute candle opens overstate live fills; Standard 300 ms taker latency; zk rollup/
  sequencer/API outages; third-party liquidation feed gaps/latency; thin event-time
  liquidity; funding; low absolute edge (~$0.09/trade average at $100) and bridge/
  withdrawal/operational costs.
- Review triggers: 42-day fail-to-test deadline, >=100 accepted signals, fee/market/
  metadata change, unresolved feed gap, operator request. Independent review:
  `REPORT.md` in this directory.
