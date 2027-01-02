# Lighter listing-day perp basis vs Hyperliquid — coordinator review (20270102T182002Z)

Status: independent review completed 2027-01-02 ~18:45 UTC. **PARTIALLY VERIFIED /
CORRECTED LEAD — read-only forward paper spec only.** No orders, wallet access,
signing, deposit, transfer, treasury move, or new daemon/cron. Hard Polymarket BUY
halt remains (`notes/entry_review_gate.json`). Worker artifacts remain gitignored
under `logs/swarm/20270102T182002Z/crypto-flow/`.

Inputs:
- `logs/swarm/20270102T182002Z/crypto-flow/report.md` (PROMISING_LEAD; deepseek-v4.1-flash)
- Worker scripts and data (`fetch_lighter_listings.py`, `fetch_hl_ref_and_basis.py`,
  `summarize.py`, `conditional_fade.py`, `liquid_filtered_fade.py`,
  `lighter_listing_hl_basis.json`, `summary_metrics.json`, etc.)
- Independent fresh public API pulls: Lighter mainnet `orderBookDetails`,
  `/candles` (1d/1h), `/fundings`; Hyperliquid `/info` `perpDexs`,
  `metaAndAssetCtxs` (main + xyz/io/para/etc.), `candleSnapshot`, `fundingHistory`,
  `l2Book`. Independent script/logs in `/tmp/opencode/verify_lighter_listing*`.

## Disposition
**The underlying listing-basis mean-reversion effect survives on a corrected full
sample, but the worker's headline sample and economics are materially overstated.**
The worker fetched Lighter hourly candles only from `created_at` to `created_at +
72h`; 10 matched listings whose first trades happened later were silently dropped.
They materially weaken the result, including one liquid loss (ARM). The worker also
misclassified `xyz:ANT` as crypto (it is a HIP-3 market), and omitted funding (which
can be material). Frozen a corrected read-only paper spec
`LISTING_BASIS_SPEC.md` (sha256
`ccfcf0d705f6e44b553fc338d0c9f9c9ebd98cc846f775edbb18077effa7fa22`) and
**DEC-0294**. No logger scheduled; no orders/writer.

## Independently verified
1. **Live universe and matching (fresh pull):** Lighter `orderBookDetails` currently
   has **256 perps**, **68 created since 2026-06-01**, matching the worker. Matching
   exact base symbols to active non-delisted Hyperliquid main + HIP-3 dex markets
   gives **43 active matches / 42 live price-parity valid** (0.90–1.10 mark ratio).
   `QNT` is excluded (ratio ~2.16, different asset; worker also excluded it).
2. **Original 20 events reproduce exactly.** Re-fetching fresh Lighter/HL 1h candles
   for the worker's 20 original symbols reproduces their values (`b0` mean +43.68bp,
   median +23.03bp, t=2.47; `|b0|>=25` n=14 mean +80.05bp, median +60.25, 92.9% win).
   So the worker's code/data were not fabricated; the problem is sample coverage.
3. **Coverage bias found.** The worker requested only `created_at-1h .. +72h` of
   Lighter hourly candles. Ten matched listings had their first positive hourly
   candle later than 72h after `created_at` (delayed launch/activation): **NBIS, BE,
   ARM, AAOI, AVGO, KIOXIA, KORU, PURRDAT, NFLX, TQQQ**. Worker's `analyze` code
   skipped them; its later daily table included some of them but its hourly basis
   test did not. One additional matched listing (`XTEN`) has its first HL hourly bar
   16h after Lighter's first hour and remains excluded from the primary sample.
4. **Corrected full-sample result (30 exact first-hour events, excluding QNT mismatch):**
   - First-hour basis `b0` all 30: mean **+54.8bp**, median **+23.0bp** (sd 95.3,
     t=3.15, 80.0% positive).
   - Directional fade from `b0` to +24h close (all 30): mean **+35.4bp**, median
     **+36.2bp**, 80.0% win, t=2.90. This is weaker than the worker's selected
     `|b0|>=25` headline.
   - `|b0|>=25bp` filter: n=**19**, mean **+52.3bp**, median **+51.9bp**, 78.9% win,
     t=3.11, first half +94.7bp, **second half +14.2bp (t=0.61)**.
   - First-hour Lighter traded notional >=$5,000 AND `|b0|>=25bp`: n=**5**, mean
     **+48.9bp**, median **+65.4bp**, 80.0% win, sd 59.4, t=1.84. This includes
     **ARM -64.4bp** (first-hour volume ~$6.7k), which the worker's 72h window
     missed; the worker's claimed `n=4, mean +77.2bp, 100% win, sd 20bp` is an
     artifact of that omission. At `$10k` volume threshold the 4 original events
     remain, but that is a post-hoc exclusion of the lost ARM event.
   - First-hour volume >=$500 all 30: n=18 mean +41.2bp, t=2.11; volume >=$5,000 all:
     n=7 mean +34.0bp, t=1.61 (not statistically strong).
5. **Crypto-only / legal subset:** Restricting to HL main-dex crypto (excluding
   HIP-3 `xyz:/io:/para:`) leaves only **4** exact first-hour events (CASHCAT, PONS,
   INJ, ALGO), all 4 directionally positive (mean +51.2bp), `|b0|>=25` n=3 (PONS,
   INJ, ALGO, mean +52.3bp), but only **PONS** had first-hour Lighter volume >=$5k
   (~$19.8k); INJ ~$160 and ALGO ~$134 are not $100-executable. Thus the legally
   default crypto-only liquid sample is **n=1 in 7 months**. The majority of the
   sample is HIP-3 tokenized-equity/pre-IPO markets (`xyz:/io:/para:`), requiring
   explicit NL legal/tax review before any live use; `xyz:ANT` is not crypto.
6. **Costs, fees, funding, and executability:**
   - Worker's live current $100 L2 book costs are real for sampled names but range
     roughly 2–100bp roundtrip; Lighter/hourly close basis is not an executable
     quote. Worker used 1h closes, not live book-walk fills; historical liquidity
     at listing is unmeasured.
   - HL fee assumption "~0.9bp/fill growth-mode" applies to HIP-3 `xyz:/io:/para:`
     entries with `growthMode=enabled`, `deployerFeeScale=1.0` (verified live).
     HL **main** perps (CASHCAT/PONS/INJ/ALGO) have standard perp fees (~4.5bp
     taker/fill base, not 0.9bp); worker's blanket 1.8bp roundtrip understates
     main-dex cost.
   - Worker did not include funding in the headline. Fresh hourly funding pulls
     show material, mixed 24h funding: e.g. SKHY -3.4bp, UNITREE +0.8bp, PONS
     -6.1bp, MRNA **-23.0bp**, NET **+99.3bp**, SHEIN **-58.5bp**, plus some new
     listing hourly rate spikes. Funding must be applied both venues.
   - Using current live $100 L2 costs + actual 24h funding + conservative fees as a
     rough proxy, corrected `|b0|>=25` n=19 net mean ~+42bp median ~+44bp (68% win),
     and liquid n=5 net mean ~+32bp (SKHY +99, UNITREE +58, MRNA +19, PONS +60,
     ARM -75) — small sample and still not historical live-fill evidence.
   - Intra-hold widening is real and large: SOXS showed -838bp mark-to-market at h6
     before finishing +182bp; IREN -171bp at h22; INJ -69bp; unexpected leverage is
     dangerous. Funding and margin/isolation risk on both venues cannot be ignored.
7. **Frequency / scaling:** Corrected liquid (`|b0|>=25`, first-hour vol >=$5k)
   events are ~5 in 7 months (~0.7/month across all categories), not 1–2/month;
   crypto-main liquid is ~1 in 7 months. Worker's "5–10% APY at 1x / 10–20% at
   2x" is not supported as a general expectation; it also ignores two-venue
   collateral, bridge/withdraw routes, and legal constraints.

## Frozen paper spec
`LISTING_BASIS_SPEC.md` locks corrected coverage (full history from first trade,
include delayed launches, never truncate at `created_at+72h`; exclude parity
mismatches), deterministic HL venue selection, causal first-hour signal, live
simultaneous L2 book-walk $100/leg entries/exits at +24h, real fees/funding,
category reporting, and pre-live legal gates. No daemon/cron or live writer added.
