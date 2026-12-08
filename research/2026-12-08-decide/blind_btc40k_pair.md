# BTC "dip to $40k by 31 Dec" — PM YES + HL HIP-4 NO cross-venue pair (re-check 23:05 CET 8 Dec)
Rules: PM = Binance BTC/USDT spot 1m candle Low ≤ 40,000 (24 Nov 2025 14:00 ET → 31 Dec 23:59 ET); HL HIP-4 outcome 59652 = HL BTC perp MARK touches 40k (3-second rule) before 1 Jan 00:00 UTC.
Own directional fair (blind, before books): BTC 47.4k (HL mid), barrier −17.0%, 23 days, continuous monitoring. σ .75 ATM → .37; σ .85 (40k smile) → .43. **Fair YES ≈ .40.**
Live books 23:05: PM YES .36 (25 sh) → eff .3623; HL NO (#596521) ask .60934 (18) / .61 (601) → eff ≈ .6102 incl. ~0.14% fee.
**Pair cost ≈ .9725 → lock ≈ 2.7c < 4c bar and below the memo's own ≥4.5c re-entry line.** The 8.2c lock from 00:52 CET is gone (HL NO repriced .5455 → .61).
Directional PM YES alone: edge ~4c gross vs fair .40, robust negative → gate SKIP.
Access/fill blockers even if the lock returned: (1) HL HIP-4 orders need an SDK resolver patch (untested signing path); (2) HL collateral is 0.70 USDC + 0.17 HYPE (~$10), so the HL leg means selling HYPE or bridging; (3) a possible $10 HL minimum would force ≥19 pairs (~$17.6, >5% cap).
VERDICT: SKIP. Re-open if pair eff. cost ≤ .955 AND the HIP-4 order path is patched and tested with a $10-min dry run.
