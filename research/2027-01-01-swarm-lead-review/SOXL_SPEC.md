# HIP-3 SOXL cross-deployer basis reversion — frozen read-only paper spec v1 (2027-01-01)

Status: PAPER / READ-ONLY ONLY. No orders, no signatures, no wallet access, no new
runtime daemon. Hard Polymarket BUY halt remains (`notes/entry_review_gate.json`).
No vetted Hyperliquid order writer exists; any future live test requires separate
operator approval. Any change to this file breaks `SOXL_SPEC.sha256` and voids the
forward record.

## Instruments and venue
- Primary pair: Hyperliquid mainnet HIP-3 perps `xyz:SOXL` and `io:SOXL`, USDC-margined,
  isolated-only (`onlyIsolated=true`, `marginMode="noCross"`).
- Diagnostic only (not pass/fail): `xyz:EWY` vs `io:EWY`; threshold 25 bp; fixed 15m
  hold; 5m-monitor exit; $50 and $300 book-walk sensitivity.
- Access: public read-only `POST https://api.hyperliquid.xyz/info` (`meta` with `dex`,
  `l2Book`, `candleSnapshot` 5m, `fundingHistory`). No signed endpoints.

## Frozen rule (primary = threshold 20 / 15m-grid exit)
1. Clock: US regular trading hours 09:30–16:00 ET on weekdays; skip US market
   holidays and early-close days. Convert ET to UTC dynamically in code.
2. Sample live L2 books for both legs at every 5m boundary (UTC minute divisible by 5)
   during RTH; record local receipt time, exchange time, best bid/ask and top-10 depth.
3. Signal only flat, at 15m grid boundaries (:00/:15/:30/:45 ET clock aligned to 09:30),
   using the simultaneous live L2 mid basis
   `b = log(mid_io / mid_xyz) * 1e4` in bp.
   Require `|b| >= 20 bp` and, over the prior 15m window, each leg has >=3 trades and
   >=$1,000 notional from `candleSnapshot` 5m bars (diagnostic cross-check vs mid).
4. Entry confirmation: at the next 5m boundary (within 5m), require the live mid basis
   to remain on the same side with `|b| >= 5 bp`; otherwise skip. Enter only if flat.
5. Position: go long the cheap leg and short the rich leg with equal one-leg notional
   of **$100** (record $50/$300 book-walk sensitivity). One position at a time. No new
   entry after 15:15 ET; hard flat by 15:55 ET (force exit at the 15:45 boundary or
   next 5m sample).
6. Paper fills: walk the recorded live L2 book for $100/leg on both entry legs and both
   exit legs (IOC cap style); record VWAP, slippage bp vs simultaneous mid, and depth.
   Fee: before every signal, re-read both `meta` entries and require
   `growthMode == "enabled"` and `deployerFeeScale == "1.0"` on both legs. Primary fee
   = 0.9 bp per fill (four fills = 3.6 bp roundtrip) under those fields; also record
   funding accrued during the hold separately (not counted as edge, not in primary net).
   If metadata differs or is unreadable, no entry and stand down with a fee-regime alert.
7. Exits: check basis at each subsequent 15m grid boundary using live L2 mid. Exit at the
   first boundary with `|b| <= 5 bp` (target), at 60m max hold, at the 15:45 ET forced
   flatten, or on a -75 bp adverse basis circuit breaker sampled at any 5m boundary.
   Exit paper fill = walk live L2 books for both legs. Net PnL = convergence PnL after
   actual book-walk fills and fees, in bp of one-leg notional; `reason` recorded.
8. Storage: raw snapshots and trade ledger under gitignored `logs/paper/soxl_basis/`.
   Log fields: timestamps, mids, bids/asks, depth, metadata, signal, entry/exit fills,
   fee, funding, gross/net bp, hold minutes, reason, and session id.

## Pass bar (all required before operator review; no live trading implied)
- Collect `>=20` clean closed primary signals across `>=4` calendar weeks of RTH data;
  stop and mark FAIL-TO-TEST if `<20` signals by 8 weeks from logger start.
- Mean net >= `+10 bp/trade` after actual recorded book-walk fills and live growth-mode
  fees. Funding reported separately.
- Session-cluster bootstrap 90% CI lower bound of mean net `> 0` (10,000 resamples of
  RTH sessions, deterministic seed 20270101).
- Positive mean net in each of two independent halves by calendar time.
- Both legs have `growthMode == "enabled"` and `deployerFeeScale == "1.0"` at every
  entry and in daily metadata checks; any change pauses the test and invalidates the
  pass bar across a regime break.
- Secondary diagnostics (EWY, threshold 25, fixed-15m, 5m-monitor, orientation split,
  funding) are reported but do not change the primary verdict.

## Boundaries and risks
- Paper only; no order writer, no deposits, no withdrawals, no leverage/margin transfer.
- Main risks to verify forward: front-loaded Dec 15–31 sample (12 sessions only),
  threshold/exit variants explored in-sample, thin `io` book widening/slippage, and
  growth-mode fee cliff (fee 10x higher if growth mode disabled: ~36 bp roundtrip fees).
- Review triggers: >=20 signals, 8-week deadline, a component seeing growthMode/
  deployerFeeScale change, max adverse trade below -75 bp, or operator request.
- Independent review: `REPORT.md` in this directory. Reference in-sample replay is weak
  evidence, not forward proof.
