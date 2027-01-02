# Balancer BAL wind-down redemption (BIP-928) — frozen paper/monitor spec v1 (2027-01-02)

Status: PAPER / MONITOR ONLY. No token purchase, swap, bridge, deposit, or treasury move.
Any live deployment requires explicit Philipp approval and all gates below. Hard
Polymarket BUY halt remains (`notes/entry_review_gate.json`). Any change to this file
breaks `BAL_SPEC.sha256` and voids the forward record.

## Event and instrument
- BAL ERC-20 on Ethereum mainnet: `0xba100000625a3754423978a60c9317c58a424e3D`.
- BIP-928 (`Orderly Winddown of Balancer and Distribution of the Treasury`) approved
  in Snapshot (closed; yes options 50%/100% tetuBAL both count as yes; 50% option won).
  Round one opens at end-May 2027 (target 2027-05-31); holders burn BAL and claim a
  pro-rata in-kind treasury distribution; claim window 6 months to end-November 2027;
  round two to redeemers within 2 months; final sweep 6 months later. Implementation
  specification due by February 2027; claim contract audited before round one.
- Entry venue: Balancer V2 80BAL-20WETH weighted pool
  `0x5c6ee304399dbdb9c8ef030ab642b10820db8f56` (poolId
  `0x5c6ee304399dbdb9c8ef030ab642b10820db8f56000200000000000000000014`),
  1% swap fee, Vault `0xBA12222222228d8Ba445958a75a0704d566BF2C8`. This legacy pool is
  not pausable and remained active at review (swap fee 1%, not paused, reserves
  27,723,120.19 BAL + 520.4087 WETH).
- Quote method: on-chain `getPoolTokens` + standard 80/20 weighted-pool out-given-in
  math including 1% fee. Reference size 0.2 ETH (~$300); also record 0.035 ETH (~$50)
  and 0.065 ETH (~$100) and actual intended size. Record spot/effective USD per BAL.
- Frozen baseline 2027-01-02 ~06:42 UTC: ETH $1524.32; pool reserves above; 0.2 ETH ->
  2636.33 BAL; effective entry $0.11564/BAL; conservative NAV $8,398,775 /
  63,069,516 redeemable BAL = $0.13317/BAL; upside NAV $9,964,619 = $0.15799/BAL;
  discount-to-conservative 13.16%; gross return to 2027-05-31 (149 days) +15.16%
  (~+37.1% annualized); upside gross +36.63%. Stable bucket $5.742M ($0.09105/BAL,
  68%); crypto bucket $2.656M ($0.04212/BAL); break-even crypto drawdown -41.6%.

## Frozen monitor rule
- Re-measure weekly at each weekly check and event-driven on BIP-928 spec/audit/claim
  contract/Snapshot changes, treasury balances/moves, or +/-10% ETH/AAVE moves.
- Read and store raw under gitignored `logs/paper/bal_winddown/`:
  - BAL totalSupply; pool `getPoolTokens`, `getSwapFeePercentage`, pool `getPausedState`,
    Vault `getPausedState`; quote outputs for reference and intended size; BAL/ETH
    prices (CoinGecko/DefiLlama/GeckoTerminal cross-check).
  - Treasury Safe `0x0EFcCBb9E2C09Ea29551879bd9Da32362b32fc89` non-BAL balances via
    direct RPC (`balanceOf`/`convertToAssets`) plus DefiLlama treasury endpoint
    `https://api.llama.fi/treasury/balancer` for vault/buffer/other-chain checks.
  - Claim/spec/audit status from Balancer forum and Snapshot; distribution token list,
    snapshot block, claim contract address/audit when published.
- NAV methodology (frozen):
  - `conservative = Treasury Safe non-BAL distributable assets + MerkleRedeem LDO +
    BizDev non-BAL + Onchain Ltd non-BAL`. Exclude BAL and the BAL leg of BPT. Use
    direct on-chain converted values where available; record any DefiLlama-only line.
  - `upside = conservative + DAO multisig 0x10A19e7eE7d7F8a52822f6817de8ea18204F2e4f
    non-BAL + OP Mainnet wallets + OpCo residual (<= $400k conservative) + Aura claim
    (available May 2027)`. Do not count unverified or non-DAO assets.
  - `denominator = approved BIP-928 redeemable supply = totalSupply - all DAO/entity-
    held BAL - Tetu permalock BAL + 50% tetuBAL payment`; baseline 63,069,516 BAL
    (gist 63,068,820.84 + live supply delta 694.78). Recompute only on verified
    supply/DAO balance changes or final audited snapshot; never silently change method.
- Log NAV conservative/upside per BAL, discount/gross return to 2027-05-31 and
  annualized, stable/crypto bucket values and crypto break-even drawdown, pool
  reserves/pause state/quote, and timeline/spec/audit status.

## Live gates (all required before any real BAL purchase; paper/monitor implies none)
1. Explicit Philipp approval of any treasury/crypto-sleeve use, size and route;
   withdraw aUSDC before approved use per AGENTS; mainnet ETH/gas/bridge route tested.
2. BIP-928 implementation specification (due by February 2027) reviewed; claim
   contract addresses/ABI/audit reviewed before round one; permissionless burn/claim
   path, snapshot eligibility, tax treatment and token list confirmed; no pending
   adverse allocation vote or unresolved material dispute.
3. Live swap simulation succeeds from the intended wallet/route; pool active and
   non-paused; 1% fee plus <0.5% additional price impact at intended size; $50-300 cap;
   exit/sell path remains.
4. Margin-of-safety gate at entry: `conservative NAV/BAL >= 1.10 * effective quote`
   (>=10% discount) AND `conservative NAV after a -30% instantaneous crypto-bucket
   haircut >= effective quote`. Baseline passes both (0.13317 vs 0.11564; -30%
   crypto -> ~0.1205 > 0.11564); re-check at live time.
5. NL legal/tax review for self-custody token redemption in kind; operator sign-off;
   no leverage, no margin, no strategy funds beyond approved amount.
- Paper tracking verdict: continue monitoring while discount >=10% and no red flag;
  live request only after gates 1-5. Stop/exit review if conservative NAV falls below
  entry quote after method-consistent update, pool becomes unusable, BIP-928 is
  reversed/materially changed, claim contract/audit fails, or treasury loses >10%.

## Timeline and risks
- Review triggers: February 2027 spec; weekly checks; 2027-05-31 round one open;
  November 2027 claim close; round two; final sweep. Independent review: `REPORT.md`.
- Main risks: 32% crypto bucket drawdown (stkAAVE/ETH linked) before snapshot; current
  NAV indicative not final/audited; in-kind ~6-token distribution and liquidity;
  claim contract/spec delay or audit issue; wrapper/eligibility; governance reversal;
  gas/bridge/tax; opportunity cost and 149-day lockup. 50% tetuBAL Snapshot choice
  already assumed; any allocation change returns to vote.
