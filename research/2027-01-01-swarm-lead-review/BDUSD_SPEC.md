# IPOR Fusion bdUSD — frozen 30-day paper/monitor spec v1 (2027-01-01)

Status: PAPER / MONITOR ONLY. No bridge, swap, deposit, withdrawal, or other treasury
move without explicit Philipp approval. Hard Polymarket BUY halt remains
(`notes/entry_review_gate.json`). Any live move must first withdraw aUSDC from Aave
Polygon per AGENTS.md, re-check gas/route, NL access, audits and exit liquidity. Any
change to this file breaks `BDUSD_SPEC.sha256` and voids the forward record.

## Asset and baseline
- Asset: Ethereum mainnet bdUSD (IPOR Fusion USD Vault)
  `0xF8F226dA66244F89e70C5B5D1a5C5b0d505Eb1d8`; underlying USDC
  `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`.
- Frozen baseline 2027-01-01T23:57Z, Ethereum block `26760827`:
  totalAssets `957,862.296086` USDC; totalSupply `817,780.18766748` shares (8 decimals);
  share price `1.1712955517`; EIP-1167 clone implementation
  `0x967fe60231ea5133f2c6516a3a14ae341c115286` (23,888 bytes); EIP-1967 impl/beacon slots 0.
- Open deposit headroom last verified block `26760809`: maxDeposit(0)
  `4,218,792.558213` USDC (re-check live before any approval).
- Observation window: 30 calendar days from baseline to 2027-01-31T23:57Z. If logging
  starts later, use the first 30 full days and freeze the first logged baseline.
- Benchmark: primary observable comparator is live Aave V3 native USDC supply APY.
  Worker-cited Harvest 40 Acres USDC Base `0xC777031D50F632083Be7080e51E390709062263E`
  was reported 100% lent / $0 withdrawable and is unverified; use only if independent
  liquidity check confirms normal withdrawals. It is not the pass/fail gate.

## Frozen monitoring rule
- At baseline and at least every 24h (+/-2h), read directly from Ethereum (read-only
  `eth_call`/RPC or verified data source), store raw under gitignored `logs/paper/bdusd/`:
  - totalAssets, totalSupply, derived share price, USDC asset;
  - maxDeposit(0), maxWithdraw(0)/redeem quote or instant-exit liquidity;
  - DeFiLlama pool chart (`944111ae-680a-43d0-802a-38ddf362f5ac`): APY, TVL, timestamp;
  - Morpho sBTCD/wBTC loop LTV and liquidation threshold if publicly readable;
  - live benchmark APY and exit route status/fees (instant sUSDS path vs 24h request/claim).
- No positions are opened; this is a paper/monitor record only.

## Pass bar (all required before asking for a live pilot)
- Realized 30-day share-price compounded annualized return (net of fees embedded in
  share price; before one-time onboarding/exit costs) `>= 18.0%`.
- Modeled net annualized return over an intended >=6-month hold at the planned pilot
  size (initially $50–70, or the operator-approved size) using actual quoted onboarding
  bridge/gas and the 0.5% p.a. management (if not embedded) + 0.2% exit/request fee
  `>= 15.0%`.
- Maximum drawdown from daily high-water mark over the window `<= 4%` (any breach fails
  and stands down the test).
- Exit/withdrawal route independently verified feasible within `<=24h` at all-in fee
  `<=0.2%` (instant path or request/claim) at start and end of window.
- No hard-fail trigger: share-price/accounting anomaly, paused deposits/withdrawals,
  Morpho LTV `>65%`, trailing net APY `<8%` for 2 weeks, audit/strategy red flag, or
  USDC depeg/bridge incident.
- Live prerequisites (not implied by passing paper): explicit Philipp approval,
  independent review of BTCD reserve/custody and audit scope covering current vault/
  engine/strategy dependencies (public audits cited cover token/RFQ/staking scope only),
  NL access/frontend terms check, exact gas/bridge quote, and withdraw aUSDC before use.

## Boundary and risks
- 2x sBTCD/wBTC Morpho loop: ~50% LTV target vs ~77% liquidation; fast BTC rally
  liquidation risk; 1% reserve loss ~2% bdUSD loss; historical -10% drawdown cited.
- Rate compression already visible: 7d mean 13.67% vs 30d 25.01%, lifetime 18.04%.
- Audit scope is limited; contract stack spans IPOR Fusion, Morpho, BTCD, wBTC, USDC.
- Review triggers: 2027-01-31 close, any drawdown >4%, LTV >65%, rate <8% for 2 weeks,
  custody/audit incident, or operator request. Review report: `REPORT.md`.
