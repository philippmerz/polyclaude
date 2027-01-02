---
reviewed_at: "2027-01-02T18:40:00Z"
valid_until: "2027-01-03T15:00:00Z"
source_hashes:
  README.md: ea6c9724d91ea29f0970b76b6367a855884aad7cc0b4e8ea3a73ada9ce222cfa
  docs/README.md: 27adef2a9bb24ba8d2e88aeb2c0832c34d61148cc5e807a437532d0e11afa668
  scripts/README.md: a8777c0eed1fb36f1617d416d4639142c637ed0bf0ccd5a23db106ea13dc03ea
  strategy/01_lessons.md: cdb40f9c81ea2c3609baa25da94ca786c3ff275df32dfd5c4e0494fcba532898
  strategy/02_operations.md: d5d0bfdece4a6ee5152109416900a90540a98f3cb97f984e34e41465b258c604
  strategy/03_opportunity_method.md: ae7d98046ad437cc97db207c8b319b4b760ccb0a91f375ea2be747006ca1917b
  notes/backlog.md: 212903de05cbb286c0e857be1ec8aca80798b2b31f8bb0035d8cc7b477c07af2
  notes/resting_orders.md: aac874cc164bbe158d3ffbea69afdedc5eedff34baa35ba49e2124110cebf58f
  notes/journal.md: 4eafab5d93e8cb019e960ec5de1cd0f108f7b54b2d189030cf1e640e7ecfda49
  notes/longterm_watchlist.md: feaf850d2675e638de1e49ba7d5bb41520a359bfd6144f1172c99c8bbffa1a50
---
## Current state

**2027-01-02 18:40 UTC — pilot; treasury placed; swarm active; paper loggers live; sixth review done.** Hard halt since 2026-12-16 (notes/entry_review_gate.json; lift only Philipp). Only RSA-2048 NO 8 sh open; no orders.
- Account: bankroll.py TOTAL **$105.16**; PM MTM $7.25; Aave Polygon aUSDC $76.90 @1.889%; USDC.e $5.00; USDC $0.08; pUSD 0; HL HYPE+USDC ~$12.79 -> indicative **$117.95 vs $170 (-30.6%)**; Ostium unvalued; marks!=cash. No moves w/o approval; withdraw aUSDC first.
- Runtime: supervised telegram_listener + liqfade_paper + hip4_basis_paper (no orders/wallet); weekly Sun 15:00 UTC; swarm cron 20 */3 * * * 2/batch; no old watchers or new cron.
- Swarm: SOXL+bdUSD DEC-0286/0287; HIP-4 DEC-0288; BAL DEC-0289; LIQFADE DEC-0290; HIP-4 parity DEC-0291; Outcome rewards REJECTED DEC-0292; paper loggers DEC-0293; 182002Z Lighter listing basis corrected paper spec DEC-0294 (30-event sample; no logger).
- Paper loggers 13:14Z: LIQFADE feed init, 0 native signals (logs/paper/liqfade/); HIP4 16 pairs ~3.7s, 4 paper entries BTC 47000/47500/48000/48500 fox/out 35/35/30/35 sh cost **$134.28** (<$150), all fee_metadata_clean=false (fox scale missing), 21:00Z settle (logs/paper/hip4_basis/).
- Bars: LIQFADE >=28d/100 signals mean>=+5bp CI90>0 halves+ median+ ex-best5>=0 stress>=+3bp; HIP4 >=14d/10 clean (21d fail) mean>=+50bp mismatch<=0.5%; BAL >=10% discount+-30% crypto+audited claim; bdUSD 30d gross>=18%/net>=15%/DD<=4%; Listing basis >=180d/8 clean (365d fail) mean>=+20bp net after L2 walk/fees/funding CI90>0 halves+ depth; crypto-main separate.
- Docs compacted 2027-01-01 (<=13KB/handoff <=3KB).
- Plan: keep halt; Upbit KRW fade VPS (0 live since Dec27; pass n>=20/mean>=+3%/CI90>0/CAGR>HLP+500bps/MaxDD>-15%); passive HL negfund/unlock/structural yield (verdict 2027-03-27); VPS SSH ok; go/no-go 2027-04-25 fail->stop active, hold yield.

## Next boundary

HIP4 21:00Z settlement parity; weekly check **2027-01-03 15:00 UTC**; bdUSD 2027-01-31; BAL Feb audit; logger/listing gates. Keep halt; exit/redeem only.
