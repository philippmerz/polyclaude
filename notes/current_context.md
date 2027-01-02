---
reviewed_at: "2027-01-02T13:18:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  docs/README.md: 27adef2a9bb24ba8d2e88aeb2c0832c34d61148cc5e807a437532d0e11afa668
  scripts/README.md: a8777c0eed1fb36f1617d416d4639142c637ed0bf0ccd5a23db106ea13dc03ea
  strategy/01_lessons.md: cdb40f9c81ea2c3609baa25da94ca786c3ff275df32dfd5c4e0494fcba532898
  strategy/02_operations.md: 6d3754721d9fe70d5748e38e74a17ae4625ebde8d550427a0a6e845465070dd2
  strategy/03_opportunity_method.md: ae7d98046ad437cc97db207c8b319b4b760ccb0a91f375ea2be747006ca1917b
  notes/backlog.md: bd28d33e2c19b874aa6dc0bad080d4d10f8454d18aa9faef875d9bc38f041383
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: abc2888e4f100c86fd6fb0016ed2c94a0052f971a0e8449e28b0aebd9e60ee79
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-02 13:18 UTC — pilot; treasury placed; swarm active; read-only forward paper loggers live.** Hard halt since 2026-12-16 (notes/entry_review_gate.json; lift only Philipp). Only RSA-2048 NO 8 sh open; no orders.
- Account: bankroll.py TOTAL **$105.16**; PM MTM $7.25 (RSA $6.92+dust $0.33); Aave Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD 0. Whole acct adds HL HYPE+USDC ~$12.79 -> indicative **$117.95 vs $170 (-$52.05,-30.6%)**; Ostium unvalued; marks!=cash.
- Treasury DEC-0285: pUSD->USDC.e->native; 76.90 Aave Polygon. No moves w/o approval; withdraw aUSDC first.
- Runtime: supervised daemons telegram_listener + read-only liqfade_paper + hip4_basis_paper (no orders/wallet); weekly Sun 15:00 UTC; swarm cron 20 */3 * * * 2/batch; no old watchers.
- Swarm: SOXL+bdUSD DEC-0286/0287; HIP-4 DEC-0288; BAL DEC-0289; 092001Z liqfade DEC-0290 + HIP-4 parity DEC-0291; 122001Z Outcome rewards REJECTED DEC-0292; **paper loggers live DEC-0293**. Seeds updated; no orders.
- Paper loggers 13:14Z: LIQFADE feed init, 0 native signals (logs/paper/liqfade/); HIP4 16 pairs ~3.7s, 4 paper entries BTC 47000/47500/48000/48500 fox/out 35/35/30/35 sh cost **$134.28** (<$150), all fee_metadata_clean=false (fox scale missing), 21:00Z settle (logs/paper/hip4_basis/).
- Bars: LIQFADE >=28d/100 signals mean>=+5bp CI90>0 halves+ median+ ex-best5>=0 stress>=+3bp; HIP4 >=14d/10 clean (21d fail) mean>=+50bp mismatch<=0.5%; BAL >=10% discount+-30% crypto stress+audited claim; bdUSD 30d 1.17129555->Jan31 gross>=18%/net>=15%/DD<=4%.
- Docs compacted 2027-01-01 (core <=13KB/handoff <=3KB tests).
- Plan: keep halt; Upbit KRW fade VPS polyclaude-paper-nl (0 live since Dec27; pass n>=20/mean>=+3%/CI90>0/CAGR>HLP+500bps/MaxDD>-15%); passive HL negfund/unlock/structural yield (verdict 2027-03-27); VPS SSH rejected; go/no-go 2027-04-25 fail->stop active, hold yield.

## Next boundary

Weekly check **2027-01-03 15:00 UTC**; 21:00Z HIP4 settlement parity; bdUSD close 2027-01-31; BAL Feb audit; LIQFADE/HIP4 gates. Keep halt; exit/redeem only.
