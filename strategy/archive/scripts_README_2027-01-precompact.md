# scripts/

Quick map for the pilot-mode repo (2027-01-01). Current operating rules are in
[`../AGENTS.md`](../AGENTS.md) and [`../strategy/02_operations.md`](../strategy/02_operations.md).
Most trading/discovery/research tooling is dormant during the hard halt; the
full pre-simplification catalog is preserved in
[`../strategy/archive/scripts_README_2026-12.md`](../strategy/archive/scripts_README_2026-12.md).

## Active in pilot mode

- `pilot_check.sh` — weekly minimal status: `bankroll.py`, `positions.py`,
  `clob_v2.py orders`.
- `research_swarm.py`, `research_swarm_prompt.md`, `research_swarm_cron.sh` —
  continuous optimistic research swarm: 2 workers per batch every 3h, lanes in
  `notes/research_queue.json`; reports/state in gitignored `logs/swarm/`;
  `PROMISING_LEAD` queues a review prompt to the main session. Workers have no
  wallet/trading access.
- `bankroll.py` — authoritative marked total bankroll (PM MTM + Aave +
  stables + natives; warnings for unvalued items). Whole-account reports add
  HL venue balances separately; marks are not settled cash.
- `positions.py` — Polymarket open positions and MTM.
- `clob_v2.py` — authenticated order/cancel/sell/redeem client. `orders`
  lists live orders; `redeem-all` redeems winning claims. `pm_net` geoblock
  check precedes order posts.
- `exit_analysis.py`, `book_walk.py`, `pm_fees.py` — held-position exit
  comparison (executable bid net vs stressed hold value; structured fee
  curve with legacy 0.07 cap only for compatibility).
- `wallet_status.py`, `crypto_status.py` — sleeve balance readers.
- `telegram.py` — outbound Telegram (default on; set
  `POLYCLAUDE_TELEGRAM_OUTBOUND=0` to route to wake alerts). Use `msg --stdin`
  with a single-quoted heredoc delimiter for shell-composed text.
- `telegram_listener.py` — the only supervised daemon: long-polls Telegram,
  spools authorized messages privately, and submits them to the operator
  queue.
- `_paths.py` — private env loading from `~/.polyclaude/env` plus
  `path()`/`scrub()`; never hardcode secret paths.
- `daily_checkin.sh`, `inject_prompt.sh`, `autoprompt_policy.py` — single
  weekly scheduled check (Sunday 15:00 UTC) and policy gate.
- `box_supervisor.sh`, `box_ctl.sh`, `daemonctl.sh`, `daemon_keepalive.sh`,
  `boot_ensure.sh`, `box_env.sh` — minimal supervisor/restart plumbing for
  `telegram_listener.py`.
- `decisions.py` — structured decision records for material actions.
- `log_storage.py` — verified lossless archive for closed untracked
  artifacts; `verify`, `restore PATH`, `read_verified_bytes(PATH)`.
- `context_packet.py` — optional bounded orientation from allowlisted public
  docs; not required for the weekly check.

## Paper loggers (run on the VPS `polyclaude-paper-nl`)

- `upbit_krw_fade_paper.py` — active forward test for Upbit KRW listing
  pump-fade (pending pass bar).
- `hl_negfund_paper.py`, `hl_unlock_paper.py` — passive HL paper loggers.
- Local `paper_strangle.py` / `quake_watch.py` are dormant; do not start them.

## Dormant / legacy tooling

The remaining scripts (news/opportunity/resting/source/heartbeat watchers,
scanner/discovery suites, deep-review/case-memory tools, on-chain helpers,
emergency exits, etc.) stay in place for reference or a future decision to
resume active research. They are not run by the simplified supervisor, weekly
check, or cron. Do not invoke them routinely during the halt.

## Conventions

- Secret/state paths come from `_paths.path("ENV_VAR")`; logs pass through
  `_paths.scrub()`. Never print tokens or private paths.
- Network calls have explicit timeouts; failures remain fail-closed on order
  paths.
- Preserve dated research reports, financial hashes, transactions, and
  archive bytes. Read archived closed artifacts with `log_storage.py`.
