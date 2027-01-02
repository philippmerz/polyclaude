# Balancer BAL wind-down redemption (BIP-928) — coordinator review (20270102T062001Z)

Status: independent review completed 2027-01-02 ~06:43 UTC. Paper/monitor only; no
token purchase, swap, bridge, treasury move, or new daemon. Hard Polymarket BUY halt
remains (`notes/entry_review_gate.json`). Worker artifacts remain gitignored under
`logs/swarm/20270102T062001Z/asymmetric/`.

Inputs:
- `logs/swarm/20270102T062001Z/asymmetric/report.md` (PROMISING_LEAD; deepseek-v4.1-flash)
- Worker artifacts: `nav_analysis.py`, `nav_results.json`, `bip928_thread.json`,
  `bip928_gist.txt`, `gist_meta.json`, `gist_sweep.md`, `dl_treasury_balancer.json`,
  `forum_*.json`, `onchain_safe_balances.json`, `cg_*.json`, `gt_bal_pools.json`.
- `logs/swarm/20270102T062001Z/event-markets/report.md` (HYPOTHESIS_WITH_PLAN; not queued).

Method: independent public forum/Snapshot/API/RPC pulls, live on-chain pool state and
weighted-pool quote reconstruction, live DefiLlama/CoinGecko/GeckoTerminal checks, and
separation of verified facts from worker-only or forward estimates.

## Disposition
**VERIFIED LEAD for a frozen paper/monitor spec only.** The live discount is real:
BAL trades around $0.1156 while the currently measurable non-BAL treasury backing is
around $0.133/BAL conservative (and up to ~$0.158/BAL including likely-consolidated
extras). Approval of BIP-928, the May 2027 timeline, and the non-pausable 80/20 pool
are independently confirmed. This is a long-dated event/claim trade (149 days) with
material crypto-price, claim-contract/audit and execution risk, not a cash-equivalent
or completed merger arbitrage. Promoted to `DEC-0289` and `BAL_SPEC.md` (sha256
`0c8cb07f2bbbbb85ee8ac326ba8b2e9426748e6909592b5d602981fbae5d5029`). No trade.

## Independently verified
- **Governance and timeline:** Snapshot GraphQL for `s:balancer.eth` proposal
  `0xeae4f8bab6f2fbfe22cfeae51ec336ef238c82e6e0017ee511ee67995235d53d` returned title
  "[BIP-928] Orderly Winddown of Balancer and Distribution of the Treasury", state
  `closed`, choices `Yes, with tetuBAL at 50%` / `Yes, with tetuBAL at 100%` / `No` /
  `Abstain`, scores 12,179,932.47 / 4,906,659.17 / 139,572.53 / 0 (42 votes, quorum
  5M). Both Yes choices count; 50% option wins. Forum topic 7107 (20 posts) confirms:
  round one opens end-May 2027; 6-month claim window; round two to redeemers within
  2 months; final sweep 6 months later; implementation specification (claim contract,
  snapshots, distributions) due February 2027; claim contract audited before round
  one; pools that cannot be paused keep working; funds in other DAO wallets
  consolidated into Treasury Safe; pro-rata over redeemable supply per approved
  formula; in-kind distribution. KPK retrospective confirms BIP-928 approved
  29 Sep 2026 and redemption in May 2027. BIP-936 (paused/pausable pools specs) and
  override snapshot 0x47126e7b... were also confirmed closed/approved in Snapshot.
- **Pool and live executable quote:** direct Ethereum RPC at block 26762822:
  pool `0x5c6ee304399dbdb9c8ef030ab642b10820db8f56`, poolId
  `0x5c6ee304399dbdb9c8ef030ab642b10820db8f56000200000000000000000014`, swapFee 1%,
  pool paused false, Vault paused false, total BPT supply 5,939,378.26, reserves
  27,723,120.19396249 BAL + 520.40867832906 WETH (about $3.97M at live prices).
  Standard 80/20 weighted-pool out-given-in formula with 1% fee gives 0.05/0.10/0.20/
  0.40 ETH -> 659.20 / 1318.32 / 2636.33 / 5271.40 BAL, reproducing the worker's
  0.2 ETH -> 2636.33 BAL quote exactly. At ETH $1524.32, effective entry is
  $0.11564/BAL; marginal spot ~$0.1146; pool 24h volume ~$22k per GeckoTerminal and
  BAL market price ~$0.1156 on CoinGecko. The legacy 80/20 pool is non-pausable and
  remains swap-enabled per BIP-928; $50-300 has negligible additional impact vs 1% fee.
- **Treasury backing / NAV:** live DefiLlama treasury endpoint
  (`/treasury/balancer`, latest timestamp 1798870691) reports Ethereum chain TVL
  $9,216,834 and OP Mainnet $120,476, Arbitrum $29,142; live CoinGecko/DefiLlama
  prices at review: ETH ~$1524-25, AAVE ~$90.8-90.9, LDO ~$0.2048-0.2054, POL ~$0.0520.
  Direct Ethereum RPC checks at Treasury Safe `0x0EFc...` confirmed sUSDS
  1,992,924.100673 shares (convertToAssets 1.121887 -> ~$2,235,836), stkAAVE
  19,549.399271, weETH 448.77709, wstETH 22.283012, WETH 0.850743, USDC 2,512.00;
  BAL totalSupply 72,374,577.9099 (vs gist 72,373,883.13, +694.78). Independent
  recomputation using live DefiLlama treasury values and verified balances gave:
  Treasury Safe non-BAL components ~$8,191,589; MerkleRedeem LDO ~$71,790; BizDev
  ~$69,248; Onchain Ltd ~$66,148; conservative base ~$8,398,775; denominator
  63,069,516 BAL -> **$0.13317/BAL conservative**. Adding likely-consolidated extras
  (DAO multisig ~$1,023,699; OP Mainnet $120,476; conservative OpCo residual
  $400,000; Aura claim $21,669) gives ~$9,964,619 -> **$0.15799/BAL upside**.
- **Live economics:** at $0.11564 entry vs $0.13317 conservative NAV, discount is
  **13.16%**, gross return to 2027-05-31 (149 days) **+15.16%** (~+37.1% annualized);
  upside gross **+36.63%**. Stable bucket ~$5.742M = $0.09105/BAL (68% of conservative
  NAV); crypto bucket ~$2.656M = $0.04212/BAL (32%). Break-even crypto drawdown before
  NAV reaches entry is about -41.6%. Worker's numbers ($0.13330 / $0.15815 / 13.08% /
  +15.05%) reproduce within price-move noise.

## Worker-only / not independently verified
- Full multi-chain DAO-held BAL sweep and denominator line-by-line (Gnosis/Arbitrum/
  Base/OP/Avalanche/Polygon plus tetuBAL 50% payment 1,395,593.07 BAL and Aura lock
  math) are taken from the proposer's Sept-18 gist and only partially spot-checked;
  final denominator and NAV will be re-measured and audited at the round-one snapshot.
- Smaller/less certain buckets (MerkleRedeem LDO under review, BizDev/Onchain Ltd
  balances, Innovation Fund/buffers/other-chain wallets) and the OpCo residual
  ($400k conservative assumption; live OpCo USDC was 579,250) are not fully audited
  here; conservative NAV is still lower than gist September NAV due to AAVE/ETH falls.
- Implementation spec and claim contract do not exist yet; claim eligibility, exact
  token consolidation, permissionless burn flow and audit remain forward gates. The
  worker's "60-day/149-day" timing is correct to end-May target; exact snapshot block/
  date not announced. No guarantee the May 2027 NAV stays at $0.133; crypto moves and
  final audited inventory can change it. Non-Ethereum/data-availability details in the
  worker's report and candlestick/social commentary are not relied on.

## Risks and gates
149-day lock-up; 32% crypto bucket (stkAAVE/ETH) can fall >40% before break-even;
current NAV is an unaudited live mark, not the final snapshot; in-kind claim in ~6
tokens with uncertain liquidity; claim contract/spec due Feb 2027 and audit before
round one; wrapper/eligibility and governance-change risk; gas/bridge/tax/legal. No
orders or treasury moves. Frozen spec requires weekly/event-driven monitoring,
conservative >=10% discount plus stress gate (conservative NAV after -30% crypto
haircut still >= entry quote), spec/audit/claim verification, legal/tax check, operator
approval, and withdraw-aUSDC-first before any live swap.

## Other batch result and next actions
- Event-markets report (EIA release windows vs on-chain WTI perp, 9 events, mean
  -0.0304% gross, 3/9 aligned) is HYPOTHESIS_WITH_PLAN; not queued/promoted.
- `notes/research_queue.json` updated with asymmetric-lane BAL/BIP-928 follow-up seed
  (monitor spec/claim audit/timeline) and new `lead_followups` batch entry.
- Frozen spec `BAL_SPEC.md` monitored read-only; no daemon/cron added. Weekly check
  2027-01-03 15:00 UTC reviews monitor; Feb 2027 spec/audit is next hard event.
