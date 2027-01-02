# scripts/ map (pilot 2027-01-01)
Rules ../AGENTS.md,../strategy/02_operations.md; old catalog ../strategy/archive/scripts_README_2026-12.md
## Active
- pilot_check.sh weekly bankroll/positions/orders.
- research_swarm.py(+prompt.md)+research_swarm_cron.sh: swarm 2 workers/3h; notes/research_queue.json; logs/swarm/; PROMISING_LEAD->main; no wallet/trading.
- bankroll.py marked total (PM MTM+Aave+stables+natives; warns unvalued); whole acct adds HL; marks!=cash.
- positions.py open PM+MTM; wallet_status.py,crypto_status.py sleeve balances.
- clob_v2.py order/cancel/sell/redeem; orders live; redeem-all winning; pm_net geoblock pre-post.
- exit_analysis.py,book_walk.py,pm_fees.py exit bid-net vs stressed hold; fee curve; legacy 0.07 cap.
- telegram.py outbound default on (OUTBOUND=0->wake); msg --stdin+single-quoted heredoc; telegram_listener.py supervised daemon.
- _paths.py ~/.polyclaude/env+path()/scrub().
- daily_checkin.sh,inject_prompt.sh,autoprompt_policy.py weekly Sun 15:00 UTC+policy gate.
- box_supervisor.sh,box_ctl.sh,daemonctl.sh,daemon_keepalive.sh,boot_ensure.sh,box_env.sh listener+paper supervision.
- decisions.py material decisions; log_storage.py verify/restore PATH; context_packet.py allowlisted public packet.
## Paper loggers
VPS polyclaude-paper-nl: upbit_krw_fade_paper.py active; hl_negfund_paper.py,hl_unlock_paper.py passive.
Local read-only forward (no orders/wallet): liqfade_paper.py,hip4_basis_paper.py -> logs/paper/; specs research/2027-01-02-*; paper_strangle.py/quake_watch.py dormant.
## Dormant/legacy
Other watchers/scanners/research/on-chain/emergency not run by supervisor/weekly/cron; no invoke during halt.
## Conventions
Secrets/state via _paths.path("ENV_VAR"), logs _paths.scrub(), never print tokens/private paths; explicit network timeouts; order paths fail closed; preserve research/financial/tx/archive bytes; closed artifacts via log_storage.py.
