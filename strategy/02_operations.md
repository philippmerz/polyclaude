# Ops — pilot (2027-01-02)
Archive strategy/archive/02_operations_2026-12.md,scripts_README_2026-12.md.
## Runtime
- OpenCode TUI; opencode_runner.py queue. Weekly cron 0 15 * * 0 daily_checkin.sh (policy notes/operator_autoprompt.json+autoprompt_policy.py); no event wakes/multi-hour/fallback.
- Daemons telegram_listener.py+read-only liqfade_paper.py+hip4_basis_paper.py start (box_supervisor.sh+daemon_keepalive.sh; box_ctl.sh status|start|stop|restart|ensure); retired watchers no restart.
- Swarm cron 20 */3 * * * research_swarm_cron.sh batch; 2 workers/batch notes/research_queue.json; logs/swarm/; PROMISING_LEAD->main review; workers read-only/scratch-write/no wallet-trading; no trades from reports.
- Paper VPS polyclaude-paper-nl: Upbit KRW fade active; HL negfund/unlock+structural yield passive; local read-only forward loggers LIQFADE+HIP4 in logs/paper/ (no orders/wallet); paper_strangle/quake_watch stopped; SSH->VPS denied(publickey), weekly unreachable; no local dupes.
- Halt notes/entry_review_gate.json blocks new PM BUY; sells/cancels/redeems/exit ok.
## Telegram
- Outbound telegram.py {setup,msg,file,md} default on; explicit POLYCLAUDE_TELEGRAM_OUTBOUND=0|false|no|off -> wake_webhook; agent msg --stdin+single-quoted heredoc (literal), --input-file PATH UTF-8.
- Inbound telegram_listener.py start: long-poll, private chat ID+authorized private spool, operator queue; status telegram_listener.py status.
- Material-only: flat scheduled weeks silent; direct operator questions direct reply; material actions/moves ping.
## Secrets/wallets
- _paths.py loads ~/.polyclaude/env (0600); env-var names only; never print/commit/paste secrets/paths (wallet keyfiles/PM API/Telegram token/watcher state); read _paths.path("VAR_NAME"), logs _paths.scrub().
- Gitignored .venv,clob_node/node_modules,data/,logs/,.env.wake; no generated/private artifacts.
- PM 0x9032ad983Ee5a22bfd078ECc4fD3D4D69E57267B: PM positions+pUSD+USDC.e+Aave Polygon idle+POL gas; positions.py; decisions notes/decisions.json.
- Crypto 0x83dADaC202cd1276E985703f90d39EE31F3D3eE6: Aave Arb/Base idle+dust (Ostium); bankroll.py; env POLYCLAUDE_WALLET,POLYCLAUDE_WALLET_CRYPTO.
## Records/context
- Authoritative bankroll.py TOTAL; whole acct adds HL HYPE+USDC indicative not settled cash; no hand-assemble.
- current_context.md public handoff: refresh after check/decision reviewed_at,valid_until next boundary/catalyst, raw SHA-256 source_hashes allowlisted docs; no expiry copy; keep dates/unknowns if no fresh check.
- Immutable dated research/, financial records, tx hashes, archives byte-for-byte; log_storage.py verify|restore PATH; never overwrite archive/shared hardlinks.
- decisions.py thesis/testable prediction/size/resolution; calibration secondary; weekly P&L review April post-mortem/request; weekly check journal+context only.
## Emergency exits
Held-fund exploit/depeg/chain halt -> 3-layer check before script: >=2/3 independent sources; validate price/chain/TVL; read on-chain state. All pass -> scoped emergency_exit_*/emergency_bridge_to_safety.py/emergency_swap_usdc_to_eth.py w/ reason+tell operator; any fail abort/tell operator/inaction; no new code under pressure; no scope beyond at-risk.
