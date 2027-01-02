---
reviewed_at: "2027-01-02T12:38:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  docs/README.md: 27adef2a9bb24ba8d2e88aeb2c0832c34d61148cc5e807a437532d0e11afa668
  scripts/README.md: c7e7884873b56ba6b882e50a985e6b2de657de04d56bc6dcfcbf29ccfb6e0f81
  strategy/01_lessons.md: cdb40f9c81ea2c3609baa25da94ca786c3ff275df32dfd5c4e0494fcba532898
  strategy/02_operations.md: 712b34e3693ed8d5581648523ced6de7a5ed3c6914a39990bfe2010f6fed324a
  strategy/03_opportunity_method.md: ae7d98046ad437cc97db207c8b319b4b760ccb0a91f375ea2be747006ca1917b
  notes/backlog.md: ccfd560a6858c510181dd2ca205f5ab633385909a745951654c4744fd746e381
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: 1e7ef92d41c47f9d2d9ec6bb664ac5f5acc2bacd968de96d49b2bcfd85c8f14c
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-02 12:38 UTC — pilot; treasury placed; swarm active; Outcome rewards rejected.** Hard halt since 2026-12-16 (notes/entry_review_gate.json; lift only Philipp). Only RSA-2048 NO 8 sh open; no orders.
- Account: bankroll.py TOTAL **$105.16**; PM MTM $7.25 (RSA $6.92+dust $0.33); Aave Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD 0. Whole acct adds HL HYPE+USDC ~$12.79 -> indicative **$117.95 vs $170 (-$52.05,-30.6%)**; Ostium unvalued; marks!=cash; VM/API excl.
- Treasury DEC-0285: pUSD->USDC.e; swap->native USDC; 76.90 Aave V3 Polygon. No moves w/o approval; withdraw aUSDC first.
- Runtime: only supervised telegram_listener daemon; weekly Sun 15:00 UTC; no old watchers; swarm cron 20 */3 * * *.
- Swarm: SOXL+bdUSD DEC-0286/0287 (research/2027-01-01-swarm-lead-review/); HIP-4 DEC-0288 (research/2027-01-02-hip4-cross-venue-review/); BAL DEC-0289 (research/2027-01-02-bal-winddown-review/); 092001Z liqfade DEC-0290 + HIP-4 parity DEC-0291 (research/2027-01-02-liquidation-hip4-review/); 122001Z Outcome Season-2 rewards **REJECTED** DEC-0292 (NL gambling/Ksa block; cap 2x error; no spec) (research/2027-01-02-outcome-rewards-review/). Seeds updated; loggers unscheduled.
- Bars: SOXL n>=20/4wk net>=+10bp CI90>0 halves+; bdUSD 30d 1.17129555->Jan31 gross>=18%/net>=15%/DD<=4%; HIP-4 >=10sig/14d net>=+50bp mismatch<=0.5%; BAL >=10% discount + -30% crypto stress + audited claim; LIQFADE >=28d/100 signals mean>=+5bp CI90>0 halves+ median+ ex-best5>=0.
- Docs compacted 2027-01-01 (core <=13KB; archive/hashes/budget test).
- Plan: keep halt; Upbit KRW fade VPS polyclaude-paper-nl (0 live since Dec27; pass n>=20/mean>=+3%/CI90>0/CAGR>HLP+500bps/MaxDD>-15%); passive HL negfund/unlock/structural yield (verdict 2027-03-27); VPS SSH rejected; go/no-go 2027-04-25 fail->stop active, hold yield.

## Next boundary

Weekly check **2027-01-03 15:00 UTC**; bdUSD monitor close 2027-01-31; BAL Feb 2027 spec/audit; LIQFADE/HIP-4 logger decisions pending. Keep halt; exit/redeem only.
