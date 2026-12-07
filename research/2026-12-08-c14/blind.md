# C14: HIP-3 extreme funding as carry (written ~00:50 CET 8 Dec, before pulling any history)
Snapshot (metaAndAssetCtxs):
- xyz:BRENTOIL −88.5% APR, xyz:CL −32.9%
- xyz:SKHX −115% (io:SKHX −125%)
- io:IONQ −125%, para:UNITREE −105%, mkts:BVIV −149%, io:PRL +110%
Hunch: a pair or hedge that receives the extreme funding (e.g. long BRENT perp / short CL perp, ~+55% APR; long SKHX / short MU, ~+128%) earns it as free carry.
BLIND prior: NOT free. Funding mostly compensates an expected oracle move: futures roll in backwardation for oil, the KRX open gap for SKHX, BVIV decay. Expected net ≈ 0 ± 20% APR.
Bar: backtested pair return (price + funding) > +30% APR with weekly t > 2.5 over ≥ 60d, the same sign in both halves, and enough OI/depth for a $6 ticket.

## Result (~00:53 CET): 120d of hourly HL funding + 1h candles
| Position | Funding | Return incl. funding | t | Halves |
|---|---|---|---|---|
| Long xyz:BRENTOIL (funding only) | mean −35.7% APR, persistent; long receives 31.8% | — | 2.65 | — |
| Long xyz:BRENTOIL (total) | | +63% APR | 0.87 | H2 −0.11%/wk |
| **Pair long BRENTOIL / short CL** | | **+23.6% APR** | **1.13** | H1 +0.97%, H2 −0.07%/wk |
| Long SKHX / short MU | | +38.9% APR, sd 5.9%/wk | 0.51 | — |
- Pair sd for Brent/CL is 1.6%/wk; the funding differential is only ~15% APR.
- SKHX's −115% is a one-day spike (120d mean +7.9%).
- Prior ("funding compensates expected oracle moves; net ≈ 0 ± 20%") roughly holds. Bar (> 30% APR, t > 2.5, both halves) NOT met. **KILL.**
- WATCH: Brent/CL carry if BRENTOIL funding stays ≤ −30% APR for 8 more weeks AND the pair H2 turns positive. Re-test mid-Feb.
