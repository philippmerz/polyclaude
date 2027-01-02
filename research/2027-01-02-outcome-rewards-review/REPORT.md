# Outcome Season-2 HIP-4 maker rewards — coordinator review (20270102T122001Z)

Status: independent review completed 2027-01-02 ~12:37 UTC. **NOT PROMOTED.**
No paper spec, order, wallet/approval, deposit, transfer, treasury move, or runtime
addition. Hard Polymarket BUY halt remains (`notes/entry_review_gate.json`). Worker
artifacts remain gitignored under `logs/swarm/20270102T122001Z/event-markets/`.

Inputs:
- `logs/swarm/20270102T122001Z/event-markets/report.md` (PROMISING_LEAD; glm-5.4)
- `logs/swarm/20270102T122001Z/meta.json`, `logs/swarm/latest_digest.md`, and worker
  scripts/data (`scan_rewards.py`, `analyze.py`, `current_incentives.json`,
  `scan_raw.json`, docs snapshots).
- Independent live pulls: Outlook docs `season-2-liquidity-rewards(.md)`, rewards API,
  `fees.md`, `risks.md`, `ai/facts.md`, `builder-codes.md`; Monarch
  `current-incentives`, `scores`, `payouts`; Hyperliquid `outcomeMeta`, `l2Book`;
  Hyperliquid Terms of Use; Ksa/Polymarket enforcement record and repo legal notes.

## Disposition
**REJECTED for this pilot — legal blocker for the Netherlands plus material
math/claim errors.** The Outcome/Monarch Season-2 program itself is real and the
live snapshots are largely authentic, but the thesis' 3.5%/day cap, target returns,
band-scoring plan and fee assumption do not hold, and using Outcome event markets from
NL is not a lawful route under project rules. No spec or decision promoting the lead
was created; **DEC-0292** records the rejection and queue/backlog are updated so swarm
workers do not repeat it.

## Independently verified / corrected
1. **Program and API are real.** `docs.outcome.xyz/season-2-liquidity-rewards.md`
   confirms Season 2 started 2026-12-28 00:00 UTC, up to $2,000,000 plus Season-1
   remainder ($3M total committed), daily USDC payouts to makers for resting quotes
   and maker fills; builder code `0xab5dbc057628bc18523c4cdfc0e1e2ebdbecb704` and
   one-time wallet builder approval; builder fee currently zero. Live
   `GET https://api.monarch.fast/marina/outcome-markets/payouts` returned
   `total_distributed_rewards_usdc = 1000969.643453` at 12:31Z, matching the report.
2. **Live snapshot reproduced.** At worker `as_of` 2027-01-02T12:20:52Z, 42 active
   `epoch` markets held 140 outcome pools; all active scoring params had 60/40
   quote/maker split, `min_in_band_notional_usd=50`, `midpoint 2%-98%`; 41 markets
   had `quote_cap_usd_per_1k_day=35` and one had 200. Outcome quote pools
   (`0.6 * reward_amount_usdc`) had median **$10.00**, p90 **$30.00**, max **$52.00**.
   A fresh independent pull at 12:31Z showed 41 markets/137 outcomes after the
   12:30 kickoffs, confirming the dynamic snapshot.
3. **Cap formula is overstated 2x.** Official docs define
   `balanced_depth_usd = (bid + ask)/2 * (1 + 2*balance)/3`, and
   `quote_cap = quote_cap_usd_per_1k_day * sum(balanced_depth_usd * time_weight) /
   86,400,000`. For balanced quotes of $25 each side ($50 total), balanced depth is
   **$25**, so cap is **$0.875/day**, not `$1.75`. At $100 total ($50/side), cap is
   **$1.75/day = 1.75% of total quoted capital**, not `$3.50/day = 3.5%`. Getting
   `$3.50/day` requires $200 total ($100/side). The report's "$50 (one outcome, $25
   per side, cap $1.75)" and "$100 = up to $3.50/day" are both off by 2x.
4. **Target estimates also used wrong elapsed time.** Worker `analyze.py` divided all
   live scores by elapsed time since 2027-01-01T12:30Z, but long-dated and later
   sports epochs start at different times (e.g. Q430/Q198/Q199/Q200 start
   2027-01-02T00:00Z). Reproducing the worker's assumptions gives their grid
   (42/140 cap-binding, median ~$1.91/day, top-3 sum $10.50/day). Using each
   outcome's actual active epoch start plus the correct cap gives, on the same
   snapshot and $100 total balanced mid quoting: **median capped quote reward
   ~$1.46/day, mean ~$1.07/day, 61/140 cap-binding, top-3 capped sum $5.25/day on
   $300**. Fresh 12:31Z live data (137 outcomes) gives median **$1.44/day**, mean
   **$1.05**, 56/137 cap-binding, top-3 **$5.25/day**. The claim that "most outcomes"
   are cap-binding is also unsupported (30% worker / 44% corrected, not >50%).
5. **±0.4¢ quoting plan contradicts active scoring bands.** Of 42 active markets,
   35 have `baseline_total_spread_cents=1` and 7 have 1.5 (not the docs' 4¢ example).
   The band is dynamic logit width `v0=logit(0.5+c/200)-logit(0.5)`. At ±0.4¢ from
   mid on a 1¢ total-spread market, normalized distance is ~0.8, and the distance
   multiplier is `5*(1-0.8)^2 ≈ 0.20x`, not the report's "2.8x or 1.25x"; on a 1.5¢
   market it is ~1.09x. Near-mid quotes (e.g. 0.05-0.1¢ offset) score ~3.2-4.1x but
   increase fill/adverse-selection risk. The report's return estimate assumes
   full-mid 5x distance / balanced 3x scoring, inconsistent with its ±0.4¢ plan.
6. **Outcome fees are not zero.** Official docs/announcement and Outcome `fees.md`
   show Outcome trading follows Hyperliquid fees; outcome fees were enabled August
   2026. Opening buys are fee-free, but closing/settlement pays the base rate times
   `deployerFeeScale + max(scale,1)`; active `out` sports outcomes returned
   `deployerFeeScale=1.0` in `outcomeMeta`, i.e. ~0.14% taker (or ~0.08% maker close)
   at tier 0 (`scale=0` would be 0.07%). Builder fee is separately currently zero and
   may change. The report's "fees currently zero testing-phase" is stale and its
   return calculation ignores settlement/close fees.
7. **Payout/wallet claims:** independent pull confirmed 34 finalized market-epochs
   ending 2027-01-02 totaling **$1,236.01**, median 21.5 wallets, median top-wallet
   share 32.9%, median share to wallets earning <=$2 = 26.4%; top payouts Q430
   $135.19, Q200 $127.55, Q199 $94.92; paid/current sample budget ~45.3%. Q935
   Brighton/Man Utd Jan-2 payout was $41.31; top wallet received **$17.785618**
   across the three outcomes. The report's "$5.93 per outcome ... fits ~$170 in
   band" is not verified: payout is grouped and not equally allocated by outcome,
   and under the correct formula $5.93/outcome at cap needs ~$169.4 balanced depth
   (~$339 total two-sided in-band per outcome), ~2x the report's implied capital.
8. **Legal/access blocker (decisive):** Hyperliquid Terms 1.6/1.7 exclude US,
   Ontario, sanctions territories and additional `Excluded Persons`; users must
   ensure legality. Outcome's own docs (`ai/facts.md`, `risks.md`) list prohibited
   jurisdictions including "Belgium and other European Union member states where the
   activity is not permitted"; outcome.xyz/terms returns 403 to our fetch, but the
   official docs enumerate EU exclusions. The Dutch Ksa decision of 20 Jan 2026
   (upheld 23 Jun 2026) classified Polymarket prediction markets as illegal gambling
   and notes event betting restrictions; repo notes flag Wok art. 1(1)(c)/36a risk
   for knowing participation. The worker's "no NL restriction for either" is
   incorrect/incomplete and their own implementation plan left access/regulatory
   confirmation as step 1 unresolved.
9. **Unmeasured core risk:** no fill-rate or adverse-selection data; the report only
   estimates quote-pool rewards assuming continuous balanced full-mid quoting with
   no fills. Any fill converts into inventory and eventual close/settlement risk;
   maker-fill pool is separate 40%. No vetted writer/agent key/approval exists; no
   paper or live spec was promoted.

## Queue and next actions
- `notes/research_queue.json` event-markets seed updated to record the rejection and
  avoid repeating Outcome sports rewards for NL; `lead_followups` batch entry added
  with status rejected and **DEC-0292**.
- Backlog/journal/context updated; no order, wallet, approval, deposit, treasury or
  runtime change. Hard entry halt unchanged.
