# Q1 (afternoon hunt) — Micron FQ1-27 segment ladders on Polymarket — BLIND section
Written: 2026-12-09 ~14:20 CET, BEFORE pulling any Polymarket book for these ladders.
Niche: company-guidance-anchored KPI ladders (segment revenue DRAM/NAND, adjusted gross margin), resolved on Micron's own 17 Dec 2026 (after close) earnings materials.
Different from O13 (earnings "beat consensus" binaries, backtest falsified) and P1 (GPU rental index): here the anchor is the company's own guidance midpoint plus segment mix.

Events:
- will-micron-q1-dram-revenue-be-above (strikes $42/44/46/48/50B)
- will-micron-q1-nand-revenue-be-above (strikes $16/17/18/19B)
- micron-q1-adjusted-gross-margin (brackets <82.5, 82.5–85, 85–87.5, 87.5–90, 90–92.5, 92.5+)

## Fundamentals (no PM prices seen)
- FQ1-27 guidance (30 Sep 2026 8-K): revenue $61.5B ± $1.5B; non-GAAP GM ~86.25% (GAAP ~85.95%). Management: FQ1 = GM floor for FY27 (incentive comp).
- Track record vs own guidance midpoint:
  - FQ3-26: guide $33.5B → actual $41.46B (+23.7%)
  - FQ4-26: guide $50.0B ± 1.0 → actual $54.229B (+8.5%); GM guide ~86% → actual 87.0% (+1.0pp)
  - Beats decelerating but still large; supply allocated, customers prepaying ($12.75B deposits).
- Segment mix: FQ3-26 DRAM $31.3B (76%); FQ4-26 DRAM $39.771B (73.3%), NAND $14.102B (26.0%).
- Intra-quarter pricing: DRAMeXchange 30 Nov — DDR4 contract +1.8% (8th monthly rise, momentum fading); 128Gb MLC NAND contract −8.0% (first decline in 23 months). TrendForce cut 4Q26 NAND contract forecast to +8–13% (from +15–20%), 1Q27 flat to −5%. BofA: NAND spot −20% since Oct; enterprise SSD contract flat/up. Micron exited most mobile NAND; data-center SSD > 2/3 of NAND.
- Street: revenue consensus ~$61.9B (SA), non-GAAP EPS est $38.26 vs guide $38.15.

## Model
Total revenue FQ1-27: lognormal-ish, median $63.5B (+3.3% vs guide; smaller than prior beats because price momentum fading), 80% range $60.5–67B.
DRAM share: 73–76%, centre 74.5% (NAND weaker → DRAM share up).
NAND share: 23.5–26.5%, centre 25%.
DRAM $: median ≈ 47.3B, sd ≈ 2.4B → P(>42) .985, P(>44) .92, P(>46) .70, P(>48) .39, P(>50) .13.
NAND $: median ≈ 15.9B, sd ≈ 1.3B → P(>16) .47, P(>17) .20, P(>18) .055, P(>19) .01.
GM: guide 86.25%; last q beat +1.0pp; mgmt calls FQ1 floor but cites comp costs. Centre 86.8%, sd ~0.9pp.
  <82.5 .00 / 82.5–85 .03 / 85–87.5 .74 / 87.5–90 .22 / 90–92.5 .01 / 92.5+ .00

## Monte Carlo (400k draws, seed 1) — BLIND FAIR (YES)
DRAM median $47.3B: >42 .999 | >44 .975 | >46 .777 | >48 .345 | >50 .064
NAND median $15.9B: >16 .443 | >17 .114 | >18 .012 | >19 .000
GM (N(86.8,0.9)): <82.5 .00 | 82.5–85 .02 | 85–87.5 .76 | 87.5–90 .22 | 90–92.5 .00 | 92.5+ .00
(Hand estimates before MC: DRAM >46 .70, >48 .39; NAND >16 .55 — MC is the recorded blind fair.)

## BOOK (CLOB ~14:30 CET, pulled AFTER the blind fairs; fairs NOT revised)
| Market | Blind YES | YES bid (size) | YES ask (size) | NO ask |
|---|---|---|---|---|
| DRAM >42 | .999 | .841 (9) / .84 (101) | .99 (9) | .159 |
| DRAM >44 | .975 | .87 (121) | .95 (122) | .13 |
| DRAM >46 | .777 | .38 (8) | .88 (62) | .62 |
| DRAM >48 | .345 | .11 (39) | .53 (43) | .89 |
| DRAM >50 | .066 | .05 (18) | .53 (51) | .95 |
| NAND >16 | .443 | .63 (15) / .62 (200) | .90 (20) | **.37 (15) / .38 (200)** |
| NAND >17 | .114 | .23 (5) | .89 (5) | .77 |
| NAND >18 | .012 | .13 (100) | .29 (28) | .87 |
| NAND >19 | .000 | .067 (40) | .164 (8) | .933 |
| GM 85–87.5 | .76 | .72 (120) | .75 (62) | .28 |
| GM 87.5–90 | .22 | .13 (63) | .27 (54) | .87 |
Taker fee 0.05·p·(1−p) ≈ 1.2c at .37. Event liquidity ~$1.7–2.2k, event volume ~$5k each. Books are MM seeds with 20–50c spreads.

## Sensitivity (labelled; not a price revision)
NAND >16 P(YES) by scenario: base .44 | Micron beats its guide by FQ4's +8.5% → .76 | NAND share stays at FQ4's 26% → .73 | both → .94 | no beat + NAND 24% → .05.
DRAM >46: base .78 | beat .98 | guide-midpoint + 73% share .28.

## Verdict: NO TRADE (dead end for now)
- NAND >16 NO: taker at .37 (+1.2c fee ≈ .382) vs blind fair NO .557 → ~17c on paper, but only 15 sh at .37 (~$5.6), and the fair swings from .06 to .95 across reasonable beat/mix scenarios. Not robust. A resting NO bid would fill when someone sells NO on news of strong NAND/enterprise-SSD pricing, i.e. adverse selection → no maker bid.
- DRAM >44 YES: ask .95 vs blind .975 → 2.5c, under the bar, and the no-beat scenario gives .76.
- GM: market brackets sit inside my distribution (.72/.75 vs .76) → efficient.
- Repeatable angle: guidance-anchored KPI ladders. Re-check after any Micron pre-announcement; otherwise the 17 Dec print resolves them.
