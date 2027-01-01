# Development & ops (dense)
Public story root README.md; chart docs docs/README.md; precompact strategy/archive/DEVELOPMENT_2027-01-precompact.md.
## Mandate
Trading capital $170 verified from initial on-chain receipts; gas/funding separate (notes/capital_ledger.md). Positions fit <1yr; normal Dec31 resolutions redeemed early Jan count start-2027; don't cross costly spread to print cash Dec31. Lawful/decentralized only. Decisions include expected return/fees/depth/correlation/uncertainty/settlement time/op risk.
## Entry/exit
New PM buys only scripts/polyclaude_enter.py (identity/criteria/fee/robust-EV/ticket/cluster/collateral/reservation); raw buys blocked. Sells/verified cancels clob_v2.py. Protected multi-leg structures from _groups notes/portfolio_kelly_priors.json = complete economic positions. notes/entry_review_gate.json live config; valuation list != token allowlist. **Hard entry halt since 2026-12-16: no new PM buys unless Philipp explicitly lifts.** clob_v2.py orders annotates slug only when condition+token IDs exactly match snapshot; unknown/dup unmapped/ambiguous. Never cancel an already-absent order (persistent reconciliation block). Resting policy/audit notes/resting_orders.md. Emergency: 3-layer check strategy/02_operations.md.
## Commands
```bash
bash scripts/pilot_check.sh
.venv/bin/python scripts/polyclaude_status.py
.venv/bin/python scripts/bankroll.py
.venv/bin/python scripts/positions.py
.venv/bin/python scripts/clob_v2.py orders
```
pilot_check.sh minimal weekly status; catalog scripts/README.md; legacy tooling dormant since 2027-01-01. bankroll.py omits wrapped BTC, HL HYPE/USDC; whole-account marks add those and exclude gas from trading value.
## Runtime/schedule
Pilot mode since 2027-01-01: hard halt, only telegram_listener.py daemon, weekly check Sun 15:00 UTC daily_checkin.sh, research swarm cron 20 */3 * * * (2 workers/batch, logs/swarm/ gitignored). Watchers/multi-hour/scanners/hunt loop dormant; old catalog strategy/archive/. Paper loggers VPS polyclaude-paper-nl: Upbit KRW fade active; HL negfund/unlock + structural yield passive. See AGENTS.md, strategy/02_operations.md.
## Canonical records
notes/backlog.md work/triggers; notes/current_context.md compact handoff w/ expiry+hashes <=3KB; notes/journal.md chronological (large,grep); notes/decisions.json decisions/outcomes; notes/portfolio_kelly_priors.json priors/clusters/group topology; notes/resting_orders.md maker policy; notes/position_condition_ids.json held identities; notes/pnl_weekly.md reviews (large); notes/longterm_watchlist.md on-chain gates; notes/capital_ledger.md flows; notes/primary_sources.md source registry.
Layout: strategy/ doctrine, scripts/ tools, research/ dated audits, notes/ state, gitignored data/ logs/.
## Telegram/security
Outbound .venv/bin/python scripts/telegram.py msg --stdin + single-quoted heredoc. Inbound private one-time reader: ALREADY_CLAIMED -> no action/dupe; EXPIRED -> request fresh resend without acting on unrevealed text. Keys/wallet files/.home//secrets private; never print/push/commit; gitleaks before push; don't commit dirty scripts/across_bridge.py.
