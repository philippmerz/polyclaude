# C15 decision memo: BTC "touch $40k by year-end", Polymarket YES + Hyperliquid HIP-4 NO (cross-venue arb). Written 00:53 CET, 8 Dec 2026
**Status: CANDIDATE (hedged pair). No order placed.** The single-venue gate (`polyclaude_enter.py`) can't price a hedged pair. It SKIPs the PM leg alone as a directional bet (7c vs 10c haircut), which is expected. Approving this means approving the PAIR by hand.

## The two contracts (same event)
- **Polymarket** `will-bitcoin-dip-to-40000-by-december-31-2026-593-522-842-874-931-776-991-167-531-959` (market 1339768):
  - Resolves YES if any **Binance BTC/USDT spot 1m candle Low ≤ $40,000**, from 24 Nov 2025 to 31 Dec 2026 23:59 ET (= 1 Jan 04:59 UTC).
  - The low since creation is $40,832.87 (4–5 Dec wick), so the market is still open.
- **Hyperliquid HIP-4** outcome 59652, `priceTouch` `perp:BTC|BTC-USDC perp mark|seconds:3|target:40000|time:20270101-0000`:
  - Resolves YES if the HL BTC perp **mark** touches $40k (3-second rule) before 1 Jan 00:00 UTC.

## Fair value (price-blind) vs price
- **Blind fair (C4, written before any book):**
  - P(touch 40k) = .44, from the Deribit smile (σ .889 at the 40k strike, T .066y).
  - The C12 ATM-vol fair is .36, with a range of .22–.48.
- **The arb doesn't depend on that fair.** At 00:52 CET:

| Leg | Price | Size | Effective cost/share |
|---|---|---|---|
| PM YES ask | .369 | ×1,034 | .3713 after the 0.23c fee |
| HL NO ask (side 1) | .5455 | ×800 | about .5469 after the ~0.14% close/settle fee |

- **Pair cost .918, so 8.2c is locked per pair** if both venues agree on the outcome.

## Resolution-mismatch risk (the only real risk)
Most of the mismatches **favor this pair**:
1. **Binance spot 1m Low vs HL mark.** Spot lows include wicks. HL mark is a median (oracle/CEX/book), which is smoother than HL trade prints.
   - HL perp *trades* printed $40,806 vs Binance spot $40,832 at the 4–5 Dec low.
   - HL 1m trade lows sat below Binance in 59% of minutes, by at most −0.7% (`basis.json`).
   - Mark history isn't public, so this check is a lower bound on how well behaved the mark is.
2. **"seconds:3" on HL** makes an HL touch harder. Favorable.
3. **PM's window runs 5h longer** (to 04:59 UTC). Favorable.

**The loss case:** HL mark ≤ $40k while Binance spot never prints ≤ $40k. That needs BTC's 24-day minimum to land in roughly the $40.0–40.3k band (about 2%, from the touch-ladder slope) AND HL's mark to run lower than Binance spot (at most half the time, and less for a median mark). So P ≲ 1%, costing ~0.9c. The mirror case (Binance wicks, HL doesn't) pays 2.0 and adds about +1c.
**Robust edge ≈ 8.2c − 1c = 7c. That clears the 4c PM bar.**

## Liquidity, size and EV
- **Depth:** PM 1,034 at .369; HL 800 at .5455. Depth is not the constraint.
- **Cap:** 5% of the ~$128 account = $6.4 total, so **7 pairs**:
  - PM 7 YES ≤ .370: about $2.60 (pUSD available ~$9.7)
  - HL 7 NO ≤ .547: about $3.83
- **Locked P&L ≈ +$0.57** (a 9% return over 24 days).
- **Precondition:** if HL enforces a $10 minimum order on outcomes, the smallest pair is 19 NO ($10.4) + 19 YES ($7.0), about $17.4 (14% of the account). That's acceptable only because the pair is hedged; it's the user's call.
- **Leg risk:** place the HL leg first (deeper, 800 at the price), then the PM leg at ≤ .372. If PM moves away, unwind the HL NO (cost is the spread, ~1c).

## Invalidation and re-check before entry
- Re-check both books. Proceed only if PM YES eff + HL NO eff ≤ .955 (lock ≥ 4.5c).
- If BTC trades < $41k before entry, both legs are near settlement. Abort if the books are stale.
- Re-read both rule texts: the HL outcome description string, and that PM still uses Binance spot 1m Low.
- If HL changes the mark definition or the deployer fee scale (now 1.0), re-price.

## Venue and legality
- **PM:** historical memo only; Polymarket is not available to NL residents (new entries halted).
- **HL:** HL ToS bar US persons; the owner is NL-resident, so access is legal. HL needs USDC on HL (via Arbitrum bridge, no KYC). Don't use scripts/across_bridge.py from this research; use the existing sanctioned funding path. No sanctioned counterparties.
- **Cluster:** this pair is direction-neutral, so it adds no exposure to `crypto-crash-dec26`.

## Secondary leg (same structure, smaller and less verified): HYPE dip to $50
- **PM** `will-hyperliquid-dip-to-50-by-december-31-2026-from-june-8-456` (Binance **futures** HYPEUSDT 1m Low): YES ask .55 ×50.
- **HL** outcome 60043: NO ask .3665 ×120.
- **Pair .9165, plus ~.004 fees: lock ~7.9c.**
- **Not verified:** the Binance futures basis vs HL mark (fapi is geo-restricted from the box), and HYPE's home venue is HL, so the basis could cut either way.
- **Verdict:** WATCH only, or at most 5 pairs inside the same $6.4 cap.
