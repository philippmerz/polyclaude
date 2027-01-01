---
reviewed_at: "2027-01-01T23:13:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  strategy/01_lessons.md: aea461739b174e7412c0a44bd71aeec152d86abed5c19c8a7bed607558ca67cf
  strategy/02_operations.md: 05b9b6b556d1afed4e1e63387a2e4549ff6be6ccd3e9ff3b8a0f598396048dce
  strategy/03_opportunity_method.md: bfa12a87b1fcabe7a8c31095ad7a878e4c56d462188e50d061acd20fee670105
  scripts/README.md: 4033b83167f638734ef4466caa0cd00e45d578fc3ffee62fbe755afa3a461e02
  docs/README.md: bacd07d38a8885d76b6df1a4e8bd27e80c45ea51c8135065d963dba41e9d7e00
  notes/backlog.md: b0a4eded02f58de0505156eb25b8c0137a54010989d65a81eb07281226c832fa
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: e029b1b294efdc0e23a57847e08381ad18a709ca0bd9e8fb2f756e0542a9cdce
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-01 22:28 UTC — pilot mode; treasury placed.** Hard entry halt since
2026-12-16 remains (`notes/entry_review_gate.json`; lifting requires Philipp's
explicit decision). Only **RSA-2048 NO 8 sh** remains open; **no open orders**.
**Treasury moved** with Philipp's approval: unwrapped 47.99 pUSD → USDC.e,
swapped 76.99 USDC.e → 76.976687 native USDC, supplied **76.90 USDC to Aave V3
Polygon** (aUSDC 76.9000, live APY **1.889%**, reserve live/unpaused/unfrozen);
~5.00 USDC.e + ~0.08 USDC float remain. DEC-0285; details/tx hashes in journal.
HLP not used (no vetted Hyperliquid deposit/withdraw writer).

- **Account:** `bankroll.py` TOTAL **$105.16**; PM MTM **$7.25** (RSA 8 sh
  mark $6.92 + Trump dust $0.33); Aave Polygon aUSDC **$76.90**; USDC.e
  **$5.00**; USDC **$0.08**; pUSD **$0**; realized settled line **−$80.31**
  (accounting residual); gas tokens $2.79, Arb ETH $12.08 trading capital.
  Add HL HYPE 0.16988101 × $71.1145 = $12.08 + HL USDC $0.70 → **indicative
  whole account ≈ $117.95 vs $170 contributed (−$52.05, −30.6%)**. Ostium
  unvalued (subgraph error); sequential marks, not settled cash; VM/API costs
  excluded.
- **Simplified runtime:** one supervised daemon `telegram_listener` (PID
  127271, cursor 317246414, pending=0) under supervisor PID 127251. Watchers
  `news_watcher`, `opportunity_watch`, `resting_watch`, `source_watch`,
  `heartbeat_watch` stopped and removed from supervisor/keepalive. No wake
  replay, no hourly arb. Weekly cron **Sunday 15:00 UTC**; short weekly
  checklist; no hunts/scans. Policy: `scheduled_ticks=true`, `event_wakes=false`.
- **Research swarm (active 23:12Z):** continuous optimistic swarm, 3 workers
  per batch every 3h from `notes/research_queue.json` via
  `scripts/research_swarm.py`/`research_swarm_cron.sh`; reports/state/digest
  under gitignored `logs/swarm/`; only `PROMISING_LEAD` queues a main-session
  review prompt. First batch `20270101T231221Z` launched with crypto-flow,
  onchain-yield, event-markets. Workers are read-only on repo and have no
  wallet/trading access; hard halt remains. Main session reviews/verifies leads
  and promotes only verified ones to frozen paper specs/research notes.
- **Docs:** `AGENTS.md`, `strategy/02_operations.md`, `scripts/README.md`,
  `notes/backlog.md` rewritten concise; old copies archived under
  `strategy/archive/`. `notes/resting_orders.md` marked historical (no open
  orders). `notes/aave_hurdle.json` updated to 1.889% at 22:24Z.
- **Pilot plan:** keep halt; single active paper test **Upbit KRW listing
  fade** (historical prior only; 0 live events since Dec 27; pass bar n≥20
  clean primary trades, mean ≥+3%/trade, CI90 low >0, CAGR > HLP+500 bps,
  MaxDD >−15%, then Philipp decision). Passive on VPS: HL negfund, HL unlock,
  structural yield (verdict 2027-03-27). VPS SSH from box still rejected
  (`Permission denied (publickey)`). Go/no-go **2027-04-25**: if nothing
  passes, stop active trading and hold passive yield. No further treasury
  moves without operator approval; withdraw aUSDC before approved use.
- **Known dormant/legacy:** local paper_strangle/quake_watch stopped; Ostium
  subgraph error; sports helper missing; `pm_net` blocked:true; old tests for
  dormant research tools have pre-existing failures; focused pilot tests pass.

## Next boundary

**Next scheduled weekly check 2027-01-03 15:00 UTC.** Yield accrues in aUSDC;
keep entry halt; exit/redemption management only.
