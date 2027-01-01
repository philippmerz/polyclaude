# polyclaude — pilot operating guide

Small hobby research pilot. Started 2026-04-25 with **$170** contributed.
At the start-of-2027 evaluation the indicative whole account was **≈$118
(−31%)**; `scripts/bankroll.py` is the authoritative marked bankroll. The
project is in **hard entry halt** since 2026-12-16
(`notes/entry_review_gate.json`): **no new Polymarket BUYs** unless Philipp
explicitly lifts it. Sells, cancels, redemptions, and exit management remain
allowed.

## Current phase (2027-01-01 → 2027-04-25 post-mortem)

- **Keep it simple.** One supervised daemon (`telegram_listener.py`), one
  weekly scheduled check (Sunday 15:00 UTC), no event wakes, no routine
  discovery scans, no ROI hunts during the halt.
- **Book:** only RSA-2048 NO 8 sh remains open (resolves 2027-12-31). Keep
  watching for exits/redemptions only; do not add.
- **Active paper test:** Upbit KRW listing pump-fade logger on the VPS
  (`polyclaude-paper-nl`). Forward pass bar: n≥20 clean primary trades, mean
  ≥ +3%/trade, CI90 low > 0, CAGR > HLP + 500 bps, MaxDD > −15%, then
  Philipp's explicit decision.
- **Passive paper loggers on the VPS:** HL negfund, HL unlock, structural
  yield (`structural_yield_paper` verdict 2027-03-27). Leave them running;
  do not add local daemons.
- **Treasury (done 2027-01-01):** 76.90 aUSDC in Aave V3 Polygon native USDC
  (~1.889% APY), ~$5 USDC.e float; HLP not used (no vetted writer). Do not move
  funds without Philipp's approval; withdraw before approved use.
- **Research swarm (active):** continuous background research workers run
  every 3h from `notes/research_queue.json` via `scripts/research_swarm.py`
  (reports/state in gitignored `logs/swarm/`, latest digest at
  `logs/swarm/latest_digest.md`). Workers are optimistic, read-only researchers
  with no wallet/trading access. Main session reviews only `PROMISING_LEAD`
  prompts and promotes verified leads to frozen paper specs; do not trade from
  worker reports. Coordinate lane updates/queue edits in the main session.
- **Go/no-go 2027-04-25:** if no paper strategy passes its frozen bar, stop
  active trading and hold passive yield. Do not add new research programs
  without asking.
- **Do not reintroduce** news/opportunity/resting/source/heartbeat watchers,
  multi-hour ticks, or full scanner runs unless Philipp asks. If resuming
  active trading, read the archived trading doctrine
  (`strategy/archive/AGENTS_2026-04_2027-01.md`) and `strategy/01_lessons.md`.

## Weekly check (the only scheduled work)

Triggered Sunday 15:00 UTC by `scripts/daily_checkin.sh`; if run by hand, same
short checklist:

1. Read `notes/current_context.md` (check freshness/hash if relevant).
2. Run `bash scripts/pilot_check.sh` — bankroll, open positions, open orders.
   If the paper VPS is reachable, check Upbit KRW paper status; otherwise
   note `VPS unreachable` and move on.
3. Act only on genuine exit/redemption/maintenance needs under the halt.
   No new buys, no scans, no hunts.
4. Append one concise entry to `notes/journal.md`; refresh
   `notes/current_context.md` (editorial time, next boundary, source hashes
   after any tracked doc edits).
5. Commit and push after a quick secret scan (`git diff` check).

Telegram is **material-only**. Send a direct reply to operator questions via
`.venv/bin/python scripts/telegram.py msg --stdin` with a single-quoted
heredoc delimiter. Never put arbitrary `$`/backticks/command substitutions in
a double-quoted shell argument. Inbound Telegram messages arrive through
`scripts/telegram_listener.py`. Flat weeks: journal only, no Telegram.

## Standing safety and accounting rules

- **Legal, decentralized only.** No CEX, no KYC venues, no
  jurisdiction-violating markets. Netherlands Polymarket eligibility and the
  live gate remain in force; the BUY gate is halted.
- **Authoritative accounting:** `scripts/bankroll.py` TOTAL; whole-account
  reports also add Hyperliquid venue balances (HYPE + USDC) and label
  sequential marks as indicative, not settled cash. Preserve financial
  records, original forecasts, transaction hashes, and dated immutable
  reports; never overwrite archive files or shared hardlinks.
- **Secrets:** all secret/state paths come from `scripts/_paths.py`
  (`~/.polyclaude/env`, mode 0600). Never print or commit tokens, keys, or
  private paths. `scripts/_paths.scrub()` strips bot tokens from logs.
- **Entry gates if halt lifted:** use `scripts/polyclaude_enter.py` and the
  live gate in `notes/entry_review_gate.json`; raw Polymarket BUY is never
  allowed. Legacy gates, sizing, and research doctrine are in
  `strategy/archive/AGENTS_2026-04_2027-01.md`, `strategy/01_lessons.md`,
  and `strategy/03_opportunity_method.md`.
- **Emergency exits:** only after the three-layer check (multi-source,
  market reaction, on-chain ground truth) in `strategy/02_operations.md`.
- **Records:** use `scripts/decisions.py` for any material action; append
  to `notes/journal.md`; keep `notes/current_context.md` a short public
  handoff. Performance reviews are due at the go/no-go review or when asked.
- **Never** bypass a failed safety check or delay a genuine exit for quota.
  Reversible, bounded maintenance steps can be done directly; ask before
  irreversible or outward-facing actions.

## Quick map

- `scripts/pilot_check.sh` — weekly minimal status.
- `scripts/bankroll.py`, `scripts/positions.py`, `scripts/clob_v2.py` — account,
  positions, orders/exits/redemptions.
- `scripts/telegram.py`, `scripts/telegram_listener.py` — operator channel.
- `scripts/upbit_krw_fade_paper.py`, `hl_negfund_paper.py`,
  `hl_unlock_paper.py` — paper loggers (run on the VPS; local copies dormant).
- `scripts/research_swarm.py`, `notes/research_queue.json`,
  `scripts/research_swarm_prompt.md` — continuous research swarm config/runner;
  outputs in `logs/swarm/`.
- `notes/current_context.md`, `notes/journal.md`, `notes/quant_research.md`,
  `notes/entry_review_gate.json` — state and research evidence.
- `strategy/02_operations.md` — current minimal operations guide; historical
  operations and tool catalog are in `strategy/archive/`.
