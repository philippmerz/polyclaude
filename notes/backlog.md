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
- **Treasury:** idle-cash yield proposal pending operator decision (pUSD ~$48
  is idle; Aave/HLP options). Do not move funds without approval.
- **Go/no-go:** 2027-04-25 post-mortem. If no paper strategy passes, stop
  active trading and hold passive yield.
- **Process:** minimal pilot mode since 2027-01-01 — one listener daemon, one
  weekly Sunday 15:00 UTC check, no watchers/scans/hunts.
