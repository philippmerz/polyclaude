# Operations — pilot mode (2027-01-01)

Minimal operating guide for the halted hobby pilot. Historical operations,
watchers, cron schedules, storage/capture procedures, and the full script
catalog are preserved in `strategy/archive/02_operations_2026-12.md` and
`strategy/archive/scripts_README_2026-12.md`; read them only if the halt is
lifted or a legacy workflow is explicitly needed.

## Current runtime

- **Interactive operator:** OpenCode TUI session; `scripts/opencode_runner.py`
  queues prompts through the durable conversation queue.
- **Scheduled work:** one weekly check Sunday 15:00 UTC
  (`crontab`: `0 15 * * 0 ... scripts/daily_checkin.sh`). Driver:
  `scripts/daily_checkin.sh` with the policy gate
  `notes/operator_autoprompt.json` / `scripts/autoprompt_policy.py`.
  It queues a short prompt; no event wakes, no multi-hour ticks, no fallback
  model.
- **Daemon:** only `scripts/telegram_listener.py start`, supervised by
  `scripts/box_supervisor.sh` + `scripts/daemon_keepalive.sh`.
  `scripts/box_ctl.sh status|start|stop|restart|ensure` manages it.
  The news/opportunity/resting/source/heartbeat watchers are retired from the
  active supervisor; do not restart them unless Philipp asks.
- **Paper loggers:** run on the VPS `polyclaude-paper-nl` (Upbit KRW listing
  fade - active forward test; HL negfund; HL unlock; structural yield).
  Local `paper_strangle`/`quake_watch` are stopped. VPS SSH from this box is
  currently rejected (`Permission denied (publickey)`), so weekly checks note
  it unreachable until the operator restores the key. Do not launch local
  duplicates.
- **No trading during halt:** `notes/entry_review_gate.json` blocks every new
  Polymarket BUY. Sells, cancels, redemptions, and exit management stay
  available.

## Weekly check

`scripts/daily_checkin.sh` queues a short "Cron tick ... weekly pilot check"
prompt. The agent follows `AGENTS.md`:

1. Read `notes/current_context.md`.
2. Run `bash scripts/pilot_check.sh` (bankroll, positions, open orders). If the
   VPS is reachable, check `upbit_krw_fade_paper.py status` and other paper
   loggers there; otherwise record `VPS unreachable`.
3. Act only on genuine exit/redemption/maintenance needs; no scans/hunts/new
   buys.
4. Append one concise `notes/journal.md` entry; refresh
   `notes/current_context.md` and recompute source hashes after doc edits.
5. Commit and push after checking the diff for secrets.

## Telegram bridge

- **Bot:** `@<bot-handle>` (token in private env; never print it).
- **Outbound:** `scripts/telegram.py {setup,msg,file,md}`. Outbound is enabled
  by default; only explicit `POLYCLAUDE_TELEGRAM_OUTBOUND=0|false|no|off`
  routes to `wake_webhook` alerts.
  For agent-composed shell messages use literal stdin with a single-quoted
  heredoc delimiter:

  ```bash
  .venv/bin/python scripts/telegram.py msg --stdin <<'TELEGRAM'
  Portfolio value is $164.65.
  TELEGRAM
  ```

  `msg --input-file PATH` is equivalent for an existing UTF-8 file.
- **Inbound:** `scripts/telegram_listener.py start` long-polls, enforces the
  private chat ID, spools authorized text privately, and submits it to the
  operator queue. Check status with `scripts/telegram_listener.py status`.
- **Material-only:** scheduled checks send nothing on flat weeks; direct
  operator questions get a direct answer; material actions/moves do ping.

## Secrets — path hygiene

- Scripts resolve secret/state paths through `scripts/_paths.py`, which
  auto-loads `~/.polyclaude/env` (private, mode 0600) on import. Public source
  contains env-var names only — never absolute private paths.
- Stored files include wallet keyfiles, Polymarket API creds, Telegram token,
  and watcher state. Never print, commit, or paste secret values/paths.
- Adding a secret: add it to `~/.polyclaude/env`, read it only via
  `_paths.path("VAR_NAME")`, and use `_paths.scrub()` in logs.
- `.venv`, `clob_node/node_modules`, `data/`, `logs/`, and `.env.wake` are
  gitignored; do not commit generated or private artifacts.

## Wallets

| Sleeve | Address | Holds | Notes |
|---|---|---|---|
| Polymarket | `0x9032ad983Ee5a22bfd078ECc4fD3D4D69E57267B` | PM positions + pUSD + USDC.e + Aave Polygon idle + POL gas | positions via `scripts/positions.py`; decisions in `notes/decisions.json` |
| Crypto | `0x83dADaC202cd1276E985703f90d39EE31F3D3eE6` | Aave Arb/Base idle + dust (Ostium venue wallet) | aggregate via `scripts/bankroll.py` |

Both addresses resolve from private env via `_paths.py`
(`POLYCLAUDE_WALLET`, `POLYCLAUDE_WALLET_CRYPTO`).

## Records and context

- **Authoritative numbers:** `scripts/bankroll.py` TOTAL; whole-account reports
  add Hyperliquid venue balances (HYPE + USDC) and mark them indicative, not
  settled cash. Do not hand-assemble an aggregate.
- **`notes/current_context.md`:** short public handoff. After an existing check
  or material decision, refresh it with actual editorial `reviewed_at`,
  `valid_until` (next scheduled boundary/catalyst), and raw SHA-256
  `source_hashes` for allowlisted public docs used. Never advance expiry by
  copying an old summary; retain dates/unknowns when no fresh check occurred.
- **Immutable artifacts:** dated `research/` reports, financial records,
  transaction hashes, and archives are preserved byte-for-byte. Use
  `scripts/log_storage.py verify|restore PATH` for archived closed artifacts;
  never overwrite archive files or shared hardlinks.
- **Decisions:** `scripts/decisions.py` records material actions with thesis,
  testable prediction, size, and resolution. Calibration is secondary.
- **Weekly P&L:** performance reviews are due at the April post-mortem or when
  requested; the minimal weekly check only journals and updates context.

## Emergency exits

If the operator or a trusted alert reports a real exploit/depeg/chain halt
affecting held funds, run the three-layer check before invoking a script:

1. **Multi-source corroboration:** ≥2 of ≥3 independent sources confirm.
2. **Market reaction:** validate the relevant price/chain/TVL signal.
3. **On-chain ground truth:** read the relevant balance/state directly.

All three pass → invoke the scoped `scripts/emergency_exit_*.py` /
`emergency_bridge_to_safety.py` / `emergency_swap_usdc_to_eth.py` with a short
reason and tell the operator. Any fail → abort, tell the operator with
evidence, and default to inaction. Never write new emergency code under time
pressure; never expand scope beyond the at-risk surface.
