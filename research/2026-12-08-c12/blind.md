# C12 PM price-touch ladders (2026 + December), blind fairs in fairs.json (written 00:41 CET before any book). GBM continuous touch, σ = 85/15 blend of max/min(30d,90d) HL daily realized vol; band σ×0.75 and σ×1.3; 'done' = touched since event start per HL daily candles. Bar: YES p_lo − ask ≥ 4c, or NO (1−p_hi) − ask ≥ 4c; done legs: YES ask ≤ .95 (UMA carry, needs a source check).

## Result (~00:46 CET)
- 316 legs priced (books.json).
- **Methodology error caught:** my "done" flag used the event start, but many legs are rolling re-listings (`-from-june-8`, `-from-december-5`, …). recheck.py re-ran each against its own market start on Binance 1h data: none of the 36 flagged legs is actually done. Near-money legs re-priced with the same GBM (post-book, mechanical; disclosed) are all within the σ band. No edge.
- Deep-OTM crash legs looked rich under GBM: ETH 1000/900/800, XRP .40, AVAX 3, ENA .04, PUMP .001 had NO asks .83–.95 vs GBM robust 4–6c.
- Fat-tail check: pooled Binance alts 2020–26, P(24d low ≤ strike), unconditional and after a ≥20% 7d drawdown:
  | Leg | Drop needed | Empirical P | NO fair | NO ask |
  |---|---|---|---|---|
  | ETH 1000 | −31% | .17–.19 | ~.82 | .826 |
  | ETH 800 | | .06 | .94 | .927 |
  | ETH 900 (Dec) | | .11 | | .905 |
  | XRP .40 | | .047 | | .937 |
  | AVAX 3 | | .054 | | .90 |
  | ENA .04 | | .032 | | .915 |
  | PUMP .001 | | pooled .027; PUMP's own 24d −57% frequency .056 (it traded down to .000411 before) | | .899 |
  - Every leg has raw edge ≤ 5c and none survives a 2× tail haircut.
- **KILL.** Lesson: GBM touch understates post-crash tails by 3–4×. PM crash legs are roughly fair against empirical fat tails.
- Cross-check of the C11 1.5T candidate: that fair (.25) already used empirical post-crash BTC data, not GBM alone, so it stands. The non-stable total is BTC-dominated, and the $283B stable floor dampens it.
