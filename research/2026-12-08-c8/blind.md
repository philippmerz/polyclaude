# C8: short new HL perp listings after TGE (written ~00:24 CET 8 Dec, before any data)
Hunch: newly TGE'd tokens bleed for 30–60 days. Airdrop recipients sell, there are market-maker loan unwinds, and float expands. HL lists perps quickly, so shorting is accessible, but crowded shorts pay funding.
BLIND prior: excess vs BTC from listing day+1 to +30 is −15% ± 10%. Short pays −3% funding (shorts pay when funding is negative). Net ≈ +10% per event, but very fat-tailed: a squeeze can be +100%.
Bar: net short > +8% per event with t > 2.5 clustered by month, the same sign in both halves of the sample, and a worst-decile loss the account can survive at 5% size. Otherwise KILL.

## Result (~00:45 CET), study.py + liq.py: 59 HL perp listings since Jan 2025 (delisted ones included), short from listing+1 for 30d
- Close-to-close, vs BTC: excess −19.5%, funding −2.2%, so net short +17.3%/event. Median +30%, hit rate 81%, t=1.87, t_month=2.21. H1 +14.4% (n43, t 1.2); H2 (≥Oct 25) +25% (n16, t_month 3.3).
- Realistic version (isolated margin, liquidation on intrawindow daily highs, unhedged):
  | Leverage | Return on margin | t | Liquidated |
  |---|---|---|---|
  | 1x | +10.0% | 1.24 | 12/59 |
  | 0.5x | +4.5% | 0.89 | — |
  | 0.33x | +3.0% | 0.76 | — |
- Tails (HEMI +837%, AVNT +572%, IP +267%, FOGO +268% max-up) eat the median. No control for general alt-beta bleed in 2025–26, which would shrink it further.
- Prior (+10% net, fat-tailed) roughly confirmed. Bar (> +8% with t > 2.5 in both halves, survivable tails) NOT met. **KILL as a strategy.**
- WATCH: re-test in Q2 2027 with more H2 events, adding a BTC/alt-basket hedge and a stop at +60%.
