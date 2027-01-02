# Swarm first-batch lead review — 2027-01-01 (batch 20270101T231221Z)

Status: independent coordinator review completed 2027-01-02 ~00:00 UTC. Dispositions are
paper/monitor only; no orders, no funds moved, no new daemon. Hard Polymarket BUY halt
remains (`notes/entry_review_gate.json`). Raw worker artifacts stay gitignored under
`logs/swarm/20270101T231221Z/`; this folder holds the tracked review and frozen specs.

Inputs reviewed:
- `logs/swarm/20270101T231221Z/crypto-flow/report.md` (SOXL PROMISING_LEAD; model fallback deepseek-v4.1-flash)
- `logs/swarm/20270101T231221Z/onchain-yield/report.md` (bdUSD PROMISING_LEAD; deepseek-v4.1-flash)
- `logs/swarm/20270101T231221Z/event-markets/report.md` (HYPOTHESIS_WITH_PLAN; not queued)
- `logs/swarm/20270101T231221Z/meta.json`, `logs/swarm/latest_lead.json`

Method: re-read public APIs/on-chain state, re-pull price data, recompute headline
metrics where feasible, and separate verified facts from worker-only claims. No worker
claim is promoted merely because its report passed the verdict parser.

## 1. crypto-flow — HIP-3 SOXL cross-deployer basis reversion

**Disposition:** VERIFIED LEAD for a frozen read-only forward paper test. Promoted to
`DEC-0286` and `SOXL_SPEC.md` (sha256 `98c3dec39a5d4fd7de813f24aa2731e7ee2ed6662c5c8e05bda37405b81f4da3`).
No live order, no order writer, no account change.

### Independently verified
- **Metadata** (`POST https://api.hyperliquid.xyz/info`, `type=meta`, `dex=xyz` and `dex=io`):
  `xyz:SOXL`: growthMode `enabled`, deployerFeeScale `1.0`, maxLeverage 10,
  onlyIsolated true/marginMode noCross, lastFeeScaleChangeTime 2026-08-06.
  `io:SOXL`: growthMode `enabled`, deployerFeeScale `1.0`, maxLeverage 15,
  onlyIsolated true/marginMode noCross, lastFeeScaleChangeTime 2026-12-02 (past 30-day
  cooldown by 2027-01-01).
- **Fee formula:** official Hyperliquid fee docs reviewed state growth mode gives a
  >=90% fee cut with a 30-day cooldown and growth taker baseline in the
  ~0.0045–0.009%/fill range. With scale 1.0 and growth mode enabled, 0.9 bp/fill =
  3.6 bp roundtrip for four fills. If growth mode is disabled, ~9 bp/fill = 36 bp
  roundtrip (critical cliff).
- **Live L2 books** (23:57Z snapshots; `type=l2Book`): `xyz:SOXL` full spread ~0.31 bp;
  `io:SOXL` full spread ~3.07–3.37 bp; top-10 depth ample for $50–300/leg. Worker
  23:35Z snapshot measured ~2.8 bp roundtrip book cost; forward spec uses actual
  book-walk fills rather than a fixed assumption.
- **Fresh 5m replay** (new public pull 2026-12-15 14:35Z–2027-01-01 23:50Z, 5,008 common
  bars, 6.4 bp assumed cost): reproduced direction but weaker than the worker headline:
  - monitor20 (5m monitor exit): n=17, gross +23.2 bp, net +16.8 bp, WR 65%, sum +286 bp,
    halves +217.6/+68.4 bp;
  - grid15 exit: n=16, net +28.0 bp; fixed-15m: n=17, net +35.0 bp;
  - threshold 25 bp: n=11, net +32.3 bp.
- **Live state:** mid basis ~+9–11 bp at check, below the 20 bp trigger.

### Worker-only / not independently re-verified
- 16-pair screen rankings beyond SOXL (EWY/IREN/AAOI/CRCL/AMD/ANDURIL), orientation split
  (short-io/long-xyz vs reverse), fundingHistory spread stats, and the exact worker
  summary numbers are retained as worker artifacts and not relied on as proof.
- Only 12 RTH sessions in the historical sample; Dec 29–31 was flat/negative and profit
  is front-loaded. Threshold/exit variants were explored in-sample. Treat as `medium-low`
  confidence reference, not a validated strategy.

### Risks and gates
Growth-mode fee cliff; thin `io` book widening; basis widening tail (worst sampled trade
-44.2 bp net); sample decay/regime shift; deployer/oracle/isolated-margin venue risk; no
vetted Hyperliquid writer. Forward spec requires live metadata checks before each signal,
actual L2 book-walk fills, >=20 signals over >=4 weeks, mean net >=+10 bp, session-cluster
CI90 >0, both halves positive, and no fee-regime break.

## 2. onchain-yield — IPOR Fusion bdUSD loop

**Disposition:** VERIFIED LEAD for 30-day paper/monitor only. Promoted to `DEC-0287` and
`BDUSD_SPEC.md` (sha256 `8cd6b661c159c5258f913f8c4b6b04bf8e801c03000453f8e7d3ccfa763e5284`).
No treasury move; any live deployment needs explicit Philipp approval and prerequisite
checks.

### Independently verified
- **On-chain state** (Ethereum public RPC `eth_call`, blocks 26760809, 26760820 and
  26760827, 2027-01-01 ~23:47–23:57Z):
  bdUSD `0xF8F226dA66244F89e70C5B5D1a5C5b0d505Eb1d8`:
  totalAssets `957,862.296086` USDC; totalSupply `817,780.18766748` shares; share price
  `1.17129555`; underlying asset USDC `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`.
  maxDeposit(0) at block 26760809: `4,218,792.558213` USDC.
- **Contract form:** runtime bytecode is a 45-byte EIP-1167 clone whose implementation
  `0x967fe60231ea5133f2c6516a3a14ae341c115286` has 23,888 bytes of code; EIP-1967
  implementation/beacon slots are zero. This is a clone; it is not an EIP-1967 proxy.
- **Return check:** launch price 1.0000 on 2026-04-02 to 1.17129555 on 2027-01-01 =
  +17.13% over 274 days = **23.44% CAGR**.
- **DeFiLlama pool chart** (`https://yields.llama.fi/chart/944111ae-680a-43d0-802a-38ddf362f5ac`,
  273 points): last TVL `957,655`, current APY `26.90%`, 7d mean `13.674%`,
  30d mean `25.008%`, 90d mean `20.867%`, lifetime mean `18.039%`; no `pricePerShare`
  field. Lumpy daily APY (7.6% Dec 24 to 64.6% Dec 18).
- **Docs/mechanism** (worker-cited BTCD docs reviewed): IPOR Fusion USD Vault since Apr
  2026; USDC -> sBTCD -> Morpho sBTCD/wBTC loop (~2x) with 50% LTV target, 77%
  liquidation, ~0.5%/yr management fee, 0.2% exit/request fee, 24h request window/
  operator release; public contract functions. BTCD risk docs flag fast-BTC-rally
  liquidation, protocol/oracle/USDC/bridge risks. Audit scope cited covers token/RFQ/
  staking contracts, not automatically the current vault/engine/strategy dependencies.

### Worker-only / not independently verified
- Independent Trading Strategy Dec 2026 metrics (1M 14.5%, lifetime CAGR 21.5%, Sharpe
  0.92, max DD -10.0% Aug 2026), detailed drawdown cause, sBTCD reserve composition/
  custody and current instant-exit liquidity.
- Harvest 40 Acres USDC benchmark `0xC777031D50F632083Be7080e51E390709062263E` was
  worker-reported 100% lent / $0 withdrawable and was not independently confirmed;
  it is unsuitable as the sole pass/fail benchmark until verified. Worker-cited extra
  contract addresses (sBTCD/wsBTCD/VaultMinting) are not relied on for the frozen spec.
- Adjacent ideas in the worker report (Cassa USD Yen Carry, Ensuro Senior/aHYPER) were
  not reviewed for this disposition; Ensuro was worker-flagged as KYC-blocked.

### Risks and gates
2x BTCD reserve loss / Morpho liquidation in a fast BTC rally; rate compression (7d 13.7%
vs 30d 25.0%); multi-protocol contract stack and limited audit coverage; exit/fee drag;
NL frontend/terms and gas/bridge costs. Frozen spec requires 30d share-price CAGR >=18%,
modeled net >=15% over intended >=6-month hold at planned size, max drawdown <=4%,
<=24h exit at <=0.2%, and no LTV>65%/rate<8% 2-week/accounting/audit trigger; live move
also requires Philipp approval, withdraw aUSDC first, and independent reserve/audit/
liquidity/route checks.

## 3. event-markets — news-lag maker/NO-basket (HYPOTHESIS_WITH_PLAN)

Not part of the queued lead review and not promoted. The report's structural scans
(962 negRisk groups, 503 date-ladder families) and live Brazil appointment example are
useful context, but it contains no verified net-positive executable edge (taker NO
basket was not clearly +EV) and any Polymarket execution is blocked by the hard BUY halt
and current no-scan policy. No spec or decision record created; kept in the lane's prior
reports/digest for future weekly review.

## Queue and next actions
- `notes/research_queue.json` updated with targeted follow-up seeds: SOXL/EWY forward
  microstructure + orientation/correlation verification; bdUSD drawdown/audit/exit/
  benchmark verification. Five lanes and model/usage config preserved.
- Frozen specs both require future implementation/logging; no local daemon or new cron
  was added. SOXL logger needs a minimal-runtime decision before collection starts.
- bdUSD 30-day monitor baseline is frozen at 2027-01-01T23:57Z; review due 2027-01-31.
- Hard halt unchanged; no account, order, or treasury changes in this review.
