---
reviewed_at: "2027-01-01T23:52:11Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  docs/README.md: 27adef2a9bb24ba8d2e88aeb2c0832c34d61148cc5e807a437532d0e11afa668
  scripts/README.md: c7e7884873b56ba6b882e50a985e6b2de657de04d56bc6dcfcbf29ccfb6e0f81
  strategy/01_lessons.md: cdb40f9c81ea2c3609baa25da94ca786c3ff275df32dfd5c4e0494fcba532898
  strategy/02_operations.md: 712b34e3693ed8d5581648523ced6de7a5ed3c6914a39990bfe2010f6fed324a
  strategy/03_opportunity_method.md: ae7d98046ad437cc97db207c8b319b4b760ccb0a91f375ea2be747006ca1917b
  notes/backlog.md: b0a4eded02f58de0505156eb25b8c0137a54010989d65a81eb07281226c832fa
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: cb813e8a4aee8874c4f684bb2b9dc3b7327b5ea312919583d83e2030c212f6a0
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-01 23:52 UTC — pilot; treasury placed; swarm active.** Hard entry halt since 2026-12-16 (notes/entry_review_gate.json; lift only Philipp). Only RSA-2048 NO 8 sh open (resolves 2027-12-31); no orders.
- Account: bankroll.py TOTAL **$105.16**; PM MTM $7.25 (RSA $6.92 + Trump dust $0.33); Aave Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD $0. Whole acct adds HL HYPE+USDC ~$12.79 -> indicative **$117.95 vs $170 (-$52.05, -30.6%)**. Ostium unvalued; sequential marks != settled cash; VM/API excluded.
- Treasury DEC-0285 (tx hashes journal): pUSD->USDC.e; swap->native USDC; 76.90 supplied Aave V3 Polygon. HLP not used (no vetted writer). No moves w/o approval; withdraw aUSDC before use.
- Runtime: only supervised daemon telegram_listener (PID 127271/cursor 317246414/pending=0; supervisor 127251); watchers retired/no wake/hourly arb; weekly cron Sun 15:00 UTC; policy scheduled_ticks=true,event_wakes=false.
- Swarm active: cron 20 */3 * * * (default 2 workers/batch, notes/research_queue.json, gitignored logs/swarm/, latest_digest.md, usage guard/fallback; workers read-only/no wallet). First batch 20270101T231221Z done 23:40Z: crypto-flow PROMISING_LEAD HIP-3 SOXL basis reversion; onchain-yield PROMISING_LEAD IPOR Fusion bdUSD loop; event-markets HYPOTHESIS news-lag NO-basket; 2 leads queued (latest_lead.json/main prompt; review pending).
- Docs compacted 2027-01-01: core AGENTS+01_lessons+02_operations+scripts/README <=13KB (13,299B); 03_method/docs README/docs DEVELOPMENT dense; precompact copies strategy/archive/; budget test added.
- Plan: keep halt; active paper Upbit KRW fade VPS polyclaude-paper-nl (0 live since Dec27; pass n>=20 clean primary, mean>=+3%/trade, CI90>0, CAGR>HLP+500bps, MaxDD>-15% -> Philipp); passive HL negfund/unlock/structural yield (verdict 2027-03-27); VPS SSH rejected (publickey); go/no-go 2027-04-25 fail -> stop active, hold yield.

## Next boundary

Next weekly check **2027-01-03 15:00 UTC**; swarm cron next 2027-01-02 00:20 UTC. Keep halt; exit/redeem only.
