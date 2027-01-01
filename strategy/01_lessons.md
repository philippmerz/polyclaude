# Lessons — dense ref (pilot 2027-01-01)
Full ledger strategy/archive/01_lessons_2026-10-12.md; precompact 01_lessons_2027-01.md. Ops 02_operations.md; method 03_opportunity_method.md.
## Evidence/forecast
- Claim=condition/ordered tokens/literal criteria/resolving source+config+dates/instrument; similar title/event != settlement; by/before/first/rounding/cutoff/fallback per contract.
- Live-interface data only; static/cache/old schema may miss; chart API only observed fields/version+cache age; separate obs/publication/cache/cutoff; HTTP fresh != publication fresh; hash=bytes not coverage.
- Missing/blocked/stale/partial=unknown; failed fetch/pagination/empty parse != nothing changed; controls/counts/live UI before sweep.
- Shared source once/family but each contract dates/thresholds/units/rules/fallback; changed criteria/evidence/model invalidates; reread at event/adverse move; memory=evidence map.
- Binary loss no recovery; separate fact/interpretation/p; p per contract/regime/horizon; central/downside+assumptions+dates not vendor/midpoint/favorite; shared/mutually-exclusive/nested -> joint scenario no double-count/hidden mass; weighted projection untested.
- Price moves need trades/depth/spread/timing; quiet book != informed; unexplained move/thesis break -> prompt reassess.
- Uncertainty default 0.10 haircut; documented tail exceptions only; no universal 0.05/copied 0.85-0.95; bond fades multiplicative stress only if tail first-hand+regime relevant; short measure can't certify longer sibling.
- Cheap worker facts; primary owns portfolio/eligibility/correlation/econ/uncertainty; independent review material/disputed bounded; more agents != facts; grade all sides net; correlated != independent; one win/replay != skill.
## Execution/accounting
- Vetted paths: PM buys polyclaude_enter.py; sells/cancels clob_v2.py; no raw/legacy sig; test modes suppress/label outward incl Telegram; single-market maker-or-skip; taker needs urgency+incremental EV; multi-leg/exits distinct.
- Quote life econ/risk reason; review != expiry; recheck fill econ/source/caps/monitoring; keep justified; hard expiry named catalyst/staleness/op risk; new material evidence -> cancel-first; no auto-repost/extend w/o underwriting.
- Fees current schedule/per-fill econ; old 7% not universal; share-paid/net hedge/rounding/depth; gas/funding/withdrawal on venue/collateral change. $ vs shares minima; tick/order-unit/lot precision; missing/nonfinite/ambiguous fail closed.
- Final checks token/condition id, criteria, account/venue, fees, fresh book rewalk, collateral/allowances/caps/reservations; scanner/old quote != approval.
- Reconcile resting vs venue; public-info maker sells at/above fair; hidden-info premium strictly above fair; pull catalyst orders pre-event; compare fee-net maker/taker/hold.
- Ack/tx/cancel != completion; verify trades/cumulative fills/orders/balances; ambiguous cancel/fill holds reservation+blocks spend.
- Protected structures=complete econ positions/canonical topology/held units; sequential legs != atomic; assess partial fills/residual/unwind before breaking hedge; floor omits settlement option.
- Transfers/redemptions: deployed contract/chain/recipient/collateral/live pause/simulation/post balances+events; unrelated sim != unblock; dust/gas dominate.
- Compare hold/trim/close/add/both sides/best lawful executable alt at actual size/window incl spread/fees/carry/opp cost/liquidity/eligibility/op risk; constant carry=sensitivity.
- Caps 15% ticket/30% factor cluster not max count; passive drift != costly sale; reservations/shared drivers count; Kelly/rho advisory; joint terminal wealth/constrained alts/partial fills; extra unit current value; sunk/free carry/house money != risk-free.
- bankroll.py aggregate both wallets; gas separate; unreconciled VM/API disclosed; midpoint+fee-net depth; sequential books indicative not NAV; residual not audited cash; preserve flows/approx; internal transfers != returns; Dec31 resolutions redeemed early Jan count start-2027.
## Ops/memory
- Scheduled run due check/trigger once+bounded safety follow-up, ends; no idle follow-up. Bounded probes: verify interpreter/parent local round-trip; fresh dir exist_ok=False; writes inside; post-probe fail preserve receipts/metadata unknown; no unrelated reset.
- Local model workers >500MB avail, <=1; check_usage.sh --brief not /usage; never skip safety for quota. Telegram material-only; private one-time reader: ALREADY_CLAIMED no action/dupe; EXPIRED fresh-resend only.
- current_context short dated index; refresh after check/decision actual time/next boundary/source hashes; no freshness by packet regen. Budgets general <=13KB, handoff <=3KB; context_packet.py 12KB cap omits whole optional sections never rules, allowlisted public docs only.
