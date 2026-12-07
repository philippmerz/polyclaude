# C11: data-resolvable year-end PM crypto markets. BLIND fairs written ~00:34 CET 8 Dec, before ANY book was pulled.
Data in data_now.json, data_now2.json and dvol_model.json (pulled ~00:30–00:34 CET). 24 days left.
| Market | Current data | Blind P(YES) |
|---|---|---|
| BTC Vol Index (BVIV) dip to 45 by 31 Dec | DVOL 77.5 after the 5 Dec spike (132). Pre-crash base 50–53. AR(1) MC says .054; spike decays faster, so blend | .09 |
| BVIV dip to 40 / 35 | MC .016 / .0035 | .025 / .006 |
| BVIV dip to 30 "in 2026" | MC .0005; 365d low 33.1 | .002 |
| ETH Vol Index (EVIV) dip to 60 / 55 / 50 / 45 | ETH DVOL 81.8. MC .24 / .11 / .04 / .012 | .28 / .13 / .05 / .015 |
| Total crypto mcap dip to 1.5T in 2026 (CG daily) | 1.7656T, so −15.0%. σ 60–75%, daily-obs barrier shift | .28 |
| Total mcap hit 3.25T / 3.5T / 3.75T / 4T | +84% or more | .001 each |
| HIP-3 OI hit $5B in 2026 (Artemis total) | xyz 3.75–4.40B (DefiLlama). xyz max 4.54B on 17 Aug; market still open, so Artemis max < 5B | .10 |
| HIP-3 OI $6B / 7B / 8B / 9B / 10B | | .02 / .006 / .003 / .002 / .001 |
| BTC fee share ≥ 3% any day in Dec (Bitbo) | Dec 1–7 max 2.48% (5 Dec crash day, mempool calc). Bitbo method may differ | .10 |
| Aave V3 USDC (Eth) supply APY ≥ 10% in 2026 | 3.2% now; 2026 max 12.6% (20 Apr) | .03 |
| PumpSwap monthly vol ≥ $20B | Dec run-rate ~$4.5B; Aug 19.99B (just under) | .002 |
| fomo fees ≥ $100M | DefiLlama cumulative already $106.4M, so should be YES unless the counting window differs | .93 |
| fomo fees ≥ $150M | +$44M needed at ~$0.3M/day | .003 |
| Stablecoins ≥ $500B / USDT ≥ $200B | 283B / 172B | .001 / .001 |
| USDC ≥ 50% of USDT (CG daily mcap) | 40.2% | .003 |
| United Stables ≥ $3B | 1.61B | .03 |
| USD1 depeg (Pyth, 24h all-highs < .98) | CG .9988; Nov-28 wick .96; WLFI crisis | .03 |
| USDC / USDS / DAI / PYUSD / GHO / USDTb / USDe / USD0 depeg | | .003 each (USDe .006, USD0 .01) |
| BTC dominance (TV BTC.D) ≥ 70% | CG 54.6% | .003 |
| El Salvador ≥ $1B BTC | ~7.5k BTC × $59k ≈ $0.44B | .002 |

## Books (00:36–00:39 CET) vs blind, and verdicts
- **Total mcap dip to 1.5T: NO ask .545 × 20 vs fair .75. Robust (−10c) edge 10c. CANDIDATE.** Memo: MEMO_total_mcap_dip_1p5T_NO.md.
- BVIV dip 45 / 40 / 35: the Volmex hourly series has a **glitch low of 39.79** in the 4 Dec 23:00 UTC hour, but the 1-min series min is 49.84 (2 Dec). The resolution is ambiguous: YES ask .966 / NO ask .82 on dip-45. If the glitch counts, YES. **KILL** (no-edge ambiguity). Dip-35: NO .971 vs fair .994 = 2.3c. KILL.
- EVIV: the 1-min candle at 4 Dec 23:45 UTC has **low 53.02** (glitch), so dip-60 and dip-55 are probably already YES under the literal rules.
  - Dip-60: YES ask .875 vs ~.92. Dip-55: YES ask .849 vs ~.88. Both ≤ 4.5c with correlated glitch-validity risk. KILL.
  - Dip-50: NO .987 vs fair .95, overpriced. Dip-45: NO .987 vs .985. KILL.
- Total mcap up-legs: NO .984–.993 vs ~.999. ≤ 1.5c. KILL.
- HIP-3 OI $5B: NO ask .994 vs fair .90. The market is MORE confident than me (YES ask .056); no NO edge. YES at .056 vs my .10 is 4.4c raw, but it fails a 10c haircut. KILL. $6B–$10B: NO .992–.995 vs .98–.999. KILL.
- BTC fee share 3%: YES ask .99 / NO ask .99, so it was likely already met on Bitbo (method differs from my mempool calc). KILL.
- Aave USDC 10%: NO .95 × 5, .96 × 50 vs .97. 1c. KILL.
- PumpSwap $20B: NO .97 vs .998 (2.8c). KILL. fomo $100M: YES ask .975–.979 vs .93, already done if the counting is right; no edge. fomo $150M: NO .989 vs .997. KILL.
- Stablecoins $500B: NO .986 vs .999 = 1.3c. USDT $200B: NO .969 vs .999 = **3c**, just below the bar. USDC 50%: NO .97 vs .997 = 2.7c. United Stables $3B: NO .989 vs .97, overpriced. KILL.
- Depegs:
  - USD1 NO .969 vs .97: none.
  - **PYUSD NO .97 vs .997: 2.7c. YES ask .266?!** That's a thin YES offer; the YES bid is .03. No.
  - USDS NO .979 × 17 vs .997: 1.8c. USD0 .97 vs .99: 2c. USDTb .97 vs .997: 2.7c. USDC/USDe/DAI/GHO: NO .988–.992 vs .994–.997, ≤ 1c. KILL.
  - A basket of 3c NO legs (USDT 200B, USDC 50%, PYUSD/USDTb depeg, PumpSwap) yields ~2.8% in 24 days; that's carry, not edge.
- BTC.D 70%: NO .989 vs .997. El Salvador: NO .994 vs .998. KILL.
