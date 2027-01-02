# Current backlog — 2027-01-01 pilot mode

- **Halt:** keep the entry halt until Philipp explicitly lifts it
  (`notes/entry_review_gate.json`); no new Polymarket BUYs. Exit/redemption
  management only.
- **Active paper test:** Upbit KRW listing pump-fade logger on VPS
  `polyclaude-paper-nl`. Pass bar: n≥20 clean primary trades, mean ≥ +3%/trade,
  CI90 low > 0, CAGR > HLP + 500 bps, MaxDD > −15%, then Philipp's decision.
- **Passive loggers:** HL negfund, HL unlock, structural yield (verdict
  2027-03-27). Leave on VPS; no local daemons.
- **VPS access (fixed/verified 2027-01-02 15:57 UTC):** `paper-vps` SSH works
  again. Upbit KRW paper status pull healthy: spec hash match, seeded
  2026-12-27T13:30:19Z, 310 KRW markets, 587 polls, 0 errors, last poll
  15:45:01Z; 2 new listings rejected (KRW-ICNT, KRW-USDGO; no active HL perp);
  0 eligible trades/pending/open/closed, ref_1000 $1000 / shadow_120 $120,
  0 drawdown. Pass bar unchanged n>=20 clean.
- **Treasury (done 2027-01-01):** **76.90 aUSDC** in Aave V3 Polygon native USDC
  (~1.889% live APY) after unwrapping 47.99 pUSD and swapping 76.99 USDC.e to
  native USDC; **~5.00 USDC.e** float + ~0.08 USDC remain liquid. pUSD 0. HL
  untouched; HLP not used (no vetted deposit/withdraw writer; complexity not
  worth the extra yield at this size). Review weekly; withdraw before approved
  use; no further moves without Philipp approval.
- **Go/no-go:** 2027-04-25 post-mortem. If no paper strategy passes, stop
  active trading and hold passive yield.
- **Research swarm (active 2027-01-01):** continuous optimistic research workers,
  2 per batch every 3h (first batch ran 3 to test box capacity), lanes in
  `notes/research_queue.json`; reports under `logs/swarm/`; main session only
  reviews `PROMISING_LEAD` reports and promotes verified leads to frozen paper
  specs. Workers have no wallet/trading access.
- **First-batch lead review (done 2027-01-02 ~00:00 UTC):**
  `research/2027-01-01-swarm-lead-review/REPORT.md`; both PROMISING_LEADs
  independently checked and frozen as DEC-0286/DEC-0287, no live orders/funds.
  - **SOXL (`SOXL_SPEC.md`, sha256 frozen):** read-only forward paper spec for
    `xyz:SOXL` vs `io:SOXL` (RTH 15m signals, live L2 book-walk fills, primary
    20bp/15m-grid exit, total growth-mode fees ~3.6bp roundtrip). Pass:
    n>=20 over >=4 weeks, mean net >=+10bp, session-bootstrap CI90>0, both
    halves positive, growthMode/deployerFeeScale intact. Logger not yet built/
    scheduled; needs minimal-runtime decision; no vetted HL writer exists.
  - **bdUSD (`BDUSD_SPEC.md`, sha256 frozen):** 30-day paper/monitor only from
    baseline 1.17129555 at 2027-01-01T23:57Z (block 26760827) to 2027-01-31;
    pass gross CAGR>=18%, modeled net>=15% over intended >=6-month hold at
    pilot size, max DD<=4%, <=24h exit at <=0.2%, no LTV>65%/rate<8% 2wk/
    audit/accounting trigger. Any live treasury move still requires explicit
    Philipp approval, aUSDC withdrawal first, and audit/exit/route checks.
  - **event-markets:** HYPOTHESIS_WITH_PLAN not promoted; no spec/decision.
  - **Queue follow-ups:** SOXL/EWY live microstructure + orientation/correlation;
    bdUSD drawdown/audit/exit/benchmark verification seeded in
    `notes/research_queue.json`; five lanes/config preserved.
- **Second-batch lead review (done 2027-01-02 ~00:32 UTC):**
  `research/2027-01-02-hip4-cross-venue-review/REPORT.md`; HIP-4 cross-deployer
  binary basis verified live but not rule-identical/riskless (`fox` trade-VWAP
  vs `out` perp mark), frozen `HIP4_SPEC.md` + DEC-0288; no orders/funds.
  Live 00:27Z top: HYPE71 net +287bp, BTC47000 +140bp; 8/8 monitor snapshots
  below 1. Pass: >=10 clean unique signals over >=14d (fail at 21d), mean net
  >=+50bp after conservative 0.14% winning-side settlement fee and realized
  settledOutcome, both halves positive, median top depth >=$30, net-negative
  mismatch impact <=0.5% of deployed cost, <=1 mismatch in first 10.
  `fox` deployerFeeScale absent 38/39 (global feeScale 1.0; verify pre-live);
  no HL writer, logger unscheduled. Open-wildcard follow-up seed added;
  asymmetric FloatProof HYPOTHESIS not promoted.

- **Third-batch lead review (done 2027-01-02 ~06:43 UTC):**
  `research/2027-01-02-bal-winddown-review/REPORT.md`; BIP-928 BAL
  wind-down verified: Snapshot approved (yes50 12.18M wins), end-May 2027
  round-one burn/claim, spec due Feb 2027, claim contract audited before round
  one. 80BAL-20WETH pool active/non-paused 1% fee, reserves ~$3.97M; 0.2 ETH ->
  2636.33 BAL effective $0.11564/BAL vs conservative live NAV $0.13317/BAL
  (upside $0.15799) on 63.07M redeemable BAL; 13.16% discount, +15.16% gross
  over 149d (~37.1% ann), 68% stable backing. Frozen `BAL_SPEC.md` + DEC-0289;
  paper/monitor weekly, live gate requires Philipp approval + audited claim/
  spec + >=10% discount and -30% crypto stress test; no swap/funds. Asymmetric
  follow-up seed added; event-markets EIA HYPOTHESIS not promoted.

- **Fourth-batch lead review (done 2027-01-02 ~09:58 UTC):**
  `research/2027-01-02-liquidation-hip4-review/REPORT.md`; Lighter
  liquidation-cascade overshoot fade independently reproduced from re-fetched
  197,028 HL legs: n=127, mean +9.28bp, median +7.51bp, CI90 [+2.65,+15.97],
  worst -189.7bp; caveats tail-heavy (ex-top-5 +1.96bp), one-slot +3.32bp,
  forced-buy/BTC-adjusted weak, candle-open proxy. Froze corrected read-only
  `LIQFADE_SPEC.md` + DEC-0290 (`$100`/signal max 3, live L2 VWAP, fixed 5m
  exit, >=28d/100 signals, mean >=+5bp, CI90>0, both halves+, median+,
  ex-best-5>=0, +2bp stress>=+3bp); stale worker 30m/1% stop paper_spec
  replaced; no orders/writer/logger. HIP-4 audit: 58/58 exact pairs matched
  `settledOutcome` (0/116 missing/mismatch; cluster 4 daily+2 intraday), 11/11
  near-key matched; 16 active exact BTC/HYPE pairs (strict seconds corrects
  prior 17); off-peak scan 0 crossings min 1.00277; existing `HIP4_SPEC.md`
  unchanged + DEC-0291; follow-up event-window scanner + 10+ expiry parity;
  no orders/writer/logger.
- **Forward read-only paper loggers (live 2027-01-02 13:14 UTC):**
  implemented and supervised `scripts/liqfade_paper.py` and
  `scripts/hip4_basis_paper.py` (no orders/wallet/signing/treasury; hard halt
  unchanged). Specs frozen unchanged:
  `research/2027-01-02-liquidation-hip4-review/LIQFADE_SPEC.md` and
  `research/2027-01-02-hip4-cross-venue-review/HIP4_SPEC.md`; logs gitignored
  under `logs/paper/liqfade/` and `logs/paper/hip4_basis/`; DEC-0293.
  - LIQFADE polls HL liquidations + Lighter public books/candles/funding
    (~2s loop); first run feed initialized, 0 native burst signals/positions.
  - HIP4 polls 16 exact BTC/HYPE fox/out 60s USDC pairs every ~3.7s (mirrored
    YES books + direct NO side1 confirmation; 3.7s respects HL 1200 weight/min);
    first scan 13:14:02Z entered 3 paper positions: BTC 47500/48000/48500
    fox-YES/out-NO, 35/30/35 shares at 0.9956/0.99524/0.999, total cost
    $99.6682; ~13:16Z a 4th BTC 47000 reverse orientation 35 shares at 0.98886
    ($34.61) brought open paper cost to $134.28 (<$150 cap), hold to 21:00Z
    settlement. All 4 flagged `fee_metadata_clean=false` (fox deployerFeeScale
    missing) while still conservatively deducting 0.14%.
  - Forward gates: LIQFADE >=28d/>=100 clean, mean >=+5bp, CI90>0, both halves+,
    median+, ex-best5>=0, +2bp stress>=+3bp; HIP4 >=14d/>=10 clean unique
    (21d fail), mean >=+50bp after settlement fee/realized mismatch, both halves+,
    median top depth>=$30, mismatch net-negative<=0.5% deployed, pause >1
    mismatch in first 10. No live trading implied.
- **Fifth-batch lead review (done 2027-01-02 ~12:37 UTC):**
  `research/2027-01-02-outcome-rewards-review/REPORT.md`; Outcome Season-2
  HIP-4 maker rewards **NOT PROMOTED** (DEC-0292), no spec/orders. Program/API
  real (Season 2 since Dec 28, up to $2M, daily USDC; 42 markets/140 outcomes;
  quote pool median $10; 34 finalized epochs $1,236; Q935 top wallet $17.79),
  but legally blocked from NL (Outcome docs exclude EU jurisdictions where
  prediction markets not permitted; Ksa treats them as illegal gambling; Wok
  user risk) and worker math/claims fail: cap formula halves balanced depth
  ($100 total => $1.75/day max = 1.75%/day, not $3.50; corrected median
  ~$1.46/day, top-3 $5.25/day on $300 vs worker $1.95/$10.50), ±0.4c scores
  ~0.20x on 35/42 1c-band markets, fees ~0.14% settlement not zero, fills/
  adverse selection unmeasured. Event-markets seed updated not to revisit;
  onchain-yield UNKNOWN not queued.
- **Sixth-batch lead review (done 2027-01-02 ~18:40 UTC):**
  `research/2027-01-02-lighter-listing-basis-review/REPORT.md`; Lighter
  listing-day perp basis vs HL **partially verified / corrected**, read-only
  paper spec only (`LISTING_BASIS_SPEC.md` sha256 `ccfcf0d7...`; DEC-0294).
  Fresh 256 Lighter perps / 68 since June / 43 HL matches / 42 parity valid.
  Worker 20-event headline reproduces (b0 +43.68bp; fade |b0|>=25 n=14
  +80.05bp 92.9% win) but its `created_at+72h` hourly window dropped 10
  delayed-launch listings incl liquid **ARM -64.3bp**. Corrected 30 events:
  b0 +54.8bp, fade all +35.4bp; |b0|>=25 n=19 mean +52.31bp t=3.11 but
  second half +14.2bp (t=0.61); liquid vol>=$5k n=5 mean +48.9bp (incl ARM);
  true HL main-dex crypto only 4 events (only PONS liquid); worker
  mislabeled xyz:ANT as crypto. Funding material (MRNA -23bp/NET +99bp),
  live L2 costs ~2-100bp, growth-mode 0.9bp/fill fee only HIP-3
  enabled/scale1 vs main ~4.5bp/fill; proxy net |b0|>=25 n=19 +42.2bp 68%
  win, liquid n=5 +32.4bp; intrahold MTM tails huge (SOXS -838bp, IREN
  -171bp). Pass >=180d/8 clean, mean>=+20bp net after live L2 walk/fees/
  funding, cluster CI90>0, halves+/median+, depth/gaps, 365d fail-to-test;
  crypto-main separate + NL legal/tax gate (HIP-3 default excluded). No
  logger/writer/orders/cron; crypto-flow follow-up seed added.
- **Process:** minimal pilot mode since 2027-01-01 — one listener daemon, one
  weekly Sunday 15:00 UTC check, research swarm runs independently on cron.
