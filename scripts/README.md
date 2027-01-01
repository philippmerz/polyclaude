# scripts/ map (pilot 2027-01-01)
Rules ../AGENTS.md,../strategy/02_operations.md; old catalog ../strategy/archive/scripts_README_2026-12.md
## Active
- pilot_check.sh weekly bankroll/positions/orders.
- research_swarm.py+research_swarm_prompt.md+research_swarm_cron.sh: optimistic swarm 2 workers/3h; notes/research_queue.json; logs/swarm/; PROMISING_LEAD->main review; no wallet/trading.
- bankroll.py authoritative marked total (PM MTM+Aave+stables+natives; warns unvalued); whole acct adds HL; marks != settled cash.
- positions.py open PM positions+MTM; wallet_status.py,crypto_status.py sleeve balances.
- clob_v2.py order/cancel/sell/redeem; orders live; redeem-all winning; pm_net geoblock pre-post.
- exit_analysis.py,book_walk.py,pm_fees.py exit bid-net vs stressed hold; structured fee curve; legacy 0.07 cap compat.
- telegram.py outbound default on (POLYCLAUDE_TELEGRAM_OUTBOUND=0->wake alerts); msg --stdin+single-quoted heredoc; telegram_listener.py only supervised daemon.
- _paths.py ~/.polyclaude/env+path()/scrub().
- daily_checkin.sh,inject_prompt.sh,autoprompt_policy.py weekly Sun 15:00 UTC+policy gate.
- box_supervisor.sh,box_ctl.sh,daemonctl.sh,daemon_keepalive.sh,boot_ensure.sh,box_env.sh listener supervisor.
- decisions.py material decisions; log_storage.py verify/restore PATH/read_verified_bytes(PATH); context_packet.py allowlisted public orientation.
## Paper loggers (VPS polyclaude-paper-nl)
upbit_krw_fade_paper.py active forward; hl_negfund_paper.py,hl_unlock_paper.py passive; local paper_strangle.py/quake_watch.py dormant.
## Dormant/legacy
Other watchers/scanners/research/on-chain/emergency scripts not run by supervisor/weekly/cron; don't invoke during halt.
## Conventions
Secrets/state via _paths.path("ENV_VAR"), logs _paths.scrub(), never print tokens/private paths; network timeouts explicit; order paths fail closed; preserve research/financial/tx/archive bytes; closed artifacts via log_storage.py.
