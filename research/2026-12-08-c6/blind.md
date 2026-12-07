# C6: holders-revenue screen of protocols NOT yet in protocol_research.md. Blind fairs written ~00:10 CET 8 Dec, before any price lookup.
Screen: DefiLlama dailyHoldersRevenue, 30d ≥ $0.3M, not yet seen. Picked USUAL (revenue is rising) and FLIP (rising volume, FLIP 2.1 pending). Supplies come from CG supply fields only; no price was printed.

## FLIP (Chainflip)
- Holders revenue (DefiLlama): Jun–Nov $0.21/.19/.27/.31/.40/.48M per month, rising. Q3 fees were a record $3.3M. Burned 2.35M FLIP in Q3 against 0.352M/month emissions, so net deflation ~0.43M/month (~6%/yr of 86.1M).
- FLIP 2.1 is shipped but NOT active. When it activates: fixed supply, and fee buys go to stakers instead of being burned. Roughly neutral for value.
- Fair = ~$5.5M/yr holders revenue × 10 (rising-volume infra; bear-market multiple of 6–14) = $55M, which is **$0.64/FLIP** (range $0.38–0.90).
- LEAK disclosed: after writing the fair I saw that $1.0M of Q3 revenue bought 2.35M FLIP, which implies an average Q3 buy price of ~$0.42. Fair left unchanged.

## USUAL
- 30% of revenue goes to USUALx holders in USD0; 70% goes to the treasury (buybacks are discretionary). Emissions are 1.35M/day (~493M/yr, ~25% of 1.98B circulating; max 3B) and run to Jun 2028.
- Holders revenue: Nov $0.28M; first week of Dec $0.33M (probably a lumpy weekly payout). Run-rate ~$3.4M/yr; total protocol revenue ~$11M/yr.
- Fair = holders revenue / (required 15% + 25% dilution) = $8.5M. Add treasury optionality of ~$4M, giving ~$12M, which is **$0.006/USUAL** (range .003–.015).

## Reveal (~00:11 CET): CoinGecko simple price
- **FLIP $0.172** (mcap $14.8M, 24h volume $55k). Blind fair $0.64. The gap is explained by the **21 Nov 2026 vault exploit**: $12M stolen and the network in Safe Mode. December revenue is $0. Incident Report Part 3 (7 Dec) says relaunch work runs another ~2 weeks or more, and the plan for socialising the $12M loss is still unpublished. That loss is ~80% of mcap; if it's covered by minting FLIP, supply could double. The trailing revenue in my blind fair is stale, which is a methodology miss: I screened on 30d revenue without a check for incidents.
  - Post-hack fair: P(relaunch by Q1) ~.7 × revenue at ~40% of before × 8 = ~$18M. Minus the loss-recovery dilution, that gives **$0.10–0.25**. Price sits inside that range.
  - Not tradable either way: there's no HL perp, and only thin Ethereum DEX liquidity. **KILL / WATCH.** Trigger: the loss-recovery plan says no FLIP mint (losses covered by the Labs treasury) AND swaps relaunch with daily volume ≥ $5M. Then re-run the fair from 2026-Q3 revenue × .6.
- **USUAL $0.00984** (mcap $19.5M). Blind fair $0.006, so the price is 1.6× fair (rich). HL perp exists: funding +0.00125%/h (~11% APR to shorts), OI $1.06M.
  - Over 365d, USUAL/BTC is −36%, but it has risen since Aug (0.45 to 0.64). 365d vol is 84%.
  - Short thesis: ~25%/yr dilution plus 11% funding, about +3%/month expected, against ~24% monthly vol. Edge/vol ~0.12, so not robust; a single treasury-buyback headline wipes it out. **KILL.**
- Lesson for the screen: subtract incident and halt states before valuing on trailing revenue. Check DefiLlama `hacks` or the protocol blog first.
