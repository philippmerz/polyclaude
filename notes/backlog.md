# Current backlog — 2027-01-01 pilot mode

- **Halt:** keep the entry halt until Philipp explicitly lifts it
  (`notes/entry_review_gate.json`); no new Polymarket BUYs. Exit/redemption
  management only.
- **Active paper test:** Upbit KRW listing pump-fade logger on VPS
  `polyclaude-paper-nl`. Pass bar: n≥20 clean primary trades, mean ≥ +3%/trade,
  CI90 low > 0, CAGR > HLP + 500 bps, MaxDD > −15%, then Philipp's decision.
- **Passive loggers:** HL negfund, HL unlock, structural yield (verdict
  2027-03-27). Leave on VPS; no local daemons.
- **VPS access:** box SSH to `polyclaude-paper-nl` currently rejected
  (`Permission denied (publickey)`); operator to restore key if remote weekly
  status should be pulled from this box.
- **Treasury (done 2027-01-01):** **76.90 aUSDC** in Aave V3 Polygon native USDC
  (~1.889% live APY) after unwrapping 47.99 pUSD and swapping 76.99 USDC.e to
  native USDC; **~5.00 USDC.e** float + ~0.08 USDC remain liquid. pUSD 0. HL
  untouched; HLP not used (no vetted deposit/withdraw writer; complexity not
  worth the extra yield at this size). Review weekly; withdraw before approved
  use; no further moves without Philipp approval.
- **Go/no-go:** 2027-04-25 post-mortem. If no paper strategy passes, stop
  active trading and hold passive yield.
- **Process:** minimal pilot mode since 2027-01-01 — one listener daemon, one
  weekly Sunday 15:00 UTC check, no watchers/scans/hunts.
