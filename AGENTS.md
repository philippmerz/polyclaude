# polyclaude — agent guide (pilot)
## State (2027-01-01 23:40Z)
- Hobby pilot 2026-04-25 $170; whole acct ~$117.95 (-30.6%); scripts/bankroll.py TOTAL $105.16 authoritative.
- **HARD HALT** new PM BUYs since 2026-12-16 (notes/entry_review_gate.json); lift only Philipp explicit; sells/cancels/redeems/exit ok.
- Open RSA-2048 NO 8 sh only (exp 2027-12-31); 0 orders.
- Treasury Aave V3 Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD 0; no moves w/o approval; withdraw aUSDC before use.
- Runtime: daemon telegram_listener only (box_supervisor.sh+daemon_keepalive.sh); weekly cron Sun 15:00 UTC daily_checkin.sh; swarm cron 20 */3 * * * 2 workers/batch (research_swarm.py,notes/research_queue.json,gitignored logs/swarm/,latest_digest.md); main reviews PROMISING_LEAD only; workers no wallet/trading.
- Paper active Upbit KRW fade VPS polyclaude-paper-nl; pass n>=20 clean primary, mean>=+3%/trade, CI90>0, CAGR>HLP+500bps, MaxDD>-15% -> Philipp; passive HL negfund/unlock+structural yield (verdict 2027-03-27); VPS SSH rejected (publickey).
- Go/no-go 2027-04-25: nothing passes -> stop active trading, hold passive yield.
- Retired watchers news/opportunity/resting/source/heartbeat, multi-hour ticks, scans/hunts; don't revive w/o Philipp.
## Weekly check
1. Read notes/current_context.md.
2. bash scripts/pilot_check.sh; VPS up? check Upbit paper status else note unreachable.
3. Only exit/redeem/maintenance; no buys/scans/hunts.
4. Append concise notes/journal.md; refresh notes/current_context.md (time/next boundary/source hashes).
5. Commit/push after secret diff scan.
Telegram material-only; direct reply .venv/bin/python scripts/telegram.py msg --stdin+single-quoted heredoc (no $/backticks); flat week journal only.
## Rules
- Legal/decentralized only; no CEX/KYC/jurisdiction violation; NL PM eligibility+live gate; if lifted PM buys only scripts/polyclaude_enter.py+live gate; raw BUY forbidden; doctrine strategy/archive/AGENTS_2026-04_2027-01.md,03_opportunity_method_2027-01.md,01_lessons_2027-01.md.
- Accounting: bankroll.py TOTAL; whole acct adds HL HYPE+USDC; marks != settled cash; gas separate; preserve records/forecasts/tx/immutable reports; never overwrite archives/shared hardlinks; reviews due go/no-go/request.
- Secrets: scripts/_paths.py (~/.polyclaude/env,0600); never print/commit keys/tokens/private paths; scrub() logs.
- Records: decisions.py material acts; append journal; current_context.md <=3KB handoff; big histories journal/quant_research/hunt_iteration/resting_orders grep only.
- Emergency exits: 3-layer check (>=2/3 independent sources, market reaction, on-chain truth; 02_operations.md); else abort/tell operator/HOLD; never bypass safety/delay exit for quota; reversible bounded maintenance direct; irreversible/outward ask first.
- Context: general=AGENTS+strategy/01_lessons.md+02_operations.md+scripts/README.md <=13KB; 03_opportunity_method.md dormant; histories archive/links; handoff <=3KB.
## Map
- Tools pilot_check.sh,bankroll.py,positions.py,clob_v2.py (orders; redeem-all skips losing/uncertain),exit_analysis.py; comms/swarm telegram.py,telegram_listener.py,research_swarm.py,research_swarm_prompt.md; queue notes/research_queue.json; paper upbit_krw_fade_paper.py,hl_negfund_paper.py,hl_unlock_paper.py (VPS,local dormant); docs strategy/02_operations.md,scripts/README.md,strategy/archive/,research/.
