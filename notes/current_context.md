---
reviewed_at: "2027-01-02T00:32:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  docs/README.md: 27adef2a9bb24ba8d2e88aeb2c0832c34d61148cc5e807a437532d0e11afa668
  scripts/README.md: c7e7884873b56ba6b882e50a985e6b2de657de04d56bc6dcfcbf29ccfb6e0f81
  strategy/01_lessons.md: cdb40f9c81ea2c3609baa25da94ca786c3ff275df32dfd5c4e0494fcba532898
  strategy/02_operations.md: 712b34e3693ed8d5581648523ced6de7a5ed3c6914a39990bfe2010f6fed324a
  strategy/03_opportunity_method.md: ae7d98046ad437cc97db207c8b319b4b760ccb0a91f375ea2be747006ca1917b
  notes/backlog.md: 1a32e3cac0f8e22901606cd8129955449c3728e16379679adbca23f8ac563135
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: 143276c8961058a64fd7781499ab0839dc21ebdcf6f7b251828ca8fa213b5701
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-02 00:32 UTC — pilot; treasury placed; swarm active; two lead reviews done.** Hard halt since 2026-12-16 (notes/entry_review_gate.json; lift only Philipp). Only RSA-2048 NO 8 sh open; no orders.
- Account: bankroll.py TOTAL **$105.16**; PM MTM $7.25 (RSA $6.92 + Trump dust $0.33); Aave Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD 0. Whole acct adds HL HYPE+USDC ~$12.79 -> indicative **$117.95 vs $170 (-$52.05, -30.6%)**. Ostium unvalued; marks!=cash; VM/API excl.
- Treasury DEC-0285: pUSD->USDC.e; swap->native USDC; 76.90 Aave V3 Polygon. No moves w/o approval; withdraw aUSDC first.
- Runtime: only supervised telegram_listener daemon (PID 127271/cursor 317246414/pending=0; supervisor 127251); weekly cron Sun 15:00 UTC; policy scheduled_ticks=true,event_wakes=false.
- Swarm: cron 20 */3 * * * (2/batch, notes/research_queue.json, logs/swarm/ ignored, guard/fallback; no wallet). Batch 20270101T231221Z: SOXL + bdUSD verified leads -> DEC-0286/0287, specs research/2027-01-01-swarm-lead-review/. Batch 20270102T002002Z: HIP-4 binary basis verified live (HYPE71 +287bp, BTC47000 +140bp; cross-source fox VWAP vs out mark, 8/8<1 monitor) -> DEC-0288; spec research/2027-01-02-hip4-cross-venue-review/HIP4_SPEC.md (>=10 sig/14d, net>=+50bp, mismatch<=0.5%; no writer/logger). FloatProof HYPOTHESIS not promoted; follow-up seeds added.
- SOXL paper: n>=20/>=4wk/net>=+10bp/CI90>0/both halves+/metadata. bdUSD 30d monitor 1.17129555 -> Jan31 (gross CAGR>=18%/net>=15%/DD<=4%/exit<=24h<=0.2%); no live move w/o Philipp.
- Docs compacted 2027-01-01 (core <=13KB; archive/hashes/budget test).
- Plan: keep halt; Upbit KRW fade VPS polyclaude-paper-nl (0 live since Dec27; pass n>=20/mean>=+3%/CI90>0/CAGR>HLP+500bps/MaxDD>-15%); passive HL negfund/unlock/structural yield (verdict 2027-03-27); VPS SSH rejected; go/no-go 2027-04-25 fail->stop active, hold yield.

## Next boundary

Swarm 03:20 UTC; weekly check **2027-01-03 15:00 UTC**; bdUSD monitor close 2027-01-31; SOXL/HIP-4 logger decisions pending. Keep halt; exit/redeem only.
