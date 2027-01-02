# Lighter listing-day perp basis vs Hyperliquid — frozen read-only paper spec v1 (2027-01-02)

Status: PAPER / READ-ONLY ONLY. No orders, signatures, wallet access, deposits,
transfers, treasury moves, or new daemon/cron. Hard Polymarket BUY halt remains
(`notes/entry_review_gate.json`). No vetted Lighter/HL writer exists; any live pilot
requires separate explicit operator approval, legal/tax review, and relevant halt
lift. Any change to this file breaks `LISTING_BASIS_SPEC.sha256` and voids the
forward record.

## Scope and data
- Public read-only data only:
  - Lighter mainnet `https://mainnet.zklighter.elliot.ai/api/v1`:
    `orderBookDetails`, `orderBookOrders`, `candles`, `fundings`.
  - Hyperliquid `POST https://api.hyperliquid.xyz/info`: `perpDexs`,
    `metaAndAssetCtxs` (main + each dex), `candleSnapshot`, `l2Book`,
    `fundingHistory`.
- Universe: new Lighter perps listed after logger start (market_id/created_at) whose
  base symbol matches an active non-delisted Hyperliquid perp (main or HIP-3). Exact
  base-symbol match must be validated with live mark/mid price parity ratio
  0.90–1.10; exclude mismatches (e.g. QNT ratio ~2.16) and record exclusions.
- Reference venue: if multiple parity-valid HL venues share the base symbol, choose
  the highest live `dayNtlVlm` (record all venues and metadata); record the exact
  `coin`/`dex` and reject if parity is outside 0.90–1.10.
- Event clock `t0`: **first hourly Lighter candle with positive trade/open after
  actual trading begins**, not Lighter `created_at`. Never truncate hourly history
  at `created_at + 72h`: include delayed-launch listings whose first trade occurs
  later. Require a simultaneous HL hourly bar at the same UTC hour `t0`; listings
  with no simultaneous HL bar (e.g. XTEN's 16h-delayed HL overlap) are skipped and
  logged as `no_hour0_hl_overlap`. Do not substitute later overlap hours.
- Category tags: `crypto_main` (HL main dex), `hip3` (xyz/io/para/etc.), and
  `non_crypto`/`equity_preipo` diagnostics; report all categories separately. Never
  label a HIP-3 symbol such as `xyz:ANT` as crypto.
- Metadata gates before any paper entry: Lighter market active perp and Standard
  regular-order taker/maker fees 0/0; HL market active, growthMode/deployerFeeScale
  read and logged. Missing/unreadable fee/scale fields skip entry and flag.
- Historical reference coverage (2026-06-01..2027-01-02, fresh pull): 256 Lighter
  perps, 68 created since June, 43 active HL matches / 42 parity valid; 31 exact
  first-hour events, 30 excluding QNT mismatch; 10 delayed-launch listings omitted
  by the original 72h fetch window (NBIS, BE, ARM, AAOI, AVGO, KIOXIA, KORU,
  PURRDAT, NFLX, TQQQ). Worker's original 20-event numbers are reproducible but
  biased; use the 30-event corrected baseline only as motivation, not forward proof.

## Frozen paper rule
1. **Signal:** at the close of the first full UTC hour after `t0` (the first
   completed 1h bar where both Lighter and HL have positive trade/close), compute
   `b0 = ln(close_L / close_H) * 1e4`. Require `|b0| >= 25 bp` and Lighter first-hour
   traded notional (quote volume in that first hourly candle) >= **$5,000**.
   Record every new matched listing, including skips below thresholds and volume.
2. **Entry timing:** at the first 5-minute UTC boundary strictly after the first-hour
   close (within 10s), fetch simultaneous live L2 books on both venues. Require
   fresh exchange timestamps (skew <=2s if both expose exchange time; record local
   receipt), non-empty books, and >= $100 top/level depth per leg. Compute live
   `b_entry = ln(mid_L / mid_H) * 1e4`; require same sign as `b0` and
   `|b_entry| >= 20 bp` (hysteresis; prevents entering after convergence). Otherwise
   log skip; never substitute a later hour or candle close for a missed entry.
3. **Direction and paper fill:** if `b0 > 0`, short Lighter / long HL; if `b0 < 0`,
   long Lighter / short HL. Paper-fill both legs at $100 notional each via live L2
   book-walk (short leg sells bids, long leg buys asks), record VWAP, slippage,
   depth, and top-5 levels; log $50/$300 sensitivity diagnostics but do not use them
   for primary net. One open position per symbol; max 3 simultaneous open positions.
   No leverage beyond 1x; record isolated margin diagnostics only.
4. **Hold and exit:** hold fixed **24 hours** from entry boundary; exit at the first
   5-minute boundary at/after +24h using simultaneous live L2 book-walk for the same
   base quantity on both legs (opposite side). If a book is missing/stale use next
   valid book within 60s and flag; never substitute a trade-candle close. No
   intra-hold stop in primary (historical widening tails are large; log adverse
   basis/MTM path and hypothetical -100bp/-200bp stop diagnostics only). Early
   convergence at |basis|<=10bp may be logged as diagnostic, not primary.
5. **Fees/funding:** Lighter Standard regular perp orders: 0/0 (verify metadata;
   otherwise skip). HL fees: for HIP-3 entries with `growthMode=enabled` and
   `deployerFeeScale=1.0`, conservatively apply **0.9 bp per HL fill** (entry+exit
   = 1.8 bp of one-leg notional); for HL main-dex perps apply **4.5 bp taker per
   fill** (9 bp roundtrip) unless a verified fee schedule says otherwise; if
   metadata changes/missing, flag and exclude/skip. Apply actual signed hourly
   funding from both venues at every hour boundary strictly after entry and <= exit;
   missing funding boundary => flag and do not count signal clean. Net USD =
   sum leg price PnL + funding receipts/payments - fees; net_bp = net USD / $100
   one-leg notional * 10000. Record funding separately.
6. **Storage:** raw/derived logs under gitignored `logs/paper/listing_basis/`:
   listing descriptor, t0 basis, all source timestamps, fee metadata, eligibility
   skips, live quotes/top5, entry/exit VWAPs, funding rows/missing flags, adverse
   path, fees, net USD/bp, category, and settlement checks. No orders or wallet.

## Pass bar (all required before operator review; no live trading implied)
- Monitor >=180 days and collect >=8 clean unique directional signals; if <8 clean
  signals by 365 days, mark FAIL-TO-TEST and stop (do not retune/relax thresholds
  mid-run). Crypto-main-only results must be reported separately with its own n.
- Mean net >= **+20 bp/event** after actual live L2 book-walk entry/exit, actual
  fees, and actual signed funding on both venues.
- Date-cluster bootstrap 90% CI lower bound of mean net > 0 (10,000 resamples,
  deterministic seed 20270102).
- Positive mean net in both chronological halves of the signal set (or of the
  180-day window if signals are sparse); median net > 0.
- Median top-level depth >=$30 per leg at entry and at least $100 book-walk depth
  both legs for every clean signal; no more than 2 unresolved feed/book/funding
  gaps across the run.
- Metadata/fees consistent on every counted signal (Lighter 0/0 active; HL scale/
  growth mode known and within frozen fee rule). Report `crypto_main` and `hip3`
  separately; HIP-3 stats cannot by themselves authorize live trading.
- Secondary diagnostics: $50/$300 capacity, volume thresholds, early |b|<=10bp
  exit, adverse-basis stop sensitivity, funding-only, per-venue/category splits.
  They do not change primary verdict.

## Boundaries and risks
- Paper only; no order writer, signing, deposits, withdrawals, bridge, treasury move,
  or runtime addition without explicit decision. Live path requires explicit Philipp
  approval, NL legal/tax review (HIP-3 tokenized equity/pre-IPO likely restricted;
  default to crypto-main only unless cleared), vetted two-venue execution, collateral/
  margin/bridge/withdrawal route/cost checks, and fee/tier verification.
- Main risks: close-to-close basis is not executable; listing-hour liquidity may be
  thin/stale; delayed launches and new assets/mismatches; tiny liquid sample and
  weak second half; huge intra-hold widening tails (SOXS -838bp MTM, IREN -171bp);
  funding spikes on new Lighter markets (e.g. NET +99bp, MRNA -23bp); HL fee regime
  cliffs (main 4.5bp vs HIP-3 growth 0.9bp); two-venue margin/liquidation and legal.
- Review triggers: 180-day review, >=8 signals, 365-day fail-to-test, any metadata/
  fee/parity change, any unresolved book/funding gap, operator request. Independent
  review: `REPORT.md` in this directory.
