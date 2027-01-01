---
reviewed_at: "2027-01-01T22:07:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  strategy/01_lessons.md: aea461739b174e7412c0a44bd71aeec152d86abed5c19c8a7bed607558ca67cf
  strategy/02_operations.md: 05b9b6b556d1afed4e1e63387a2e4549ff6be6ccd3e9ff3b8a0f598396048dce
  strategy/03_opportunity_method.md: bfa12a87b1fcabe7a8c31095ad7a878e4c56d462188e50d061acd20fee670105
  scripts/README.md: a875f355d88813896fb91122a6a5a3f00f9202ac68c16c3eff69ef09609a0243
  docs/README.md: bacd07d38a8885d76b6df1a4e8bd27e80c45ea51c8135065d963dba41e9d7e00
  notes/backlog.md: b30fc659f843daddecb5d89f5fa14f193dc4eaea9cf690c65834c87fe5c41851
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: 9f8c4c4aa3b06a06a01197d2d3d203163c0a8553e80039a8fb69be91794b6c8a
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-01 22:07 UTC — pilot mode simplified.** Hard entry halt since
2026-12-16 remains (`notes/entry_review_gate.json`; lifting requires Philipp's
explicit decision). Only **RSA-2048 NO 8 sh** remains open; **no open orders**;
no trades. Kimi, Clarity pair, and Trump-out resolved 2027-01-01; Clarity >58
NO 29 sh redeemed $29.00.

- **Account:** `bankroll.py` TOTAL **$105.13** at 22:07Z; PM MTM **$7.25**
  (RSA 8 sh mark $6.92 + Trump dust $0.33); pUSD **$47.99** + USDC.e
  **$34.00**; realized settled line **−$80.29** (accounting residual); gas
  tokens $2.80 (Arb ETH $12.03 trading capital). Add HL HYPE 0.16988101 ×
  $71.09 = $12.08 + HL USDC $0.70 → **indicative whole account ≈ $117.91 vs
  $170 contributed (−$52.09, −30.6%)**. Ostium unvalued (subgraph error);
  sequential marks, not settled cash; VM/API costs excluded.
- **Simplified runtime:** one supervised daemon `telegram_listener` (PID
  127271, cursor 317246414, pending=0) under supervisor PID 127251. Watchers
  `news_watcher`, `opportunity_watch`, `resting_watch`, `source_watch`,
  `heartbeat_watch` stopped and removed from supervisor/keepalive. No wake
  replay, no hourly arb. Weekly cron **Sunday 15:00 UTC**; prompt short weekly
  checklist; `scripts/daily_checkin.sh` no longer runs hunts/scans. Policy:
  `scheduled_ticks=true`, `event_wakes=false`.
- **Docs:** `AGENTS.md`, `strategy/02_operations.md`, `scripts/README.md`,
  `notes/backlog.md` rewritten concise; old copies archived under
  `strategy/archive/`. `notes/resting_orders.md` marked historical (no open
  orders).
- **Pilot plan:** keep halt; single active paper test **Upbit KRW listing
  fade** (historical prior only; 0 live events since Dec 27; pass bar n≥20
  clean primary trades, mean ≥+3%/trade, CI90 low >0, CAGR > HLP+500 bps,
  MaxDD >−15%, then Philipp decision). Passive on VPS: HL negfund, HL unlock,
  structural yield (verdict 2027-03-27). VPS SSH from box still rejected
  (`Permission denied (publickey)`). Treasury/yield placement pending
  approval. Go/no-go **2027-04-25**: if nothing passes, stop active trading
  and hold passive yield.
- **Known dormant/legacy:** local paper_strangle/quake_watch stopped; Ostium
  subgraph error; sports helper missing; `pm_net` blocked:true; old tests for
  dormant research tools have pre-existing failures; focused pilot tests pass.

## Next boundary

**Next scheduled weekly check 2027-01-03 15:00 UTC.** No action due before
then; keep entry halt; exit/redemption management only.
