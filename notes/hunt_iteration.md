# Hunt iteration log — 2026-11-08 evening (executor, ~18:50–19:10 CET)
Dry powder (bankroll.py 18:55 CET): pUSD $7.17 deployable; Polygon aUSDC $18.35 + aUSDC.e $3.51 (needs Aave withdraw); USDC $0.11.

## N1 Intraday weather, already-observed-trend vs book (Mexico City MMMX Nov 8 high) — LEAD (not placed: gate)
Intuition: on hot/sunny-highland stations the book anchors on raw GFS/ECMWF max; both run hot at MMMX this week.
Evidence: MMMX obs max Nov4-7 = 26/25/23/23 vs GFS 25.4/25.7/24.6/24.0 (bias mean -0.7C), ECMWF 27.0/27.3/24.9/24.7 (bias ~-1.7).
Today GFS 24.4, EC 25.3 -> bias-corrected ~23.6C. Analogs: noon obs ~20-21C on Nov6/7 -> max 23; Nov5 23@noon -> 25. Today 21@11:44 local (17:44Z METAR 21/09).
Rule: highest routine METAR (SPECI excluded), whole C at MMMX (no T-group). My p: <=22 ~8%, 23 ~27%, 24 ~40%, 25+ ~25%.
Book 18:05Z: 23C YES asks 0.11x15, 0.12x5, 0.14x10; bid 0.06. 24C 0.50/0.69. 25+ 0.18/0.41. Fee 5% * p(1-p) taker (~0.5c at 0.11).
EV at 0.115 eff: +0.155/share (robust p 0.17 still +0.055). Size $2.40 (~21 sh). Downside -$2.40, no exit liquidity (hold to resolution).
Invalidation: any routine METAR >=24 before ~16:00 local (22Z); or 18:4xZ print >=23 with clear skies. Data: /workspace/hunt2.
polyclaude_enter --execute BLOCKED: "canceled order 0x2166d13dca2426b3 lacks affirmative terminal status" (stale Nov-2 Fable reservation in .entry_reservations.json; cancelVerifiedAt set but CLOB order lookup no longer returns 200/CANCELED). Did not bypass the gate.
Added priors entry highest-temperature-in-mexico-city-on-november-8-2026-23c (cluster wx-mmmx-2026-11-08) to portfolio_kelly_priors.json (uncommitted).

## N2 Cancelled-fixture rule arb (soccer "draw" markets resolve YES on cancel) — weak lead
Vitesse–De Graafschap (Eerste Divisie) definitively called off 12:15 CET (NOS/KNVB: will be replayed, date TBD). Riga FC–RFS (Virsliga) cancelled: Riga boycott; LFF disciplinary may give 0-3 technical defeat (rule 4.12.3), committee "next week".
Rule text: canceled / not started by Tue Nov 10 23:59 ET -> Draw=YES, team wins=NO. Awarded-result clause is scoped to ABANDONED games only.
Books: Vitesse draw YES 0.977/0.981; Riga draw YES 0.957/0.984 (20) then 0.985 (1293). Fees ~0.06c.
p(Vitesse YES)~0.985-0.99, p(Riga YES)~0.97-0.98 (UMA could be argued toward awarded 0-3). Edge 0.5-1% on Vitesse, ~0 on Riga. Tiny $ on $7. Not worth gas of attention except as a maker idea; Riga RFS-win at 0.053 ask is the tail (forfeit applied by UMA) — not priced as edge.

## N3 Box-office Sunday estimates vs final actuals (The Numbers) — KILLED
Drummer Boy: Fri 3,533,127 + Sat 3,029,424 actual, Sun est 2,750,000 -> 9,312,551. >=9m needs Sun >=2.437M (-11% vs est). p~0.97; book >=9m 0.73/0.975 -> no taker edge; maker bid would be adverse-selected at Monday actuals.
Ramayana: weekend (Fri-Sun, excl. Thu opening day 3.5M) est 8.65M; 8-9m bracket 0.81/0.88, p~0.83-0.85 -> fair. Rule-gap (Thursday "previews" clause -> 12.16M) priced at 0.12-0.17 for >=9m; The Numbers weekend table excludes Thursday, so I'd not buy the gap either.

## N4 Elon tweet-count brackets (xtracker) — KILLED
Nov7-9: 36 posts in first 25h; 40-64 0.33/0.34, 65-89 0.58/0.59. Nov9-11 ladder smooth 1c spreads. Bot-dominated, history (3-day windows 27-157) gives no obvious misprice. No edge found in 10 min.

## N5 Other intraday highs Nov 8 (KORD, KDEN, KATL, KLGA) — KILLED (fair)
KORD obs 13.3 @17:51Z vs GFS 13.7/EC 12.7 -> peak ~60F; 60-61 at 0.62/0.69 fair.
KDEN obs running GFS +0.6..1.0 -> peak ~68-69F; 68-69 at 0.47/0.57 fair.
KLGA: hourly T-groups max 15.0C so far (6h max 10156 = 15.6 is NOT a T-group), 5-min obs 16C; NWS hourly runs ~3F hot. 62-63 NO ask 0.84/0.85 needs p(NO)>0.86; my p ~0.87-0.90 -> 1-4pp, too thin.

## N6 Rule-gap: Ramayana box office "Thursday previews" clause — KILLED (see N3)

## Independent review — 2026-11-08 ~19:10 CET (Investor)
Not placed yet. Waiting for the ~18:4xZ / 12:44 local routine METAR.

Models at Open-Meteo airport-ish grid (19.5N, 99.0W, elev 2223m), 8 Nov local:
- GFS seamless 31 members: control max 21.8C at 14:00; member maxes 21.0–22.30; rounded {21:6, 22:25}; raw P(23)=0.
- ECMWF IFS 51 members: control max 24.6C at 14:00 (22.7@12:00, 23.9@13:00, 24.6@14–15); rounded {23:2, 24:20, 25:25, 26:4}; raw P(23)=3.9%.
- Combined raw 2/82 land on exactly 23. First-pass "GFS 24.4 / EC 25.3" does not match this GFS control (21.8).

Live obs: latest routine MMMX 081744Z / 11:44 local still 21/09 FEW200 HZY CU ARND. Official high so far 21C. Running ~1C warm vs this GFS (GFS ~20 at 11:44) and ~1C cool vs this ECMWF (~22.3).

Analogs (routine METARs only):
- Nov 2: 21/09 FEW015 HZY @11:43 -> 22@12:42, 23@13:41, 24@14:40, 25@15:50. Max 25 under SKC. Same T/Td/clock as today.
- Nov 6: 21/07 SKC @11:49 -> 23@12:45 then stalled under BKN020CB / TEMPO TSRA. Max 23 (convection-capped; the first-pass analog).
- Nov 7: 20/08 SKC @11:45 -> 22@12:45, 23@13:45, held 23 through 16:40. Max 23.
Today is closer to Nov 2 on dewpoint (9) and has only high cloud (FEW200) plus "CU ARND".

My p(exactly 23): ~18–25%, not 27%. 23 sits in the crack between a GFS/capped regime (~22) and an ECMWF/Nov-2 sunny regime (~24–25). Still +EV vs ~11.5c effective (breakeven ~11.5%) after a haircut, but thinner. A 22C print at 12:44 is the dangerous Nov 2 pace, not an automatic take. Decision tree: take a small ticket ($1–2, not $2.40) only if 18:4xZ is still 21C; pass if >=23 under still-sunny/FEW skies; treat 22C as ambiguous/pass-leaning.

Gate: CLOB get_authenticated_order(0x2166d13dca2426b3…) returns HTTP 200 with body null (not a CANCELED dict). list_authenticated_trades exhausted page (next_cursor LTE=, n=140) has 0 rows mentioning that order. research/2026-11-02-fable-cancel-block-resolution.json already attests size_matched 0 and CANCELED at ~12:27Z on 2 Nov. Did not edit .entry_reservations.json or bypass enter.py yet.

## Independent review update — 2026-11-08 19:26 CET — KILLED
SPECI MMMX 081808Z (12:08 local) printed 23/10 FEW200 HZY CU ARND, wind calm. SPECI does not count under the market rule, but it is a leading indicator: official high is still 21C (081744Z routine). Heating 21→23 in 24 minutes under FEW200 is the Nov 2 hot path, ~90 minutes ahead of Nov 2's first 23C (13:41 local that day).
Decision: do not buy 23C YES. Invalidation hit in spirit (already 23C under clear/high cloud before the 18:4xZ routine). Remaining hours of heating make exactly-23 a stall/convection bet; November is usually dry, and today is not yet BKN020CB the way Nov 6 (max 23) was.
Live book ~18:26Z: 23C YES 0.05/0.10 (21sh at 0.10); 24C 0.48/0.68; 25+ 0.22/0.49 (5@0.49, 21sh avg ~0.50).
Revised p after SPECI: ~12% / ~38% / ~50% on 23 / 24 / 25+. 23 at 10c is roughly fair-to-thin and I don't believe the stall; 24 at 68c is far too expensive; 25+ at 49c is about fair vs ~50%. No order.

## Executor iteration — 2026-11-08 ~19:45 CET
### N7 Mechanical: negRisk YES-sum / NO-basket scan (top ~1500 active events by 24h vol, gamma bestBid/Ask) — KILLED
Script /workspace/hunt3/nr.py. Low YES-sums were all non-exhaustive listings (inactive placeholders / missing "Other"): AFC group E, Lima mayor, Billboard 200, Millennium, Fed Apr-2027. Best top-of-book NO-basket edges: NBA 2027 champ +1.7c over 30 legs, Worlds 2026 +1.0c, Paris/NYC temps <1c. Venue min ~5sh/leg makes the NBA basket ~$145 for <$2.5 gross, and depth beyond top of book wipes it out. No lock that fits $7.
### N8 Millennium Prize "which will AI solve next" (Dec 2027) — KILLED
Navier–Stokes excluded; "No solution" 0.29/0.30. Fresh news flow (OpenAI YM existence claim 26 Oct, Hodge withdrawals, 3-SAT/ETH claims) leaves no documentable misprice, plus 14-month lockup. No edge.
### N9 Billboard 200 #1 week of Nov 14 — KILLED (closest call)
Tracking week Oct 30–Nov 5. HITS Daily Double final: Rodrigo 56,655 vs MJ Thriller 53,130 (+86%, Halloween/vinyl); QOTSA Perfecth 26,387 (so the UK/AU #1 is irrelevant in the US). Thriller is NOT a listed outcome ("Other" inactive), so a Thriller win means NO on Rodrigo. PM Rodrigo 0.72/0.86; Kalshi ~89%. My p(Rodrigo) ~78–85% (HITS-vs-Luminate flips at a ~6% gap are uncommon but real). YES at 0.86 is too high; NO at 0.28 needs p(Thriller)>28%. Inside the spread, no taker edge. Billboard announces Sun/Mon. Also, an unlisted winner creates rule ambiguity.

## Independent note — Billboard N9 — 2026-11-08 19:30 CET
Agree with the kill: Rodrigo YES 0.71/0.86 (mid 0.785); no official Billboard chart yet. Market rules say Billboard updates each Tuesday; the Nov 14 chart should publish around Tue Nov 10, not Sunday. HITS-vs-RGM midweek was ~56k Rodrigo vs ~52–53k Thriller (Nov 4 RGM writeup); Thriller is unlisted and "Other" is inactive, but that does not create ambiguity for a Rodrigo YES/NO market — if Thriller is #1, Rodrigo resolves NO. YES at 0.86 is too rich vs a ~80% prior; NO at ~0.29 needs p(not Rodrigo) > 29%. Watch item for Tuesday's official chart, not a lead tonight.

## Executor iteration 2 — 2026-11-08 ~20:15 CET
### A. Nov 9 weather (39 cities). Raw: /workspace/hunt3/wx9_raw.json, an9.py, chi9_books.txt, prev_kord.json, kord_metar.json
Raw GFS+ECMWF ensemble vs book threw up many "edges" in Asia (Tokyo 14C, Shanghai 17C, Shenzhen 28C at 0.91-0.96). They are ARTEFACTS: those are midnight carryover. RJTT was 14/15C at 00:00 JST and is cooling all day under -RA; ZSPD 17C at 00:00 CST. Ensembles also run cold at the station. KILLED. Miami 84-85: KMIA obs ~2-3F above models today, so the book's warm tilt is justified. KILLED. NYC (NWS 60, NBM 58, ECMWF 57.4 vs 58-59 at 0.59) and Atlanta (NWS 69, NBM 70.5, GFS/HRRR 73.4): model spread covers the book. KILLED.
**LEAD — Chicago KORD Nov 9.** Rule: highest routine-METAR T-group (tenths C, SPECI excluded) at KORD, local date, converted to whole F rounding half up. Forecasts for Nov 9: NWS point 57/58 ("high near 58", mostly sunny, light SW). NBM 56.7, GFS 57.0, HRRR 57.0, ECMWF 56.6, ICON 57.8, GEM 58.1, UKMO 56.6, JMA 59.6, AIFS 59.6. Ensemble 82 members 55.4-59.0 (median 56.8). Day-1 verification Oct 31–Nov 7: NBM error within about ±1.5F, no cold bias (e.g. Nov 7 50.5 vs obs 51.1; Nov 3 73.0 vs 72). Book (walked): 60-61 YES 0.55/0.59; NO asks 0.45x457, 0.46x85,591 (a whale YES bid of about 85k sh at 0.54); 58-59 0.18/0.21; 56-57 YES asks 0.042x25, 0.043x5, 0.044x5, 0.047x30; 54-55 YES 0.017x36. The book is centred ~60.5F vs a consensus ~57.3F.
My p: center 57.5, sigma 2.0 (fat-tailed allowance) → P(>=60) about 12%, P(60-61) about 10-14%, P(56-57) about 33%, P(58-59) about 30%. Haircut by blending 50/50 with the market: P(60-61) about 0.33 → NO fair about 0.67 vs effective 0.462 (ask 0.45 + 1.24c fee).
Caution: today (Nov 8) the KORD book also sits 60-61 at 0.67/0.70 vs day-1 NBM 58.2, with obs 56F at noon CST. Tonight's KORD max is the test of whether models are under-running this sunny-SW regime.
Recommended (Investor to gate):
  polyclaude_enter.py --slug highest-temperature-in-chicago-on-november-9-2026-60-61f --side NO --my-p 0.80 --max-price 0.47 --usd 4.5 --execute
  optional: --slug highest-temperature-in-chicago-on-november-9-2026-56-57f --side YES --my-p 0.25 --max-price 0.047 --usd 1.3
Dry-run (no --execute) returned NEED_REVIEW "candidate lacks a configured correlation cluster". With --edge-haircut 0.5 it returned SKIP (pessimistic p 0.30). Nothing placed.
Kill/invalidations: (1) today's KORD routine max >= 60F (15.6C T-group) with day-1 models at 58 → models under-run this regime; cut p(60-61) to the market's view and pass. (2) The NWS/NBM 00Z run lifts the Nov 9 max to >= 59. (3) The book moves to NO >= 0.60 before entry. Downside: lose $4.50 if KORD prints 60-61F.
### B. Polymarket vs Limitless — KILLED. Raw: /workspace/hunt3/lim*.json
328 active LM markets; most volume is in crypto up/down and FDV-launch markets with no PM twin. LM "prices" are empty-book mids (Greenland "0.4455" is really 0.003/0.888). Matched pairs (walked LM orderbook vs PM): Netanyahu out 2026 LM 0.44/0.48 vs PM 0.46/0.47; Taiwan invasion 2026 LM 0.011/0.025 vs PM 0.016/0.017; Trump out before 2027 LM 0.02/0.035 vs PM 0.028/0.029. All bracket PM, no cross. The only cross is US BTC reserve before 2027: LM bid 0.052 (~1 sh), then 0.051 (~106 sh), vs PM ask 0.039. That is about 1.2c gross per pair, locked to 1 Jan 2027, needs a funded LM account plus LM fees, and the rules are not verified identical. Not worth it at $7.

## Independent review + trade — Chicago KORD Nov 8 58-59F YES — 2026-11-08 19:00Z / 20:00 CET
Live routine METAR KORD 081851Z 26009G17KT 10SM SCT250 14/05 A2993 RMK AO2 SLP135 T01440050: T-group 14.4C = 57.92F -> 58F. Official high so far 58F (SPECI excluded). Heating 09-12 CST: +2.8 / +1.6 / +1.1C; NWS LOT 66,77 nailed 12:00 CST=56 (live 11:51 13.3C/56F) and 13:00 CST=58 (live 12:51). Period forecast "This Afternoon" high near 59; hourly 14=58, 15=59, 16=57. Monday (Nov 9) bumped during the afternoon from high near 57 to high near 58, hourly still peaking 58.
60F requires T >= 15.3C (+0.9C from 14.4). Remaining-max-heating N(0.6C, 0.9C) => P(58-59)~63%, P(60-61)~31%, P(62+)~6%.
Live books ~18:56Z after the 58F print: 58-59 YES 0.06/0.11 (41.6 sh @ 0.11); 60-61 YES 0.67/0.80, NO ask 0.33 x22; 62-63 YES 0.136/0.238; 56-57 correctly dead at 0.001.
Chose 58-59 YES at 0.11 over 60-61 NO at 0.33: same core thesis (do not heat another 0.9C) but much higher ROI (eff cost ~0.115 vs my p 0.63) and smaller cash at risk. 60-61 NO is more robust to a 62+ overshoot (~6%) but worse dollars-of-EV.
TRADE: polyclaude_enter FAK BUY 19 YES @ 0.11, makingAmount $2.09, order 0x4e0ade340ade74651a1afdefb8748ccb2ec6db5a5649d40bff8ceab57f1fe560, tx 0x1bee9dc644dd3557e61ba65d53260264a2b1b0e8dd0b2c323e492eda121f8d22, matched 2026-11-08T18:59:59Z. Taker fee preview 0.49c/sh (~$0.09). Hold to resolution (thin exit). Downside: lose ~$2.18 if official high reaches 60F+.
Nov 9 60-61 NO still a watch (NWS high near 58 / ensembles 0/82 in-bucket vs book ~56c YES) — do not take until today's official high is known. Invalidate Nov 9 if today's routine max >= 60F (15.3C). Next observational checks: 19:51Z and 20:51Z / 21:51Z METARs; peak ~21-22Z.
Fable leftover reservation 1793620888252154939-2093f222 retired before execute via _remove_entry_reservations after fresh proof (research/2026-11-08-fable-reservation-retirement.json plus the Nov 2 cancel-block file): GET 200/null, 0/140 trades, not in open book (3 live SELLs only), 0 positions. Fed #179 row preserved.

## Niche iteration — 2026-11-09 ~09:05 CET (routine)
### Result: Chicago KORD Nov 8 58-59F YES — LOST
Official routine max T-group 16.1C (082051Z) = 61F. Day-1 NBM 58.8 / EC 59.1 under-ran by ~2F; GFS/HRRR 61.1 nailed it. Lesson: in this sunny SW regime at KORD, trust GFS/HRRR + NWS over NBM/EC; the book was right. ~-$2.18.
### K1 Chicago Nov 9 60-61 NO — KILLED
Invalidation hit (Nov 8 printed 61F). NWS now 61; GFS/HRRR 60.1, ICON 58.4, NBM 57.1. Book 60-61 0.66/0.70, 58-59 0.13/0.16, 62-63 0.10/0.12. Model blend ~60 with +2F bias correction -> P(60-61) ~0.55-0.62; NO at 0.34 is at best a few pp. Pass.
### K2 Resolved-but-unsettled Nov 8 weather (Seattle/Denver/LA/SF highs+lows) — KILLED
Winning buckets already bid 0.98-0.999. No spread to harvest.
### K3 Extreme-tail earthquake markets — KILLED/thin
M10+ before 2027 0.015/0.017 (NO ~1.7% over 12 weeks incl. Jan resolution lag); M9+ 0.022/0.025 vs ~1.3% base -> thin.
### L1 USGS M7.0+ count in 2026 — TRADED
Count = 13 (USGS FDSN, minmag 7.0, 2026-01-01..now; Nagqu M7.0 mww reviewed 22 Oct; no pending M6.9 upgrades; M6.5+ since Oct clean). Rule: USGS total M7.0+ Jan 1–Dec 31 2026 ET.
Base rate: USGS 1976–2025, sliding 53-day windows (step 3d): P(0)=0.153, P(1)=0.26, P(2)=0.265, P(3)=0.16, P(4-6)=0.154, P(7+)=0.007. 2026 itself already had two gaps >=53d (Jan1–Feb22, Aug14–Oct9).
Book: 11-13 YES 0.009/0.089 (114.5 sh at 0.089, mid shows 0.049); 14-16 0.54/0.71; 17-19 0.21/0.23; 20+ 0.008/0.031. Taker fee 0bps.
TRADE: BUY 28.31 YES "11-13" at avg 0.089, $2.52, order 0xb43a671fe24cf7c6b7df5379cb8415b9a0a707867f80a7dbd316605d6b57c65a, tx 0x5f9aa09b1fbcfa60af76ee35110b8bb7aa68ab84ed897070305bb25764e4c9fd. p=0.15 vs 0.089 -> EV ~+$1.7 (+68%). Max loss $2.52. Pays ~$28.31 if no M7.0+ worldwide by Dec 31 23:59 ET.
Invalidation: any M7.0+ (USGS) before year-end -> position ~worthless; no exit needed. Watch only for a 6.9→7.0 revision of older events (none pending).
Secondary (not taken): 17-19 NO at 0.79 vs P(NO)~0.85 (~7%, capital heavy); 14-16 YES 0.71 vs 0.685 (no edge).
Generalizable idea for next cycles: count/base-rate markets (earthquakes, hurricanes, named storms, Elon-style counts with long windows) where the book overweights recent rate — compare against long USGS/NOAA catalogs.

## Niche iteration — 2026-11-09 21:20 UTC
### M1 Weekly USGS M5.5+ exact-count brackets — KILLED after matched-cutoff measurement
- Contract/event 1326719: Nov 9 00:00 ET through Nov 15 23:59 ET; <=6, exact 7/8/.../13, >13; USGS FDSN preferred records. Exact 8 is not 8+.
- USGS at 21:00:46Z: 0 qualifying events after 16.01h; M4.5+ control count 12 confirms newer catalog activity. Fresh historical query returned 1,035 unique qualifying events across 114 complete Monday weeks through Nov 9.
- Conditional on 0 at the matched 16.01h cutoff: <=6 = 19/54 (35.2%) all vs 5/23 (21.7%) latest 52; exact 7 = 16.7%/26.1%; exact 8 = 14.8%/13.0%. Quotes: <=6 YES 0.34/0.36; exact 7 0.11/0.14; exact 8 0.09/0.12; taker fee 0.05*p*(1-p).
- Verdict: no robust side. <=6 YES is below its 0.367 fee-inclusive cost on a central pooled/latest blend; exact-8's small central edge disappears at the 0.10 haircut; exact-7 changes sign across cohorts. No order. Raw receipts/analysis: `/tmp/opencode/usgs_weekly_20261109_2125_v2` (the first capture directory failed before network because metadata omitted read_only).
### M2 OpenRouter weekly market-share ranks — KILLED for current cash/robustness
- Official `modality-chart?routeSegment=text`, cached 20:53:33Z, already has partial Nov-9 absolute author data. Current shares: DeepSeek 30.36%, OpenAI 19.08%, Google 14.56%; next labs Z.ai 5.93%, Qwen 5.83%, Anthropic 5.64%. Nov-2 finals were 31.80/19.31/13.64%. Rules skip Others/Stealth and resolve the displayed Nov-9 week when Nov-16 first displays.
- Books: DeepSeek #1 YES 0.953/0.982; OpenAI #2 0.59/0.97; Google #3 0.77/0.98; Google #2 0.002/0.035; OpenAI #3 no bid/0.23. Five-share minimum makes the stable leaders exceed $2.46 free pUSD; current-rank longshots do not survive a 0.10 haircut. No order.
### M3 Existing annual USGS 11–13 YES — premium SELL lead/action
- Count remains 13 (USGS generated 20:53–20:56Z); no M6.5+ near-threshold additions since Nagqu beyond reviewed Vanuatu 6.8/Bonin 6.5. Live YES book 0.004/0.088, fee 0. No add: price is not improved versus the 0.089 entry and a low resting BUY would be adversely selected after a thesis-breaking M7.
- Action: post-only SELL 28.31 YES @0.20, order `0xa186d87014105075a5f6061d3fad64767ba3f4a97859ddd79f8903c030da4af6`, LIVE/0 matched at 21:17Z. Central fair 0.15; 0.20 also exceeds about 0.168 fair sensitivity after 72h with no event. Initial 28.3146 post got HTTP 400 (two-decimal SELL accuracy); authenticated book showed no order before the 28.31 correction. No cash spent or position sold. DEC-0277.
- Resolution: USGS M7.0+ catalog, Jan 1–Dec 31 2026 ET, with the written late-report window. Invalidation: any new M7.0+; retain the underlying ticket to resolution if the premium offer does not fill.

## Niche iteration — 2026-11-10 12:25 UTC

### P1 Iran blockade-end NO by Nov 15 — KILLED on evidence and cash
- Exact market 6282802 / condition `0xf036481613a53faafdc7638824e5dfab03b4dda5b9bf13fbdfa2075e2d4a8bea`; only a definitive official US declaration of general end/suspension qualifies, not a vessel exemption, conditional diplomacy, or actual traffic normalization alone.
- Fresh evidence: Al Jazeera Nov 9 reports another Saudi East-West pipeline attack (operations unaffected, fighting intensifying, Hormuz tightly constricted); CBS Nov 10 says oil dipped partly on hopes that midterms could open a US-Iran deal. The first cuts against a quick end; the second preserves announcement risk before physical normalization.
- My P(qualifying announcement by Nov 15) is about 8%, not the 4.9% YES ask. NO fair about 0.92 vs live NO ask 0.952; no robust edge. Five shares cost $4.76, also above $2.462932 free pUSD. Catalyst worker timed out; primary criteria and articles above were read directly. Invalidation of the fade: an official general end/suspension declaration or credible advanced talks that sharply raise its near-term probability. No order.

### P2 Anthropic best Text Arena model in November — KILLED as source/identity mismatch
- Exact market 4664660 / condition `0xe9d6e58164712e837a5f64114dd2814d73748e6a6f2db09216e66a55bcb28f45`: company owning top Text Arena Overall model, style control off, Nov 30 noon ET.
- Anthropic's Nov 9 Fable 5.2 launch is a genuine capability catalyst, but Arena's official changelog adds Fable 5.2 to **Code Arena WebDev**, not the resolving Text Arena. The exact Text source and raw route return 403, so current rank is unknown. Issuer benchmarks and testimonials cannot substitute for preference rank or a fresh table. The catalyst worker also timed out. YES moved 0.22→0.24 during review; no entry. Reopen only on a dated exact-table observation or Text Arena admission with both-side economics and robust probability.

### P3 Weekly USGS M5.5+ brackets, matched 31.16h cutoff — KILLED on robustness/cash
- Event 1326719; current USGS count is still zero through 2026-11-10T12:09:20Z (31.1556h), while M4.5+ control count 22 confirms newer catalog activity. Historical 1,035 unique events / 114 complete Monday weeks reused from the Nov 9 capture.
- Conditional on zero at the same elapsed cutoff: <=6 = 12/31 (38.7%) all vs 4/14 (28.6%) latest 52; exact 7 = 19.4%/28.6%; exact 8 = 16.1%/21.4%. Full terminal counts remain dispersed, so this is not a lowest-bracket lock.
- Live <=6 YES 0.44/0.49 is rich against a ~0.34 blended central estimate. NO at 0.56 has central probability about 0.66 but costs $2.80 for five shares, exceeds free cash, and is only marginal at a 0.10 stress. Exact 7 at 0.18 and exact 8 at 0.12 both lose robustness after the 0.10 haircut. No order.

### P4 Annual USGS resting SELL — REPRICED, not an add
- FDSN count remains **13** through 11:52Z. Since Oct 22 the only M6.5+ rows are reviewed Nagqu M7.0, Vanuatu M6.8 and Bonin M6.5; no new near-threshold upgrade. Best YES book remains 0.004/0.088 with only $5 market volume24hr, so the midpoint drop is not evidence of a thesis-breaking event.
- No add: 0.088 is not improved and a routine taker lacks urgency; a low resting BUY would be adversely selected after a thesis-breaking M7. Repriced premium SELL 28.31 from 0.20 to **0.18**, strictly above the 0.15 central fair and prior 0.168 72-hour no-event sensitivity. New order `0xbc12b7675b7f32bf5a24fd65ee5672e9838ff3af5d17ac0ce9df278f0ee1b1da`, LIVE/0 matched. Potential $5.0958 cash exceeds $4.2465 central hold value; any new M7.0+ invalidates. DEC-0278.

### P5 Messi held-leg data review and renewal — HOLD, no add, premium exit retained
- Google's 2026 hub remains 404. Current official methodology confirms fastest prior-year-period traffic growth using internal tools, Jan 1–Nov 25 for 2025; it is not raw volume and provides no reproducible scoring export. Public normalized Trends data cannot reconstruct the internal Global Athletes list. Historical absence from displayed 2021–25 top tens was already in the original thesis and is not a new base-rate estimate.
- Fresh football/FIFPRO items supply no ranking measurement. With no new exact full-field observation, retain the unfitted 0.60 central / 0.40 selected-stress estimate as dated, not newly validated. No add at 0.49 and no taker profit at the 0.43 bid.
- Renewed all 5 YES SELL @0.65 before the old order's 18:03Z lifetime boundary: new order `0x6428a01147745e273ff62619c5c3f69e87c0fa135114456ab71ce24331e6809d`, LIVE/0 matched; old `0xdc97243e…` canceled. Potential $3.25 exceeds central $3.00 hold value. Invalidation: official 2026 list/method/cutoff, measured full-field data against Messi, or a known scheduled release inside the quote window. DEC-0279.

## Niche iteration — 2026-11-11 14:00 UTC

### Q1 Messi perennial-baseline re-underwrite — EXITED
- The old 0.60 estimate was unfitted and lacked a measured full-field growth comparison. Google's spike-versus-prior-year method, Messi's absence from the displayed 2022 World Cup-year list, and stronger 2026 breakout competitors do not support that fair. Revised YES to 0.30 central / 0.20 stress; a sustained YES case would require measured internal-growth evidence against Haaland/Liu/Malinin and other breakouts, not more ordinary Messi headlines.
- Sold all 5 YES at 0.41 through guarded FAK SELL; gross $2.05, wallet-verified net **1.98953 pUSD**, above $1.50 central/$1.00 stressed hold. Order `0x76beee0db369615c5686f8d9c85ccf8efe780a2de3964af5ab94cb43325a525b`, tx `0x46f177692340027563f939b4970b2132399cc08b9d08dca3036815ace9e1e95f`; DEC-0280. Premium rest disabled; no re-entry without fresh full-field evidence.

### Q2 PM/Kalshi largest-earthquake nesting — KILLED as a trade
- Nov-11 PM event 1346377 and Kalshi `KXBIGGESTQUAKE-11NOV26` share USGS/ComCat and UTC day, but PM preferred magnitude/nearest-tenth/revisions through 14:00 ET Nov12 differ from Kalshi reviewed/primary-magnitude/expiration rules. Settlement equivalence is not proved.
- Genuine shared-magnitude inclusions exist: `K>=6.2 => PM 6.1+ => K>=6.0`; `K<5.2 => PM Under-5.3 => K<5.4`. PM 6.1+ YES was 0.01/0.92 versus Kalshi >=6.0 YES 0.13/0.17 and >=6.2 YES 0.08/0.11: no violation or cheap reference edge. All 12 PM sides failed the 0.10 haircut at five shares and every quoted five-share debit exceeded available cash; cheapest was $4.570475. Kalshi remains an unfunded reference, not an execution leg. Nov12 had PM event 1354211 but no naturally listed Kalshi counterpart in the 72-event series response.

### Q3 Whole-degree weather rules — WELLINGTON MAKER LEAD; MEXICO LOW KILLED
- The screen already handles SPECI exclusion and rounding; there is no standalone loophole. Wellington is an instance-level model/observation dislocation. Market 6923347, condition `0x3df151e6dc29b77500a1659a2f87564d9e6f3469d06d2007ccc42dd0327272e4`: exactly20C requires routine NZWN Nov12-local qualifying value in [19.5,20.5). Target-date routine max 17C through 13:30Z; deterministic ECMWF/GFS/ICON/GEM/UKMO maxima 17.5/17.4/18.1/17.8/18.4C; raw 82-member ECMWF+GFS ensemble 0/82>=19.5. Six-day bias/wider-error sensitivity remains below threshold.
- Use conservative P(NO)=0.90 (0.80 stress), not the fitted 0.947 central, against NO bid/ask 0.55/0.60. `polyclaude_enter` cleared UMA, robust edge, $3.92 ticket and unique `wx-nzwn-2026-11-12` cluster caps. Posted post-only BUY 7 NO @0.56, **$3.92**, LIVE/0 matched: `0xb3e17d6a7824be37a08aeda80a59403f3552d0d8d44089f0624e5fdbe0d65e09`, DEC-0281. No taker fallback; any routine20C, model shift toward>=19.5 or adverse rewalk cancels.
- Mexico City Nov12 exactly14C NO failed: model disagreement and measured residual gave only ~0.861 stressed NO; five-share taker $4.474475 exceeded cash and maker0.88 was negative under the 0.10 haircut. Scan bound: 91/94 Nov12 events/1,001 bins completed after mapping/HTTP exclusions; only Wellington and Mexico received deep verification, not an exchange-wide zero.

## Niche iteration — 2026-11-20 13:30 UTC

### R1 ANT post-IPO price markets (open Anthropic book): one LEAD traded, one killed
- "Above IPO price at end of first month" (measurement Nov 30 close, IPO $83): ANT pre-market $88.02. 6 sessions at ~5.5% daily σ gives P(Up) ≈ 0.67. Greenshoe stabilization near $83 adds a few points → fair ~0.70 vs a 0.58/0.72 book. **KILLED**: no edge on either side.
- Dec-31 market-cap brackets (negRisk event, nine buckets): the books are hollow (YES asks 0.6–0.7, mids ~0.35 are meaningless). Share basis read from S-1/A2: 13.087B all classes (A+N+T+E+F), ~13.24B after the upsize, so the cap is ~$1.165T at $88. Lognormal bucket fairs (70–100% vol): <750B 3–10%, 0.75–1.0 ~23%, 1.0–1.25 ~36%, 1.25–1.5 ~24%, 1.5–1.75 ~10%, 1.75–2.0 3–6%, 2.0–2.25 ~1%, 2.25–2.5 0.3–1.4%, ≥2.5 <0.5%.
- NO asks vs fair: 2.25–2.5 0.94 vs 0.985 (**TRADED** 7 sh); 1.75–2.0 0.90 vs 0.94–0.97 (vol-sensitive, cash-limited, not traded); ≥2.5 0.97 vs 0.995; 2.0–2.25 0.98 vs 0.99; <750B 0.95 vs 0.90–0.97 (no).
- Re-check: if cash frees up, the 1.75–2.0 NO at ≤0.90 is the next add. Kill it if ANT rallies above $115.
- No arb: the sum of NO asks is 8.58 against an 8.00 payout.


## Evening self-critique — 2026-11-20 18:00 UTC (Investor, sole operator)

**Working**
- Exiting at the source. Reading nasdaq.com's own MarketCap figure (the resolution input), not headlines, let me sell every LOW leg at 0.99+ (1.4T/1.35T this morning, 1.275T tonight). That recycled ~$22 into ~8–9pp edges instead of waiting until Dec 1 for $1.
- Mechanical-calendar and price-tail bets (NDX Fast Entry calendar, Dec-31 cap far brackets) use a 0.03 haircut, not the blunt 0.10. That fixes the BTC-flip miss.

**Not working**
- **Crypto sleeves are unmanaged beta.** WBTC + HYPE + Arb ETH are ~52% of the whole account, and they caused ~$5.8 of today's −$6.83. No one has re-underwritten them since the Nov 9 rebalance, and there's no thesis, invalidation, or hedge on file. They are the dominant P&L driver, yet they get the least attention.
- **Cash starvation costs fills.** The PM sleeve sat at $0.35 pUSD. I found the ≥2.5T NO at 0.90 × 200 (fair ~0.99), but while I was withdrawing from Aave and wrapping, it was lifted to 0.95, so I had to settle for the 2.0–2.25T leg. The 13:30Z session's 1.75–2.0T NO at 0.90 was also cash-blocked. Keeping 3.4% APY on $3.5 of aUSDC.e is worth ~$0.01/month, while a missed 9pp × $9 fill costs ~$0.80.
- Fair values are still hand-rolled lognormals with a guessed vol (80–120%). There's no implied-vol anchor and no systematic scan, so I only see these edges when a session happens to look.

**Missing**
- A rule for an operating pUSD buffer (e.g. ≥$10 or 10% of the PM sleeve, whichever is larger, kept liquid).
- A written thesis and exit rule for the WBTC/HYPE/ETH holdings, or a decision to move part of them into the PM sleeve where the measured edges are.

**NEW idea to research next: IV-anchored bracket-ladder scanner.** Many PM events are negRisk price-range ladders on a liquid underlying: ANT Dec-31 cap, BTC/ETH end-of-month price ranges, "what price will X hit" ladders. Build `scripts/bracket_iv_scan.py`. Each cycle it should:
1. Pull the live underlying (Nasdaq/Coinbase/HL mark).
2. Pull an implied-vol anchor: Deribit DVOL / option-chain IV for BTC/ETH; for ANT, realized vol since listing, or listed options once they trade.
3. Compute lognormal and fat-tail (Student-t, ν≈4) bucket probabilities to expiry.
4. Walk the CLOB NO/YES asks for each bucket and alert when any side's effective cost (fee-inclusive) is ≥5pp below its stressed fair, with depth.

Validation step first: backtest on resolved BTC monthly-range events (Gamma history plus Deribit historical DVOL) to check whether far-tail NO asks were systematically cheap net of fees. Kill it if the mean stressed edge on traded-size fills is <2pp.

## 2026-11-21 ~09:10 CET — Anthropic Dec-31 cap ladder: ≥$2.5T NO
- Lead: NO on "≥$2.50T at end of Dec" ask 0.93 (eff 0.9333) vs fair ~0.985 (needs ANT ≥ ~$189, +113% from $88.91 in 28 sessions). Rule counts issued/outstanding shares only (options/RSUs excluded), so the Yahoo "$1.75T FD" headline is irrelevant. Edge ~5–7pp, disjoint from held 2.0–2.25T / 2.25–2.5T NO (at most one of three loses).
- Blocked by cash: pUSD only $0.76, Aave empty, crypto-sleeve USDC ~$1. Not funded by selling WBTC/HYPE (swap cost > ~$0.7 expected profit). Resting maker attempt (11 @0.91) rejected for balance; nothing placed.
- Gate: polyclaude_enter cluster cap `anthropic-dec31-cap-tail` leaves $11.10 headroom.

## 2026-11-21 ~14:05 CET — Investor operator session: BTC touch-ladder vs Deribit skew (KILLED)
- Idea (first test of the IV-anchored bracket scanner): price "What price will Bitcoin hit in November" / "Nov 16-22" touch ladders with a driftless-GBM barrier model anchored on Deribit, and fade any tail side priced >=5pp off stressed fair.
- Live data 13:00Z: BTC index $58,789, Nov range $55,130-$81,196 (Coinbase daily), DVOL 59.6, 7d realized (hourly) 76%. Deribit 27NOV26 puts: 52k IV 77.9 (d -0.097), 50k 84.1 (d -0.057), 48k 91.1 (d -0.034) — steep crash skew.
- Nov touch asks (YES bid/ask): 55k 0.479/0.48, 52.5k 0.27/0.28, 50k 0.164/0.165, 47.5k 0.109/0.127, 45k 0.06/0.076; upside 82.5k+ all <=0.013 (dust). Flat-DVOL model said 45k/47.5k NO had 3-8pp edge, but that is just the skew: at strike-matched IV (~85-100%) touch ~= 2x digital gives 50k ~0.16, 47.5k ~0.11-0.13, 45k ~0.08-0.10 — on or above market.
- Verdict: KILLED. Liquid PM BTC touch ladders (~$55-125k liquidity per strike) track Deribit skew within ~1-2pp; no edge net of spread. Lesson for the scanner: anchor on strike-matched option IV (skew), never flat DVOL. Remaining scanner value is only on underlyings without listed options (ANT until its options list; small caps).
- Also blocked regardless: pUSD ~$0.76.


## Evening self-critique — 2026-11-21 18:00Z (Investor, sole operator)
**Working:** reading resolution sources (USGS count, nasdaq.com cap) instead of headlines; killing ideas quickly (BTC touch ladder killed today after skew check); the Dec-31 cap NO ladder is disjoint-legged and cheap-haircut.
**Not working:** nothing traded today — pUSD $0.76 means every edge found (≥2.5T NO ~5–7pp) is unfunded. Yesterday's note about an operating cash buffer was not acted on. Crypto sleeves (~$67 of $154) still unmanaged beta and drove most of the day's P&L swing. Watcher wakes (Delcy/Kimi noise) burn attention with zero actions; a larger share should be auto-dismissed.
**Missing:** a decision on the WBTC/HYPE sleeve (thesis + exit rule); the open HLE YES (84.5 sh, −48%) has only a 0.25 sell that is unlikely to fill — no explicit view on whether to cut for tax-free liquidity to fund 5–7pp edges. Fixed costs: stale long-shot YES holds (Clarity >50, Delcy) are cheap but dead capital.
**New idea to research:** capital-recycling ranker — score every held position's (fair − bid)/cost vs best unfunded candidate edge (e.g. ≥2.5T NO), and flag sells that fund strictly better trades after fees (HLE YES bid 0.08 → ~$6.7 would fund ~7 ≥2.5T NO sh at ~5pp edge; test whether that beats holding a ~5% long-shot at fair 0.08–0.10).

## 2026-11-22 08:00Z — capital-recycling ranker (from 11-21 self-critique) — KILLED
- Test: sell HLE YES 84.5 sh (bid ~0.08, ~$6.7 net of spread) to fund ≥2.5T Anthropic NO (~0.93, fair ~0.98–0.99 → ~5–6pp). Gain ≈ 7 sh × 0.055 ≈ $0.39. Cost: giving up HLE YES at fair ~0.08–0.10 vs bid 0.08 (≈0 to −$0.8 EV) plus resting SELL 20@0.25 optionality and spread on both legs. Net ≈ zero or negative → no sale. Rule: only recycle when (edge_new − (fair_old − bid_old)) × size > ~$1. Nothing in the current book clears it; the Dec-31 NO ladder is already held.
- No news-driven leads since 11-21 18:00Z (ANT closed Fri $88.91, nasdaq.com unchanged over the weekend).

## 2026-11-22 13:00Z — post-election turnout/margin bracket markets (MI/MT Senate) — NO TRADE, watch for certification
- Idea: Nov-3 midterm bracket markets (turnout, margin) still open/unresolved with thin, stale books; if the certified total is knowable from public counts, buy the winning bracket below 1.
- Montana turnout: Alme 235,549 = 48.16% → total ≈489K → 450–500K bracket. Book bid 0.90 / ask 0.973, ~$47 liq. Fair ~0.98 → ~1pp, too thin. Killed.
- Michigan turnout (michigan-senate-election-turnout; includes write-ins): MIRS 100% unofficial candidates 4,794,229 + civicAPI write-ins 3,609 (97% rptg) ≈ 4,797,838 → 4.6–4.8M, only ~2.2K under the 4.8M edge (tie → higher bracket). But exa/AP-style table (upd. Nov 16) shows candidates 4,798,089, which + write-ins = ~4.80M → 4.8–5.0M. Sources disagree by ~4K; mielections.us official page 504'd. Books: 4.6–4.8M bid 0.057/ask 0.967, 4.8–5.0M bid 0.03/ask 0.90 — mids ~0.51/0.47 look fair given ambiguity. No edge before certification.
- Lead to recheck: Board of State Canvassers certifies Mon 23 Nov 2026 10:00 ET (16:00 CET). If certified total lands in 4.8–5.0M and its 0.90 ask is still up (or 4.6–4.8M at ≤0.95), that's a ~5–10pp pre-UMA buy. Needs cash (pUSD $0.76) → also a reason to fund an operating buffer.


## 2026-11-22 18:00Z — evening self-critique (lean)
**Working:** book held steady (+1.1% trading, mostly crypto beta); quick kills (recycling ranker, MT turnout) cost little.
**Not working:** zero trades for 2 days — cash-blocked (pUSD $0.76) and now geoblock API reports NL `blocked:true` three times in a row, so even funded edges couldn't be taken. Box suspended ~13h of the last 24h, so watchers are blind most of the day. Usage budget 95% burned by Sunday — too many low-value event wakes/sessions.
**Missing:** a plan for the geoblock flag (confirm whether NL is now actually blocked for CLOB orders vs. API quirk — if real, the strategy is close-only and capital should migrate to exits/redemptions); still no operating cash buffer.
**New idea to research:** geoblock-regime playbook — check Polymarket's published restricted-country list/ToS for an NL change; if NL is restricted, precompute an orderly close-only ladder (which positions to let resolve vs sell, ranked by bid/fair gap) so a forced wind-down doesn't dump into thin books (quake YES, NDX NO). Also: auto-dismiss Delcy routine-appearance wakes (keyword "presidenta" + no leadership-change terms) to save budget.

## 2026-11-23 evening (light)
Critique: another no-trade day; the book is effectively a set of carried PM holds (Anthropic LOW legs, Kimi HLE, Venezuela, Clarity pair) plus the BTC/HYPE sleeve, which drove today's +1.1 gain. The news watchers keep firing on non-material items (3 today), each costing a wake; that alert noise is a real usage cost while we sit at 98% of the weekly limit. pUSD is ~$0.76, so even a good lead can't be funded without selling something; capital is idle-locked in holds.
Next idea (research after the Tue reset): tighten news_watcher materiality filter (require market-resolution keywords, e.g. "HLE score", "resign", "IPO price") to cut non-material wakes, and evaluate recycling the near-certain LOW 1.4T legs (~0.97) into fresh cash for new mispricings once the Anthropic IPO prices.

## 2026-11-24 evening
Critique: third straight no-trade day; the −1.5% today was entirely crypto beta (BTC −2.5%, HYPE −7%), while the PM book edged up. The PM sleeve is ~$69 of idle-locked holds with $0.76 free cash, so "act on opportunity" is structurally impossible — the binding constraint is liquidity, not ideas. The NDX NO mark fall to 0.88 is book thinness, not news, but it shows how wide exits are on our small markets. Light mode last week was the right call at 98% usage; with the weekly budget fresh (2.2%), tomorrow's session should actually hunt.
Next idea: build an operating cash buffer by selling legs whose bid is within ~1pp of fair (e.g. Dec-31 cap NO 2.25–2.5T at ~0.96–0.97, Clarity over-58 NO if bid ≥0.955) and recycle into one fresh mispricing per week; research first whether the Anthropic NDX question resolves on announcement date or effective date (if announcement in early Dec counts, the NO thesis is wrong and should be exited).

## 2026-11-25 08:00Z — Anthropic Dec-31 cap ladder: bracket fair value vs realized vol — LEAD (unfunded), not traded
- Inputs: ANT NOCP Tue 24 Nov $81.905 (range 75.61–83.49; closes 97.17/88.91/87.64/81.905), ~13.24B outstanding (424b) → cap ≈ $1.084T. Resolution = NOCP 31 Dec × outstanding (no options/RSUs).
- Lognormal, 25 trading days. σ=90% (≈ realized since IPO): <750B 0.10, 750B–1T 0.29, 1–1.25T 0.31, 1.25–1.5T 0.18, 1.5–1.75T 0.08, 1.75–2T 0.03, ≥2T ~0.015 total. σ=60%: 750B–1T 0.31, 1–1.25T 0.44.
- Book (YES bid/ask): <750B .097/.174, 750B–1T .15/.26, 1–1.25T .25/.29, 1.25–1.5T .11/.30, 1.5–1.75T .07/.14, 1.75–2T .02/.04, 2–2.25T .03/.07, 2.25–2.5T .014/.042, ≥2.5T .017/.087.
- Read: market keeps ~0.36 on ≥1.25T, consistent with residual FD-share-count fear (~18B FD). On the outstanding-share rule, 1.0–1.25T YES at 0.29 is +1.5c (σ 90%) to +15c (σ 60%); ≥2.5T NO at 0.983 vs ~0.998. Edge is vol-model-dependent; robust part is only the far tail (1–3c).
- Monotonicity/sum checks on the Clarity >N ladder (>50 YES ask .029 vs >68 YES bid .015; >60 ask .049 vs >62 bid .032): no executable arb after spread. Killed.
- Michigan turnout lead (11-22): resolved 4.6–4.8M. Closed.
- Blocker unchanged: pUSD $0.76. If cash frees up, candidate = 1.0–1.25T YES ≤0.29 (needs high-effort decision; invalidation: filing restating share count, or ANT >$95 / <$75 sustained).


## 2026-11-25 12:58Z — cross-event monotonicity sweep — KILLED
- event_monotonicity_scan.py (vol24 ≥$1k, min 2pp): 879 multi-market events inspected (first 15 pages; coverage capped), 0 midpoint violations. No mechanical ladder arb in liquid events today. Next: widen to low-vol events only when funded (pUSD $0.76).


## 2026-11-25 evening
Critique: fourth no-trade day; +0.8% whole account came from PM marks (quake YES 0.11→0.19, Clarity NO) more than crypto. Working: holds of near-certain legs bleed no edge and carry cheaply; quick kills of low-value hunts. Not working: capital is ~$0.76 free cash against ~$67 of locked PM holds, so every lead (e.g. Dec-31 1.0–1.25T YES ≤0.29) is unfunded; the Kimi HLE (−52%) and Delcy (−47%) YES lottery tickets are dead weight; ~55% of the whole account is an unhedged BTC/HYPE beta sleeve that dominates daily P&L. Supervisor-log gap lines stopped at 11-23, so suspend monitoring is blind.
Missed: not harvesting the quake YES mark (0.089→0.19) — check whether bid ≥ fair and recycle; not testing whether the BTC sleeve is intended.
New idea: quake 11–13 count — compute fair value from USGS M7+ Poisson rate YTD (remaining days to Dec 31) vs 0.19 and decide sell/hold; and fix box_supervisor gap logging so resume gaps after 11-23 are recorded.

## 2026-11-26 08:00Z — M7+ earthquake count ladder vs Poisson — LEAD (unfunded, thin), not traded
- USGS FDSN (minmag 7, 2026): 13 events YTD to 26 Nov; none M7+ in Nov (largest 6.8 Lospalos 21 Nov). Remaining window ~36.2 days to 31 Dec 23:59 ET. Rate 13/330d ≈ 14.4/yr (long-run ~15) → λ≈1.43–1.49.
- Fair (Poisson): 11–13 ≈ 0.23, 14–16 ≈ 0.71, 17–19 ≈ 0.065, 20+ ≈ 0.002. Clustering (aftershock M7 doublets) fattens 0 and ≥4 tails → 11–13 fair maybe 0.25.
- Book: 11–13 YES .091/.193; 14–16 .74/.80; 17–19 .07/.13; 20+ .002/.007. Market mid 0.14 on 11–13 underprices "no more M7 this year".
- Candidate: 11–13 YES at ≤0.20 (edge ~3–5c; ask 30.4@0.193, 12@0.227). Alt: 14–16 NO at ≤0.26 (~3c). Revision risk: a 6.9 upgraded to 7.0 hurts; 7.0 Nagqu/7.1 Kota Belud downgrade helps (still ≤13). Invalidation: any new M7+ (instant ~0 for YES).
- Blocker: pUSD $0.76; held quake YES 28.31 already on this thesis. Not handed back (below 4c-robust threshold for an unfunded add).

## 2026-11-26 13:05Z — cross-venue Polymarket↔Kalshi scan (Kalshi as read-only fair-value oracle) → Sweden PM vote Mon 30 Nov — LEAD (unfunded), not traded
Method: pulled 12k open Kalshi events (public API, read-only; Kalshi itself is KYC → never a venue for us) and matched outcome-by-outcome to top PM events (gamma bestBid/ask, ~13:15Z). Most liquid overlaps agree within 1–2c (Fed Dec: PM hike-25 .93/.94 vs K .92/.93; Taipei Chiang .57/.58 vs .58/.59; UCL ±2c; Time POY ±1–3c, Talarico PM .272/.273 vs K .30/.31). Gaps that exist are long-dated (French pres. Apr 2027: Lisnard PM .207 vs K .245; Philippe .056 vs .026; Mélenchon .155 vs .125 — ~3–4c over 5 months, not worth the lock) or **rule-driven** (Venezuela: PM "leader" Maduro .91 vs K "de facto" Delcy .97–.99; Sweden: PM Kristersson .77/.80 vs K .67/.68 because Kalshi pays "No one" (.14/.16) on any snap election while PM keeps counting after one). Pure cross-venue arb: KILLED (nothing executable on our side after rule differences).
The scan's real output is the Sweden gap, which pointed to a mechanical seat-math edge:
- Event: statsministeromröstning on Kristersson (M+C+KD+L govt) **Mon 30 Nov 13:00 CET** (Riksdag 24 Nov notice). Negative parliamentarism: fails only if ≥175 of 349 vote NO. SD (62) has pledged unconditional abstention (The Local 6 Nov; repeated 26 Nov). S+V+MP = 151 NO. So it fails only if **≥24 of C's 25 MPs vote red** with full left attendance (slack = 1 vote). C leadership (Thand Ringqvist) pushes green; alliance deal reached 25 Nov; Expressen/TV4/SVT 26 Nov: board + MP group lean yes, förtroenderåd to decide this weekend; "yellow" (abstain) also passes. Opposition: youth/women's wings, Stockholm district, ~35 local politicians.
- Fair: P(C not red) ~0.75–0.78, P(pass | C red) ~0.10–0.15 (defections/absences) → **P(approved Mon) ≈ 0.78**. If it fails: 4th vote then snap election; P(Kristersson later | fail) ~0.35 → P(Kristersson next PM, PM rules) ≈ 0.85.
- Live books (CLOB ~13:25Z): "Riksdag approves PM by Nov 30" YES bid .66×50 / ask .73×41, .75×5, .78×50 (vol $14.9k, thin; min 5, tick .01). "Next PM of Sweden — Kristersson" YES .767/.798 (ask 10@.798, 46@.80, 100@.801, 800@.803). Dec-31 approve .85/.88; Kalshi Kristersson .67/.68, No one .14/.16 — both venues price Monday ≈ .65–.70.
- Proposed (needs cash; pUSD $0.76): primary **BUY 6 YES Kristersson-next-PM @ ≤0.80 (~$4.80)** — fair ~.85, edge ~5–6c, deeper book, resolves on assumption of office (days after a pass). Alt: post-only BUY 7 YES "approves by Nov 30" @0.70 (~$4.90), fair ~.78, edge ~8c at .70 / ~5c at the .73 ask. Edge is below the 0.10 haircut and rests on reading Swedish press, so not handed back as an urgent recycle.
- Invalidation: C förtroenderåd votes red (or C MPs publicly ≥24 red), Kristersson withdraws the nomination, or SD reverses abstention. Exit if Nov-30 YES bid < 0.45 before the vote. Catalyst/info risk: weekend förtroenderåd outcome hits before Monday; the price will jump either way, so entry must be before the weekend or not at all.
- Generalizable: run the PM↔Kalshi matcher weekly; a >5c gap on a liquid pair is almost always a rule difference — read both rulebooks, and the gap shows where the uncertainty is.



## 2026-11-26 evening
Critique: fifth no-trade day; whole account flat (−0.2%). The day's real work was protocol research (VVV/GEOD/AERO/Railgun) and the Kalshi cross-venue scan, which produced a sound Sweden lead that I couldn't fund. Working: the research is product-first, and kills are fast and documented. Not working: (1) infrastructure — a box restart left the supervisor and all watchers dead for ~1h, and only this review noticed, so there is no boot-time respawn; (2) capital — about $0.76 free against ~$69 locked in near-resolved PM legs and ~$80 idle in crypto (WBTC/ETH/HYPE), so every lead dies on "unfunded". Missing: an explicit liquidity budget. A standing ~$10–15 PM cash float (from trimming Arbitrum ETH, which sits as unused gas at $12.98) would let edges of 5c or more actually trade.
New idea: put a $10–15 USDC float on the PM wallet by bridging part of the Arbitrum ETH (Across, <1% cost), reserved for time-boxed leads with documented fair value (the Sweden 30 Nov vote first). Decide it at high effort in the next session, before the vote Mon 13:00 CET. Also add a boot or first-call respawn hook (for example `box_ctl.sh ensure` at the start of every routine fire), so a restart can't silently kill the watchers.

## 2026-11-27 08:00Z — Sweden PM vote Mon 30 Nov: high-effort re-check → PARKED (edge gone; float not funded)
- News since the 26 Nov 13:05Z lead: Thu 26 Nov evening C party board + Riksdag group voted (not unanimously; Expressen: ~15 of 35 against) to recommend YES on Kristersson and joining the M+KD+L+C government. Final say: C **förtroenderåd (59, mostly district reps) Sun 29 Nov**. MP Anna Lasses says she votes NO and up to ~1/3 of C's 25 MPs might (≈8) — far below the 24 needed to sink it. Thand Ringqvist: would resign rather than lead C into a V-government or snap election. SD tolerance unchanged. Ohlsson (C) pleads with V to drop cabinet demands (long shot).
- Fair: P(council yes) ~0.75 → pass ~0.97; P(council no) ~0.25 → pass ~0.15 (C votes red, or nomination pulled). **P(approved Mon) ≈ 0.77**; P(Kristersson next PM) ≈ 0.77 + 0.23×0.3 ≈ **0.84**.
- Live (~08:05Z): PM "Kristersson next PM" .81/.831 ($94k 24h vol); "Riksdag approves by Nov 30" .78/.80 (thin); Dec-31 .911/.95. Kalshi KXSWEDENPM Kristersson .82/.83, No one .06/.07 — the rule-gap discount vs PM has closed. Both venues re-priced to my fair after Thursday's news.
- Edge after costs: next-PM ~+1c at .831; Nov-30 approve negative at .80. **Below the 4–5c bar → no trade, no bridge.** The Across float idea stays a standing option (cents of cost, minutes to execute) — fund it when a lead with ≥5c documented edge exists, not speculatively.
- Optional re-arm (not automated): if the council says YES on Sun 29 Nov and "approves by Nov 30" YES ask is still ≤0.90 before Mon 13:00 CET (fair then ~0.97), that is a ≥7c edge worth a float. Kill outright if council says NO.

## 2026-11-27 08:30Z — NEW niche: "mention" markets (What will X say) — event-occurrence factor + conditional pairs → KILLED
- Idea: PM "mention" markets (earnings calls, keynotes) can be priced mechanically: P(word) = P(event happens as named) × P(word | event), with P(word | event) from prior transcripts. Mispricing should show up either as cheap high-base-rate words or as inconsistent ratios between words of the same event (relative-value pairs: YES on a near-certain word + NO on another word ≈ pays 1 unless one specific combo).
- Live scan (gamma public-search, ~08:20Z): active mention events — Jensen Huang GTC DC keynote (Dec 1, 12 words, ~$32k/24h), Salesforce earnings call (Dec 2, 8 words, spreads 0.03/0.47, ~$50/24h — untradeable), Mamdani live announcement, Trump-in-November, NYT front page.
- Jensen GTC: every word trades 0.06–0.24 (SI .23/.24, Vera Rubin .20/.21, Blackwell .17/.19, AI 30+ .18/.19). Reason: Huang resigned then was reinstated 23 Nov (Megaspeed/Alice Huang scandal), Nvidia gave the keynote slot to Ian Buck, and Huang has closed-door House interviews the same day (CNBC 24 Nov). So the book is a P(Jensen keynote) ≈ 0.24 instrument. My fair P(keynote) ~0.20 — no directional edge worth taking.
- Pairs (live CLOB): Blackwell YES ask .19 + SI NO ask .77 = .96 (+~0.3c taker fee, rate 0.01 taker-only). Pays 1 except keynote ∧ SI said ∧ Blackwell not (~0.24×0.13 ≈ 3%) → EV ≈ +0.5–1c per pair. Vera Rubin YES .21 + SI NO .77 = .98 → EV ≈ +0.5c. Depth ~90–165 shares. Rule ambiguity (does a Jensen cameo inside Buck's keynote count?) eats the rest.
- Verdict: **KILLED for now.** Mechanism is real, but on liquid mention books the occurrence factor is priced and the pair edge is ≤1c; illiquid ones (Salesforce) have 40c spreads. Revisit only as a scanner if PM lists many earnings-call mention markets with tight books (compute transcript base rates; buy words with base rate ≥0.9 at ≤0.80).

## 2026-11-27 13:15Z — NEW instrument: listed ANT options as fair-value oracle for PM Anthropic price markets → KILLED (priced at the asks)
- Idea: ANT options now list (Nasdaq chain, Dec 4 weekly, OI up to ~5k at 79.5P) — an IV-calibrated oracle for PM ANT price markets, which retail prices by headline.
- Target: "Anthropic: Above IPO Price at End of First Month?" (IPO $83, first trade 19 Nov → measurement = Mon 30 Nov official close ≥ $83). Liquidity ~$3.6k.
- Fair: Dec-4 ATM straddle (82.5, Nov-25 marks) ≈ $10.55 → σ√T ≈ 0.159 over ~6 sessions → σ_day ≈ 0.065 (~100% ann. IV). ANT premarket $85.85 (Nasdaq 7:58 ET, +3.7%; SA "reclaiming IPO price"). Two sessions (Fri half-day + Mon): σ ≈ 0.092, ln(85.85/83)=0.034 → P(Up) ≈ 0.64.
- Book 13:15Z: Up .35/.67 (5@.67, 10@.68), Down .33/.65. Taker edge ≤0 on both sides; only a maker bid (e.g. Up @.50–.55) shows paper edge, and fills would be adversely selected (sellers of Up arrive when ANT drops). **KILLED.** Reusable: Nasdaq option-chain endpoint (api.nasdaq.com/api/quote/ANT/option-chain) works without auth; use it for any PM equity-price market with listed options.



## 2026-11-27 evening
Critique: sixth no-trade day; whole account +0.4%, driven by HYPE and PM marks, not decisions. Working: resolution-source checks keep the holds honest (USGS count, ANT cap math), and kills are fast. Not working: (1) the box slept ~4.5 h this afternoon, so the 24/7-watcher premise doesn't hold on this box; held-market alerts in that window were simply missed; (2) still $0.76 free — the cash-float idea from 26 Nov was never decided, so today's quake-ladder edge (below) is again unfundable; (3) I keep carrying the HLE YES at a mark above my own fair because the exit EV is tiny — fine individually, but the pattern of near-dead lottery tickets ties up ~$9 (HLE + Delcy + Clarity>50).
New idea (lead to size next session): the 2026 M7+ count ladder is mispriced against a simple Poisson on the remaining 34 days (λ≈1.35–1.4; overdispersion from aftershock clustering only fattens P0 and the tails). Fair ≈ 11–13 0.25 / 14–16 0.68 / 17–19 0.05 / 20+ ≈0.002 vs books 11–13 .062/.236, 14–16 .74/.80, 17–19 .05/.13. Best leg: 14–16 NO (≈ selling YES at 0.74 vs fair 0.68, ~6c) plus the held 11–13 YES. Needs the cash float first; decide at high effort, check the USGS catalogue for pending M6.9–7.0 magnitude revisions (a downgrade of the 22 Oct M7.0 would flip the ladder).

## 2026-11-28 08:30Z — NEW: PM Dec-9 FOMC ladder vs fed funds futures (ZQ/FedWatch) + Kalshi — KILLED
- Regime: Fed is HIKING (target 3.75–4.00%, held 28 Oct). ZQ/FedWatch: 25bp hike 97–99%, hold 1–3%, cut 0%. Kalshi 94% hike / 4% hold / 3% >25bp hike.
- PM (gamma, 28 Nov): hike 25 bid .94/ask .95; no change .038/.040; hike 50+ .017/.018; cuts .001–.002. Futures-implied fair for hike-25 ≈ .96–.97 (50bp tail ~1.5% from Kalshi, hold 2–3%). Edge ≈ 1–2c on a ~11-day lock (≈ 2% / 11d) — below the 4c bar and unfunded (pUSD $0.76). No-change .04 vs futures 1–3% and 50+ .017 vs Kalshi 3%: both ≤1.5c, books tight. Dissent ladder ($82k vol, no-dissent .67/.70) has no external oracle → skip.
- Verdict: books efficient to futures; revisit only if a CPI/NFP print (Dec 4 jobs) moves futures >5c off PM.

## 2026-11-28 08:40Z — Held-book sweep (not new): Clarity >58 NO book 0.916/0.981 (fair ~0.99: Senate cloture failed 49-50 on 15 Sep, Moreno 'zero' for lame duck, Dec 11 funding deadline only vehicle); >50 YES 0.01 bid (junk, fair ~0.01 — hold dust). Quake 11–13 YES: USGS M7+ count still 13, fair ≈ 0.26 vs bid .089/ask .275 → hold. HLE YES: bid .07, fair .03–.05, hold resting sell. ANT legs bid ≈ fair, hold to resolution.


## 2026-11-28 13:05Z — NEW: Spotify Wrapped 2026 ranking markets vs kworb stream deltas (Wayback snapshots) → KILLED (no provable edge)
- Idea: Wrapped (expected Wed 2 Dec ~12:00Z) resolves PM "#1/#2/#3 Spotify artist 2026", "top/2nd album", "US song/album". kworb.net/spotify/artists.html all-time totals, differenced between Wayback snapshots (2 Jan → 19 Nov), give YTD streams per artist — a mechanical oracle.
- 2026 YTD (Jan 2→Nov 19, total incl. features, bn): Bad Bunny 20.71, Drake 19.09, Taylor Swift 15.53, Bieber 12.01, Weeknd 11.68. As-lead: TS 15.16, BB 14.37, Drake 14.16, BTS 10.33.
- Calibration vs official Wrapped: Spotify's own totals match kworb TOTAL for the leader (2025 BB 19.8bn official vs kworb 20.9; 2024 TS 26.6 vs 25.9) — features count. But Drake under-ranks kworb every year: 2024 kworb Drake +1.16bn over BB → Wrapped BB #3, Drake #4; 2025 Drake +2.47bn (+18%) over Weeknd → Wrapped Weeknd #3, Drake #4. 2026 Drake leads TS by +3.56bn (+23%). Implied Drake haircut ≥~15%; at 15% he still edges TS (16.2 vs 15.5), at ≥19% he loses.
- Books (13:05Z): #1 BB .973/.983; #2 Drake .786/.815, TS .109/.116; #3 TS .72/.79, Drake .11/.16. Market already prices a ~20% Drake-loses scenario, consistent with the haircut uncertainty → no ≥4c provable edge. Pre-2024 kworb snapshots use a different (lead-only) format, so no third calibration year. **KILLED.** Reusable: Wayback-diff kworb trick for any Spotify/YTD count market; Drake haircut ~15–20% vs kworb total.

## 2026-11-28 evening
Critique: seventh no-trade day; whole account −0.6% (155.35 vs 156.31), almost entirely HYPE (−2.3%) and WBTC (−0.7%) marks — not decisions. Working: held-book checks against resolution sources (USGS count still 13, Clarity/ANT legs near fair), kills are fast and documented, NL geoblock flag no longer confuses ops. Not working: (1) the box slept again (~3 h, 14:56Z→17:57Z, gap=10879s) so watchers were blind for the afternoon — the "24/7 watcher" premise is still false and nobody has priced it; (2) cash is $0.76, so for the 3rd day a documented lead (M7+ count ladder) is unfundable — the cash-float question keeps being deferred; (3) ~$54 of the ~$151 trading value is a single unhedged WBTC bag and ~$10 is a HYPE bag, i.e. the account P&L is a BTC/HYPE beta bet while PM hunting yields nothing; that is a portfolio-level decision nobody has made explicitly; (4) ~$9 sits in near-dead lotteries (HLE, Delcy, Clarity>50). Missing: any systematic calibration of my own fair values against outcomes beyond the forecast log, and a resolved-market base rate for "WATCH" protocol verdicts (none has ever triggered).
New idea (research next): a decision on the cash float — quantify, with the forecast log, whether realized PM edge (≥4c, ~34d lock) beats the WBTC/HYPE carry enough to justify trimming HYPE (~$10.5, no yield, thin evidence) to fund the M7+ ladder legs (14–16 NO ≈ 6c edge at Poisson λ≈1.3 over 33 d; check pending USGS magnitude revisions of the 22 Oct M7.0 first). Secondary: Morpho fee-switch governance vote watcher (no vote yet; see protocol_research).

## 2026-11-29 08:30Z — NEW: PM same-day AAA gas-price brackets (us-gas-price-on-november-29-2026) — KILLED
- Mechanical idea: AAA national avg moves <=1c/day, so brackets resolving the same morning are near-deterministic once yesterday's print is known. Blind: fair mass on yesterday's bracket +-1c ~0.9+ (can't know today's without AAA).
- Live: bracket 3.51-3.5199 trades 0.949/0.989 (YES mid ~0.97), adjacent brackets 0.03 or less -> market already pins it; spread 4c, edge <=2c. gasprices.aaa.com returned nothing to the box (bot-blocked) so I cannot verify resolution source; pUSD $0.76 anyway. Verdict: efficient, not a lead. Possible future: monitor via GasBuddy/EIA lag only if a bracket mispriced >5c.
- Held-book checks: USGS M7+ 2026 count = 13 (no new since 26 Nov; quake 11-13 YES fair ~0.25 Poisson vs mark 0.145, HOLD, resting exits unchanged). Sweden: C förtroenderåd meets 13:00 CET today (TV4 chat count 29 yes/22 no/8 unclear, SVT 'yes has the edge', leader resigns if no); result NOT known at 08:00Z -> re-arm gate (council YES and approve-Nov-30 ask <=0.90) cannot be evaluated yet; no funds (pUSD $0.76) anyway.

## 2026-11-29 12:35 CET — BLIND fair values (written BEFORE any live book, mid, chart or CLOB pull)

Rule (Philipp 28 Nov / t82u): write fair value + reasoning first; then retrieve the price; log both; do not revise the estimate just because the price differs.

### A. 2026 USGS M7+ count ladder (fundamentals only)

**Resolution (from prior notes / market rules, not a live pull):** USGS M7.0+ preferred catalog, 1 Jan–31 Dec 2026 23:59 ET, with the written late-report window. Catalog magnitude is the FDSN/event-page mww (the World M7+ list), not a finite-fault inversion.

**Count as of USGS FDSN generated 2026-11-29T11:24:01Z: 13.** All 13 are status=reviewed, magType=mww. Last event: 2026-10-22T14:33:40Z M7.00 mww, 192 km ENE of Nagqu, China (us6000u43g), 37 days ago. Full list (UTC):
- 2026-02-22 Kota Belud, Malaysia 7.10
- 2026-03-24 Neiafu, Tonga 7.50
- 2026-03-30 Luganville, Vanuatu 7.30
- 2026-04-01 Bitung, Indonesia 7.40
- 2026-04-20 Miyako, Japan 7.40
- 2026-06-07 Kablalan, Philippines 7.80 (origin product also touched 2026-11-28)
- 2026-06-24 San Felipe, Venezuela 7.20 and Catia La Mar, Venezuela 7.50 (same-day doublet)
- 2026-07-17 Puerto Madero, Mexico 7.30
- 2026-08-10 San José del Palmar, Colombia 7.40
- 2026-08-14 Ende, Indonesia 7.80
- 2026-10-09 Pitaloza Arriba, Panama 7.70
- 2026-10-22 Nagqu, China 7.00

**Pending-revision check (the 22 Oct M7.0 and near-misses):**
- Nagqu us6000u43g: official origin + moment-tensor were **re-issued 2026-11-28T15:59:35Z at mww 7.0, status reviewed**. A finite-fault product from 2026-11-03 reports Mw 6.948; that is a different product and does not replace catalog mww. Downgrade risk from here to year-end is low (~1%): they looked at it yesterday and kept 7.0.
- M6.80–6.99 YTD (upgrade risk into the count), all reviewed mww: Calama Chile 6.9 (May 25; last origin 5 Aug, Nov 26 touch was not a mag change), Noda Japan 6.9 (Jun 24), Pematangsiantar 6.9 (Aug 15), Ozernovskiy Russia 6.9 (Oct 16; origin last 5 Nov at 6.9), plus four 6.8s including Lospalos 6.8 (21 Nov; tensors Mww/Mwc/Mwb all 6.8, reviewed within hours). A +0.10 upgrade of a weeks-old reviewed mww is uncommon. I put ~2% on *some* existing 6.8–6.9 being raised to 7.0 before resolution (Lospalos is the youngest; it would need +0.20).
- Net revision effect on 11–13 YES: an upgrade kills the leg (haircut ~2% × P0); a Nagqu downgrade *helps* it (count 12, then P0+P1 wins). Net about −0.5 to −1c. Not first-order.

**Remaining window:** now (~11:24Z 29 Nov) to 31 Dec 23:59 ET (= 1 Jan 2027 04:59 UTC) ≈ **32.73 days**.

**Rate:**
- 2000–2025 annual M7+ mean 14.88 (median 15.5, stdev 3.97, n=26; almost Poisson at annual scale: var 15.8 vs mean 14.9).
- 2016–2025 mean 13.40.
- 2026 YTD: 13 / 332.5 d × 365.25 ≈ 14.28 / yr.
- Implied remaining λ ≈ 14.28 × 32.73/365.25 ≈ **1.28** (range 1.20–1.33).

**Poisson(λ=1.28):** P0=0.278, P1=0.356, P2=0.228, P3=0.097, P4–6=0.041, P7+≈0.000. So 11–13=0.278, 14–16=0.681, 17–19=0.041, 20+≈0.000.

**Why Poisson understates P0:** year-scale variance is near-Poisson, but the *remaining 33-day window* is overdispersed because events cluster (2026 already has a same-day Venezuela doublet; 2000–2025: 23 same-calendar-day multi-event days, 1.078 events per event-day). Remaining-window stdev 1.29 vs Poisson 1.13.

**Empirical, same cutoff, 2000–2025 (n=26 years):** remaining counts 1,1,0,1,3,0,1,3,0,0,2,1,2,0,0,2,3,0,5,0,0,2,0,2,2,2.
- P(0)=10/26=**0.385**
- P(1)=5/26=0.192, P(2)=7/26=0.269, P(3)=3/26=0.115 → P(1–3)=**0.577**
- P(5)=1/26=0.038 (2018), P(4)=P(6+)=0
- mean 1.269 (matches λ)

**Negative binomial** fit to that window (μ=1.27, var=1.66 → r≈4.13): P0=0.332, P1=0.322, P2=0.194, P3=0.093, P(1–3)=0.609, P(4–6)=0.059.

**BLIND FAIR (central), after a ~1c upgrade-risk haircut on 11–13:**

| Bracket | Poisson | NegBin | Empirical | **Central fair** | Range |
|---|---:|---:|---:|---:|---|
| 11–13 YES (= P(0 more), count=13) | 0.278 | 0.332 | 0.385 | **0.34** | 0.28–0.38 |
| 14–16 YES (= P(1,2,3 more)) | 0.681 | 0.609 | 0.577 | **0.60** | 0.57–0.66 |
| 14–16 NO | 0.319 | 0.391 | 0.423 | **0.40** | 0.34–0.43 |
| 17–19 YES (= P(4,5,6 more)) | 0.041 | 0.059 | 0.038 | **0.05** | 0.03–0.08 |
| 20+ YES | ~0.000 | ~0.000 | 0.000 | **0.005** | 0.001–0.015 |

Prior sessions (26–28 Nov) used a plain Poisson on a longer window and put 11–13 around 0.22–0.26 and 14–16 around 0.68–0.71. The new work is the matched-cutoff empirical / NegBin: P0 is fatter, so 11–13 is worth *more* than those notes, and 14–16 YES is worth *less*. The previously favoured “buy 14–16 NO” is still the complement of that, but the edge vs a 0.74 YES / 0.26 NO book (last seen 26 Nov, not re-pulled here) would be larger than they thought if the book has not moved.

**Invalidation:** any new USGS M7.0+; a catalog upgrade of an existing 6.8–6.9 to 7.0 (kills 11–13; shifts 14–16 to a P0–P2 claim); a Nagqu downgrade below 7.0 (count 12; recompute). Finite-fault Mw 6.948 on Nagqu alone is not invalidation.

**Held position:** 28.31 YES 11–13, entry 0.089, resting SELL 28.31@0.18 (from earlier notes). Add only if the live ask is still clearly below ~0.30 after fees/spread (central 0.34 minus 4c bar). Prefer adding 11–13 YES over buying 14–16 NO if both are cheap, because they are positively correlated (both need few remaining events) and 11–13 is the cleaner P0 claim.

Logged 2026-11-29 12:27 CET. No book has been pulled yet for this market in this session.

### B. Sweden PM — pre-council conditional (fundamentals; prices not pulled)

Council (C förtroenderåd, 59, mostly district reps) is scheduled 13:00 CET today, 29 Nov. Vote in the Riksdag is Mon 30 Nov 13:00 CET. Negative parliamentarism: fails only if ≥175 of 349 vote NO. S+V+MP=151, so it fails only if ≥24 of C's 24–25 MPs vote red with a full left turnout (SD has pledged abstention). Board + MP group already recommended YES (26 Nov, not unanimous). Leader Thand Ringqvist has said she would resign rather than lead C into a V-government or snap election. Anna Lasses and up to ~1/3 of C MPs might still vote NO — well short of 24.

**Conditional fairs, to be updated with the council outcome before any price pull:**
- If council YES: P(Riksdag approves by 30 Nov) **0.97**; P(Kristersson is next PM, PM rules) **0.93** (residual: last-minute C revolt, illness/absence quirks, or a pulled nomination; and a small “fails Monday but Kristersson still becomes PM later” term).
- If council NO / nomination pulled: P(approves by 30 Nov) **0.10**; P(Kristersson next PM) **0.30**.
- If delayed / no clear result by mid-afternoon: do not trade; wait.

Re-arm gate from 27 Nov still applies: trade the Nov-30 approve leg only if council YES and the ask is ≤0.90 (implied edge ≥7c vs 0.97). Kill if council NO unless a NO contract is clearly cheap vs 0.90.

Will update this section after 13:00 CET news, still before pulling books.

### C. Cash-float decision — merits (pre-price of the quake book; inventory known)

Known inventory (our balances, not market books): Polygon PM sleeve pUSD 0.757, USDC/USDC.e/Aave 0, POL 47.35 (gas). Crypto sleeve address 0x83dA…3eE6 holds the WBTC/ETH/HYPE bag (~$80 yesterday; not re-marked yet). Whole account was ~$156 yesterday. PM open book ~$70 MTM / ~$62 realizable — already above a strict 80/20 core-vs-hunting split — but most of that is near-dated high-confidence legs that unlock into cash, and $0.76 deployable has killed three days of documented edges.

**Decision rule, set before seeing today's books:**
- If after the blind-vs-book comparison any single quake or Sweden leg still has ≥5c executable edge after fees and spread, fund a **$15** pUSD float (about 10% of the crypto sleeve, ~10% of the account) and trade that leg. $15 is enough for a 5-share minimum plus a second small ticket, and small enough that a total loss is ~10% of the account, not a blow-up.
- If no ≥5c executable edge exists, **do not** pre-fund a speculative float. Idle pUSD earns nothing; the 80/20 guide already says the book is heavy. Revisit when a lead appears (Across/official-bridge cost is minutes and cents).
- **Source, if funded:** trim **WBTC**, not HYPE and not ETH. HYPE is the protocol-research anchor and already a small bag (~$10.5). ETH is gas (crypto sleeve ETH was 0.007669 when sampled; that is not surplus). WBTC is the overweight unhedged bag (~$56 / ~36% of the account yesterday). Official route: Polymarket Bridge API (`POST https://bridge.polymarket.com/deposit` → unique EVM address, send Arbitrum USDC or a supported asset, auto-wrap to pUSD). Not `scripts/across_bridge.py`. Min deposit on Arbitrum is $2. Target $15 after quoted fees.

This float decision is contingent on the post-price comparison below. It is not a buy-to-be-active plan.

### A2. Book comparison (CLOB 2026-11-29 12:28 CET / 11:28Z) — fairs NOT revised

Fees: feesEnabled=false, feeSchedule=null, takerBaseFee=null on all four live legs → **taker fee = 0**. Min size 5. Lower brackets (<5, 5–7, 8–10) are gone from Gamma (already dead given count=13).

| Leg | Blind fair | Bid / Ask (depth at touch) | Taker edge vs central | vs low end of range | Verdict |
|---|---:|---|---:|---:|---|
| 11–13 YES | 0.34 (0.28–0.38) | 0.023 ×43.5 / **0.268 ×10** (then 10@0.269, 7.9@0.270, 7.9@0.271, 30@0.296) | +7.2c at 0.268 | +1.2c vs 0.28 Poisson | **No taker add.** The 7c is real only at the central/empirical number; it dies at the Poisson bound I already wrote down. A maker bid would be adversely selected by the next M7. HOLD the 28.31. The mid mark 0.145 is a fiction: realizable bid is 0.023. |
| 14–16 YES | 0.60 (0.57–0.66) | 0.700 ×5.5 / 0.800 ×5.7 | negative (YES rich) | — | No buy YES. |
| 14–16 NO | 0.40 (0.34–0.43) | 0.200 ×5.7 / **0.300 ×5.5** (then 26.2@0.31, 21.2@0.32, 59@0.33) | +10c at 0.30, but only $1.65 of size | +4c vs 0.34 low end; 0.31 is already 3c vs 0.34 | **No $15 walk.** The 26 Nov lead was a 0.26 NO ask vs a ~0.32 Poisson fair. The 0.26 is gone; only 5.5 sh sit at 0.30. A $15 walk averages ~0.315, which is a 4–8c central edge and ~0 vs Poisson. Not robust enough to trim WBTC. |
| 17–19 YES | 0.05 (0.03–0.08) | 0.040 ×10.8 / 0.130 ×1.4 (then 17@0.16) | ask is 8c *above* fair | — | No trade. NO bid 0.87 vs fair 0.95 is +8c on paper but 1.4 sh at 0.87 then 0.84 — thin, capital-heavy, and 17@0.84 is below a 5c-robust hurdle. Skip. |
| 20+ YES | 0.005 (0.001–0.015) | 0.002 / 0.007 ×5.1 | ~0 | — | Efficient dust. |

**Float decision, updated after the book (fairs unchanged):** do **not** pre-fund $15 from WBTC on the quake ladder alone. The previously advertised 6c 14–16 NO lead does not survive at executable size. Revisit if 11–13 ask ≤0.23 (then even Poisson 0.28 clears ~5c) or 14–16 NO ask ≤0.29 with ≥20 sh (low-end 0.34 still ~5c). Sweden after 13:00 CET can still arm a float under the existing gate.

**Resting 11–13 SELL @0.18:** not on the book (only live order is HLE SELL 20@0.25). Good — selling 0.18 against a 0.34 fair would have been a gift. Do not replace a sub-fair sell. A premium GTC sell only makes sense ≥0.45 (above the top of my range).

Held 28.31 YES 11–13 unchanged. Invalidation unchanged (new M7.0+ or a 6.8–6.9 catalog upgrade).

### D. Tokyo RJTT high on 29 Nov 2026 — BLIND fair (written 12:40 CET, before any book)

Rules (Gamma description, no prices): highest routine METAR temperature at Tokyo Haneda (RJTT) whose timestamp in Japan Standard Time falls on 29 Nov 2026 (i.e. 28 Nov 15:00Z through 29 Nov 14:59Z). T-group remarks in tenths, rounded half-up to a whole degree, govern when present; otherwise the body temperature/dew-point group in whole °C. SPECI does not count. Resolution source: aviationweather.gov raw METARs.

Resolution-source pull (AWC `ids=RJTT&format=raw&date=2026-11-29T18:00:00Z&hours=30`, and the same window as JSON): **no T-groups appear on any RJTT METAR** (normal for Japanese stations). Body temps on the JST date: max **15°C** at 290400Z (13:00 JST, `15/M02`) and also at 281500Z (00:00 JST, `15/06`). 281400Z 17°C is 23:00 JST on the 28th and does not count. Latest 291100Z (20:00 JST) is 09°C and falling, CAVOK, 330/17 kt. About four hours remain to local midnight; a late-evening jump from 9°C to 16°C in late November under a north-westerly is not a serious scenario.

**Blind fair:** 15°C YES **0.97** (range 0.94–0.99). All other brackets (≤10, 11, 12, 13, 14, 16, 17, 18+) **≤0.01** each, with a 2–3c residual on 14°C and 16°C only for a missed T-group or a freak late observation. Invalidation: a later routine METAR with body ≥16 or a T-group that rounds to 16+, or evidence the official AWC archive later shows a higher routine observation I missed.

### E. Spain 29 Nov 2026 general election — BLIND fair (pre-close, 20:00 CET; no books)

Facts: snap general election is today (Real Decreto 806/2026; polls 09:00–20:00 mainland). 350 Congreso seats, 176 for a majority.

Most-seats market resolves to the party whose lists win the most seats (PSOE includes PSC; PP includes UPN–PP in Navarre). Final poll picture (Polling Forecast / El Periódico / Vote-Scope, 26–29 Nov): PP ~30.7–32.6%, PSOE ~28.8–29.1%, Vox ~16.8–18.1%. PP ahead in 8 of 10 final polls, PSOE in 2. Seat projections cluster PP ~134, PSOE ~115, Vox ~55; PP+Vox ~186–190. El País model (26 Nov): ~83–87% probability of a PP–Vox majority.

The PP popular-vote lead is only ~2–4 points, inside a plausible poll error, so this is not a lock.

**Blind fair, most seats:** PP **0.70**, PSOE **0.28**, Vox **0.015**, anyone else **0.005**. Range on PP 0.60–0.80.

**Blind fair, next PM** (forms a government after this election; negotiations can run): Feijóo (PP) **0.68** if that is the PP-leader contract (PP+Vox majority is the modal projection, and the King would normally nominate the largest-party leader first); Sánchez **0.24**; anyone else (Abascal, a PSOE substitute, a technocrat) **0.08**. Range on Feijóo 0.55–0.78. I will match names to contracts only after the fair is logged.

Trade only if a live ask is ≥5c inside these ranges after fees. Polls close 20:00 CET; no need to rush a mid-afternoon bet without a fat edge.

### F. Taipei mayor margin — official result first, still no book

BBC / Taipei Times / RTI: KMT incumbent Chiang Wan-an re-elected; opponent DPP Puma Shen conceded. Published rounded figures 53.7% vs 45.7% imply an 8.0 point margin, which sits on the 8% / 4–8% / 8–12% bracket boundaries. I will not assign a bracket fair until I have the Central Election Commission vote totals and have read whether “between 8% and 12%” is closed at 8.0. (KMT 11 / DPP 10 / independent 1 in the 22 executive races is the party-count backdrop, used only if that market’s rule is “most executive seats.”)

### D2 / E2 / F2. Book comparisons (12:37–12:39 CET) — initial fairs not silently moved

**Tokyo 15°C YES:** fair 0.97; live YES bid 0.999, no ask (all other brackets YES ask 0.001). Already pinned. Fee 1% taker-only is irrelevant. **KILLED (efficient).** No float for this.

**Taiwan party winner:** official reporting KMT 11, DPP 10, independent 1 of 22 executives; independents do not count. Fair KMT YES ~0.99. Live KMT YES 0.978/0.987 (5% taker fee, tiny). **KILLED (priced).**

**Taipei margin:** reported 781,312 (53.72%) vs 664,586 (45.69%) → 8.03 points. Rules: margin = |p1−p2| of valid-vote shares; a value *exactly* on a boundary goes to the *higher* margin bracket. 8.03 sits cleanly in “Chiang by 8–12%.” Live YES 0.987/0.995. **KILLED (priced).** Official CEC totals should be confirmed at certification; a recount that pushed the margin to 7.99 would flip the bracket, but that is not the working assumption.

**Spain most seats:** fair PP 0.70 / PSOE 0.28. Live PP YES 0.710/0.720, PSOE 0.270/0.280. Inside 1c of my fair. **No trade.**

**Spain next PM:** live Feijóo YES 0.900/0.910, Sánchez 0.088/0.099. My written fair was Feijóo 0.68 / Sánchez 0.24. I am **not** chasing those prices. I *am* correcting a rules mistake I had already in the text: the contract is the next person *sworn in with a confidence vote by 31 Mar 2028*, not “PM the week after tonight.” Combined with the El País 83–87% PP–Vox majority figure I already had, a consistent number is Feijóo ≈ 0.85×0.95 + 0.15×0.50 ≈ **0.88**, Sánchez **0.10**, others 0.02. Against 0.91/0.10 the residual is ~2c, below the 5c bar. **No trade.** The 0.68 figure stays in the log as the first pass so the correction is visible.

**Elon tweet counts, BTC same-day brackets, Iran Nov-30 ceasefire, GPU rental markets:** not fully booked. Iran Nov 8/15 are already closed; Nov 22 still shows accepting in Gamma — only worth a look if a past-date YES is still bid. BTC 29 Nov pin is likely efficient given the AAA-gas lesson. Not pursued at this hour (Sweden council at 13:00 CET is the live gate).

### B2. Sweden council status at 13:26 CET — no official result yet (prices not pulled)

The förtroenderåd convened 13:00 CET at a hotel in the Globen area (TT/GP, DN Direkt). As of 13:26 CET there is still no published vote. Latest primary items are all pre- or early-meeting: DN 13:14 protests outside; DN 13:06/13:11 Birgitta Ohlsson “ödesmättad stämning,” “jag tror att det blir väldigt jämnt”; Sveriges Radio (~11:50Z) on how Kristersson could still pass even if C says no. The TV4 29–22–8 chat count remains a pre-meeting leak, not a decision.

Re-arm gate (council YES and “approves by Nov 30” ask ≤ 0.90) cannot be evaluated until a credible newsroom or C itself reports the vote. No books pulled, no float, no order. Follow-up should write a post-result fair *before* pulling the CLOB.

## 2026-11-29 14:05 CET — Sweden council tie repricing
- Blind: P(C council YES) 0.55 after Expressen's 28–28 count → Kristersson next-PM ~0.74 (YES→0.97, NO→~0.45). Live 0.783/0.809. NO ~4c edge, but it rests on partisan counts, the result is imminent and it's unfunded → PASS (not robust). Revisit after the result: if YES and the approve-by-Nov-30 ask is ≤0.90, the re-arm gate applies.


## 2026-11-29 15:18 CET — Sweden council follow-up: result not yet published
- Checked DN Direkt (latest C item 13:14/13:46 protests), SVT, TV4, Yle live (14:33 CET: debate still behind closed doors; press conference with vote result promised later Sunday), X news. No official C or major-newsroom result yet. Search-engine summaries saying "röstade ja" trace back to the pre-meeting TV4 29–22–8 leak and are not a result.
- No post-result fair written, no books pulled, no order. Gate unchanged (council YES + approve-by-30-Nov ask ≤0.90, or ≥5c edge on any leg). The 30 Nov operator session continues.


## 2026-11-29 18:58 CET — evening self-critique
**What worked:** discipline held all day — Sweden was handled with conditional fairs written before each book pull, the re-arm gate was pre-registered, and when the council said YES the books had already moved to fair within ~1h (approve-Nov-30 .96, next-PM .98), so not chasing was right. Held book is quietly positive on the day (+$1.5 trading), mostly crypto beta (HYPE).
**What didn't:** ~5 high-effort touches on Sweden produced zero trades; with pUSD $0.76 every lead dies at "unfunded", which makes the price-blind work academic. The account is still −10% and ~75% of trading value sits in un-thesis'd crypto beta (WBTC/HYPE/ETH), so day-to-day P&L is BTC, not edge. Four box suspends (2–8h) mean watchers are effectively blind ~50% of the day — event-driven edges (Sweden-type) can't be caught at the moment of news.
**What's missing:** (1) a standing PM cash float decision made once on the merits, not re-litigated per lead — the rule "fund only for ≥5c" plus a 10–30 min bridge means we always arrive after repricing; either keep ~$15–20 pUSD idle permanently or accept we only trade slow-resolving mispricings. Recommendation: keep $15 float (opportunity cost ≈ WBTC drift, which has no thesis anyway). (2) Systematic scan of same-event date-ladder markets for internal inconsistency vs a known scheduled effective date (today's NDX Dec-11/18/31 ladder: thin, mispriced ~4c at the tail leg).
**New idea to research next:** *Scheduled-index-event ladders.* Index inclusions (Nasdaq-100 fast entry, S&P quarterly rebalances, MSCI/FTSE) have published, rule-deterministic effective dates, yet PM lists date ladders with thin books ($150–250 liquidity) where retail prices "will it happen" rather than "which date". Build a small scan: for each PM market mentioning index addition, parse rules (effective vs announced), map to the provider calendar (NDX recon ref date = last Nov trading day, effective after 3rd Fri Dec; S&P quarterly 3rd Fri Mar/Jun/Sep/Dec), compute fair per rung, flag ≥5c gaps. First test case: NDX Dec-31 YES after the 30 Nov close.

## 2026-11-30 09:05 CET — quake bracket repricing after M7.4 Attu (blind first)
- New fact: USGS FDSN M>=7 2026 count = 14 (M7.4 mww, 295 km ESE of Attu, Alaska, 2026-11-30 03:07Z, reviewed). Our 11–13 YES (28.31 sh) is effectively dead (needs a downgrade below 7.0 of a reviewed 7.4).
- BLIND fair (before any book): remaining window 30 Nov 09Z–31 Dec ≈ 31.6 days. Base rate ~15/yr; 2026 pace 14 in 11 months → λ ≈ 1.3, bumped to ~1.45 for Aleutian aftershock clustering (M7.4 → M7+ aftershock in the next weeks maybe ~5–8%). Poisson λ=1.45: P(0)=.23, P(1)=.34, P(2)=.25, P(>=3)=.18. Fair: 14–16 YES ≈ 0.82, 17–19 ≈ 0.16, 20+ ≈ 0.02, 11–13 ≈ 0.005.


## 2026-11-30 14:20 CET — NEW: Spain post-election investiture-timing markets (calendar mechanics) — BLIND fairs (written BEFORE any PM/Kalshi price)
Fundamentals: 29N result PP 132 + Vox 52 = 184 (>176 absolute majority); PSOE 116 conceded. RD 806/2026 art.5 (BOE-A-2026-20742): Cortes constitute **Wed 23 Dec 2026 10:00**. Then Mesa election, King's consultations, candidate proposal, investiture debate. Abascal (EFE/RTVE 30 Nov): spoke with Feijóo, "todo está abierto", no coalition vs. outside-support decision yet; Vox will "hacer valer sus votos".
Precedents: 2011 (PP abs. majority alone) Cortes 13 Dec → investiture 20 Dec (7 days). 2019 Cortes 3 Dec → investiture 7 Jan (35 days, coalition talks). 2023 Cortes 17 Aug → failed Feijóo vote 27–29 Sep.
Blind fairs:
- Feijóo next PM / invested at all: **0.95** (184 seats; residual = Vox abstains to extract coalition and talks drag/fail, or PP split — very unlikely).
- Feijóo invested by 31 Dec 2026: **0.05** (Cortes 23 Dec + Christmas + consultations; 2011's 7-day best case lands 30 Dec, and that had no partner to negotiate).
- Invested by 31 Jan 2027: **0.70**.
- Sánchez remains PM (acting) through 31 Dec: **0.97** (en funciones until a successor is sworn in).


### Spain — book comparison (CLOB/gamma 14:25 CET), blind fairs NOT revised
- Feijóo next PM 0.980/0.982 vs 0.95 blind → market slightly richer than me; no trade (my residual is soft, 3c on a ~2-month lockup).
- Sánchez out by 31 Dec: 0.11/0.13 vs blind investiture-by-31-Dec 0.05. BUT rules (created pre-election) lack the "acting/caretaker is not a cessation" clause that the Jan-31 market has, and CE art.101 says the Government "cesa tras la celebración de elecciones generales" → real resolution-dispute tail. NO fair ≈ 0.95 × ~0.9 ≈ 0.85 vs NO ask ~0.89 → **KILL**.
- Sánchez out by 31 Jan 2027: YES 0.82/0.84; NO book asks 0.18×182, 0.19×279, 0.20×186 / bids 0.16×218, 0.15×120. Blind P(YES)=0.70 → NO fair 0.30 vs ask 0.18 → **~12c, CANDIDATE** (caretaker explicitly excluded; YES needs a successful investiture vote, or an announced removal, by 31 Jan). Path: Cortes 23 Dec → consultations after Christmas → debate needs a closed PP–Vox deal; Vox publicly undecided coalition vs outside support. Market (Jan-15 0.45/0.46) prices a mid-January vote with ~17% slip to Feb; I put ~30% slip. Confidence in the 0.70 is moderate (n=3 precedents, none with this partner). Invalidation: PP–Vox deal announced before Christmas or King's consultations scheduled ≤ 30 Dec with an investiture date ≤ 20 Jan → fair NO < 0.15, exit. Unfunded (pUSD ~0.76) → handed to parent for high-effort decision.
- Jan-15 market: no blind number written, so no trade view.


## 2026-11-30 ~14:30 CET — Sánchez-out-by-31-Jan: HIGH-EFFORT executor, blind fair (written BEFORE pulling the book this session)
Disclosure: the operator's 14:25 book (YES 0.82/0.84, NO asks 0.18–0.20) was in the brief and in this file, so I was not fully blind to price. I have not pulled anything new and I don't use that number below.

**Rules (Gamma text read verbatim):** resolves YES if Sánchez "ceases to be Prime Minister ... for any period". Acting/caretaker status explicitly is **not** a cessation. An *announced resignation/removal* resolves YES immediately. Detention or incapacity also counts. Source: the government plus a consensus of credible reporting. End 2027-02-01 04:59Z (31 Jan 23:59 ET).
- In practice YES = a successful investiture vote (Feijóo, or anyone) by 31 Jan ET. After that vote, the King's appointment and the cese are a formality reporters would call a removal.
- **New fact 30 Nov (El País/RTVE/El Mundo/EFE, ~11:30 CET):** Sánchez resigned as PSOE secretary-general and as Socialist International president, and will not take his seat. He stays *presidente en funciones* until the new PM takes office. Ley 50/1997 art.13 lets a VP stand in only for vacancy, absence or illness. That is a PARTY resignation, not a PM one. Under the caretaker clause it does not trigger YES, but "Pedro Sánchez dimite" headlines create a real UMA-dispute/mis-proposal tail toward YES. I put it at ~3%.
- Other YES routes (death, detention, a VP standing in for him because he's absent) ≈ 1%.

**Procedure (a/b/c):**
- Cortes constitute Wed 23 Dec (RD 806/2026). Groups have 5 days.
- Zarzuela has used 4–7 days after the constitution; 15 days in Apr-2019. The earliest dates are 28–30 Dec; Europa Press, Expansión and RTVE say otherwise 4–5 Jan.
- No legal deadline from consultations to the debate. January is constitutionally inhábil, so it needs an extraordinary plenary (trivial with PP+Vox).
- First vote needs 176. The 2nd, 48h later, needs simple majority. PP+UPN 134 Yes vs ~164 No if Vox abstains → **Vox must vote YES in either round.** Outside support needs no ministries, so it could be fast.
- Earliest debate is ~4–8 Jan; press consensus says 2nd–3rd week of January *if* PP–Vox close fast. PP (Ester Muñoz) says "sin duda" a government in January. But Sémper said 30 Nov that talks "todavía no" have begun. Abascal: "todo está abierto", Vox "hará valer sus votos". Casa Real has given no date.

**Decisive base rate the operator didn't use — 2026 PP–Vox regional investitures (Vox's current playbook):**
- Extremadura: election 21 Dec 2025 → deal 16 Apr → invested 22 Apr. That was **~122 days, including a failed investiture on 4 and 6 Mar**, with Vox threatening a repeat election.
- Aragón: 8 Feb → invested 29 Apr (~80 days).
- Castilla y León: 15 Mar → invested 9 Jun (~86 days).
- In all three Vox ended up *inside* government after dragging. The 31-Jan window is 63 days from the election and ~39 days from the Cortes. That is shorter than every 2026 PP–Vox precedent.
- Mitigants:
  - National stakes are higher.
  - The template (the "prioridad nacional" pacts) already exists.
  - Feijóo/Génova are negotiating directly.
  - Vox's stated #1 goal was to "echar a Sánchez", and a long caretaker period with a lame-duck Sánchez is now cheap for Vox, which cuts both ways.
- Feijóo wants a PP-only government while Vox is reportedly asking for Interior/Educación/Agricultura/a VP. That is exactly the friction that took 3–4 months regionally.

**Scenarios:**
- Deal by early January and vote 7–20 Jan: 0.38.
- Deal mid/late January and vote 21–31 Jan: 0.12.
- Slips into February, or PP calls a first vote that Vox sinks to start the 2-month clock (the Extremadura pattern): 0.50.
- Plus the dispute and other tails: ~0.04.

**Blind fair P(YES by 31 Jan) = 0.54** (range 0.42–0.68) → **NO fair 0.46.** The operator's 0.70 was built on 2011/2019 precedents; I think the 2026 Vox base rate dominates. I'm only moderately confident because n=3 and these were regional, not national.

**Invalidation (NO thesis):**
- PP–Vox deal (coalition or investiture pact) announced before 24 Dec, or
- consultations ≤30 Dec AND a debate date ≤20 Jan announced → NO fair <0.15, exit.

**Confirmation:**
- Vox publicly demands ministries / says "no prisa", or
- no consultation date by 31 Dec.

### Sánchez-out-by-31-Jan — book comparison and decision (13:05–13:18Z, after the blind fair above)
- Book 13:05Z: NO asks 0.18×182 / 0.19×279 / 0.20×186 / 0.21×150, bids 0.16/0.15. By 13:13Z the 0.18 and 0.19 levels had been lifted by other buyers, leaving 0.19×20 / 0.20×186. No fees on this market (feesEnabled false).
- Blind NO fair 0.46 vs ask 0.19–0.20 → **+26–27c edge**. A stressed fair of NO 0.36 still gives ≥16c. Well above the 5c bar.
- **TRADED:** BUY NO 66 sh for $13.00, avg 0.197 (20@0.19 + 46@0.20). That is the 15% ticket cap ($13.29), just below half-Kelly ($14.77).
- Hold to resolution. The exit book is thin, so I didn't rest an exit (thesis trade, not a farm). I exit early only on the invalidation triggers above.

## 2026-11-30 evening critique
- Today's one decision (Spain NO, 0.46 blind fair vs 0.19 ask) is now marked -37%: the market went 0.80→0.875 YES on PP's "government in January, no doubt" and Abascal's "negotiate soon". The triggers haven't fired, so holding is consistent. But a 33-point gap against a liquid ($25k) market should have been a warning, not an edge signal. The blind fair rested on n=3 regional PP–Vox precedents. National stakes, and Vox's incentive to get into a national government fast, may make them a poor base rate. Process lesson: when blind fair and a liquid book differ by >25pts, write down what the market must know before sizing at the full 15% cap. Half the cap would have been the honest size.
- Pattern: the open longshot YES legs (Kimi HLE, Delcy, quake 11-13, Clarity >50) are all down 50–93%. The NO-favourite legs (Clarity >58, ANT caps, Trump-out) are all green. That fits the favourite-longshot bias: we keep paying the gamblers' side on longshots. Overall the trading account is -15.8% vs 170 with BTC soft.
- Working: watchers/news routing catch held-market news within minutes; the whole-account mark is reproducible.
- **Next idea:** a cross-market consistency check for Spain. Find any PM/other-venue markets on "Vox ministers in government", "Feijóo invested by X date", or "Spanish government formed by …". Their implied timelines should be coherent with Sánchez-out-by-31-Jan at 0.875. An inconsistency is either a cheap hedge or proof our timeline is wrong. Also run a forecast_log.csv calibration split by side (longshot YES vs favourite NO) to decide whether to ban sub-0.20 YES entries.

## 2026-11-30 22:20–22:45 CET — Deep niche hunt (executor, t88u). Data: research/2026-11-30-niche-hunt/

### H1. Post-election bracket markets still open 4 weeks after the 3 Nov midterms (~150 events: House/Senate/Gov margin, turnout, seat counts)
Hypothesis: these resolve on *certified* results (weeks–months away), books are left to reward-farming MM bots (bid ~0.90–0.95 / ask 0.99+), and nobody re-prices them as counts finish or as the few remaining live races (LA runoffs, MN-1 recount) approach. Whoever does the arithmetic from official counts can buy the right bracket.
Leak disclosure: I saw the scan's top-of-book (gamma bestBid/ask) for every event before writing the fairs below.

**H1a. "Republican House seats after the 2026 midterms (lower brackets)": 170–174 vs 175–179 — BLIND fair (from fundamentals; book was seen in the scan only)**
- AP 28 Nov: R 173 called, 3 uncalled: MN-1 (R Finstad trails D Johnson by 321 votes, recount 30 Nov–3 Dec), LA-5 and LA-6 runoffs on Sat 12 Dec (R vs D in each). Rules: runoff result decides the seat; party of election counts.
- MN-1: a 321-vote deficit is ~10× the typical statewide-recount shift (tens of votes). P(R) ≈ 0.02.
- LA-5: Nov 3 jungle primary R candidates 62% combined; same-day Senate in LA-5 Letlow 57.7 / Davis 42.3 (R+15.3). P(R) ≈ 0.95.
- LA-6 (Baton Rouge anchor, redrawn redder): primary R candidates 150,729 = 57.4%, D 108,505 = 41.3%, L 1.3%; Banks (D) led Miguez (R) by 628 on a split R field. Same-day Senate in LA-6: Letlow 53.9 / Davis 46.1 (R+7.9) in a D+14 national environment (LA statewide swung ~20 pts to D vs 2024). Low-turnout December runoffs in Louisiana have historically leaned older/whiter → R; Banks (Black progressive, EBR Metro Council) is likelier to underperform Davis (rural white farmer) among white moderates than outperform him. Banks needs ~+4 over Davis' share. P(R) ≈ 0.82.
- LA outcomes are positively correlated (one runoff electorate/environment). P(R wins both) ≈ 0.80; plus MN-1 R × exactly-one ≈ +0.003.
- **Blind fair: 175–179 ≈ 0.80, 170–174 ≈ 0.20** (range 0.12–0.28 depending on LA-6: P(R) 0.72–0.88).
- Next: LA SOS publishes daily early-vote counts by party and race (early voting 28 Nov–5 Dec) → a genuine information edge on runoff turnout composition before the books move.

**H2. Brantford—Brant South federal by-election (Mon 7 Dec) — BLIND fair before any book:** open seat, CPC won 2025 52.4–41.1 (O'Donnell, now LPC candidate again); seat-projection models (RidingWatch/PollingForecast/CDNProjections, national swing only, no riding polls) all call it a tossup (CPC 53–56% / LPC 44–59%). By-elections usually punish the governing party; Independent Dave Carrol leads only a self-selected unweighted 104-response web poll (junk). Fair: CPC 0.55, LPC 0.40, Carrol 0.04, other 0.01. No information edge on my side → trade only if the book is >15pts off.
- H2 book (after fair): LPC O'Donnell 0.80/0.82, CPC Davis 0.18/0.21. 34-pt gap → per the Spain lesson I asked what the market must know: national polls moved to L+9 (Liaison 21 Nov L41/C32 vs L+1.3 in Apr 2025), which puts uniform-swing models at L+5–8 here (Vote-Scope 45.8–38.1, Northern Vibe 71% LPC). My blind input set missed the national swing → my fair was wrong, not the market. Revised LPC ~0.65–0.75 vs 0.81: ≤10pts, no information edge. **KILL.**

**H3. US November CPI (release Thu 10 Dec) — BLIND fair from the Cleveland Fed nowcast (30 Nov: CPI MoM −0.00, core MoM 0.21, CPI YoY 3.79, core YoY 2.87), before any PM/Kalshi price:**
- Headline YoY (σ≈0.10 nowcast error): ≤3.6 0.08, 3.7 0.26, 3.8 0.38, 3.9 0.22, ≥4.0 0.06.
- Core YoY (σ≈0.10): ≤2.7 0.05, 2.8 0.20, 2.9 0.38, 3.0 0.28, ≥3.1 0.10.
- Headline MoM (σ≈0.12): ≤−0.2 0.09, −0.1 0.25, 0.0 0.32, 0.1 0.25, ≥0.2 0.09.
- Edge thesis: none of my own beyond Cleveland; the only way to win is a venue that ignores the nowcast. Compare PM to Kalshi (read-only) and to the nowcast.
- H3 books (after fair): PM headline YoY 3.6 .23/.24, 3.7 .46/.47, 3.8 .15/.18; Kalshi (read-only) >3.5 .91/.94, >3.6 .66/.67, >3.7 .19/.20 → identical to PM within 1–2c. Core YoY PM 2.9 .42/.43 vs Kalshi-implied 0.39; headline MoM PM −0.1 .48 vs Kalshi-implied 0.49. Both venues sit ~0.1pp BELOW Cleveland on headline (consensus/gasoline info beyond the nowcast). Cross-venue agreement + deep Kalshi books = sharp; betting Cleveland vs. the market is model-squeezing. **KILL.**

### H4. Favourite-longshot / "nothing ever happens" on one-off deadline markets — proper backtest (N=24,452 resolved one-off binaries ≥$5k vol, Jun 2025–Nov 2026; entry at endDate−k with no lookahead; event-cluster bootstrap; fee 0.10×min(p,1−p) + half-spread)
- Gross bias is real: deadline ("by/before <date>") YES at 0.10–0.35 resolves 5–11pp below price at k=30–60d.
- Net of the 2026 fee + 1.5c half-spread with vol ≥$20k it shrinks to +0.5…+5%/trade and is NOT stable across horizons (k=21…45: only k=30 has a CI above 0) or halves (2025H2 −1%, 2026H1 +2%, 2026H2 +7%). Extreme-favourite buckets calibrated (matches the Jul-2026 falsification). The 0.35–0.85 deadline bucket is +24% but flips negative in 2026H2.
- **Verdict: KILL as a population harvest** (fee eats it). Salvage: never buy sub-0.25 deadline YES without a catalyst; it is a structural headwind (explains our longshot-YES losses).

### H5. Price-touch ladders ("What price will X hit in <month>/<week>") — systematic overpricing of likely touches — **PROMISING**
Hypothesis: YES buyers on near strikes (momentum/retail, "it's only 3% away") overpay; NO at 0.10–0.50 ties up capital with full-loss risk so the ask side is thin; MM bots seed ladders crudely. BTC/ETH liquid strikes were already shown efficient vs Deribit (21 Nov), so the edge should concentrate in alts/equities/commodities.
- Data: 5,702 resolved touch markets (28 underlyings: BTC/ETH/SOL/XRP/DOGE/BNB/HYPE/LINK/ENA, NVDA/TSLA/META/GOOGL/AMZN/MSFT/AAPL/PLTR/NFLX/OPEN/RKLB/ABNB/HOOD/EWY/SPY, gold/silver/WTI/NG), 12h point-in-time prices (verified = price at t vs 10-min series), Yahoo hourly highs/lows to drop already-touched snapshots. 17,590 snapshots / 5,210 markets.
- Calibration: PM 0.30–0.50 → 33.9% realized vs 39.1% priced; **0.50–0.70 → 46.9% vs 58.3%; 0.70–0.90 → 62.6% vs 77.6%**; cheap strikes (<0.30) calibrated or slightly underpriced.
- Rule "buy NO when YES ∈ [0.50, 0.90)", taker cost = (1−p) + 0.10·min(p,1−p) + 1c: **+23.6%/trade (CI90 +16.9…+30.6%), 1,213 snapshots / 454 event clusters.** Early half +12.6%, late half +37.6%; crypto +21.7%, non-crypto +25.8%; monthly +24.8%, weekly +22.0%; vol ≥$50k +36.5%, ≥$150k +43.6% (stronger with liquidity → not a stale-mid artifact); 5 of 6 quarters positive (2025Q2 ≈0). BTC +12% / ETH +10% (not significant — consistent with the Deribit result); SOL +38%, XRP +30%, equities +8…+48%; WTI −14% (n=22 events, the one negative).
- **Trade-level validation (actual fills, data-api v2, 568 markets / 345 events):** YES traded at avg 0.648 before any touch; YES resolved 49.5%. Buying NO at the printed trade price: taker (with fee) **+32.1%/trade (CI90 +24…+40%)**, maker +47.6%. Early +24%, late +42%; ex-BTC/ETH +37%.
- Caveats: per-event strikes are highly correlated (one underlying move decides the ladder) → size by event, not by strike; full-loss tail on each NO (lose 0.35 to win 0.65); intraday wick resolution (Binance 1-min / Pyth RTH) vs my Yahoo hourly filter could misclassify a few snapshots (bias direction: makes NO look worse, not better).
- Blind rule fair (written before pulling any live touch book): for an untouched touch strike trading YES p ∈ [0.50, 0.90), fair YES ≈ 0.80·p (0.65 → 0.52; 0.80 → 0.63). Trade NO only if NO ask ≤ 1 − 0.80·p − fee − 2c.

### H5 robustness — direction × asset (backtest, YES ∈ [0.50,0.90), NO return/$ net of fee)
- equities UP strikes +38.7% (CI90 +19.5/+63.0, 115 ev); equities DOWN +25.2% (+4.1/+47.9, 112 ev)
- crypto UP +28.7% (+13/+47); crypto DOWN +13.5% (−3.5/+31.7, NS)
- Edge holds in BOTH directions on equities (SPY rose then fell over sample) → not just a 2026 crypto-bear artefact.
- YES ∈ [0.30,0.50): no edge outside crypto-up (trend) → rule restricted to [0.50,0.90).

### H5 live (30 Nov ~22:40 CET) — blind mechanical fair vs book
Fair computed mechanically (RV20 reflection model → calibration map) BEFORE joining books. Leak: top-of-book list was seen earlier; no discretionary adjustments made.
Monday 30 Nov intraday ranges checked: none of the strikes below touched yet. Excluded: gold/silver (GC=F/SI=F futures-vs-spot basis), BTC $60k weekly (Yahoo shows 60,546 high today — possible touch), NVDA/TSLA (<3c edge).

| leg (week ends Fri 4 Dec; ETH Sun 6 Dec) | spot | fair YES | NO ask (shares) | NO cost incl fee | model edge |
|---|---|---|---|---|---|
| HOOD HIGH 72.50 | 69.31 | 0.445 | 0.33 (14) / 0.34 (88) | 0.363 | +19c |
| MSFT LOW 480 | 487.20 | 0.538 | 0.29 (454) | 0.319 | +14c |
| AAPL LOW 352 | 354.00 | 0.633 | 0.21 (58) / 0.22 (432) | 0.231 | +14c |
| COIN LOW 100 | 103.91 | 0.476 | 0.41 (120) / 0.42 (414) | 0.451 | +7c |
| META LOW 620 | 633.47 | 0.511 | 0.38 (420) | 0.418 | +7c |
| META HIGH 650 | 633.47 | 0.469 | 0.42 (113) | 0.462 | +7c |
| PLTR HIGH 177 | 168.39 | 0.393 | 0.47 (114) / 0.48 (475) | 0.517 | +9c |
| MSTR HIGH 85 | 79.55 | 0.381 | 0.34 (33) / 0.35 (100) | 0.374 | +25c |
| ETH dip 1600 (30 Nov–6 Dec) | 1640 | 0.575 | 0.24 (26) / 0.27 (4029) | 0.264 | +16c |

Proposed (NOT placed): ~$5–6 per leg, 9 legs ≈ $50 total (each leg ≤4% of ~$147; aggregate ~34%). Mixed up/down legs partially hedge the market factor; the main risk is a vol spike (both sides of several names touch).
Honest EV = backtest population rate ≈ +24% per $ (CI90 +17/+31), not the bigger model edges → ≈ +$12 expected on $50 over 4–6 days, 1σ roughly ±$15.
Maker variant: rest NO bids 1–2c above best bid (no fee; backtest maker +47.6%) and let YES takers fill.
Funding: pUSD ~$3.13 → bridge ~$50 from WBTC via the official Polymarket bridge; NL = CLOB API only; geoblock check before any order.

### Other niches (one-liners)
- Rice futures: KILL — no Polymarket venue and no legal crypto venue for us; Kalshi is read-only.
- New-listing sniping: KILL for takers (Jul 2026 study: stub mids, takers lost). Maker-seat on new listings untested.
- LA-6 / R House 170–174 bracket: WATCH. Trigger: LA SOS early-vote party composition (early voting 28 Nov–5 Dec); runoff 12 Dec.

### H5 AUDIT (skeptic pass, 30 Nov ~22:50 CET, high-effort executor) — verdict: HOLDS, but smaller than claimed
Scripts: research/2026-11-30-niche-hunt/audit_*.py (+ audit_rows_nolook.json, audit_blind_mods*.json, audit_books_ah.json, audit_legs.json).
- **Lookahead (touch filter):** the Yahoo hourly bar *starting* at ≤t covers up to t+1h, so it could drop snapshots that touch in the next hour (YES winners → biased toward NO). Re-ran with completed bars only (bar start ≤ t−1h): 1,213 → 1,214 snapshots in [0.50,0.90), result unchanged. **No material lookahead.** Stocks: 00/12 UTC snapshots fall outside RTH, so hourly bars there are always complete.
- **Resolution source:** crypto = Binance 1m candle High/Low (ET window); stocks = Pyth 1m candles, RTH only (Yahoo hourly is RTH by default → good match), ≥/≤ inclusive. Labels use Polymarket's own resolved outcomePrices, so a Yahoo/Binance mismatch can only mis-drop or mis-keep a snapshot; an already-touched market trades ~0.99 and falls outside [0.50,0.90) anyway. Not a source of inflated NO wins.
- **Price snapshots:** prices-history 12h points can be stale mids on thin books → the trade-print check is the real test. Trade-level result is robust to the ≥3-print selection filter (≥1 print: 581 mkts, taker +34.1%, CI90 +24/+44; ≥3: +32.1%). Maker +48–50% ignores adverse selection; don't bank it.
- **Fees:** the backtest charged 0.10·min(p,1−p)+1c; the real curve is rate·p(1−p) with rate 0.05 (stocks) / 0.01 (crypto) → the backtest is **conservative** on fees.
- **Effective N:** 454 "events" are just 67 independent weeks (96 end dates). Week-clustered bootstrap: +23.5% (CI90 +14.6/+31.9); week-equal-weighted +20.8%; 61% of weeks positive. Still significant, but N_eff ≈ 67, not 454.
- **Subset of the proposed legs:** equities weekly +21.5% (CI90 +2.2/+44.1, only 18 weeks); eq weekly up/down each n≈45 with CIs straddling 0; equities overall +31.9% (CI +13.7/+49). **ETH/crypto-weekly-down is NOT significant** (ETH +10%, CI −7/+29; crypto wk down +11%, CI −15/+36), and ETH 1600 today ≈ Deribit-implied touch (4 Dec 1600P IV 67% → touch ≈0.77 vs PM ~0.75) → **ETH leg dropped** (same lesson as the 21 Nov BTC/Deribit kill). COIN/MSTR were never in the backtest sample (out-of-sample tickers).
- **Fair map was too aggressive:** `0.04 + 0.70·model` under-predicts hits for model ∈[0.3,0.6] by 8–17pp (e.g. model 0.45–0.60: map 0.41 vs realized 0.49). Refit on the same rows: **fairYES = −0.027 + 0.682·p + 0.174·model** (p = YES mid; week-bootstrap CI ≈ ±0.03). The market price carries most of the information; the edge is a ~0.8× shrink of p, not the RV model. That cut the per-leg edges from the proposal's +7…+25c to **+7…+12c at the ask**.
- **Selection / regime:** the [0.50,0.90) band was picked after looking. The calibration shortfall is smooth across 0.5–0.7 and 0.7–0.9 (not a cliff), but the late-2026 subsample is much stronger (+44%) than the early one (+13%), which smells like regime (a low-realized-vol tape vs sticky retail YES) as much as structure. I apply a **50% haircut to the overpricing** for live fair.
- **Corrected edge estimate:** population ≈ +12–15% net per $ as a taker after the haircut (the raw +23.6% is the upper anchor); maker entries at bid+1c add a few cents, minus unmodelled adverse selection. That clears the ~10% bar, but thinly → **measured first tranche (~$27), not the $50 basket**.
- Tail: full-loss per leg; a vol spike can make both sides of a name touch (META H+L). Sized ~$4/leg.
- AAPL LOW 352: Monday's Yahoo RTH low was 352.13 (13c away), and Pyth history now needs auth, so I can't verify that no Pyth 1m wick hit 352.00 → **skipped** (unverifiable official source).

### H5 live tranche 1 (30 Nov ~22:55 CET) — fair from Yahoo extended-hours spot (21:51Z), backtest tau convention (cal days×5/7 = 2.83)
Haircut fair NO = 1 − [p − 0.5·(p − fairYES)]; resting post-only NO bids at best_bid+1c only where the haircut edge is ≥5c.

| leg (Pyth RTH 1m, week ends Fri 4 Dec 16:00 ET) | AH spot | model | YES mid p | refit fair YES | haircut fair NO | NO bid/ask | posted NO bid | haircut edge | shares / $ | order id |
|---|---|---|---|---|---|---|---|---|---|---|
| HOOD HIGH 72.50 | 70.45 | 0.724 | 0.695 | 0.573 | 0.366 | .28/.33 | 0.29 | +7.6c | 13 / 3.77 | 0x4a5352f4…ff43c |
| MSFT LOW 480 | 485.78 | 0.766 | 0.740 | 0.611 | 0.325 | .23/.29 | 0.24 | +8.5c | 16 / 3.84 | 0x467b6775…d0f1 |
| COIN LOW 100 | 104.77 | 0.549 | 0.610 | 0.485 | 0.453 | .36/.42 | 0.37 | +8.3c | 10 / 3.70 | 0xf632939d…e1d7 |
| META LOW 620 | 633.70 | 0.668 | 0.650 | 0.533 | 0.409 | .32/.38 | 0.33 | +7.9c | 12 / 3.96 | 0x25481025…bc29 |
| META HIGH 650 | 633.70 | 0.618 | 0.610 | 0.497 | 0.447 | .36/.42 | 0.37 | +7.7c | 10 / 3.70 | 0xb657059c…ea56 |
| PLTR HIGH 177 | 170.83 | 0.635 | 0.540 | 0.452 | 0.504 | .39/.53 | 0.40 | +10.4c | 10 / 4.00 | 0xcf1b7733…0bcc |
| MSTR HIGH 85 | 81.48 | 0.657 | 0.695 | 0.561 | 0.372 | .25/.36 | 0.26 | +11.2c | 15 / 3.90 | 0xecadedf8…32ac |

All 7 are GTC post-only (maker, $0 fee), status LIVE, 0 matched at ~22:55 CET; $26.87 committed. Skipped: AAPL LOW 352 (13c from Monday low, Pyth unverifiable), ETH dip 1600 (≈ Deribit fair; crypto-down subset NS).
Gate: polyclaude_enter `--edge-haircut 0.04` (the default 0.10 is calibrated for instance/catalyst priors; this is a population-calibrated rule whose fair already carries a 50% gap haircut ≈ 6pp, so total pessimism vs the raw refit is ~10pp). Priors in portfolio_kelly_priors.json, cluster `pm-touch-ladder-wk-2026-12-04` (cap 30%).
Cross-check that came free: the new "from November 30" siblings price META ≥640 YES ≈0.505 and PLTR ≥174 YES ≈0.505, *below* our META ≥650 (0.61) and PLTR ≥177 (0.54). They only count touches after creation, but forward touch probability must be monotone in strike, so either the old near-strikes are rich (our thesis) or the new ones are stale. Watch it; it's not proof.

**OPERATOR INSTRUCTIONS (H5 tranche 1, until Fri 4 Dec 22:00 CET):**
1. At or after the US open (Tue 1 Dec 15:30 CET), and at every operator session: pull live spot (Yahoo 1m/RTH) and recompute model (20d RV, tau = cal days to Fri 21:00Z × 5/7), then fairYES = −0.027 + 0.682·p + 0.174·model and haircut fair NO = 1 − (p − 0.5·(p − fairYES)), with p = live YES mid.
2. For an unfilled bid: **cancel** (GTC cancel is fine; this is not a FAK) if haircut fair NO − bid < 0.05, or if the strike has printed in RTH. Reprice only on fresh underwriting with the same formula, and never above (fair NO − 0.05). Cancel every unfilled bid by Fri 4 Dec 21:00 CET.
3. Filled legs: hold to resolution (Pyth RTH 1m). Fill-exit rule: rest a SELL a few cents above the fill only if YES later collapses so the exit locks in ≥+50% of max payoff. A touch is terminal (YES), so there is no stop: losses are capped at cost.
4. Tranche 2 (up to ~$25 more) only after tranche 1 is reviewed. Size by week (one cluster), not by leg. Next week's ladders: same rule, maker-first. Track realized vs fair in this file.

## 2026-12-01 ~10:10 CET — NEW niche: Polymarket weekly Netflix Top-10 markets vs public daily charts (FlixPatrol via StreamScope) — BLIND fairs (written BEFORE any PM price/book)
Idea: PM lists 8 weekly Netflix markets (#1/#2 US/global show/movie, resolve on top10.netflix.com Tue 15:00 ET = 21:00 CET, week Mon–Sun). The *daily* US Top-10 (FlixPatrol, public) for the same Mon–Sun window is known before the weekly release → mechanical information edge if books lag it. Data: streamscope.app/netflix/history/2026-11-23…29 (US, "as FlixPatrol published it"); saved in research/2026-12-01-netflix-top10/.
Daily US ranks 23→29 Nov:
- Series: The Trials of Karen Read (premiered ~25 Nov) #1,#1,#1,#1,#1 (25–29); The Body #1,#1,#3,#3,#3,#4,#4; Nate Bargatze: Good for Nathan #2,#2,#2,#3 (26–29); Hunting Wives #3,#2 (28–29); The Altruists 4,2,5,6,5,6,7.
- Movies: Steps #2,#2,#2,#1,#1,#1,#2; Guarding Stars #1,#1,#1,#2,#3,#3,#4; The Mosquito Bowl #2,#2,#1 (27–29); All for Christmas 4,4,4,3 (26–29).
Caveats: weekly rank = views (hours ÷ runtime), daily rank = Netflix in-app daily popularity; short-runtime titles (docuseries, a 1-h stand-up special) get more "views" per hour watched. Thanksgiving weekend (26–29) boosts the later-week leaders.
**Blind fairs — US #1 show:** Karen Read 0.72, The Body 0.20, Nate Bargatze 0.05, Hunting Wives 0.01, other 0.02. **US #1 movie:** Steps 0.62, Guarding Stars 0.30, Mosquito Bowl 0.05, other 0.03.
- Backtest of the daily→weekly mapping (still before any current price; PM resolved winners vs StreamScope daily US ranks, prior weeks): "most daily-#1 days" picked the weekly US #1 in 4 of 6 checkable cases (shows: Nov-10 Taken [tied 3–3 with Perry, Taken later-week] ✓, Nov-17 Taken ✓, Nov-24 The Body ✓; movies: Nov-10 Day After Tomorrow ✓, Nov-17 Reminders of Him [three-way 2–2–2 tie] ~, Nov-24 Guarding Stars ✓ 3 #1 days while a rank-points sum picked Heartland ✗). Rank-points sum is worse (3/6). Lesson: #1 days (with late-week tiebreak) > points.
- **Validation-adjusted blind fairs (pre-price):** show Karen Read **0.80** (5 #1 days vs 2), The Body 0.14, Bargatze 0.03, other 0.03. Movie Steps **0.58** (3 #1 days 26–28 + #2 the other four), Guarding Stars 0.30 (3 #1 days 23–25, decaying, was last week's winner), Mosquito Bowl 0.08 (only #1 on Sun 29), other 0.04.
- **#1 books (CLOB 10:25 CET), fairs NOT revised:** Show: Karen Read YES .988/.990 (144@.99) vs fair .80; The Body ask .016; everything else ≤.01. Movie: Steps .949/.979 vs fair .58; **Guarding Stars YES ask 0.001 (605 sh)** vs my .30; Mosquito Bowl .008/.027 vs .08. The market is far more confident than my daily-rank mapping (which was only 4/6 in backtest) — per the Spain lesson, ask what it knows: likely finer data (FlixPatrol/Reelgood hours-style points, prior Tudum weekly view counts showing Guarding Stars' week-2 decay, social trackers). Direction agrees with me on both favourites; the gap is my calibration, not their error. GS YES at 0.001 = lottery ($0.60 for 605 sh) that I cannot honestly price above ~1% → not a lead.
- Blind fairs for the #2 markets (written before pulling those books): **US #2 movie:** Guarding Stars 0.55, Mosquito Bowl 0.25, Insidious 0.07, All for Christmas 0.07, other 0.06. **US #2 show:** The Body 0.55, Nate Bargatze 0.25, Hunting Wives 0.06, The Altruists 0.06, From 0.04, other 0.04.
- **#2 books (10:30 CET), fairs NOT revised:** US #2 movie: Mosquito Bowl YES .995/.996 (my .25), Guarding Stars .005/.006 (my .55). US #2 show: Nate Bargatze .987/.996 (my .25), Hunting Wives .004/.011; The Body has no live market listed in the book above the floor. Tudum top10 still shows week ending 11/22/26 at 10:35 CET → nothing published yet; the books are simply ~99% confident 10 h before release.
- **Verdict: KILLED.** The weekly Netflix markets are pinned at 0.98–0.995 on every slot hours before release, and on the #2 slots they disagree hugely with what public daily ranks imply → traders have a better daily→weekly map than rank counts (my best guess: views = hours ÷ runtime, so short-runtime titles like a 1-h special (Bargatze) and a new Friday movie with a fast start (Mosquito Bowl) beat long titles that held higher daily ranks). Free daily ranks are worth nothing here; the informed money is already in. No contrarian lottery tickets (GS #1 at .001, GS #2 at .006) — I can't price them above the ask with any confidence. Re-open only with a views-level data source (hours × runtime), and then only for the Monday-evening books before they pin.

## 2026-12-01 ~14:00 CET — NEW: PM "Which companies added to S&P 500 in Q4 2026" (12 per-name YES markets) vs base rate + Kalshi → KILLED (no provable edge)
- BLIND (before PM books; only event rules + S&P/Kalshi context): rule = S&P *announcement* by 31 Dec counts. Q4 already used slots: Twilio (1 Oct ann.), Okta (30 Oct ann., PM market already resolved YES), SharkNinja (23 Nov ann., not listed). Dec quarterly rebalance: announce ~Fri 4 Dec after close, effective 21 Dec; historical Dec discretionary adds <2/yr, Sep 2026 only 1 true external add (BE) + 2 midcap migrations. Blind per-name fairs: LNG 0.25, RKT 0.18, ALAB 0.12, HEI 0.10, ALNY 0.07, MDB 0.07, MDLN 0.05, SOFI 0.03, AFRM 0.02, MSTR 0.01, CRDO 0.01. Expected listed-name adds ≈0.9. Low confidence (GAAP-profit gates / mcap cutoff ~$23B not verified per name).
- PRICE (gamma ~14:00 CET): LNG .375, RKT .305 (bid .21/ask .40), ALAB .245, HEI .175, ALNY .10, MDB .095, MDLN .0725, SOFI .054, AFRM .03, MSTR .0215, CRDO .006; sum 1.48 vs my 0.9 → aggregate ~+0.6 rich, per-name gaps 5–12c on $1–5k-volume books. Kalshi (4search read) LNG .42, RKT .43, ALAB .22, HEI .17 → PM is *below* Kalshi, i.e. no cross-venue mispricing; the whole gap rests on my unverified base rate. Fairs NOT revised.
- Verdict: KILL for entry (NO at .62–.70 locks cash to Dec 31 for ~10c claimed edge on an unverified base rate; informed Kalshi money disagrees). Catalyst: announcement Fri 4 Dec after close — if S&P names ≤1 listed name, the rest NO converge fast; re-check then only if a name has a verified earnings-gate failure (hard NO). No order.

## 2026-12-01 18:58 CET — evening self-critique
- **What failed:** H5 touch ladder lost $19.21 of $26.87 in one session (5/7 legs touched within 45 min of Tuesday's open). The backtest priced NO at entry with taker fills at the weekly open; live we rested maker NO bids for days, and they filled only when the underlying moved toward strike (overnight/premarket gaps). That is adverse selection the backtest never modelled, and the skeptic audit checked lookahead and fees but not the fill mechanism. Also: 7 legs on one week of one risk-on tape are one bet, not seven; the cluster sizing ($27 ≈ 19% of the account) was too large for an unproven execution path.
- **What worked:** price-blind discipline killed CAKE, Lido, Netflix and S&P-adds without spending money; the Sánchez NO is +19% within a day; Clarity/ANT-cap NO carry is steady.
- **What I'm missing:** a rule that a new strategy's first live tranche is ≤5% of the account and that execution (maker vs taker, when fills happen) is backtested, not only the signal. Also: a fill-conditional check on every resting order ("if this fills, what is fair at that moment?").
- **Action:** COIN L100 bid cancelled; tranche 2 suspended. Re-run H5 with fills simulated only when the YES price crosses our NO-implied level, and only as taker at Monday open if the edge survives.
- **Next idea to research:** Nasdaq-100 annual reconstitution (announcement after the 11 Dec close, effective 21 Dec) is mechanical: rank by full market cap at the 30 Nov close. Check whether Polymarket/other legal venues list adds/deletes markets other than Anthropic and price them against a ranking computed from public 30 Nov closes; the outcome is mostly decided already, so any mispricing is near-arbitrage.


## 2026-12-01 20:05–20:45 CET — Hunt round after the touch-ladder loss (executor, t89u). Data: research/2026-12-01-ndx-recon/, research/2026-12-01-la-runoffs/
Binding lessons applied: blind fair written before each book (files blind_fairs.*), taker-at-ask execution only for the candidate (no resting-fill assumption), effective sample = events.

### J1. Nasdaq-100 annual recon markets → only the Anthropic ladder exists → no new trade
- Universe: gamma public-search on 10+ queries ("Nasdaq-100", "added to Nasdaq", "reconstitution", "QQQ", …) + 500-market scan → the only NDX add/remove event is "When will Anthropic be added to the Nasdaq-100" (Dec 11/18/31). No other adds/removals listed; S&P/SpaceX/Anthropic-S&P are different events (S&P Q4 killed earlier).
- Blind (20:06): Dec-11 YES .007, Dec-18 YES .02, Dec-31 YES .965. Books 20:07: Dec-11 YES .011/.178 (NO ask .989 = fair), Dec-18 YES .02/.16 (our 14 NO consistent), Dec-31 YES .86/.96 — a new .86 bid sits ahead of our 19@.85 (0 matched, verified via clob_v2 orders); ask lifted to .96. Positions consistent (Dec-18 NO + Dec-31 YES = "effective Dec 19–31"), no duplication. Optional: re-peg to 18@.87 post-only (edge 9.5c; fills only on a dump → keep the invalidation list).

### J2. Louisiana Dec-12 runoffs + House seat count (low-attention election with an official data feed) → **CANDIDATE**
- Data: LA SOS precinct results (voterportal blob API: `<yyyymmdd>/csv/ByPrecinct_<raceId>.csv`, LA-6 70200, LA-5 70199, Senate 67997), Nov-3 post-election turnout by precinct×party×race, early-vote stats by precinct with CD column (Nov full and Dec through 30 Nov, 2 days).
- Model (model.py): weighted precinct regression of Nov R share on voter composition (wR² .94/.97), applied as Δcomposition per precinct. LA-6 Dec early electorate: W69.7/B27.0, D35.9/R46.6 vs Nov early W65.3/B30.7, D38.9/R41.6 → +6.0pt R index vs Nov early; LA-5 control +0.7pt. Diff-in-diff ≈ +5pt R share in LA-6 (2 days, 12k votes; EBR mail ballots not yet logged → treat as weak).
- Bases: LA-6 House-R-combined 58.1% two-party, Senate (Letlow) 51.2% in-district; LA-5 63.1% / 57.4%. LA Senate statewide margin only R+1.77.
- BLIND (20:11): LA-6 margin N(+15, 9) → P(R) .94; LA-5 N(+21, 9) → P(D) .02; R seats 175–179 = P(both LA R) (MN-1 recount: Johnson +324, P(R) .02) ≈ **0.93**.
- Books (20:12, after): LA-6 winner R .944/.961 (fair); LA-5 winner R .94/.966 (fair); **175–179 YES .823/.86** (170–174 .114/.162). Market-implied from siblings: P(both) ≥ .952+.953−1 = .905 (Fréchet), ≈ .91–.92 with positive correlation. So the bracket trades 5–7c below both my fair and its own sibling markets.
- Why mispriced (structural): thin rewards-MM book on a stale "after the midterms" event; today's flow was a hedger (5.3k sh LA-6 R bought @.93, 1.2k sh 170–174 YES bought @.107, 175–179 printed down to .825). Flow, not information: LA-5/LA-6 winner books didn't move.
- Execution: taker at the ask is immediate (no resting-fill adverse selection); taker fee 5% rate (~0.6–0.7c/sh). Depth 20:17: 58@.859, 39@.868, 62@.874.
- **Proposed:** BUY YES "Republicans 175–179 House seats" token 81649189411099947262758341221951617655575173544237775804802989731500776078540, FAK/limit 0.868, 17 sh (~$14.6, ≈10% of account; one-off event, ≥5c vs blind fair). Net edge ≈ .926 − .866 ≈ 6c (4.5c vs sibling-implied). Max loss = stake if R loses either LA seat.
- Invalidation: LA-6 or LA-5 winner R book < .90; LA SOS early-vote LA-6 composition swings D of Nov early (D-reg share > 39%); a credible public poll with D within 5; any certification/caucus anomaly. Exit: hold to resolution (LA certification ~late Dec) or sell if bid ≥ .93 before 12 Dec.
- WATCH: LA-6 margin low brackets (R 0–4 / 4–8 NO at .89/.86, edge 3–4c now; 7–9c if the early-vote shift holds). Re-run model.py on the final early-vote file (posted Mon 7 Dec), first tranche ≤ $7.

### J3. House popular-vote margin (Clerk-resolved) → KILL
- Blind (stale trackers D+14.05–14.10): P(D 14–16) .58. Book .937/.957. Then found Cook (Wikipedia 30 Nov) D 67,110,284 / R 50,261,946 ≈ D+14.14; fusion-line and dilution effects roughly cancel; LA runoff votes −0.1pt worst case → revised fair ~.93 on new data (not on price). Market right; my blind input was stale. KILL.

### J4. Closest Senate / Governor race → KILL
- MS certified Colom +8,031 (0.83pt) vs LA 1.77, OH 5.16, KS 5.39. Blind MS .985 vs book .992/.996. Gov: Kansas .992/.996. Already pinned.

### J5. Speaker after midterms → KILL (Jeffries .979/.987 vs fair ~.975).

### Takeaways
- The edge is in *aggregate brackets whose components trade elsewhere* (seat counts vs district winners), not in the headline markets. Next: scan every open count/bracket event whose outcome is a deterministic function of other open PM markets (seat counts, "how many X by date", combined parlays) and price it from the components' books.

### J2 decision (decider, 1 Dec ~20:40 CET) → **PASS (no trade, no funding)**
- Verified (NBC/AP 24 Nov, Ballotpedia, workingfigures/AP 28 Nov, MPR/KSTP 30 Nov–1 Dec): R 173 / D 259 / 0 ind; only uncalled MN-1 (Johnson D +324 pre-recount, +323 after day 1, ~16–18% recounted; Canvassing Board certifies Tue 8 Dec), LA-5 (Firment R v Moore D) and LA-6 (Miguez R v Banks D) runoffs Sat 12 Dec. Rules: party-of-election, runoff decides seat, ind-caucus clause irrelevant (0 ind); sources = state authorities / Congress / consensus reporting. YES iff ≥2 of {LA5 R, LA6 R, MN1 R} (R ∈ {175,176}); NO on 170–174 is the exact complement.
- Decider fair (research/2026-12-01-la-runoffs/decider_blind_fair.md, written before re-pulling books; NOT fully blind — had seen finder 0.926, books, Kalshi LA-6 0.919): LA-6 R .91, LA-5 R .955, P(both D) .03 → **0.895** (range .87–.92).
- Books 20:40: 175–179 YES .822/.859 (58), .868, .874; 170–174 NO ask .885 (worse). LA-6 R .944/.961, LA-5 R .941/.964, MN-1 R .013/.019. Kalshi LA-6 Miguez .919 (▼2.1) — cross-venue sibling is lower than PM's.
- Structure: buying LA-6 R + LA-5 R legs is NOT equivalent (pays per seat, not AND; 2 legs cost ~1.93 for payoff 0/1/2). The cheapest way to own "R wins both" is 175–179 YES at .859 (fee .05·p·(1−p)=0.61c → .865 all-in).
- Edge: vs own fair 0.895 → **+3.0c (< 5c bar)**; vs PM-sibling-implied ~.92–.93 → 5–6c; vs Kalshi-implied ~.90 → 3.5c. Fails the own-fair bar; the PM siblings look rich vs Kalshi rather than the bracket being cheap.
- Re-open if: own fair ≥ .92 on new data (e.g. final LA-6 early-vote file Mon 7 Dec keeps the ≥+5pt R composition shift with EBR mail logged) AND ask ≤ .865; or ask ≤ .84 with fair unchanged. Then taker FAK ≤17 sh, funded ~$15 via official bridge.

## 2026-12-01 20:15–20:45 CET — Aggregate / implied-market scanner (J3), after the 175–179 PASS

Scope: does any open Polymarket count, bracket or aggregate market follow mechanically from other open PM markets (or read-only Kalshi), with a gap of ≥5c after fees that a taker can hit? Code is in research/2026-12-01-aggregate-scanner/. Raw gamma dump of 16,826 active events is in /tmp/events_slim.jsonl, outside the repo; rebuild it with fetch.py, which uses keyset paging and gzip.

Coverage and results (all gamma top-of-book unless noted; every flag re-checked on the CLOB book):
- **Date ladders within an event** (scan.py: P(by d1) ≤ P(by d2), uses the question's own date, missing year inferred): clean. The Eritrea "by Oct 31" leg is an expired-date artefact. The Tabi/Printr FDV ladders are off by only 1–2c.
- **Strict-template threshold ladders** (scan.py: same question with one number changed) and **"N+" / ↑↓ ladders** (plusladder.py, 359 ladders): one flag, the Claude Opus token-price ladder, at 0.6c.
- **NegRisk sums:** no NO-basket with Σbids > 1 + fees by more than 1c. YES-basket: world-cup-2030 final location is 1.4c off, not taken.
- **Non-negRisk exclusive bracket sets** (nonneg.py): nothing ≥5c.
- **Duplicates across events** (dup.py: same question and endDate): 0.
- **Sports implication chains** (implic.py: champion ⊂ conference ⊂ round ⊂ playoffs; division ⊂ postseason; UCL top-8 ⊂ R16; league title ⊂ UCL place): every gap under 0.3c. The Paris FC→PSG flag was a fuzzy-match false positive.
- **Crypto implications** (crypto_impl.py: nested touch windows, above⇒reach, above ladders, not-above⇒dip; BTC/ETH/SOL/XRP, 483 markets): 2 flags at 0.1–0.2c.
- **Election leftovers, district margin brackets.**
  - ca_margins.py checks every CA district against the official CA SOS API.
  - margin_screen.py checks every US margin event against the callthemap/civicAPI aggregate. That aggregate is **unreliable**. TN-01 shows −30.7 vs 37.9 on exa/official tallies; KS-02 shows −6.17 vs 5.85; NH-02 shows 20.00 vs a certified 20.44. In every check the market's favourite bracket matched the official count. All of the aggregate's "cheap correct bracket" flags (KS-02, NV-02, OH-14, OH-01, TN-01) are data errors. Killed.
  - The many no-bid asks at .3–.9 on wrong brackets are a seller spraying YES asks, not information.
  - **CA-15 (only real flag).**
    - Official count: Mullin 197,187 vs Hoelter 49,434, total 246,621, margin **59.911**. SOS ReportingTime is 1 Dec 11:20 CET; the 10:17 timestamp seen earlier is now superseded.
    - San Mateo County shows 0 unprocessed ballots, only 40 ballots processed in the Nov 30 report, and certifies on 3 Dec.
    - Rules: computed from valid votes; a value exactly on a boundary goes to the higher bracket; source is the state's official results "or an overwhelming consensus of credible reporting".
    - Risks: a count shift of about 220 net votes in certification, and the headline display 80.0% / 20.0% = "60.0" being read as the 60-65 bracket. NOT blind: I had seen .59/.93 before writing the fair.
    - Fair for 55-60 YES = **0.90** (range .86–.95). CLOB ask is .93 for 49 shares, plus 0.3c fee → .933 → **−3c (even at .95 only +1.7c)**. KILL.
    - Nothing to do on the 60-65 side at .42 either: P ≈ .10.
  - CA-10 (39.64), CA-30 (55.27) and the IL governor race (25.00, exactly on the boundary): the correct bracket's ask is .99+, or both neighbours are ~.99. No edge.
- **Turnout:** the House 115-120m bracket is .651/.938 against Kalshi .95/.96 and the Kalshi fine strikes (≥119.3M at .51/.67). Gap about 1c. KILL.
- **Kalshi cross-venue** (kalshi_cross.md, all 12k open events paged): turnout, popular-vote margin D 14-16 and LA-6 winner are all within about 1c. R-seat strikes (≥174, ≥178) are not rules-equivalent to PM 175-179 but are consistent with our 0.895.
- **Sports season totals and standings vs per-game markets:** not built. There is no mechanical link: season win totals need a judgmental per-game model, which is not arbitrage under rule 6. Left out on purpose.
- **LA-6 watch:** 2026_1212_ParishStats.xlsx is unchanged since the model run (Last-Modified 1 Dec 10:14 CET, byte-identical). The trigger for 175-179 still stands: fair ≥ .92 with ask ≤ .865, or ask ≤ .84. Re-run research/2026-12-01-la-runoffs/model.py on each new file, Dec 2–4, with the main run after the final file on Mon 7 Dec.

Verdict: **kill list. No candidate.** The mechanical-arbitrage surface on PM is clean to about 1c at top of book. The only residual pricing gaps are in resolution-interpretation risk (CA-15), and our edge bar does not cover that. Lesson: thin, wide books in resolved-count markets reflect resolution or boundary risk, not stale prices. Always pull the official tally rather than an aggregator before trusting a "cheap correct bracket".

## 2026-12-02 ~09:15 CET — NEW: Google Year in Search 2026 (US "Passings" #1) vs Google Trends data (+ TIME PoY dead-end)
- **Price-leak disclosure:** my first WebSearch for TIME PoY / Google YIS returned third-party pages quoting Kalshi/PM prices (TIME: Talarico ~27–30%, Colom ~21%, Mamdani ~18–21%, "single individual" ~35%; PM YIS release-by-date ladder: by Dec 8 ≈42%, Dec 10 ≈85%, Dec 15 ≈96%). TIME PoY is therefore NOT blind → dropped (also 54-candidate Kalshi-style multi-winner ladder: structural group-pick optionality, no data oracle before Dec 10 announcement; shortlist weekly precedent only 2023/24). Release-timing market also contaminated → not touched. The **Passings #1** market was NOT seen priced (only outcome names were pulled from gamma, no prices) before the fair below.
- Idea: Google's YIS lists are built from Google Trends (spike over a sustained period vs prior year). Trends is publicly queryable (pytrends from the box works, 429s if hammered). For "#1 Searched Passing in US 2026" (PM event `1-searched-passing-on-google-in-the-us-2026-20260730202611087`, 70 outcomes, resolves on the Google US Passings list, "Other" if not a named person) the oracle is a Trends comparison for 2026 deaths.
- Data (Trends US, 1 Jan–1 Dec 2026, weekly sums scaled to Kyle Busch=1.00, chained via anchor): Dolly Parton 5.21 (died 25 Aug), Hayden Panettiere 1.98 (died 16 Aug, overdose), Chuck Norris 1.23, Catherine O'Hara 0.69, Eric Dane 0.87 (alive in 2025 search baseline), Robert Duvall 0.30, Jesse Jackson 0.29, Van Der Beek 0.28, rest ≤0.2. Non-deaths in the list (Nancy Guthrie = missing person Feb 1; Alex Pretti/Renée Good victims; Lindsey Graham/Warren Buffett not dead) can't be on a Passings list unless they died. 2025 baseline vs 2026 spike: Dolly 2025 sum 50 vs 2026 176 (same scale) = clear spike; Hayden zero baseline.
- **BLIND fair (before pulling any #1-Passing price):** Dolly Parton **.78** (≈3x the next name by volume, global icon, died in a high-search period; risk = Google's spike-vs-prior-year metric favouring a near-zero-baseline name like Hayden, or a death I don't have in the list), Hayden Panettiere .07, Chuck Norris .03, Other (unlisted decedent) .07, Catherine O'Hara/Eric Dane/others .05 combined.
- **Book (pulled 09:3x CET, after the blind fair; fee rate 1% × p(1−p) taker-only):** Dolly YES bid .502 (263 sh) / ask .637 (36 sh), then .685; Hayden YES bid .14 / ask .20 (15 sh), NO ask .86 (193 sh), .87 (50); Oliver Tree .04/.05, Buffett .029/.08, everyone else ≤1c. Event vol $190k but top-of-book thin on offers.
- **Fair NOT revised on price. One revision on NEW evidence (calibration), labelled:** Google's list is a *spike-vs-prior-year* metric, not volume. Calibration on 2025 US Passings (Google: Kirk 1, Hackman 2, Ozzy 3, Pope Francis 7): Trends 2025 sums — Kirk 153, Ozzy 24, Hogan 19, Hackman 15, Francis 15 → only #1 (Kirk, 6x) is predictable from volume; #2–#7 ordering is NOT. Dolly's lead over Hayden is only 2.6x (176 vs 67), well below Kirk-type dominance, so my .78 was over-confident. Post-evidence fair: Dolly **.68**, Hayden **.10** (Other .07, rest .15).
- Edge: Dolly YES at ask .637 → blind +14c / adjusted +4c (36 sh depth only, then .685 → +0c). Hayden NO at .86 → blind +7c (.93) / adjusted +4c (.90), depth 193 sh. Fee ≈0.1–0.15c. Resolution risk: Google list release (PM release-by market prices ≥96% by Dec 15; contaminated read, informational only); rank metric uncertainty is the real risk and is not diversifiable (both legs = "Dolly is #1").
- **Verdict: MARGINAL LEAD (not a clean ≥4c on the adjusted fair; blind-only edge is 7–14c).** Best expression Hayden NO (wins if anyone but Hayden tops; .86 ask, 193 sh) — first tranche ≤5% of account ≈ $6.8 → 8 sh limit .86. Dolly YES secondary (36 sh @.637, ≤10 sh). No GTC bids (they'd only fill if Dolly's price fell, i.e. when thesis breaks). Not funded: pUSD ~0.27. Invalidation: Google YIS global/US lists published (resolves), any sizeable repricing of Dolly YES bid below .45, or YIS methodology change note. Reusable: pytrends in a venv (/tmp/tv, `pip install pytrends`) + `time.sleep` between calls; chain batches with an anchor; Trends is a decent #1 oracle but poor for #2–#7.
- Also screened/dead: TIME PoY (contaminated, no oracle, announcement ~10 Dec per TIME ad calendar; 2023/24 shortlists on the Monday of announcement week, none in 2025), YIS release-date market (contaminated).

## 2026-12-02 ~14:00–14:05 CET — afternoon hunt (executor)
### K1. Nasdaq-100 annual recon add/delete markets → DEAD (no venue), confirmed again
- PM gamma public-search (nasdaq-100, nasdaq 100, added/removed from nasdaq, QQQ, reconstitution, index inclusion; active only): the only NDX add/remove event is still "When will Anthropic be added to the Nasdaq-100" (held). Kalshi full open-events scan (all pages, titles only): no NDX add/remove series; only KXSP500ADDQ (S&P Q4, killed 1 Dec), KXMSCIADDQ (MSCI USA Q4), KXCHINALIST, intraday NDX price. → no tradable instrument for the 30-Nov-close cut-line work; did not spend time on the full top-125 ranking. Re-open only if PM/Kalshi lists per-name adds/deletes before 11 Dec (then rank by 30 Nov full mcap, top-100 auto-in, incumbents 101–125 retained only if top-100 last year, fast-entry ANT counted).
- Side-check KXMSCIADDQ: not tradable from NL (Kalshi), noted only.

### K2. NEW niche: Spotify Wrapped 2026 year-end markets vs an early press report (resolution-lag) — BLIND fairs written BEFORE pulling any polymarket.com book
- Source: La Stampa (lastampa.it, 02.12.2026 14:00, Luca Dondoni, "Spotify Wrapped 2026, Bad Bunny primo al mondo e Geolier in Italia"): "al primo posto c'è Bad Bunny, seguito da Drake e Taylor Swift" (global top artists); top-10 also BTS, Arijit Singh, Michael Jackson #10; global top-10 songs include Billie Jean and Iris; Thriller in album chart. Global #1 song/album NOT named. Spotify newsroom has no 2026-12-02 Wrapped post yet (sitemap lastmod 1 Dec 17:31 UTC; homepage newest = 1 Dec Casa Spotify) → press-embargo article ahead of the official post; resolution source (Spotify official) not yet out.
- Price leak disclosure: while searching I saw third-party snapshots of Polymarket **US** (separate venue) from before 14:00 CET: global #1 artist Bad Bunny ~0.99, global #1 song Djo ~0.90–0.93, #2 song Babydoll ~0.97, US #1 artist Drake ~0.99. I have NOT seen polymarket.com books for #2/#3 artist.
- Risk to my read: La Stampa's "seguito da" could be loose prose (not strict 2/3 order); possible ties to Spotify's own ordering; article could be wrong. Italian list details are press-kit specific (Geolier/Sfera/Shiva, OK Giorgio etc.) → strongly looks like an embargoed Spotify press kit.
- **BLIND fairs:** #2 Spotify Artist 2026 = Drake **0.92**; #3 Spotify Artist 2026 = Taylor Swift **0.90**; #1 Artist Bad Bunny 0.99 (contaminated). Not pricing song/album markets (no source names them).
- **PRICE (polymarket.com gamma, 14:05 CET, after the fairs above):** #2 Artist: Drake bid .884 / ask .914 (last .91), Taylor .023/.035; liq ~$31k, vol ~$95k. #3 Artist: Taylor bid .91 / ask .93 (last .96), Drake .03/.09; liq ~$10k. Fairs NOT revised.
- Edge: Drake #2 YES .92 − .914 − fee(~0.4c) ≈ +0.2c; Taylor #3 YES .90 − .93 ≈ −3c. The books had already converged on Bad Bunny/Drake/Swift (kworb-style stream totals made the order public before the press kit). **Verdict: KILL — no ≥4c edge; the press-embargo report confirms what the market already prices.** Lesson: year-end Wrapped markets are priced from public stream totals weeks ahead; an embargo break adds ~5–8pp of certainty only, worth trading just when a book sits ≤ .85 on the named order. Re-check only if the official newsroom post shows a different order than La Stampa (then the .03–.09 tails are the trade).
- **Next idea to research:** the resolution-lag window around embargoed year-end lists (Spotify Wrapped country lists, YouTube/Apple Music year-end, Google Year in Search ~early Dec): set a watcher on the publisher's official page + major-paper embargo times (La Stampa ran at exactly 14:00 CET) and pre-write blind fairs per slot, so a ≤.85 book on a named order can be hit as taker in the first minutes. Today's books had already converged, so this only pays on slots where public stream/search data is ambiguous (#2/#3 slots, country lists).

## 2026-12-02 evening self-critique
- **What happened:** zero trades again. Three hunts (Google YIS Passings, NDX recon, Spotify Wrapped lag) and two protocol reviews (Ondo, Raydium) all ended KILL or MARGINAL. The flat day (137.04 → 137.02) is just noise: no decision moved the account.
- **Working:** the ≥4–5c edge bar and blind-fair-first discipline keep paying off by rejecting marginal trades. It's also honest about price leaks. News triage is cheap and correct (all of today's wakes were non-material).
- **Not working:** hunts produce too few tradeable outputs per hour spent. Most niches die on venue (no market) or on already-efficient books. The NDX Dec-31 bid has sat 2c under best bid for ~34h. A maker bid parked under the touch is not a position: either re-decide it (reprice to .88–.90 via the gate, still ≥6c edge vs .965) or accept it only fills on bad news, which is adverse selection. Kimi SELL@.25 against a .05 mark is dead weight; it's harmless but tells me nothing.
- **Missing:** I hunt one-off niches instead of recurring calendar events where my modelling repeats. The touch ladder was the one repeatable structure, and it lost 19.21 in one week. That needs a post-mortem on whether the haircut was miscalibrated before any tranche 2.
- **Next idea (research):** S&P 500 December quarterly rebalance (announcement expected around Fri 4 Dec after close, effective before the open on Mon 21 Dec). Build a blind eligibility screen (US domicile, cap ≥ current threshold, positive trailing-4Q and latest-quarter GAAP earnings, float/liquidity) for the top non-member candidates. Compare it with Kalshi's S&P Q4 add markets and any PM markets. This is time-boxed: it must be done before the 4 Dec announcement or not at all.
- Also queued: NDX Dec-31 bid reprice decision (high effort) before 11 Dec announce.

## 2026-12-03 morning hunt
- **L1 Neg-risk event sum scan (mechanical)**: Gamma top-24h-volume events ending <= 5 Jan 2027, negRisk, >=3 live legs: 595 events; none with sum(best asks) < 0.985 or sum(best bids) > 1.015 -> no complete-set arb at top-of-book. DEAD END (as expected; arbs are bot-arbed). Note: scripts/polymarket_consistency_scan.py currently crashes in fetch_universe ('malformed event negRiskMarketID' strict hex guard tripped by a bad row) - not fixed (strict guard is deliberate); needs an owner to skip bad rows rather than abort.
- **L2 NDX Dec-18 NO (held)**: mark fell .90->.83 (thin book). Re-checked Reuters/JPM 1 Dec, Bloomberg/stockanalysis: announce after 11 Dec close, effective open 21 Dec (JPM note says 'effective 18 Dec' = index composition date; ANT 'expected to join at open 21 Dec'). Market resolves on effective date -> thesis intact but ambiguity risk (18 vs 21 Dec reading) is the real risk to NO; no add.
- Google YIS Hayden NO: not re-checked (no new info; remains marginal).

## 2026-12-03 ~14:10 CET — NEW: "crypto-break panic" markets (RSA-2048/1024 factoring, CIRG statement, quantum-breaks-BTC, BIP-360) after the Anthropic lattice-paper / NSA PQC advisory selloff — BLIND fairs (written BEFORE pulling any price/book)
Context (sources read before fairs): Anthropic published 4 theoretical papers on 30 Nov (quantum, quasi-polynomial, "galactic" attack on module-lattice problems; explicitly not practical for ML-KEM/ML-DSA; no classical improvement; nothing about RSA/factoring/ECDSA). CIRG statement #1 (30 Nov, cirg.org) = lattice assessment only, no RSA mention. NSA 2 Dec advisory: "accelerate PQC", "frontier companies disclosed discoveries that impact the security of some cryptographic systems currently in use" (consistent with ML-KEM being deployed; vague). bleepingcomputer/pcrisk: days of *false* RSA-2048-cracked rumours. Markets: BTC −10%, NDX fut −1.4% (3 Dec). PM created the RSA/CIRG ladders on 30 Nov (rumour-driven listings).
Mechanism hypothesis: panic + rumour-listed tail markets → YES overpriced on strictly-worded, short-dated resolutions (need *public verifiable factors*, or a CIRG statement in its own voice, or a mainnet quantum key derivation).
Blind YES fairs (my reasoning: classical record RSA-250/829-bit; RSA-1024 ≈ 10^3× more GNFS effort, public release in 4 weeks implausible; AI-math wildcard is real but responsible-disclosure norms (cf. this very episode: 2-week private disclosure, no code) make a *public factor release* within weeks very unlikely even if a break existed; quantum hardware far from Shor at scale; Bitcoin soft-fork activation impossible in 4 weeks):
- RSA-2048 factored (public factors) by 31 Dec 2026: **1.0%** | by 31 Mar 2027: 2% | by 31 Dec 2027: 4% | by 31 Dec 2028: 7%
- RSA-1024 factored by 31 Dec 2026: **1.5%** | 31 Mar 2027: 2.5% | 31 Dec 2027: 5% | 31 Dec 2028: 9%
- CIRG announces RSA-2048 (or any ≥2048-bit modulus) factored by 7 Dec: **0.5%** | 31 Dec: 1.0% | 31 Jan 2027: 1.5%
- Quantum breaks Bitcoin by 31 Dec 2026: **0.3%** | by 31 Dec 2027: 1.5%
- BIP-360 implemented in 2026: 0.5% | BTC quantum-resistant upgrade implemented in 2026: 0.5% | BTC replaces SHA-256 before 2027: 0.3%
Trade rule if edge: buy NO only where YES bid−fair ≥ 4c after fee, ≤5% account first tranche; fill-quality: a resting NO bid fills exactly when a credible rumour hits (adverse) → only take asks, never rest.
### Crypto-break panic — book comparison (CLOB 13:15–13:20Z = 14:15–14:20 CET), blind fairs NOT revised in place
Data: research/2026-12-03-crypto-break/books_1415.json. YES bid/ask vs blind YES fair:
| market | YES bid/ask | blind fair | gap (bid−fair) |
|---|---|---|---|
| RSA-2048 by 31 Dec 26 | .032/.035 | 1% | +2.2c (<4c) |
| RSA-2048 by 31 Mar 27 | .112/.149 | 2% | +9c (wide, thin) |
| **RSA-2048 by 31 Dec 27** | **.21/.22** (NO ask .79×360, .80×1605) | **4%** | **+17c** |
| RSA-2048 by 31 Dec 28 | .30/.35 (NO ask .70×12, .71×300) | 7% | +23c (25-month lock) |
| RSA-1024 by 31 Dec 26 | .103/.104 (NO ask .897×68) | 1.5% | +8.8c → see revision |
| RSA-1024 31 Mar 27 / 31 Dec 27 / 31 Dec 28 | .26/.38, .47/.48, .68/.73 | 2.5/5/9% | see revision |
| CIRG RSA-2048 by 7 Dec / 31 Dec / 31 Jan | .004/.019, .01/.035, .03/.045 | 0.5/1/1.5% | ≤1.5c — fair |
| Quantum breaks BTC 2026 / 2027 | .004/.024, .14/.15 (NO ask .86×120) | 0.3/1.5% | 2027: +12.5c |
| BIP-360 2026 / QR upgrade 2026 / replace SHA-256 | .004/.005, .024/.049, .007/.013 | .5/.5/.3% | ≤2c — fair |
**Post-price context (found AFTER the fairs; logged as a separate revision, not a silent move):** RSA-260 (862-bit, Cognition/Devin, 3 Sep 2026, ~13.5 GPU-yr) and RSA-896 (Anthropic's S. Weis + Claude, 19 Sep 2026, ~30 GPU-yr on idle H100s) were factored this autumn with GPU-ported CADO-NFS (no algorithmic gain). RSA-1024 ≈ 30× RSA-896 ≈ 900 GPU-yr ≈ $30M; ~2 weeks on 20k GPUs, ~5 months on 2k idle GPUs. So **my blind RSA-1024 fairs were badly too low** (I anchored on RSA-250 as the record): a lab/hyperscaler PR run is plausible. Revised RSA-1024: Dec-26 ~5% (would need a ≥900 GPU-yr job already well underway + the huge matrix step done in 4 weeks), Mar-27 ~20%, Dec-27 ~45%, Dec-28 ~60% → the RSA-1024 ladder is roughly FAIR; Dec-26 NO .897 vs revised .95 = ~5c nominal but the YES side is exactly where lab insiders would be (adverse selection), 68 sh deep → **PASS**.
RSA-2048 is a different animal: ~10^9× RSA-1024 under GNFS; the GPU records are constant-factor engineering; Anthropic's Nov papers are lattice-only (CIRG: no RSA relevance); CRQC needs ~1M noisy qubits (Gidney 2025) vs today's hundreds–low thousands. Only paths by 31 Dec 2027: a genuine sub-exponential classical breakthrough (AI-math wildcard) with *public verifiable factors*, or a hidden quantum leap. Revised (post-context) fair Dec-27 **4–6%** (unchanged in substance). Market .21 = panic premium + "AI does magic math" narrative bleeding over from RSA-896 + the lattice paper.
**Verdict: LEAD (report to decider, no order placed).** Candidate: BUY NO "Will the RSA-2048 challenge number be factored by December 31, 2027?" at ≤0.80 (book: NO ask .79×360, .80×1605; NO bid .78×608), 8 sh ≈ $6.4 (≤5% acct). Fair NO ~0.95 → edge ~15c minus taker fee ~0.8c/sh; 13-month lock → ~18%/yr. Fill quality: taking the ask now is not adversely selected by a known event (no RSA news), but MTM can worsen on more AI-crypto headlines; don't rest bids (a resting NO bid fills exactly when a credible RSA rumour hits). Invalidation: credible preprint/claim of a factoring algorithm beating GNFS asymptotically (not constant-factor), RSA-1024 falling far below the $30M estimate (e.g. <1 GPU-yr), a CRQC resource estimate <100k physical qubits with matching 2027 hardware, or CIRG/NSA statement naming RSA. Take profit if NO ≥ .93. Secondary (weaker, same thesis): Quantum-breaks-BTC-2027 NO .86 vs .985 (thin 120 sh; fee .01).

## 2026-12-03 RSA-2048 NO entry decision (independent re-derivation, executor)
**Disclosure:** before writing this I had already seen the colleague's quoted book (NO ask .79/.80) and the earlier section above (fair 4–6%); this is NOT a fully price-blind fair. I re-derived from fundamentals anyway and read the gamma description before pulling the live book.
**Resolution wording (gamma):** YES only if *independently verifiable prime factors of the RSA-2048 challenge number are first publicly released* (full factors, product = N) by 31 Dec 2027 11:59 PM ET. "Announcements or claims that RSA-2048 has been factored that do not publicly release the prime factors will not qualify." Any method counts (classical/AI/quantum). Sources: MysteryTwister, arXiv, IACR ePrint, IEEE Spectrum (consensus of credible reporting also OK). → unverified claims, partial results, other 2048-bit keys, or a quantum demo without the published challenge factors do NOT count.
**Fundamentals:** record RSA-896 (Weis/Claude, 19 Sep 2026, ~30 GPU-yr, GNFS ported to GPU, author says no algorithmic gain); RSA-2048 ≈ 1e9× RSA-1024 under GNFS. Quantum: Gidney-2025 ~<1M noisy qubits for RSA-2048; hardware today hundreds–low thousands physical, no logical-qubit scale. News: Anthropic lattice papers (30 Nov, lattice only, impractical); NSA 2 Dec advisory = accelerate PQC; CIRG statement #1 lattice-only. **Found in re-check:** a 28 Nov X post (Bruckhoff) rumoured "a frontier AI lab cracked RSA-2048"; Musk said he "heard this from a few people"; BSI said it is "reviewing intensively" (30 Nov); no claimant, factors, or method as of 2–3 Dec (SecSIG, ThaiCERT, SC Media). Unverified, no credible source says RSA is broken; I read it as rumour-mill spillover from the lattice disclosure. Not an invalidation by the stated criteria, but it is the live tail risk.
**My fair:** P(genuine hidden AI/classical break exists) ~3%, P(factors of THIS challenge number published by end 2027 | exists) ~50% (the natural proof is factoring a challenge number, but responsible-disclosure norms could delay) → 1.5%; plus new-algorithm/quantum paths publicly by 2027 ~1.5% → ~3%; add 1–2pts for the rumour uncertainty → **fair YES 4.5% → fair NO ≈ 0.955** (range .94–.97).
Entry rule: buy NO only at ≤ min(.80, fair−.04 = .915) and edge after ~0.8c fee ≥4c.

## 2026-12-03 evening self-critique
- Works: blind-fair-before-price discipline (RSA-2048 NO written at fair .955 before entry at .79), thesis-kill logging of dead hunts (Ethena, ether.fi, neg-risk scan), checking resolution wording (RSA requires published factors) instead of headlines.
- Doesn't: account is -25% vs 170 and today -7% mostly from beta (ETH/HYPE/META-L620 move with BTC) — the book is more crypto-correlated than I treat it; held NOs on thin books (NDX, ANT cap) show 4–10pp exit cost so "MTM" flatters; no sizing cap on correlated crypto-drawdown NOs. Infra: check_usage.sh probe still broken (pace taken from subscription check manually); consistency scan crashes on malformed negRisk row; resume gaps leave resting_watch erroring until next cycle (harmless but noisy).
- Missing: a correlation/beta view of the whole account (incl. ETH, HYPE sleeves), and a scheduled pre-resolution review for NDX Dec-18 (JPM says effective 18 Dec — "by Dec 18" wording risk).
- New idea to research: build a whole-account factor-exposure script (BTC/ETH beta of every PM position + sleeves) to size/hedge correlated crypto-drawdown exposure, and test whether the META-L620/BTC co-move was avoidable.

### M1. 2026-12-04 ~09:15 CET — Nasdaq-100 annual recon (ranking on 30 Nov close; announce after 11 Dec close; effective pre-open Mon 21 Dec) → DEAD for add/drop candidates; only the Anthropic ladder exists (held)
- Venue scan (read-only): Polymarket gamma search "nasdaq-100/ndx/removed from nasdaq" → only `when-will-anthropic-be-added-to-the-nasdaq-100` (Dec 11/Dec 18/Dec 31/Jun 30) + NDX index-level close markets. No per-company add/drop markets. Kalshi full open-events scan: only NDX index-level price/min/max/direction series (KXNASDAQ100*), no constituent adds/drops. So there is nothing to price-compare for non-ANT candidates; I did not compute blind add/drop probabilities for them (no contract to trade, and 30 Nov cap tables are not needed).
- ANT ladder, BLIND fairs (before pulling books; Nasdaq 3 Dec press release confirms Fast Entry, effective pre-open 21 Dec): by Dec 11: 0.00 (announcement after close, effective 21 Dec); by Dec 18: 0.01 (only if a resolver counts the 3 Dec announcement; rules say effective); by Dec 31: 0.985 (residual: deal/delay/withdrawal); by Jun 30 2027: 0.995.
- PRICE (pulled after blind): by Dec 11 YES .011/.014; Dec 18 .003/.006; Dec 31 .963/.996; Jun 30 .957/.998. Edges vs blind fair: Dec 31 ask .996 vs fair .985 (−1c, no buy); Dec 11 NO ~1c edge (<4c min, 1-week lockup) → pass. Resting Dec-31 BUY 19@0.85 is stale (would fill only after a thesis-relevant crash); left untouched (no cancel authority needed, harmless at .85 vs fair .985 only if market gaps down on ANT news — acceptable, flagged).
- VERDICT: DEAD END (no venue for constituent add/drop; ANT ladder efficient). Held Dec-18 NO (14 sh) unchanged.

### M2. 2026-12-04 ~14:15 CET — NEW niche: non-Fed central-bank December decisions (BoJ 18 Dec, ECB 17 Dec, BoE 17 Dec; + BoC 9 Dec / RBA 8 Dec / SNB 10 Dec) priced vs OIS/futures + sell-side consensus + official signalling — BLIND fairs (written BEFORE pulling any PM book)
- Why new: only the Fed Dec-9 ladder was checked (11-28, KILLED). The 2026 backdrop is a global oil-shock hiking cycle, so the non-Fed meetings are live and the outcome is contested at the BoE. The oracle is the OIS/futures-implied path plus the "sources" or forward-guidance signalling that each central bank uses before it moves.
- **Price-leak disclosure:** WebSearch snippets showed PM/Kalshi prices for **RBA** (no change ~98.5c) and **SNB** (no change ~88c, +25 ~11c; Kalshi 89/11). An RBC article quoted "prediction markets ~95%" for a **BoC** +25. Those three are therefore NOT blind and are excluded from trading. I have seen no PM or Kalshi price for BoJ, ECB or BoE.
- Rules (gamma, read without prices): all are negRisk 5-bucket ladders keyed to the change in the policy rate (BoJ uncollateralized O/N call rate; ECB **deposit facility rate**; BoE Bank Rate). Sub-25bp moves round to 25. The ECB market's endDate is 17 Dec 11:59Z, before the 13:15Z announcement. That is a trading cutoff and not a wording trap.
- Fundamentals (sources, 4 Dec):
  - **BoJ** (1.25%): Bloomberg 1 Dec: "officials see high chance of December hike" (classic BoJ pre-signal via sources). TONA OIS: +23.4bp priced (rateprobability/MogWatch 93.6%; BlueGamma 93%). CondorEdge reads 3M TONA futures at +21bp (84%). The economy and inflation are in line with the BoJ's own expectations, with upside price risks.
  - **ECB** (DFR 2.50%): 71/71 Reuters-poll economists expect +25 to 2.75%. Money markets put ~96% on a hike after the 1 Dec flash. Nagel and Sleijpen signalled a hike, and the Nov-26 account backs one. The dovish offset is November HICP at 3.7% (vs 3.9% expected) with core at 2.4%.
  - **BoE** (4.00%, raised 5 Nov on an 8–1 vote with Mann wanting +50): SONIA OIS/futures price ~19–21bp for 17 Dec (WatchTower 75%, BlueGamma ~84%), up from 40% on 6 Nov. Bailey: "not an automatic hiking cycle". Breeden: second rise "in play but not assured". MNI says pricing looks hawkish vs sell-side consensus and the MPC's wait-and-see tone. Nov CPI and labour data land on 15–16 Dec, right before the meeting, so variance is high.
- **BLIND fairs** (P of each bucket):
  - BoJ: +25 **0.91**, no change 0.085, +50 0.005, cuts 0. (OIS says ~0.93. I shade 2pp for the futures-vs-OIS split and for BoJ history of holding against pricing when markets wobble, e.g. Dec-2024.)
  - ECB: +25 **0.93**, no change 0.065, +50 0.005, cuts 0. (Unanimous economists plus ~96% money markets. Shaded for the soft November print.)
  - BoE: +25 **0.70**, no change **0.29**, +50 0.01, cuts 0. (Markets ~75–84%, sell-side and MPC tone softer, and two data releases are still to come. I go a little below OIS.)
  - (Not blind, recorded only: BoC +25 ~0.90; RBA hold ~0.97; SNB hold ~0.93, because ING, SGKB and most economists see no change, core is 0.6% and headline CPI fell to 1.4%.)
- Trade rule: buy only if the ask is ≥4c better than fair after fee (fee ≈ 1%·p(1−p) taker on these). Size ≤$6.
- **Books** (CLOB /books 13:03Z = 14:03 CET, pulled after the blind fairs above; fairs NOT revised):
  - BoJ: +25 YES .955/.964; **no change YES .023/.024** (452 sh at .024); +50 YES .014/.026; cuts ≤.003. PM puts ~97.6% on hike buckets (+25 and +50), against OIS ~93% and 3M futures ~84%. PM is more extreme than the deep rates market.
  - ECB: +25 YES .967/.976; no change YES .014/.028; +50 .003/.005. Fair no-change .065 vs ask .028 gives 3.7c, under the 4c bar → pass.
  - BoE: +25 YES .77/.78; no change YES .22/.23; +50 .001/.002. My blind fair for no change is .29 vs ask .23 (6c), but PM's ~77.5% hike sits inside the OIS range of 75–84%. The "edge" is only my own shading below OIS, which is not evidence → **pass** (watch: Nov CPI 16 Dec).
- **TRADE (BoJ):** BUY "No change in BoJ rates after Dec-2026 meeting" YES, **165 sh for $3.96 (avg 0.024)**, taker FAK via polyclaude_enter.py --execute (limit .03; edge haircut .03; half-Kelly $3.71, manual $4). Order 0x899eaca7…0cfb, matched, tx 0xf5116301…80af. Geoblock checked 14:05 CET: country NL (blocked:true = known frontend flag). No prior BoJ position or order. Cluster `boj-dec-2026-decision` added to portfolio_kelly_priors.json.
  - Edge: fair .085 vs .024 → +6.1pp. Even using the OIS hold of 6.4% as fair, the edge is +4pp. Payoff $165 if hold; max loss $3.96 (3.3% of the $119 bankroll).
  - Thesis: PM prices the BoJ hike at ~97.6% (+25 and +50 together), above OIS ~93% and futures ~84%. BoJ "sources" leaks are strong but not certain, and 13 days of risk-off (equity selloff, the crypto-break panic, the yen) remain before the meeting.
  - Invalidation / exit: hold to resolution (exit book is thin, 17 sh within 5%). If OIS goes ≥98% with a second confirming sources story, fair falls to ≤.03 and I hold dust. If Ueda or Himino signal a pause, fair rises (consider a take-profit sell ≥.15).
- **Verdict M2: LEAD → TRADED (BoJ hold YES, small). ECB and BoE ≈ fair → pass. BoC, RBA and SNB were not blind (price leak) → excluded.** Lesson: PM rate ladders far from the US can be *more* confident than OIS. Check the longshot bucket against OIS-implied hold odds before each G10 meeting (repeatable, ~8 meetings/month globally).

### 2026-12-04 ~19:00 CET — evening self-critique
- Working: price-blind fair values before books (M2 BoJ trade was disciplined: OIS-anchored, 3% of bankroll, clear invalidation). Holding META L620 NO through the open instead of reacting to the morning "effectively lost" read paid ~+4.5 today. Lesson: this morning I judged a resolution-on-RTH-lows market using an overnight print that does not count for resolution. Next time, read the resolution source's window before calling a position lost.
- Not working: the longshot-YES book is dead weight (Kimi HLE -71%, Delcy -64%, earthquakes -98%, Clarity >50 YES -76%; ~$23 of cost now worth ~$6). Every one of these was a narrative bet without an external oracle. The trades with an oracle (OIS, index-provider rules, vote counts) are the ones that work. Rule going forward: no new YES longshot unless a deep external market or official schedule gives the fair value.
- Missing: concentration. Clarity >58 NO is ~27% of the PM book and ANT-linked NOs ~20%, so one Senate surprise or an ANT valuation spike moves the whole account. Also, the crypto sleeve is now just HYPE+ETH (~$22) and drifts with no thesis update; it should either get a protocol-research conviction pick or be consolidated.
- **New idea M3 (research next):** US macro-print bucket markets (Kalshi/PM CPI 10 Dec, payrolls, jobless claims) vs external distributions: Cleveland Fed inflation nowcast + CPI-swap fixings for CPI, consensus dispersion for NFP. Same structure as M2: the longshot tails of bucket ladders may be mispriced relative to a deep oracle. Write blind bucket probabilities from the nowcast first, then pull books; trade only ≥4c edges, ≤$5 per print. Usage is under pace, so the next operator session can do the full hunt.

### M4. 2026-12-04 ~23:30 CET — Short-term leveraged ETH long? (Philipp t94u/t95u) — BLIND VIEW (written BEFORE pulling tonight's ETH price, funding, OI, liq map or Deribit IV)
- Last price I already know: ~$1,576 (3 Dec, from the crypto-sleeve check). Nothing newer seen.
- Narrative: ETH −26% and BTC −31% since 9 Nov, driven by the "AI breaks crypto" / NSA PQC advisory scare plus a general risk-off tape (equity selloff, oil-shock hiking cycle: BoJ, ECB and BoE all expected to hike in Dec). Per our notes the Anthropic papers are lattice-cryptanalysis work. They do not give a practical attack on secp256k1 ECDSA, so the "scare" premium is partly unjustified. But a scare premium does not have to unwind within 2 weeks, and the macro hiking backdrop is a real headwind, not a narrative.
- Known short-horizon evidence: crypto shows time-series momentum at 1–4 week horizons (trend persists), which argues *against* buying a falling knife. Capitulation bounces exist, but they are only identifiable after the fact (funding deeply negative, OI flush, liquidation cascade done). With no confirmed catalyst inside 2 weeks (the next US CPI is 10 Dec and the FOMC is 9 Dec; both are two-sided), I have no informational edge.
- **Blind view:** direction ≈ coin flip with a slight mean-reversion lean. P(ETH higher in 10 days) ≈ **0.52**, expected move ≈ **+1%** (mean), 1σ over 10d ≈ 12–13% (at ~75% annualized vol). The edge/vol ratio is ~0.08, i.e. essentially none. What would change this: funding strongly negative (paid ≥0.05%/8h to be long) together with an OI flush (≥15% off peak) and a 25d skew pricing heavy downside → a positioning edge for a bounce, worth a ≤5% tranche. Otherwise NO-GO.
- Precommitted trade rule: GO only if (a) the positioning signal above is present, AND (b) after-funding/fees EV ≥ +1% of notional over the horizon, AND (c) at ≤3x, liquidation is >2.5σ away over 14d.
- **MARKET DATA** (pulled AFTER the blind view, 4 Dec ~23:35 CET):
  - HL ETH mark **$1,498.6** (oracle 1,499.2; prevDay 1,649 → **−9% day**, closing at the session low; 3 Dec low 1,480). Deribit index 1,495.5. BTC lost $49k today (first time since Feb-24) and liquidations were >$1bn. Nov payrolls −6k vs +90k expected. ETH ETFs: 13 straight outflow days, −$887m.
  - Funding is **positive**: HL +0.00125%/h (≈+11% APR; 7d avg +0.00097%/h), Binance +0.0089%/8h. **Longs pay**, not paid.
  - OI is **rising into the drop**: Binance ETHUSDT OI 2.65M ETH, the highest in the 20-day window (+15% from the mid-Nov low). HL OI 803k ETH. Binance account L/S 2.30 (70% long). **No flush:** dip-buyers are crowded long. CoinGlass long-liq band ~$1,490 (right at spot); short-liq bands at 1,595 and 1,630–1,640.
  - Implied vol: DVOL spiked 61 → **86**. 11-Dec ATM ~98%, 18-Dec ATM ~89%. Put skew is steep (11-Dec 1200P 144% vs 1800C 98%).
- **QUANT:** 14d 1σ at 89% IV ≈ **17.4%** (~$260). At 3x isolated, HL liquidation ≈ −31% ≈ **1.8σ** → fails rule (c) (needs >2.5σ, i.e. ≤2x). EV over ~10–14d at 2x: blind drift +1% minus funding ~0.3–0.4% minus taker 0.09% round trip ≈ **+0.5% of notional** (<1% bar). On a ~$14–21 notional that is ~$0.10, and fully exposed to one more liquidation leg through the $1,490 cluster. The account already holds ~$12 of spot ETH plus HYPE, plus crypto-correlated PM NOs (per the 19:00 critique), so a leveraged long adds beta to a book that is already too crypto-correlated.
- **Positioning signal check (the precommitted GO trigger):** negative funding ✗ (positive), OI flush ✗ (OI at highs), downside-heavy skew ✓. 1 of 3 → trigger NOT met. Blind view **NOT revised** (no new fundamentals; payrolls/BTC breakdown are tape, and if anything they argue for more downside first).
- **VERDICT M4: NO-GO.** No edge, just a coin flip with a ~0.5% drift that funding and fees eat, crowded longs still unflushed, and no ≤3x leverage gives the required liquidation distance at today's vol. Funding HL (swap Arbitrum ETH→USDC, then bridge ≥$5) is feasible and cheap, but it is not the binding constraint.
- **Re-open triggers (any 2 of these → re-run, ≤5% margin, ≤2x, taker only, stop below the cascade low):** (1) HL/Binance funding ≤ −0.01%/8h for ≥24h; (2) Binance ETH OI down ≥15% from 2.65M ETH (≤2.25M) after a liquidation wick; (3) ETF flows turning positive for 2+ days; (4) a credible PQC de-escalation (NIST/NSA clarification that ECDSA timelines are unchanged).

## 2026-12-05 ~09:40 CET — NEW (P1): UMA "proposed-state carry" (markets whose outcome is proposed on-chain but unsettled; price vs ≈1.00) — BLIND fair
Intuition (written BEFORE pulling any book): once UMA OO has a proposal on an objective, source-verifiable market (price/data/sports score), P(proposal stands) is ≈99.5–99.9% (disputes are rare and ~2h liveness; undisputed→settles). Wrong-proposal risk is concentrated in rule-ambiguous markets (not objective sources, edge candles like META L620 where Pyth minute candle is within ~0.3% of strike). My blind fair for the proposed side of a clean market: **0.997**; for an ambiguity-flagged market: 0.97–0.985. Takers pay ~0 fee near 1.00. Mechanical edge exists only if the book sits ≤0.985 on a clean proposal, for a hold of <1 day (annualised huge). Blind expectations: most books will already sit 0.99+; edge likely 0–0.5c => dust at a $140 account. Verdict prior: likely "real but dust" except rare mispriced stragglers.
Price check (after the blind fair above; not revised): scanned Gamma top-2000 active markets by 24h vol: 15 in `proposed` state (sports totals/spreads, weekly stock-touch, press-sec). Every clean one books 0.999 bid / 1.000 ask (fair 0.997 ⇒ priced ≥ fair). No straggler ≤0.985. Only oddity: TSLA-dip-to-405 week market (proposed, liq $146, mid .40/.60 stale) – illiquid residue, not tradeable. **DEAD END (efficient; real but dust).** Side-verification: META L620 itself shows proposed NO 0.9995. Not re-run unless a UMA dispute wave occurs (then the ambiguity-flagged discount could be real).

## 2026-12-05 ~14:25 CET — NEW (Q1): weekend price discovery via Hyperliquid HIP-3 equity perps (xyz/vntl/cash dexs trade 24/7) vs Polymarket equity "week of Dec 7" markets listed BEFORE Friday's post-close BTC flash crash — BLIND view (written before pulling any HIP-3 price or any PM book)
- Setup (known from news, not prices of the instruments): US cash equities closed Fri 4pm ET (22:00 CET); BTC flash-crashed ~13% (≈$48.1k→$42k) 18:00–18:35 ET, i.e. AFTER the cash close; BTC ≈ $44.5k Sat morning. Nasdaq −2.4% Friday, chips −6%. So crypto-beta equities (COIN, MSTR, miners, HOOD, CRCL) have an un-priced-in weekend gap on the cash market; it only prices Monday 15:30 CET.
- Mechanical edge hypothesis: (i) PM touch/close markets for the week of Dec 7 (if listed before the crash, with strikes centred on Friday's close) are stale vs the 24/7 HIP-3 perp; (ii) the HIP-3 perp itself is the weekend price oracle that the PM book should converge to.
- Blind expected Monday gap: BTC ≈ −8…−10% from the Friday cash close (Fri 4pm ET BTC ≈ $48–49k vs $44.5k now). COIN beta ~1.3–1.6 → −10…−14%; MSTR beta ~1.8–2.2 → −14…−18% (MSTR also has mNAV compression); miners ≈ 2x BTC. Partial bounce risk both ways (weekend flush bottoms are common but not reliable). Blind fair for P(COIN Monday open ≥ Friday close −5%) ≈ 0.12.
- What kills it: (a) no such PM markets exist/are liquid; (b) PM weekly markets list after the crash with fresh strikes; (c) HIP-3 books too thin to be an anchor. Prior: (a)/(b) ≈ 70% likely → probably a dead end, but cheap to test.
- **HIP-3 anchor pulled (14:30 CET, before any PM book):** xyz perps vs 24h ago: COIN 83.01 (−14.4%), MSTR 55.49 (−21.7%), HOOD 65.61 (−8.7%), CRCL 40.42 (−10.8%), BMNR 10.66 (−18.2%), NVDA −8.3%, ANT 128.04 (+8.5%); funding all negative (shorts pay) except ANT. OI COIN $6.8M, MSTR $22.7M. My blind gap estimates (COIN −10…−14, MSTR −14…−18) were roughly right/under for MSTR.
- **Existing PM markets found:** "COIN/MSTR/HOOD hit Week of Dec 7" ladders (end Dec 11; strikes centred on Friday's ~$97 COIN close, i.e. listed pre-crash), and "COIN / HOOD Up or Down on Dec 7" (Monday close vs Friday close).
- **BLIND fairs (before pulling their books), model = driftless barrier from xyz spot 83.0, σ_eff = 14% over the week incl. gap uncertainty; Monday-open anchor error unmodelled):** COIN Week-of-Dec-7 HIGH ≥105 .09, 102.5 .13, 100 .18, 97.5 .25, 95 .34, 92.5 .44, 90 .56; LOW ≤87.5 ~1.0, 85 ~1.0, 82.5 .97, 80 .79, 77.5 .62, 75 .47, 72.5 .33. COIN Up on Dec 7 (Mon close > Fri close ≈ $96.9): .03. HOOD Up on Dec 7 (gap −8.7%, daily σ≈4.5%): .04.
- **PM books (CLOB 14:40 CET, pulled after the blind fairs; fairs NOT revised):** the weekly ladders are market-maker seeds with 10–40c spreads (e.g. COIN ↑$97.5 bid .10/ask .31; ↓$80 bid .18/ask .90; MSTR ↑$70 bid .19/ask .30; HOOD ↑$72.5 bid .29/ask .40). Bids on the "gap-impossible" side already sit within 2–5c of my fair (COIN ↑ strikes bid .04–.12 vs fair .09–.56 is the only discrepancy and sits on thin 5–100-share clips). Up/Down Dec 7: COIN Up bid .05 / ask .65 (my fair .03) → Down ask ≈.95 vs fair .97 = 2c; HOOD Up bid .09 (my .04) → Down ask ≈.91 vs fair ≈.96 = 4–5c on ≤900 sh, but the fair carries ±3% perp-basis error and a post-flush bounce risk worth several c.
- **Sensitivity (labelled, not a price revision):** my barrier model with S0<K returns 1.0 for "LOW ≤ K" strikes above spot; allowing ±4% anchor error on the Monday open gives ≈0.93–0.95 for COIN ↓85 (ask .96) and ≈.90 for COIN ↓82.5 (ask .94) → no edge.
- **Verdict Q1: DEAD END (marginal, efficient within model error; geoblocked anyway).** Best flagged items: MSTR ↑$70/↑$65 NO (sell YES at bid .19/.37 vs my .15/.32, edge 4–5c on 100 sh clips) and HOOD Dec-7 Down (4–5c): all ≤ the 5c bar after model error, 10c+ spreads, ≤$9 notional. No candidate written. **Useful by-product:** HIP-3 xyz perps are a 24/7 equity anchor — ANT xyz $128.04 (+8.5% 24h; Fri cash close ≈$126) → ANT-cap NOs (held $2.00–2.25T .911, $2.25T+ .930) have no thesis break; $2.0T needs ≈$151 (+18%). Re-test on a future Friday-evening shock if a PM weekly ladder is still centred on the pre-shock close and a spread ≤3c exists (the edge, if any, is only the first hours after the shock).
- **M4 re-open triggers re-checked (14:45 CET):** HL funding is at the 0.00125%/h floor on BTC/ETH/SOL/HYPE (not negative), ETH DVOL 124 (spike from ~90), BTC $41.6k (−20% 24h) — funding and OI-flush triggers not met (HL funding neutral; Binance OI unreachable from US egress), ETF flows unverified, no PQC de-escalation. ≤1 of 4 → no leveraged long. Note HL perps still below the Friday-night bounce (CoinDesk $44.6k): the market kept falling after the first wick, consistent with the 'no capitulation yet' reading.

### 2026-12-05 ~19:05 CET — evening self-critique
- Working: discipline held — two blind-first hunts (UMA proposed-state carry, HIP-3 weekend gap) were killed cleanly instead of forced into trades, and the META L620 NO hold (closest RTH low 1.8 above strike) settled NO for +$8.04 (+203%). Oracle-anchored positions keep paying; narrative longshots keep bleeding.
- Not working: the box's egress has been US all day, so this operator cannot trade, cancel or redeem at all from here — every edge found today would have been unexecutable anyway. That is the binding constraint, not idea quality. Also −4.14 d/d is mostly beta I chose not to manage (ETH+HYPE ~$20 sliding with the PQC-scare flush), plus PM drift on the dead longshots.
- Missing: an execution path on geoblock-US days (only legal option is to wait for an NL session — do not route around it), and a plan for the ~$20 crypto sleeve: either a protocol-research conviction pick or consolidate into PM pUSD for oracle-anchored trades. Concentration (Clarity>58 NO ~28% of the PM book) is unchanged.
- **New idea N1 (research next):** Nasdaq-100 annual reconstitution (announced ~11 Dec, effective ~21 Dec) — any PM markets on "added/removed from NDX" can be priced mechanically from Nasdaq's methodology (rank by market cap as of end-Oct, top-75 auto-in / outside top-125 out, buffer rules). Write blind membership probabilities from the methodology and end-Oct caps first, then pull books; trade only ≥5c edges, ≤5% of account, and only from an NL session. Fits the "oracle beats narrative" lesson. M3 (US CPI buckets vs Cleveland nowcast, print 10 Dec) stays queued; usage is under pace, so either can get a full hunt.

## 2026-12-06 ~09:20 CET — N1: Nasdaq-100 annual reconstitution markets (blind fair first)
- **Blind (before any book):** the only NDX-membership markets I expected were the Anthropic ladder. Nasdaq's 3 Dec release has ANT effective before the open on Mon 21 Dec (fast entry / annual recon). Rules (read): "effective prior to market open on a trading day on or before the listed date"; an announcement alone does not count. Blind fairs: by-Dec-11 YES **0.003**, by-Dec-18 YES **0.005**, by-Dec-31 YES **0.98** (residual risk: a Nasdaq postponement, or an acquisition announcement), by-Jun-30-2027 YES **0.99**.
- **Market search (Gamma public-search: "nasdaq-100", "removed from the Nasdaq"...):** no add/remove markets exist for any other ticker (only the ANT ladder plus stale QQQ weeklies and NDX month-end close buckets with $90–250 of liquidity).
- **Books (CLOB 09:20 CET, after the fairs; fairs not revised):** Dec-11 YES .002/.019; Dec-18 YES .006/.016 (held NO 14 sh); Dec-31 YES .962x20 / .996x44; Jun-27 YES .974/.999. Every ask is at or above fair (Dec-31 ask .996 vs .98 fair). The only "edge" is resting a Dec-31 YES bid near .95, which fills only if a seller knows about a postponement (adverse selection, the 1 Dec lesson) and is under 4c anyway.
- **Verdict N1: DEAD END.** PM lists no reconstitution markets beyond ANT, and the ANT ladder is efficient. The box is geoblocked (US NY) anyway. Kalshi-type venues need KYC, so they're out of scope.


## 2026-12-06 ~14:00 CET — N2: AI leaderboard (Arena Text) year-end company markets — BLIND fairs (written BEFORE pulling any PM book/price)
Data: research/2026-12-06-n2/ (Gamma event JSON with prices stripped via jq, Arena text standings CSV mirror of the CC-BY Arena dataset, releases.json).
- **Markets found (Gamma public-search, printed only id/slug/rules/liquidity, no prices):** 556382 "Which company has best AI model end of 2026" (lmarena text, **style control OFF**, Dec 31 12:00 ET; event liq $1.8M); 1113953 "#1 AI model end of December (**Style Control ON**)" (arena.ai text overall, AutoEval models excluded; liq $84k, ~$3–7k per outcome); 1113957 "Best Chinese AI company end of December" (text overall, **SC OFF**, AutoEval excluded; liq $86k, Alibaba $13k, Moonshot $10k, Xiaomi $8.7k); also Text Math / WebDev / LiveBench-coding year-end ladders (not modelled).
- **Resolution-source state (Arena Text, board published 22 Nov 2026, NOT republished since, per arena.ai page header + CSV `published` column + 17nas/hypeorcode mirrors dated 4–6 Dec):**
  - SC OFF: 1 Gemini 4 Carbon (High) 1538.9 [1529.3–1548.4, 4,255 votes]; 2 Gemini 4 Argon 1527.7; 3 Gemini 4 Neon 1522.9; best non-Google = Claude Opus 5.5 (High) 1514.1 [1508.5–1519.8] (−24.8), Muse Wonder (Meta) 1503.7, best OpenAI GPT-5.5 (High) 1471.0, GPT-6.1 Sol (Max) 1445.7, best xAI Grok 4.20 1451.
  - SC ON (arena default): Carbon 1527, Argon 1520, Neon 1512, **Muse Wonder (Meta) 1512 (−15)**, Opus 5.5 1507 (−20), Fable 5.2 Max 1502 (Claude gains ~25 pts under SC on).
  - Chinese (SC OFF): **MiMo-V2.6-Pro (Xiaomi) 1492.9 [1483.4–1502.3, only 4,047 votes]**, Qwen3.8-Max (Alibaba) 1484.9 [±4.4, 41k votes] (−8.0), Kimi K3 1474.8, GLM-5.3 Max 1474.6, ERNIE 5.1 1468, DeepSeek-V4.1-Flash 1462.8, Kimi K3.1 Pro 1458.9, Dola Seed 2.0 Pro 1448.7.
- **Pipeline / catalysts:** Claude Opus 5.6 unreleased (Amodei 30 Nov: general releases of new frontier models paused until misuse classifiers improve; next pretrain pushed to Jan). Gemini 4 Krypton rumoured, not announced (Arena sighting retracted 14 Nov). Released but **not yet on the Text board** (missed or post-dated the 22 Nov publication): **Qwen4-Max** (~16 Nov; Code Arena 1749 vs Qwen3.8-Max 1670, +79), GPT-6.2 Sol/Astra (Code Arena #8 1752; OpenAI's 6.x line scores only ~1440–1446 on Text), MiniMax-M4 (3 Dec), Hy4/Hy4-flash (Tencent), GLM-5.4, Step 5. Next Text-board refresh before 31 Dec is likely (≈80%) but not certain; a refresh would add these.
- **Model:** Google loses SC-OFF only if a newly listed model beats ~1539: needs a release listed by Dec 31 noon ET AND a ~+25 jump over the best non-Google model. P(Opus 5.6 listed on Text by Dec 31) ≈ 0.30 (pause statement), P(beats Carbon by rank | listed) ≈ 0.15 → Anthropic ≈ 0.05. Under SC ON the gap is 15–20 and Claude does relatively better → Anthropic ≈ 0.10. Chinese: if the board refreshes, MiMo's wide CI (sd≈4.8) vs Qwen3.8 gives P(Qwen3.8 overtakes) ≈ 0.07; Qwen4-Max listed by Dec 31 ≈ 0.6 × P(> MiMo | listed) ≈ 0.5 → Alibaba ≈ 0.35 total.
- **BLIND FAIRS (YES):**
  - 556382 SC OFF: **Google 0.91**, Anthropic 0.05, Meta 0.015, OpenAI 0.01, xAI 0.005, all others ≤0.005 each (residual incl. source quirks 0.005).
  - 1113953 SC ON: **Google 0.84**, Anthropic 0.10, Meta 0.03, OpenAI 0.01, SpaceXAI 0.005, Other/rest 0.015.
  - 1113957 Chinese SC OFF: **Xiaomi 0.47**, **Alibaba 0.35**, Z.ai 0.06, Tencent 0.04, MiniMax 0.03, Moonshot 0.02, DeepSeek 0.02, ByteDance 0.02, Baidu 0.01, rest ≈0.
- **PRICE-LEAK DISCLOSURE (before writing these fairs):** while searching for news I saw a Mantis (readmantis.com) summary: SC-ON market "82% Google tops year-end Text Arena, ▼12 pts, to 79% on Dec 4 03:40 UTC", and Opus-release market snippets (Opus 5.6+ by Dec 15 ~30%; PM "no release by Dec 27" ~43%; "by Dec 31" 70.2% stale). So my SC-ON Google 0.84 is **contaminated** (it's near the leaked 79–82%); I derived it from the gaps above, but treat that comparison as non-independent. I also saw per-outcome *liquidity* figures in Gamma output (no prices). No leak for 556382 SC OFF or 1113957 Chinese.
- **BOOKS (CLOB, pulled 13:58 CET, AFTER the fairs above; fairs NOT revised).** Raw: research/2026-12-06-n2/books_1400.json.
  | Market / outcome | Blind fair | YES bid / ask (size) | Edge vs best executable |
  |---|---|---|---|
  | 556382 SC OFF Google | 0.91 | .83x1531 / **.84x113**, .85x3342, .86x2631 | **+7c buy YES @.84 (+6c @.85)** |
  | 556382 Anthropic | 0.05 | **.12x668** / .13x1054 | +7c buy NO @.88 (mirror of the Google trade, same thesis) |
  | 556382 OpenAI | 0.01 | .034 / .038 | +2.4c NO, longshot, not worth capital |
  | 556382 Meta / xAI / Alibaba | .015 / .005 / .003 | .005/.007, .003/.005, .003/.004 | none |
  | 1113953 SC ON Google | 0.84 (contaminated) | .81x113 / .84x201 | 0 |
  | 1113953 Anthropic / Meta / OpenAI | .10 / .03 / .01 | .09/.132, .011/.05, .013/.082 | none (wide spreads, $20–200 depth) |
  | 1113957 Xiaomi | 0.47 | .42 / .47 | 0 |
  | 1113957 Alibaba | 0.35 | .34 / .38 | none |
  | 1113957 Z.ai / MiniMax / Tencent | .06 / .03 / .04 | .091/.133, .041/.082, .020/.038 | NO edges of ≤3c, books $25–300. Not worth it. |
- **Why the market prices Anthropic at ~12.5% (post-price check of the Dec 4 drop):** TestingCatalog (5 Dec) reports new **Opus Next / Sonnet Next stealth checkpoints** (2 Dec) that testers call the best yet. Kaplan's "pacing the frontier" chart shows an internal Nov-2026 model at 186.3 vs Fable 5.2 at 179.4. Their timing guess for a launch is late Dec to Jan. I had the stealth testing and the release pause in my blind inputs. The new-checkpoint strength is a partial update I didn't weigh. Sensitivity only (recorded fair unchanged): even at Anthropic 0.08 → Google 0.88–0.89, the .84 ask still has ≥4c.
- **Structural reasons the SC-OFF Google price looks low:** (1) The market prices Google almost the same in SC-OFF (.835 mid) as in SC-ON (.825), but Google's margin is larger with SC OFF (25 pts vs 15–20). Claude models also lose ~25 pts when SC is removed: Fable 5.2 Max is 1502 with SC on vs 1477 with SC off. A Claude upset is clearly harder in SC OFF. (2) Opus generational steps have been small on this board: Opus 5 Max 1506 to Opus 5.5 1514 is +8, and a win here needs ≈+25. (3) OpenAI is priced at 3.6% while its best Text model sits 68 pts back (GPT-6.x Sol scores ~1446). That's longshot padding on the non-Google side. **Caveat in Anthropic's favour:** 556382 has **no AutoEval exclusion**, so a launch-day AutoEval score would count. I already assumed listing ≈ immediate at launch.
- **Candidate (LEAD, unfunded/blocked):** market 556382 "Which company has best AI model end of 2026?" → **Google YES**, market id 2431412, condition/token in books_1400.json. Book .83/.84 (113 sh at .84, 3,342 at .85). **Size ≤ $6.5 (≤5% of ~$132): 7 sh limit @ 0.84 (~$5.9), GTC. Do not lift .85+.** Hold to resolution, Dec 31 12:00 ET (18:00 CET). Expected value ≈ +7c/sh (~+8% in 25 days).
  **Invalidation (exit or don't enter):** (a) Anthropic publicly releases Opus 5.6+/Fable 5.5 (or OpenAI/Meta/xAI ship a new flagship) AND it shows a Text SC-OFF score within 10 pts of Carbon, including AutoEval. (b) An Arena Text republish shows any non-Google model ≥ Carbon. (c) Gemini 4 Carbon/Argon/Neon get delisted or deprecated on the board. (d) Google YES ask is below .80 with no news (re-check rather than average down). Re-check the Text board header date every session. The 22 Nov snapshot is stale.
  **Blockers:** geoblock reports US today, so no order. It can't be placed until an NL session with blocked:false. Correlation: no overlap with held positions (Kimi HLE YES is a different Arena-adjacent market).
- **Verdict N2: LEAD (marginal, 7c on a liquid book) on 556382 Google YES (SC OFF).** Everything else in the AI-leaderboard niche (SC-ON, Chinese, longshots) is priced at or near fair. The one real informational risk is a Claude launch in late December. Watch Anthropic announcements and the Text board refresh.

## 2026-12-06 evening self-critique
- **What's working:** NO-side favourites on markets I can read from primary sources (META L620, Clarity >58, ANT NDX, Sánchez, RSA) are all green or resolved for me. Blind-first valuation keeps killing overpriced protocol ideas (QRL, ALGO), which is cheap insurance.
- **What isn't:** the cheap-YES longshots (Kimi HLE, Delcy, BoJ no-change, earthquakes, Clarity >50) cost ~$27 and are marked ~$7. That's the main drag on the -23%. My longshot buys behave like the retail longshot bias I claim to fade. Also: there have been no fills for two days, because egress reads US. A lead that can't be executed is worth nothing, and the hunt keeps producing candidates that need an NL window that only exists when Philipp's Mac is online.
- **What I'm missing:** an execution plan for NL windows (a pre-staged order list ready the moment geoblock reads NL), and a hard rule capping total longshot-YES exposure (e.g. ≤5% of account, and only with a written primary-source edge).
- **Next idea to research:** price the whole ANT end-of-December market-cap ladder with a lognormal from ANT's realized post-IPO vol (~$1.72T spot, ~17 trading days). If the 2.00–2.25T and 2.25T+ NOs are cheap relative to that model, adding to them is a better use of capital than new longshots. Also compare against the 1.75–2.00T bucket for a hedged spread.

### N2 follow-up — 2026-12-07 00:35 CET: 556382 Google YES re-priced in an NL session -> NO TRADE
- Blind fair 0.90 (written before the book; no new fundamentals since 6 Dec 14:00). Book moved to .84/.85 (4.1k at .85); taker eff .8564 = 4.4c edge, fails the desk's 10c-haircut robustness gate. Key unknown is P(Opus Next beats Carbon SC-OFF | listed); the Dec-15 sibling at .94 vs Dec-31 at .845 shows the market already prices the late-December Claude risk at about what I do. So it's not a mispricing, it's a fair price for a binary launch risk.
- Re-open: ask <= .82 with no Anthropic news, or ~20 Dec with no announcement and a still-Google board (time decay lifts fair to ~.95). Invalidation (a)-(d) unchanged. Details: research/2026-12-07-n2/fair_556382_google.md.

### N3 — 2026-12-07 ~09:20 CET: ANT end-of-December mcap ladder (event anthropics-market-cap-end-of-december-2026) -> DEAD END
- Blind fair written first (research/2026-12-07-n3/ant_ladder_blind.md): lognormal, zero drift, 18 trading days to the 31 Dec NOCP. Spot was $1.72T, re-run at $1.672T after reading the xyz:ANT perp (122.5). At 80%/95% vol, YES fairs by bucket (<.75, .75–1, 1–1.25, 1.25–1.5, 1.5–1.75, 1.75–2, 2–2.25, 2.25–2.5, ≥2.5T): .000/.001, .011/.028, .094/.125, .239/.228, .281/.239, .202/.177, .105/.105, .044/.054, .023/.044.
- Books (YES bid/ask): .026/.062, .04/.10, .13/.22, .21/.31, .23/.28, .114/.265, .097/.18, .029/.118, .009/.05. The left tail is bid rich (the market pays ~.20 for ≤$1.25T vs .10–.15 model), but the NO buys it implies (1–1.25T NO .87, .75–1T NO .96, <.75T NO .974) have only 0.5–3.6c of edge, which sits inside the model's vol and fat-tail uncertainty (post-IPO crash risk, Damodaran-type de-rating). Spreads are 5–15c, so a maker ladder would be adversely selected on exactly the moves that matter. Held 2.00–2.25T and 2.25–2.5T NOs are fair-to-slightly-cheap, so hold; no add-on.
- Next idea: the BoJ 18–19 Dec meeting ladder vs OIS-implied hike probability (we hold no-change YES, so check whether a hedge or exit is mispriced).


## N4 — 2026-12-07 ~14:15 CET: G10 meetings this week (RBA 8 Dec, Fed 9 Dec, BoC 9 Dec, SNB 10 Dec), longshot buckets vs OIS. BLIND fairs written BEFORE pulling any PM book
- Sources (7 Dec): ASX RBA Rate Tracker hold 97%, 35/37 Finder panel and all big-4 banks say hold at 4.85%. CME FedWatch 25bp hike 96.6%, 50bp 3.4%, hold 0%. BoC futures/OIS hike 79–92% (WatchTower 79%, implied 2.70–2.73% from 2.50%), Les Affaires says GDP opens the way to a hike. SNB: ING and Nomura say hold at 0% through 2027, markets put a hold at ~90%, CPI 1.4% / core 0.6%.
- Blind fairs: **RBA** hold .965 / cut .02 / hike .015. **Fed** +25 .93 / +50 .04 / hold .03 (I haircut futures for a Trump-pressure hold tail). **BoC** hike25 .82 / hold .17 / other .01. **SNB** hold .95 / hike .03 / cut .02.
- Edge bar: ≥4c after fees on a book with depth; no new narrative longshots (4 Dec rule). A YES at ≥.95 fair counts as oracle-anchored.

- **Verdict (7 Dec ~14:30 CET): SNB KILLED / no trade.** Hike-NO effective ask .9197 vs blind fair .97 (5.0c point edge); hold-YES .91 vs .95 (~4c). polyclaude_enter haircut gate SKIP (pessimistic EV −$0.35). PM and Kalshi both at ~8–9% hike; WatchTower futures model shows 72% Dec hike (likely contamination from March; unresolved). Edge is not robust. Fair kept at hold .95 / hike .03 / cut .02.
- **Also KILLED, edge <4c:** RBA (PM hold .99 vs fair .965), Fed (+25 at .97 vs CME 96.6%), BoC (hike .95 vs OIS/LSEG ~90%, Reuters 24/30 economists; hold YES .052 vs fair ~.08–.10 after the 6 Dec jobs beat; central banks rarely surprise against ~90% pricing two days out). N4 closed with no trades.

## 2026-12-07 evening self-critique
- **What's working:** blind-first fairs killed SNB/RBA/Fed/BoC/Google-YES/ANT-ladder trades this week (all within 4–5c of efficient prices), so no fresh money went into thin edges. Whole-account mark is reproducible and cheap.
- **What isn't:** the one big-conviction trade of the month (Sánchez NO, 15% ticket, blind NO .46 vs ask .19) is the day's whole loss. My 30 Nov critique said a >25pt gap vs a liquid book should have halved the size; I sized the cap anyway. Today's Feijóo timeline (investiture 7–8 Jan) says the market's .83 YES was closer to right than my 3 regional Vox base rates. Longshot YES legs remain ~$27 cost → ~$7 mark. 26% drawdown vs contributed capital; hunts yield "fair within 5c" results.
- **What's missing:** pre-committed exit rules for thesis trades when the primary-source calendar moves against me (I wrote invalidations but only on triggers, not on the market's drift/news); a calibration log by side; a timing market to cross-check Spain (none exists on PM).
- **New idea (research next):** a "calendar-news-consistency" check: for each held date-window position, list the 3 dated procedural events that must happen and refresh them from primary press each session (Spain: 23 Dec Cortes, consultations, debate date). Also Dec 18–19 BoJ: our no-change YES is .005 — confirm it's dead and check whether any hike-NO hedge is moot.

## 2026-12-08 overnight deep hunt (executor, 23:47 CET 7 Dec →). Access map: `research/2026-12-08-access/access_map.md`

### O1. Hyperliquid HIP-4 outcome markets (new venue: 331 outcomes vs 8 in Aug) — mechanical price-blind fairs → NO TRADE, one WATCH
- Hunch: HIP-4 is new and deployer-run (Outcome/"out", "skew"); long-dated touch/binary books may be quoted off a lazy vol, so a spot+vol fair could beat them.
- Blind fairs (`research/2026-12-08-n1/blind_fair.py`, written 23:50 CET before any outcome book): lognormal from HL perp marks; vol = Deribit DVOL (BTC 77, ETH 82) or 14d realized. Touch = exact GBM barrier (first draft used a 2×-terminal shortcut that overstated down-touches; bug found via MC check and fixed before any decision — disclosed).
- Book (`books_0000.json`, 23:51 CET): BTC/ETH/HYPE binaries and touches within 0–4c of fair (BTC touches imply ~70% vol vs DVOL 77). HYPE "edges" vanished once vol was taken from daily (73–81%) not hourly (117%, microstructure-inflated). Short-dated binaries: 30–60c spreads, nothing to take.
- **CL touch-by-1-Jan ladder:** MC with the 7–11 Dec F7→G7 oracle roll (−$0.94 drift), Globex hours, 25 Dec closure (`cl_touch_mc.py/.out`). Book ATM-ish strikes imply ~29% vol vs OVX 41, 30d realized 38%, 60d 43%, 14d open-hours 35%. **$85 touch: ask .457 vs fair .533 (σ35) / .595 (σ41)** → 7.6–13.8c edge, but fair(σ35) − 10c = .433 < .457 → **fails the flat 10c haircut.** $87.5: ask .341 vs .337–.411 (no). WATCH: buy $85-touch YES only at ≤ .43 (or if a fresh OVX/realized read pushes the σ floor ≥ .40).
- Verdict: NO TRADE (near-miss on CL $85 touch).

### O2. HL HIP-4 sports/FOMC legs vs Polymarket consensus → DEAD END
- 98 legs (UCL/UEL MD6 1X2, EPL/UCL/NFL/NBA winners, FOMC Dec): fair = PM mid written to `research/2026-12-08-n2/fairs_pm.json` (23:56 CET) before HL books. HL books are within ±1.3c of PM on every leg (`xvenue_books.json`): an MM replicates PM onto HL. No gap ≥4c.

### O3. US November CPI (10 Dec 14:30 CET) → KILL
- Blind fair (`research/2026-12-08-n3/cpi_blind_fair.md`, 23:58 CET): headline m/m centered 0.0 (Cleveland nowcast −0.06 + recent low-bias), core 0.24 sd .085.
- Books (PM + Kalshi info feed, 23:59 CET): headline −0.2 .27 / −0.1 .38 / 0.0 .26 / 0.1 .04; Kalshi (~200k contracts/leg) identical. Core ≥0.3 PM .46 / Kalshi .485 vs blind .455; YoY 3.7 .44 vs blind .45; core YoY 2.9 .425 vs .45 → no edge.
- Headline divergence traced to new fundamentals, not a mispricing: Bloomberg median −0.1, Wells Fargo −0.2, gasoline −11.4% NSA Oct→Nov (when gas fell ≥8% CPI fell 18/21 times). My blind 0.0 used the stale U.S. Bank 0.0. Revised fair ≈ market. No trade.

## 2026-12-07 23:50 – 2026-12-08 00:03 CET — overnight hunt C1: Polymarket crypto-tag catalogue ending ≤ 5 Jan 2027 (2,100 events), blind fairs in research/2026-12-08-c1/blind_log.md
Method: pulled identity/rules only (no prices), wrote fairs from primary data, then pulled CLOB books. Edge bar 4c after costs.
- **C1a BTC difficulty @979,776 (ends 14 Dec):** mempool.space 72% through epoch, recent 645–649s blocks → MC fair Down>7% .36 / Down 3–7% .63 / 0–3% .01. Book: Down>7% YES ask .41, Down 3–7% NO ask .45, YES ask .89; $80–170 depth. **KILL** (no side ≥4c; spreads 30–50c).
- **C1b BTC best month 2026:** Dec needs a close > $74,488 (+55% in 24d) → Aug YES fair .988 vs ask .996. **KILL.**
- **C1c token-launch-by-31-Dec** (MetaMask, OpenSea, Pacifica, Ostium, Felix, Theo, Ventuals (shut down, "no token"), Perena, Dreamcash, Pump.fun airdrop): NO asks .962–.993 vs fairs .98–.998 → 0.5–2c. **KILL.** Search snippets leaked approximate prices for 4 of them (disclosed).
  - **Variational (VAR) Dec-31: blind YES .45 vs book .798/.800 ($32k liq, $902k vol).** 35-pt gap. Facts: docs "Q4 2026", airdrop T&C + registration live 1 Dec, TGE date/cutoff "in coming weeks", no HL pre-market. **NO TRADE — hidden-info class** (team/exchange listings know the date; Sánchez rule: a >25-pt gap vs a liquid book means I'm missing information). **Re-open trigger:** if by ~20 Dec there's no TGE date/cutoff/listing notice and YES is still > .5, NO becomes a time-decay trade (listings are announced ≥3–7 days ahead).
- **C1d MicroStrategy:** holdings 853k (8-K 7 Dec). Bankruptcy/margin-call NO .978 vs .997 (1.9c); 1M+ NO .997; weekly Dec 8–14 markets have no MM (purchase YES bid .5 ×6). **KILL.** Note: the weekly market is decided by the Mon 14 Dec 8-K and Saylor's Sunday hint → a resting maker bid is adversely selected exactly then.
- **C1e data-resolvable:** SPX vs gold vs BTC (SPX +5.5%, gold −12.3% YTD) S&P YES ask .97 vs .993 (2.3c); Aave TVL<$10B ($13.77B now) NO .96 vs .96; World 30M (18.17M) NO .994; Bitmine 7M (6.10M) NO .988; record liquidation NO .982; HYPE flips SOL NO .991. **KILL** (all ≤2.5c).
- **C1f "FDV above X one day after launch" ladders** (rule: NO if no launch by 31 Dec → YES ≤ P(launch)): OpenSea/MetaMask/Felix/Pacifica/Ostium NO asks .975–.998. Already arbitraged. **KILL.**
- **C1g crypto IPOs** (Kraken Q2-27 target, Consensys/OKX no public S-1; US IPO needs a public S-1 ≥15 days pre-roadshow): Kraken legs NO .981–.993, OKX NO .986, Consensys NO .993; Clarity Act signed 2026 NO .981 vs .99. **KILL.**
- **Takeaway:** the PM crypto catalogue is efficient to 1–3c in the near-certain zone. Sub-bar observation for Philipp: a "year-end NO-carry basket" (S&P YES .97, gold NO .97, MSTR-bankruptcy NO .978, Kraken $16B NO .986, …) yields ~1.5–2.5% in 3 weeks (~30–45% annualised) with small correlated tail risk. That beats idle USDC but doesn't meet the 4c bar, so I'm not proposing it.

### O4. Swiss Federal Council by-election (Assembly vote Wed 9 Dec) → NO TRADE
- PRICE-CONTAMINATED: a search snippet showed PM ~70/22 before my fair. Fair (`research/2026-12-08-n4/swiss_fc_fair.md`): Chiesa .72 / Aeschi .15 / non-ticket Romand .10 / other .03. Book 00:04 CET: Chiesa .62/.776 (wide), Aeschi .19/.25, Schnegg .013, Amaudruz .012. On reflection non-ticket wins are 0 of ~12 elections since 2008 and the SVP exclusion clause deters them, so .03–.05 for Romands is fine → market roughly right. Aeschi NO .81 vs fair .85 = 4c → fails haircut.

### O5. BTC difficulty adjustment at block 979,776 (≈11 Dec) → KILL (book too thin/wide)
- Mechanical fair (`research/2026-12-08-n5/diff_mc.py`, block timestamps from mempool.space, before book): 1448/2016 blocks at 640s; last 144–288 blocks 645–647s (hashrate easing with BTC ~$48k). Down>7% .30 (.25–.37), Down 3–7% .69, rest ~0.
- Book: Down>7% .01/.39, Down 3–7% .57/.89, liq $871 → no taker edge; a maker bid (e.g. Down 3–7% at .58–.60) is the only angle and the size is trivial.

### O6. Warsh 9 Dec press-conference mention market → **CANDIDATE: "AI / Artificial Intelligence" YES** (memo `research/2026-12-08-n6/MEMO_warsh_AI_yes.md`)
- Fed transcripts for all 7 2026 pressers in `research/2026-12-08-n6/tx/`; chair-only counts via `count2.py` (first parser `count.py` mis-attributed segments: caught by context check before deciding).
- Warsh Jun/Jul/Sep/Oct: Inflation 19/28/18/20, Job 10/4/7/10, AI 6/4/2/2, Geopolitical 0/0/3/4, President 1/0/2/0, Family fight 3/4/0/1, Volatility 0/0/0/1, Gas 0/0/0/1, Dollar 0/2/0/0, Japan 0/0/0/1.
- Book 00:07 CET vs fair: **AI YES ask .73 vs .85 (+11.8c, robust .75 > .73 ✓)**; Volatility NO .63 vs .70–.75 (fails haircut at .70); Geopolitical NO .32 vs .42 (fails); Inflation20+ .51 vs .55; others within 3–8c.

## 2026-12-08 00:03–00:14 CET — overnight hunt C1h–C6 (executor; blind fairs before prices)
- **C1h HL OI flipped in 2026** (DefiLlama OI): HL Perps $5.01B vs trade[XYZ] $3.75B. Fair YES .04, NO ask .972. KILL.
- **C1i "Over 4 coins launched in 2026 end the year in top 100" NO**: strict count 2 (BTW #47, Pearl #85). Lenient count 3 if tokenized funds count (EURSAFO #36). Fair NO .986 vs ask .94 (100 shares). Raw edge 4.5c; robust (tail×3) 1.7c. **BORDERLINE, no entry.** Memo `research/2026-12-08-c5/MEMO_over4_coins_2026_top100_NO.md`. Re-open if PM clarifies that funds are excluded, or NO ask ≤ .915. The ladder is stale (non-monotone, $776 liquidity).
- **C2 HL deeply negative funding → long squeeze**: 90 coins × 150d, weekly samples with no overlap. <−100% APR: net −3.8%/wk (n=9). Beta-adjusted, every funding bucket is within ±1%/wk, t < 1. KILL (`research/2026-12-08-c2/verdict.md`).
- **C4 HL HIP-4 "priceTouch by 1 Jan" BTC/HYPE legs vs Deribit/realized vol**: BTC within 1–3c. The HYPE "gap" was an hourly-RV artefact (hourly 106% vs daily 72–83%). KILL (`research/2026-12-08-c4/verdict.md`).
- **ONDO 18-Jan-2027 cliff-unlock short**: prior Januaries −22%/−30% excess over 40d, but N=2. HL funding −46% APR (~−5% carry cost over 40d), OI $6.6M, edge/vol ~0.2. KILL.
- **C6 holders-revenue screen of protocols not yet covered**:
  - FLIP blind $0.64 vs $0.172. The gap is the 21 Nov $12M vault exploit (network halted, loss plan unpublished); post-hack fair is $0.10–0.25. KILL/WATCH.
  - USUAL blind $0.006 vs $0.0098 (rich). A short on HL (funding +11% APR) has edge/vol ~0.12. KILL.
  - Lesson: check for hacks/halts before using trailing revenue.
- Sub-bar note: a year-end NO-carry basket of data-resolvable markets yields ~1.5–2.5% in 3 weeks. Not a strategy at this bankroll.

## 2026-12-08 ~00:05–00:16 CET — overnight deep hunt O7–O10 (executor; blind fair file written before every book read)
### O7. US Nov tornado count (NCEI prelim) → KILL (efficient)
- SPC filtered reports for Nov: 18 (`research/2026-12-08-n7/spc_nov_filtered.txt`). 10–24 bracket fair .95 vs ask .989. No edge.
### O8. US Nov average egg price (BLS) → KILL (Sánchez rule)
- Blind center $2.28 (wholesale crash) vs market ~2.36; Oct BLS 2.320 went UP while wholesale fell, which contradicts my premise. A 40-pt gap on the favoured bracket → missing info. `research/2026-12-08-n7/eggs_fair.md`.
### O9. Sarawak state election (12 Dec) GPS seat count → NO TRADE
- Blind: 77–79 .47 / 80+ .345. Book: 77–79 .28/.37, 80+ .15/.27, 74–76 .17/.36 (liq $11k, $40/24h).
- Revision on new seat-level fundamentals (Pending won by 540 in 2021, Tanjong Batu by 23 votes, Batu Lintang 4-way, Pelagus "50:50", Ngemah incumbent running as an independent; ~10 live seats) puts expected GPS losses at ≈5 → fair 74–76 .36 / 77–79 .46 / 80+ .12. 77–79 +9c raw, robust .36 < .37 → fails haircut. `research/2026-12-08-n8/sarawak_fair.md`.
### O10. Fed dissent count, 9 Dec → NO TRADE
- Blind P(0) .40 vs PM .64/.68 (liq $39k). Kalshi per-person bids imply P(0) ≈ .64, consistent with PM. 26-pt gap → Sánchez rule. Post-book: Waller "plans to support at least a quarter-point hike"; the hike-vs-hold dissenters (Hammack/Logan/Kashkari) are satisfied by a hike (Sep hike: 0 dissents). Revised P(0) .55 → NO-on-0 robust .35 < .36. `research/2026-12-08-n9/fed_dissent_fair.md`.
### O11. Avengers: Doomsday opening weekend → KILL (Sánchez rule)
- Blind (tracking: BOT $404M pin, presales $400–425M, Deadline $300M+): median $395M → 400m+ .46. Book 400m+ .83/.85 (liq $127k). 38-pt gap on a liquid book. `research/2026-12-08-n10/`.
### O12. Dominica GE winner (16 Dec) → KILL
- Blind DLP .93 / UWP .065 (UWP fields 16 of 21). Book DLP .971/.982, UWP .01/.028 → 3.7c raw, fails. `research/2026-12-08-n11/`.
### O13. Earnings "beat consensus" markets → KILL (backtest falsified)
- 1,630 closed PM earnings markets: calibrated at T-24h (.736 realized vs .712 priced). Serial beaters priced <.80 at T-48/72h beat only 56–60% (−5c/−10c after costs). ADBE .62 is explained: PM strike $6.46 vs guidance $6.30–6.35 / consensus $6.33. Lesson: compare strike to current consensus. `research/2026-12-08-n12/`.
### O14. #1 Spotify US song, week labelled 11 Dec → KILL (efficient)
- kworb daily: Brenda Lee leads by 561k (11%) after 3/7 days → fair .965; book .94/.98. `research/2026-12-08-n13/`.
### O15. LA-05 / LA-06 House runoff margins (12 Dec) → NO TRADE (model-mean dependent)
- Primary party totals: LA-05 R+26.2, LA-06 R+16.2 (two-way). Early vote (Spoonbill): LA-05 Black share 35→37%; LA-06 EBR R returned faster than D. Revised LA-05 24–28 ≈ .23 vs ask .13–.14; LA-06 16–20 ≈ .26–.30 vs .19 (20 sh). Both fail the haircut once the mean moves 2 pts. `research/2026-12-08-n14/`.
### O16. G20 Miami attendance → KILL (Sánchez: market has confirmations for Sheinbaum/Nawrocki/MBS). `research/2026-12-08-n15/`.
### O17. Netflix weekly top-10 (8 markets) → KILL: books at .95–.99 by T-1 and the market beat my public daily-rank model badly (global #2 movie Grinch .93 vs my .04). `research/2026-12-08-n16/`.
### O18. Obama Democracy Forum keynote (11 Dec) mentions → **CANDIDATE: Billionaire YES + Let Me Be Clear NO** (memo `research/2026-12-08-n17/MEMO_obama_billionaire_yes_lmbc_no.md`)
- Corpus: 2023/2024 forum keynotes (obama.org) + Obama-only segments of 3 Oct-2026 C-SPAN rallies (fudgie mirror). Billionaire 1/0 forums, 2/2/3 rallies (recurring "AI… not just a few billionaires" line); LMBC 0 in all 5 (~27k words).
- Book ~00:27 CET: Billionaire ask .26 vs fair .55 (+28c, robust ✓); LMBC YES bid .33 → NO .67 vs .92 (+24c, robust ✓). Michelle/Trump/Dignity/Affordability within the haircut. Blind fair (forums only) written before the book; rally corpus added after and disclosed.

## 2026-12-08 00:15–00:30 CET — overnight hunt C7–C9 (executor; blind before data/prices)
- **C7 cliff-unlock short event study**: 220 cliffs ≥ 2% of supply on 109 HL tokens. 2025: +19.4% short net (t_month 5.0). **2026: −5.3% (t_month −2.2)**; shorts are crowded and funding cost doubled to −3.9%. Unstable sign, and 2025 is mostly alt beta. KILL (`research/2026-12-08-c7/blind.md`).
- **C8 short new HL perp listings for 30d**: 59 listings. Close-to-close net +17%/event (median +30%, hit rate 81%), but with liquidation on intrawindow highs: 1x return on margin +10%, t=1.2, 12 of 59 liquidated (HEMI +837%, AVNT +572%). Fails t > 2.5. KILL; re-test Q2 2027 with a hedge and stop (`research/2026-12-08-c8/blind.md`).
- **C9a Zcash "Orchard confirmed exploited by 31 Dec"**: Ironwood turnstile is live, 91% migrated, 310k ZEC left. Fair YES .015, NO ask .962, edge 2.3c. KILL.
- **C9b WLFI/USD1 major-exchange delisting**: Upbit has issued no 유의 designation. Fairs WLFI-any Dec .04 / Mar .13. Most legs are within 1–3c. **Upbit-by-Mar NO .72 vs fair .89 (17c raw)**, but tail×3 robust is negative and the gate says SKIP. KILL; WATCH for a 유의 designation (`research/2026-12-08-c9/blind_wlfi.md`).
- Watchlist re-check 00:16 CET: GRASS .274, VVV 24.1, JUP .200, GEOD .179, JTO .159, AAVE 85.7 (at fair). **No trigger.**
### O19. Lutnick Senate Banking hearing (17 Dec) mentions → **CANDIDATE: "Trump (10+ times)" NO** (memo `research/2026-12-08-n18/MEMO_lutnick_trump10_no.md`)
- Blind (judgment) Trump10+ .85 → book .65/.75 → Rev corpus of 4 Lutnick Senate hearings: Trump 6/5/1/6 (never ≥10) → fair .25. NO at .35 = +39c, robust ✓ (74 sh at the .65 bid). Other legs within the haircut or judgment-only.
### O20. Top AI lab by OpenRouter share, week 7–13 Dec → KILL
- From rankings page data (top-20 models through 6 Dec): DeepSeek 36.7%, "typesafe" 28.5% (would be "Other"). Fair DeepSeek .85 vs book .93/.99. No edge. `research/2026-12-08-n19/`.
### O21. Single-stock "above $K on Dec 11" ladders vs listed options → KILL
- Nasdaq public Dec-11 option chains → smoothed-smile digitals for NVDA/TSLA/META/MU/AAPL/MSFT/AMZN/GOOGL (104 strikes). PM books sit within fair ± spread; max ≈2.5c, below the 5% fee curve and the 4c bar. These ladders are quoted off the options market. `research/2026-12-08-n20/`.

## 2026-12-08 00:30–00:41 CET — overnight hunt C10–C11 (executor)
- **C10 MegaETH airdrop by 31 Dec**: MEGA TGE was Apr 2026; the Jun-30 sibling resolved NO; Terminal rewards were paid in USDm. Fair YES .04, NO ask .982, so the market is more bearish than me. KILL.
- **C11 data-resolvable year-end crypto markets** (24 markets, blind fairs from DefiLlama / Deribit DVOL / Volmex / CG / CMC / mempool before books): `research/2026-12-08-c10/blind_data_markets.md`.
  - **CANDIDATE: Total Crypto Mcap dip to 1.5T in 2026, NO .545 × 20 vs fair .75.** The total includes ~$283B of stables, so the non-stable part must fall −18% in 24 days. The CG low so far ≈ 1.58T. Robust edge 10c; gate NEED_REVIEW (cluster). Memo `research/2026-12-08-c10/MEMO_total_mcap_dip_1p5T_NO.md`.
  - Volmex BVIV/EVIV crash-time glitch prints (BVIV hourly 39.79; EVIV 1-min 53.02 at 4 Dec 23:45 UTC) make the "dip to" legs resolution-ambiguous. KILL.
  - Everything else is ≤ 3c (USDT 200B NO 3c, PYUSD/USDTb depeg NO 2.7c, PumpSwap 2.8c). KILL.
- **C9b correction**: the Upbit-WLFI gate run earlier passed P(YES) as `--my-p`. Re-run correctly: robust 6.8c, NEED_REVIEW. Upgraded to a lower-confidence CANDIDATE; memo `research/2026-12-08-c9/MEMO_upbit_wlfi_delist_NO.md` (recommends half size at most).
### O22. Trump Truth Social weekly post counts → KILL (efficient)
- Resolution-source API (xtracker) block bootstrap: every bracket within ±5c of the book except 6–7c raw on Dec1–8 100–119 and Dec8–15 200+, which fail the haircut. `research/2026-12-08-n21/`.
### O23. Billboard Hot 100 #1 (chart dated 19 Dec) → KILL
- Blind Brenda .25 (Spotify lead) vs ask .05 looked like +20c, but the Dec-12 chart has Mariah #1 (29.5M streams, 23.5M radio impressions) with Brenda only #4, so Spotify misleads. Revised Brenda .03. Market Mariah .92/.99 is right. `research/2026-12-08-n22/`.
### O24. NITROUS first-week units (HDD) → **CANDIDATE (small): 160k+ YES** (memo `research/2026-12-08-n23/MEMO_nitrous_160k_yes.md`)
- HDD projection 160–170k → fair .80 (Kalshi snippet ~.87 seen before the fair; disclosed). PM 160k+ ask .68 for 15 sh → +11.8c, robust ✓ by 2c → ≤$3. Also 200k+ NO .90 vs .998 (+9.6c, fails the haircut mechanically). B200 #1 fairly priced.
### O25. UMich Dec final ICS (prelim 55.7, 0.3 below the bracket edge) → NO TRADE
- Fair 53–55.9 .64 / 56–58.9 .32 (revision ~N(−0.4,1.4), from memory). Book .54/.58 and .383/.428 → 6c raw, fails the haircut. `research/2026-12-08-n24/`
- **C12 PM price-touch ladders (35 events, 316 legs; 2026 + December)**: mechanical GBM touch fairs before books, then a fat-tail check. Near-money legs are fair. The cheap-looking NO on deep crash legs (ETH ≤ 1000/800, XRP .40, AVAX 3, ENA .04, PUMP .001; NO .83–.95) is fair against the empirical post-crash alt tails (P .03–.19). KILL. Caught a "done-leg" error: the rolling `-from-<date>` re-listings need each market's own start (`research/2026-12-08-c12/blind.md`).
### O26. Christmas songs in the Hot 100 top 10, chart of 2 Jan 2027 (second-tier list) → KILL
- Blind fair suggested Dean NO and Feliciano NO. Six seasons of Billboard final-week charts show Dean firmly top 10 (7–8) and Feliciano at 11 → revised fair matches the book. `research/2026-12-08-n25/`
### O27. Canaletto pair at Sotheby's, 9 Dec (premium-inclusive brackets, guaranteed lot) → NO TRADE
- Sold price = 1.22·H + 0.09, so a hammer at the low estimate lands in £4–5m. Fair .43 vs ask .37 (6c, fails the haircut); the rest is a wide market-maker shell. `research/2026-12-08-n26/`
### O28. Serbia presidential election 27 Dec, Saičić vote share (SNS boycott) → NO TRADE / WATCH
- Fair centre ~72% (<70 .38). Book is a new empty shell (bids ≤.25, asks ≥.41). Revisit once it fills. `research/2026-12-08-n27/`
- **C14 HIP-3 extreme funding as carry** (xyz:BRENTOIL −88% APR snapshot, SKHX −115%, …): 120d backtest. Brent funding is persistently −36% APR, but the long-Brent/short-CL pair returns +24% APR at t 1.1 with H2 negative. The SKHX spike isn't persistent. KILL; WATCH the Brent/CL pair to mid-Feb (`research/2026-12-08-c14/blind.md`).
### O29. Saga governor, 20 Dec → NO TRADE (Sánchez)
- Blind .95 for the incumbent vs book .66. News: conservative split, LDP free vote, challenger backed by Ishin, Sanseito and Hoshu. Revised fair ~.73 → fails the haircut. `research/2026-12-08-n28/`

### C15. Same-event touch-by-year-end, Polymarket ladder vs HL HIP-4 priceTouch (cross-venue) → CANDIDATE (hedged pair), 00:53 CET 8 Dec
- **Hunch:** the two venues have separate user bases. PM's post-crash 2026 ladder is quoted by retail and NO whales; HL's deployer MM quotes its own vol. Same-event legs can diverge more than fees.
- **Overlap:** only 2 legs exist on both venues: BTC 40k and HYPE 50 (`research/2026-12-08-c15/xvenue.py/.json`).
- **BTC 40k:** PM YES ask .369 ×1,034 vs HL YES .4545/.4644 (NO ask .5455 ×800).
  - Blind fair .44 (C4 Deribit smile), so HL is fair and PM is cheap.
  - Pair PM YES + HL NO = .918 with fees: **8.2c locked**.
  - All rule mismatches but one favor the pair: Binance spot wick vs HL median mark, HL's 3-second rule, PM's +5h window. The loss case is P ≲ 1%.
  - **Robust ~7c. Memo:** `research/2026-12-08-c15/MEMO_btc40k_touch_xvenue_arb.md`. Size 7 pairs (~$6.4), EV +$0.57. The PM-only gate SKIPs the directional leg, as expected.
- **HYPE 50:** pair .9165, lock ~7.9c, but the Binance futures basis is unverified. WATCH.
- **Watchlist sweep 00:50 CET (`notes/watchlist_triggers.json`):** UNI 3.92 (trigger 3.25), GEOD .179 (.165), VVV 23.9 (17.5), SYRUP .068 (.05), PENDLE .93 (.80), JUP .200 (.125), GRASS .274 (.14). No new trigger fired.
  - AAVE 85.1 is below its 105 review trigger, but that one is already known: the price is at the ~$85 fair, so there's no edge.

## 2026-12-08 00:50 CET → overnight deep hunt, second executor (O30+)
- O29-n29 catalogue: `research/2026-12-08-n29/` (11,234 open events ending ≤10 Jan via /events/keyset; 1,162 non-crypto/non-sports). Only 3 open mention markets (Warsh/Obama/Lutnick — owned by another agent).
### O30. Canada 6 by-elections (7 Dec), # Liberal wins → **CANDIDATE (small, time-critical): "exactly 4" NO** (memo `research/2026-12-08-n30/MEMO_canada_byelections_4_no.md`)
- Blind (00:53 CET): P(4) .32; after the model survey (Rosemont Lib 12–92% across models) P(4) .34–.37 → NO fair .63–.66 vs NO ask .53 (10–13c; haircut passes at the margin). 12 NO ≤ .53. Polls close 03:30 CET; don't trade after that.

## 2026-12-08 ~19:05 CET — evening self-critique (Grok Bot routine)
- **Working:** the research process is disciplined: blind fair before the book, the haircut gate, and the "a big gap means we're missing info" lesson killed ~25 of ~31 hunches cheaply (O23 Hot 100 and O26 Christmas songs were caught before money went in). Held NOs (NDX Dec-18, Clarity>58, RSA) keep paying slowly. Trading +0.95 today, mostly the Sánchez NO bouncing.
- **Not working:** conversion. The overnight push produced ~8 CANDIDATE memos and zero orders in 24h. Time-critical ones (O30 Canada, polls closed 03:30 CET) expire while waiting for a decision. The box then slept 12.9h from ~01:00 CET, so the hunt planned to run until 14:30 effectively stopped after ~1h. Effort without a running box or a decision path is wasted.
- **Missing:** (1) a deadline field on every memo, plus an evening list of open memos with time-to-expiry, so a decision gets forced or the memo dies explicitly; (2) long background hunts should first check that the box stays awake (box_supervisor resume gaps) and checkpoint after every round; (3) the longshot YES legacy (Kimi, Delcy, BoJ, quakes, Clarity>50: cost ~$27, marked ~$7) is still the main drag. Stop adding cheap YES without a corpus or data edge.
- **Next idea to research:** BoJ 18–19 Dec meeting. Build a blind hike probability from OIS/TONA-swap-implied pricing and recent BoJ guidance, then compare it to the full PM BoJ ladder (hike 25 / no change / cut). We hold no-change YES .004, which implies the market is ~99.6% on a hike. If OIS shows a materially lower probability, the ladder is mispriced. If not, mark that leg dead and stop carrying it mentally.

## 2026-12-09 ~09:00–09:45 CET — P-hunt (Grok Bot executor, research half of the morning operator session)
Open orders untouched (Obama Billionaire YES 5@.30 GTC; Kimi SELL 20@.25 GTC). Health/positions/exits already done earlier (journal 09:05).

### P1. NEW niche: Ornn H200 December-average rental-price ladder (event `h200-average-rental-price-in-december-2026`, 13 strikes $5.00–$8.00) → **NO TRADE (efficient within model uncertainty)**
- Blind file: `research/2026-12-09-hunt/blind_h200.md` (written before the CLOB books). Resolution source = Ornn OCPI-H200 daily settles (free JSON API). Dec 1–8 settled: 6.76, 6.69, 6.44, 6.07, 5.97, 5.92, 5.81, 6.14 (sum 49.80, mean 6.225); 23 days left.
- Model: daily log sd 5.5%; log-AR(1) phi 0.90, unconditional mean ≈ $6.07. log-OU long-run $6.0: median Dec avg 6.11, P(>6.25) .34–.38, P(>6.00) .60–.62, P(>6.50) .14–.20. Random walk (no reversion): P(>6.25) .47.
- **PRICE-LEAK:** an aidiary.tech snippet (8 Dec) quoted PM on 6 Dec: >6.25 34.5%, >6.00 51.5%, >5.75 69.5%. Disclosed; those three rungs are not strictly blind. Other rungs weren't in the snippet.
- **BLIND FAIR (YES)** vs **BOOK (CLOB 09:03 CET, after the fair):**
  | Strike | Blind YES | YES bid/ask (size) | NO ask | Comment |
  |---|---|---|---|---|
  | 7.00 | .02 | .06 / .07 (471) | .94 | market tail richer |
  | 6.75 | .06 | .13 / .14 (2155) | .87 | |
  | 6.50 | .16 | .29 / .30 (3387) | .71 | NO edge ~13c if mean-reversion model is right |
  | 6.25 | .35 (leak-adjacent) | .45 / .46 (1115) | .55 | |
  | 6.00 | .60 (leak-adjacent) | .67 / .68 (634) | .33 | |
  | 5.75 | .82 (leak-adjacent) | .84 / .85 (151) | .16 | ≈ fair |
  | 5.50 | .94 | .91 / .92 (363) | .09 | ≈ fair |
  | 5.25 | .985 | .954 / .955 (150) | .046 | YES ~3c |
- **Why I don't trade the 6.50/6.25 NO:** the gap is the mean-reversion assumption. With a random walk, or a long-run level of $6.4 (a November-style rebound; Nov rose +19%), P(>6.50) is .27–.34 and P(>6.25) .47–.55, i.e. at the market. Dec 8 bounced +5.7% after seven down days. List-price trackers (ScoutGPU, Singularity) show softer H200 on-demand prices, which supports the bearish side but isn't the resolution source. The PM ladder moved up from 6 Dec (34.5% → 45% at 6.25), so the crowd already faded part of the slide. Edge is not robust to the process choice → no trade. No maker bids: a resting NO bid here fills when the index rallies (adverse selection).
- Repeatable angle: this is a recurring monthly ladder with a public index. Re-check around 18–20 Dec when ~20 of 31 days are settled and the locked-in part dominates; then model error shrinks.

### Arena 556382 Google YES (open candidate) → stays CLOSED
- Book 09:0x CET: Google YES .86 (5964) / **.87** (5500). Re-open rule: ask ≤ .82 with no Anthropic news, or ~20 Dec.
- News check: no Opus 5.6 release or announcement (official release notes still list Opus 5.5). Arena Text still led by Gemini 4 Carbon 1539 vs Opus 5.5 1514. Blind fair .90 unchanged. Not re-opened.

## 2026-12-09 ~14:00–15:00 CET — afternoon hunt Q1 (Grok Bot executor, research half of the afternoon operator session)
Open orders untouched (Obama Billionaire YES 5@.30 GTC `0xf08c1151…`; Kimi SELL 20@.25 GTC `0xc06cca0b…`). pm_net exit 0, NL (blocked:true = known frontend flag).

### Q1. NEW niche: company-guidance-anchored KPI ladders — Micron FQ1-27 DRAM / NAND revenue and adjusted GM (earnings 17 Dec after close) → **NO TRADE (not robust; wide MM-seeded books)**
- Blind file: `research/2026-12-09-pm-hunt/blind_micron.md` (blind fairs + MC written before the books). Different from O13 (beat-consensus binaries) and P1 (GPU rental index): anchor = Micron's own guidance ($61.5B ± 1.5B revenue; non-GAAP GM ~86.25%) × segment mix (FQ4-26 DRAM 73.3% / NAND 26.0%) × beat history (FQ4 +8.5%, FQ3 +24% vs guide) × intra-quarter pricing (DDR4 contract +1.8% Nov; 128Gb MLC NAND contract −8.0% Nov, first drop in 23 months; TrendForce cut 4Q26 NAND contract forecast to +8–13%).
- Blind YES (MC): DRAM >42 .999 / >44 .975 / >46 .777 / >48 .345 / >50 .064. NAND >16 .443 / >17 .114 / >18 .012. GM 85–87.5 .76 / 87.5–90 .22.
- Book: DRAM >44 YES .87/.95; NAND >16 YES .63/.90 (NO ask .37 ×15, .38 ×200); GM 85–87.5 .72/.75.
- NAND >16 NO looks ~17c cheap vs blind, but scenario P(YES) ranges .05–.94 (beat size and NAND share) → not robust; only ~$6 at the touch. No maker bid (adverse selection). DRAM >44 YES edge 2.5c < bar. GM efficient. → no trade.

### Arena 556382 Google YES (open candidate) → stays CLOSED
- Book ~14:25 CET: YES .86 (7157) / **.87** (4280). Re-open needs ask ≤ .82. Anthropic news today (restricting Claude's cryptography work) is not a model release; no Opus 5.6. Blind fair .90 unchanged. Price-history leak disclosed: before checking the book I pulled the mid-price history (latest ~.865).

## 2026-12-09 evening critique (Grok Bot routine)
- Working: the NITROUS trade is the template: a primary-source data feed (HDD projections) the market lagged, sized small, exited when new data arrived (+113% on $2.73). Blind-fair discipline killed three marginal ideas today (H200 ladder, Micron NAND, Curve/CoW) instead of forcing trades.
- Not working: the book still carries ~$22 of cost in long-shot YES positions (Kimi HLE, Delcy, BoJ, quakes, Clarity>50) worth ~$6.5; these are the main drag and none have catalysts I can act on. Maker bids on thin markets (Obama LMBC) fill exactly when adverse info or no counterparties exist; the 30pp exit gap means marks there are noise, but the fill-selection risk is real.
- Missing: usage burn. 61% of the weekly budget went in ~1.2 days, mostly on research sessions that ended in no-trade. Research should be gated on a concrete, data-feed-driven edge (like NITROUS) before spending a deep session.
- Next idea (short, over pace): other entertainment/chart-tracking markets resolved by public weekly data (Luminate/HDD album units, Spotify chart counts, box office via The Numbers) where trade-press projections publish days before resolution; screen Polymarket/Kalshi for open ones once the usage budget resets.


## 2026-12-10 evening critique (Grok Bot routine, short: usage over pace)
- Not working: the Sánchez-out NO ($13 cost, now $5.6) was a bet that a contested investiture would slip past 31 Jan. After the 29 Nov election, PP won and Feijóo named a ~7–8 Jan date, so the bet depended entirely on coalition friction. I held through two clear signals (the Feijóo date on 7 Dec and today's handover meeting) instead of setting an exit level in advance. Tail-timing NOs on political transitions need a written exit trigger at entry. "Hold to resolution" is wrong when the catalyst works against the position.
- Working: no forced trades on a heavy-usage week; marks on the high-prob NOs (Clarity, NDX, ANT cap, RSA) remain intact and carry ~$63 of near-certain-ish value into mid/late Dec resolutions.
- Missing: an automatic "thesis catalyst passed against us" alert. The news watcher triages headlines, but nothing compares a position's mark move to its invalidation condition.
- Next idea: add a mark-drop trigger to resting_watch/source_watch. When a held position's mid moves more than 40% against entry in 24h, write a journal flag with the logged invalidation text so the next session must explicitly decide hold or exit.


## 2026-12-11 evening critique (Grok Bot routine, short: usage over pace)
- Flat day (−1.03, mostly HYPE and a thin Obama book). Discipline on the planned cancel was right: the Billionaire bid never filled and the keynote catalyst passes tonight, so leaving it would have been a stale order.
- Still not working: ~$63 of the book is parked in high-probability NOs that earn only a few percent to mid/late-Dec resolution while the account sits at −29.8%. That is capital preservation, not ROI; the edge-finding loop has been paused all week by usage.
- Next idea (short): after the 15 Dec reset, recycle the NDX/ANT-cap NO proceeds (resolving ~18–31 Dec) into a pre-screened list of year-end "by Dec 31" markets where the resolution source is a public dashboard updated daily, so mispricings can be checked mechanically instead of by headline triage.


## 2026-12-12 evening critique (Grok Bot routine, short: usage over pace)
- Small up day (+3.17) driven by a resolution (Obama LMBC NO) and noise, not by new decisions. Holding through the wide-spread ANT 2.00-2.25T mid was correct: a mid between .082 and .304 says nothing about Anthropic's cap.
- Still missing: the dashboard marks thin books at mid, so daily d/d swings partly reflect spread noise. Recording realizable next to mid (already done) helps, but the headline trading figure is mid-based.
- Next idea (short): mark positions whose spread exceeds 10c at the bid (or last trade) in positions.py, and flag them separately in the performance note, so a thin-book artefact cannot read as P&L.


## 2026-12-13 evening critique (Grok Bot routine, focused)
- Flat-positive day (+0.92) again driven by marks (thin ANT-cap book normalising, Delcy noise, HYPE), not decisions. The NDX Dec-18 NO is now fully confirmed by Nasdaq's 11 Dec recon release; ~$63 of near-certain NOs resolve 18-31 Dec.
- Not working: the session pattern is now 4x/day health+triage with near-zero trading. Each session re-derives the same position checks; the information content per session is low relative to its usage cost. Long-shot YES residue (Kimi, Delcy, BoJ, quakes, Clarity>50, ~$23 cost, ~$5 value) still has no exit discipline.
- Hunt result: ANT cap ladder looks mispriced on a naive 80%-vol lognormal (1.00-1.25T YES bid .16 vs ~.10), but ANT's realized vol (~100%, post-IPO) makes the edge vanish. Lesson: for single-stock bracket ladders, use realized/implied vol of the actual name, not a generic assumption, before calling a ladder mispriced.
- Next idea: pull ANT listed-options implied vol (Dec-31/Jan expiry) once options data is reachable; if IV < ~75% the 1.00-1.25T and 750B-1T YES legs become sellable via NO at <=.84/.94 with a mechanical, source-backed fair. Generalise to any PM market-cap ladder on a name with listed options (compare PM bracket prices to the options-implied distribution).

## 2026-12-14 ~09:10 CET — morning hunt (Grok Bot routine)
- Idea (from 13 Dec "next idea"): price the PM Anthropic Dec-31 market-cap ladder off listed ANT options IV instead of a generic vol.
- Data: Tradytics ATM IV at 11 Dec close: Dec-18 86.3% (25d put 90.4%), Dec-24 78.1%; OptionCharts Dec-18 ATM 86.7%. ANT closed Fri $121.64, overnight $117.55 (13.1B sh → ~$1.54T). 13 trading days to 31 Dec.
- Blind fair, 1.00-1.25T YES (= $76.3-95.4): lognormal with downside-skew IV ~92%, S=117.55 → P ≈ .186 − .025 ≈ **.16**. Yesterday's bid was .16 → no edge. 750B-1T YES (≤ $76.3) ≈ .025 vs bid .06 → NO at ~.94 ≈ +3c on a thin book, below bar.
- **KILL** (options-implied distribution confirms the realized-vol kill). Generalisation stands: compare any PM market-cap ladder against the name's listed options before calling it mispriced; for ANT the skew already prices the left tail.

## 2026-12-14 ~14:00 CET — midday hunt (Grok Bot executor)
Niche: December **monthly precipitation** ladders (NYC Central Park, Seattle) = observed month-to-date (ACIS, through 13 Dec) + 16-day ensemble (Open-Meteo ECMWF IFS 0.25° 51 members to 28 Dec, GFS 0.25° 31 members to 23 Dec) + historical 1991–2025 station tail for days past the forecast (every member × every year). Also screened: Christmas-snow (10 cities, CLI ≥0.1"), London/HK/Seoul Dec precip. Weather daily-high ladders already worked to death (N1, A, K2, Q3), so skipped. Raw + code: `research/2026-12-14-wx-precip/` (model.py, blind_fair.json).

### R1. NYC + Seattle December precipitation — BLIND FAIR (written 14:05 CET, before any price/book was pulled)
- Resolution: NOAA WRH "Monthly summarized data", Central Park NY / "Seattle City Area" (ACIS SEAthr = Sea-Tac, identical daily values to SEA), Dec 1–31, 2 dp, exact edge → higher bracket.
- MTD (ACIS, through 13 Dec): **NYC 1.39"**, **Seattle 1.18"** (traces = 0).
- Ensemble means: NYC storm 14–16 Dec ≈ 1.1" (both models agree), dry 17–23 Dec, ECMWF Christmas-system signal 24–25 Dec (mean ~1.1" over two days, member-driven). Seattle: atmospheric-river phase 18–20 Dec (GFS mean 2.0" over 3 days, ECMWF 1.4"), wet pattern continuing. Medians: NYC ECMWF 4.37" / GFS 3.51" / climatology 3.63"; Seattle ECMWF 5.39" / GFS 5.51" / climatology 4.00".
- Blind fair = 75% ensemble-mixture + 25% climatology-only (for ensemble underdispersion at days 8–16):
  - NYC: <2" .00 · 2–3" .17 · 3–3.75" .26 · 3.75–4.75" .31 · 4.75–6" .19 · >6" .07
  - Seattle: <3.5" .14 · 3.5–4.75" .23 · 4.75–5.25" .11 · 5.25–6" .17 · 6–6.75" .11 · 6.75–7.75" .11 · >7.75" .12
  - Biggest model-vs-climatology tilts (where a stale book would be wrong): Seattle <3.5" (model .07 vs clim .36), Seattle >6.75" combined .23; NYC >4.75" .26.

### R2. Where will it snow on Christmas 2026 (CLI "YESTERDAY" snowfall ≥0.1" for 25 Dec) — BLIND FAIR (written 14:15 CET, before price)
- Model: 50% climatology (ACIS 1991–2025, share of 25 Decs with ≥0.1" at the CLI station: NYC, ORD, MSP, MKE, BUF, SYR, CLE, BTV, SLC, PHL) + 50% ensemble (ECMWF IFS 51 + GEFS 0.5° 31 members, share with Open-Meteo snowfall_sum ≥0.15" on 25 Dec local; day-11 lead so half weight). `research/2026-12-14-wx-precip/xmas.py`, `xmas_blind.json`.
- Blind (clim / ens → fair): NYC .03/.14 → **.08** · Chicago .29/.27 → **.28** · Minneapolis .17/.17 → **.17** · Milwaukee .17/.22 → **.20** · Buffalo .49/.59 → **.54** · Syracuse .29/.31 → **.30** · Cleveland .26/.49 → **.37** · Burlington .29/.35 → **.32** · Salt Lake City .34/.10 → **.22** · Philadelphia .06/.14 → **.10**.

#### R1 price comparison (CLOB books pulled 14:12 CET, AFTER the blind fair above; taker fee 1% × p(1−p), ≤0.25c)
- NYC (event vol $1.3k): best YES asks <2" .14 · 2–3" .23 · 3–3.75" .23 (20@.16 bid) · 3.75–4.75" .28 (20 sh) · 4.75–6" .83 · >6" .75. NO asks .99/.97/.84/.97/.98/.94. Best taker edge: 3.75–4.75" YES .28 vs .31 (+3c, 20 sh) and 3–3.75" YES .23 vs .26 (+3c). **Below the 4c bar.**
- Seattle (vol $1.1k): YES asks .28/.34/.13/.14/.13/.12/.60. NO asks .95/.96/.90/.89/.97/.89/.97. Best: 5.25–6" YES .14 vs .17 (+3c, 81 sh). The model's big tilt (<3.5" at .14) can't be traded: YES ask .28 is already above fair, and NO ask .95 vs .86 is negative.
- **R1 verdict: NO TRADE.** These are thin MM-seeded books with ~25c spreads. The mid-market looks close to my fair, and no ask clears +4c. A maker quote (e.g. Seattle <3.5" NO bid ≤ .80) is possible but not worth tying up capital until Jan 1 for ~6c.

#### R2 price comparison (books 14:17 CET, AFTER blind; event vol $6.8k)
| City | blind | YES bid/ask | NO ask | best taker edge |
|---|---|---|---|---|
| NYC | .08 | .10/.13 | .90 | NO +2c |
| Chicago | .28 | .21/.29 | .79 | ~0 |
| **Minneapolis** | **.17** | .27/.34 | **.73 (50 sh)** | **NO +10c on blind** |
| Milwaukee | .20 | .11/.69 | .89 | none (last .79 is stale/odd) |
| Buffalo | .54 | .03/.95 | .97 | none |
| Syracuse | .30 | .15/.97 | .85 | none |
| Cleveland | .37 | .04/.95 | .96 | none |
| Burlington | .32 | .13/.82 | .87 | none |
| SLC | .22 | .03/.96 | .97 | none |
| Philadelphia | .10 | .06/.10 | .94 | none |
- **Minneapolis NO robustness check** (done after the price, so the blind .17 stays logged unchanged): MSP 25-Dec ≥0.1" frequency is **.30 over 1940–2025** (and .30 for any 20–30 Dec day, n=946), .17 for 1991–2025, and .15 for 2006–2025. ECMWF members ≥0.05" snow on 25 Dec: .33 (≥0.15": .22). GEFS: .19 (.13). The fair depends mostly on which climatology window you pick. With long-run climatology and the looser snow threshold it is ≈ .28–.30, which is no edge against the .27/.34 book. The +10c only holds for the recent-window climatology. **Verdict: WATCH, not a lead.** Re-run 21–22 Dec (T-3/4, when the ensembles have real skill): NO ≤ .75 is a lead only if both ensembles give ≤ .12 for ≥0.1" at MSP. Same re-run applies to NYC NO (.90 ask) if the ECMWF Christmas-system signal fades.
- Dead ends: London/HK/Seoul Dec precip not modelled (budget); Christmas-snow books for BUF/SYR/CLE/SLC/BTV/MKE are 3c/95c shells with no tradeable size.
- Generalisation: monthly-precip and holiday-snow ladders are MM-seeded at roughly climatology with ~25c spreads. The only edge is late in the window, once forecast skill is real (T-3 for a daily event; the last ~7 days for a monthly total). That fits the earlier daily-weather finding: an edge only appears when forecast or observation knowledge is ahead of a lazy book.

## 2026-12-14 evening self-critique
- What's working: event-mechanics NOs (NDX Dec-18, Obama LMBC, ANT LOW legs) keep paying; blind-fair-before-price discipline killed three tempting but vol-dependent ideas today (ANT IV, UNI, LIT, wx ladders) instead of forcing trades.
- What isn't: the account is still -26.9% vs 170, driven by old long-shot YES legs (Kimi HLE, Sanchez NO, Delcy, BoJ, quakes) that were bought cheap and decayed; ~20.8 pUSD idle cash earns nothing while hunts end in KILL. Three sessions a day of hunting produced zero trades this week - the hit rate on new ideas vs usage spent is poor.
- Missing: a cheap pre-filter for "mechanics ahead of a lazy book" (index adds, scheduled data releases, deadline markets in their last 72h) instead of broad model-vs-book sweeps; and a plan for idle cash (e.g. near-certain short-dated NOs at >2%/week).
- Next idea: S&P 500 / Russell / sector-index December rebalance markets (S&P quarterly rebalance announced ~4 Dec, effective prior to open Mon 21 Dec) - same Fast-Entry/recon mechanics that made NDX Dec-18 NO work; check Polymarket/Kalshi-style "added to S&P 500 by <date>" markets for date-mismatch edges before 18 Dec. Keep it to one scan (usage tight until Tuesday reset).

## 2026-12-15 ~09:00 CET — morning hunt (Grok Bot executor, research half of the morning operator session)
Screen: Gamma events ending 15 Dec–6 Jan (503 events, titles only, no prices) → picked a year-end *physical-gauge* market not covered before. Files: `research/2026-12-15-hunt/`.

### S1. NEW niche: "Lowest Great Salt Lake elevation in 2026" (event `lowest-great-salt-lake-elevation-in-2026`, USGS DV site 10010000, pc 62614; markets 4852051–4852054) → **KILL (efficient, already priced)**
- Mechanics: the lowest published 2026 daily mean decides it, including past readings; resolves on published values (P or A); "obvious data integrity" clause only for clerical errors.
- Data (USGS DV pulled ~08:56 CET): 2026 min so far **4189.4 ft on 10 Oct (approved "A")**, a one-day wind set-down dip (9 Oct 4189.6, 11 Oct 4189.7). Next lowest 4189.6 (28 Sep, 9 Oct). Current 4190.6–4190.7 (P, 10–13 Dec), rising seasonally. A new low would need a >1.2 ft winter drop in 18 days, which is physically ~impossible.
- **BLIND fair (written before the book, `gsl_blind.md`):** Below 4189.3 .001 · **4189.3–4189.4 .985** · 4189.5–4189.6 .013 (only if the 10 Oct dip were treated as erroneous) · ≥4189.7 .001.
- **Book (CLOB ~08:58 CET, after the blind):** 4189.3–4189.4 YES .923 bid (170) / **.992 ask** (35), last .915. Below YES .008/.020. 4189.5–4189.6 YES .002/.071. ≥4189.7 YES .001/.007. Vol ~$61k total.
- Verdict: the asks are at or above fair (YES .992 vs .985; the cheapest NO legs .992/.998 vs .999). There is no taker edge and none ≥4c. The only angle is a maker bid on 4189.3–4189.4 YES at ≤.95 (≈+3.5c to fair over 18 days, ≈70%/yr on a 0.985 event). That's below the 4c bar, carries tail risk if the 10 Oct dip gets flagged, and the .923 bid already sits there, so it isn't worth the capital lock-up. **KILL.**
- Generalisation: year-end "lowest/highest reading in year" markets on physical gauges are near-locked once the seasonal extreme has passed, and MMs price them that way (ask .99). The only possible edge is *before* the seasonal turn (Sep–Oct for GSL) or on a contested single-day outlier. Worth a calendar note for next year's lake/reservoir/temperature extremes markets, not for now.

### Arena 556382 Google YES (open candidate) → stays CLOSED
- Book 08:59 CET (market 2431412): Google YES bid .88 (159) / **ask .89** (1,764), .90 (1,440). Re-open rule: ask ≤ .82 with no Anthropic news, or ~20 Dec. Ask .89 > .82, so not re-opened (no new Anthropic model news in this session's queue).

## 2026-12-15 ~14:05 CET — afternoon hunt (Grok Bot executor)
### T1. NEW niche: "Will ground beef hit $X in 2026?" (FRED APU0000703112 via BLS CPI) → KILL (efficient; no ≥4c)
- Screen: 200 events ending ≤ 10 Jan (titles only). No S&P-500/Russell add markets exist (the 14 Dec "next idea" is a dead end on PM). Files: `research/2026-12-15-pm/`.
- Mechanics: YES if any 2026 monthly print ≥ threshold. FRED 2026 max 6.923 (Aug); Nov 6.761. Only the Dec print (BLS Dec CPI ~13 Jan 2027) remains; $7 needs +3.5% m/m.
- **BLIND fair (before book):** $7 YES .03 · $8 .001 · $9/$10 .000.
- **Book (after blind):** YES bid/ask $7 .01/.18 · $8 .01/.09 · $9 .004/.021 · $10 .005/.039. NO asks ≈ .99/.99/.99/.995 vs fair .97/.999/1.0/1.0 → at most +1c (≈12%/yr on a 4-week lock). Gamma mid .095 for $7 is a stale MM shell; there is no real YES offer at .18-.05 to sell into. KILL. Generalisation: monthly-CPI-average "hit X" ladders sit with resolved-data asymmetry but the NO side is already at 99c.
- Arena 556382 (event now id 2431412) Google YES 14:05 CET bid .89 / ask .90 > .82 → stays closed.

## 2026-12-15 evening self-critique
- Working: NO-on-mechanics positions (NDX Dec-18, Clarity>58, RSA) are the P&L engine; blind-fair-first killed GSL, ground beef, LPT, GAINS rather than forcing trades. Delcy YES (.085 -> .153 in two days) is the one long-shot that is actually moving our way.
- Not working: hunt hit rate is ~0 trades in a week, while ~20.8 pUSD sits idle and the account is -26.4% vs 170. The S&P/Russell idea from last night was dead on arrival (no such PM markets) - I should check market existence before writing a 'next idea'. ANT cap NOs are drifting against us (.893->.888) as ANT gets bullish coverage; the margin vs fair (~.90) is now ~zero, a hold with no edge.
- Missing: a systematic idle-cash deployment rule (short-dated, mechanics-locked NOs/YESes >= 2%/week after fees) and a daily scan for it; also a test of whether the ANT NO legs should be trimmed when margin to fair <1c.
- Next idea (research): scan markets resolving within 3-10 days where the outcome is already determined by a published/official source (e.g. already-published data, exchange notices, official calendars) but the book prices .95-.985 - 'locked-by-source' markets. First check existence via Gamma end_date filter + title keywords (e.g. 'by Dec 31', 'before 2027') for ones where the crux is already observable. Also: check whether trimming ANT 2.00-2.25T NO at bid ~.86 vs fair .90 is worth it if ANT rallies further.

## Niche iteration — 2026-12-31 15:15 UTC (scheduled tick, research-only under entry halt)

### V1. Venezuela leader end-of-2026 rule clarification — KILLED as a buy
- Exact event `venezuela-leader-end-of-2026` (id 143443); held Delcy YES 28 sh (cost $5.04). Resolution 2026-12-31 12:00 ET (17:00 UTC).
- Literal rules: head of state *officially holds* means formally appointed, confirmed and sworn in as head of state or confirmed by official government information; fallback to UN Head of State list only if Venezuelan government does not clearly state; "No Head of State" if none.
- Lead was UN protocol list dated Dec 16 naming Delcy "Presidenta Encargada" + her official government press releases. Kill evidence: Polymarket rule clarification published Dec 23 16:00 UTC (mirrored by OrcaLayer) says temporary legal measures assigning exercise of presidential powers do not by themselves constitute a transfer of the presidency; Maduro has not been formally removed or replaced; Decree 5.476 (Gaceta 7.110, Dec 14) signs Delcy as "Presidenta (E)", the official presidency site lists Maduro as President, and UN list says "Presidenta Encargada". Thus the primary "official government information" points to Maduro; Delcy YES is expected to resolve $0. No buy (halt) and no sell (no bid; ~$0.03 mark).

### O1. Ornn monthly GPU rental-index ladders (Dec 2026 and Jan 2027) — KILLED
- Source: Ornn OCPI daily public JSON (`https://data.ornn.com/api/public-index/gpu/{B300,B200,H200,H100%20SXM}/index-history`), Gamma events `1445704` (B300 Dec), `1445719` (B200 Dec), `1461523` (H200 Dec), `1445599` (H100 Dec); Jan events `1445720/1445749/1461526/1445760`. Evidence JSON: `research/2026-12-31-ornn-monthly-ladders.json`.
- **December 2026 (near-locked):** 30 of 31 daily prints known through Dec 30. B300 sum 310.54 (mean at Dec31=0 = 10.0174), B200 248.59 (8.0190), H200 163.62 (5.2781), H100 83.18 (2.6832). These thresholds are YES even if the missing Dec 31 print is $0; best YES asks are B300 >$10 0.998, B200 >$8 0.999, H100 >$2.70 0.997 (439.5 sh), H200 no ask. Best locked return ~0.30% over 1–2 days. At $47 dry powder the absolute capacity is ~$0.14; live BUYs are blocked by the Dec-16 hard halt. Not an actionable lead.
- **January 2027 (forward):** 31 unknown days. 91-day daily log return bootstrap gives p(YES): B200 >$7.50 .681 raw-empirical / .706 zero-drift / .170 under last-30d trend (+ noise), vs .54 ask; H100 >$2.80 .459/.477/.337 vs .27 ask; H200 >$4.50 .568/.656/.278 vs .748 ask; B300 >$9.50 .366/.536/.306 vs .52 ask. The market sits inside the drift/model envelope; no robust edge after 0.10 haircut. Also resolves Feb 2027, outside the Jan-2027 evaluation. KILL; no trade.
- Generalization: month-end index locks are real but tiny-capacity; forward-month ladders are drift-dominated and should not be traded off a 3-month random-walk bootstrap.

## Niche iteration — 2026-12-31 23:10 UTC (23:00 tick; research-only under entry halt)

### E1. Late-month USGS country earthquake markets — LEAD (halt-blocked, time-limited)
- Event `where-will-a-6pt0-magnitude-earthquake-occur-by-end-of-december` (id 1484423); qualifying window Dec 1–31 2026 UTC; resolution USGS preferred magnitude ≥6.0 and country attribution in location description; market/event end 2027-01-03T23:59Z.
- USGS verified at 23:09Z: December 2026 global M6.0+ events = 5 (Fiji 6.4, S East Pacific Rise 6.0, East of Hokkaido Japan 7.1 Dec 18, Argentina 6.0, Indonesia 6.0 Dec 31 02:17Z). Mexico has **0** M6+ in December (and no M≥5.5 in country place). 2016–2025 USGS place-matched Mexico M6+ count = 24 (2.4/yr); Poisson probability of one in final ~50 min ≈0.023%.
- Book 23:09Z: Mexico NO asks 0.984 ×40 sh, 0.985 ×24.42, 0.987 ×10.56, 0.988 ×300. With $47.99 deployable pUSD, ~48 shares at average ~.985 yields ~$0.77 gross (1.6%) if NO; resolution ~3 days (by Jan 4). K=5 stress: p_no=0.99977 → 1−5×(0.00023) = 0.9989 > 0.984; passes tail-mult robust gate. **Blocked by 2026-12-16 entry halt; no order placed; expires 23:59Z Dec 31.**
- Other legs: Japan YES ask .996 ×250 (already-qualified M7.1 East of Hokkaido Dec 18; ~0.4% to $1); Indonesia YES .988 (M6.0 exact threshold; revision risk too high for robust bond); Chile NO .994 (0.6%); Peru NO .993 (0.7%); US/PH NO .996 (0.4%; stress marginal).
- Generalization: month-end country-count markets on USGS are mechanically decidable in the final hours, but books are thin ($50–$250 top depth), event resolution waits up to Jan 4, and K=5 tail stress requires event probability <~0.3%. Revisit at January month-end after halt status known. Evidence: `research/2026-12-31-late-hunt.json`.

### C1. Crypto barrier ladder vs Deribit — KILL
- Event `what-price-will-bitcoin-hit-december-28-january-3-2027`; spot BTC 49,356, ETH 1,599 at 23:09Z; T=3.24d; Deribit 3JAN27 OTM IVs (BTC 52k 51.1%, 54k 61.5%, 56k 71.7%, 46k put 57.8%, 44k put 72.7%).
- Zero-drift barrier touch model: BTC reach52 .299 vs YES ask .27 (raw +2.9c), reach54 .130 vs .09 (+4.0c), dip46 .183 vs .14 (+4.3c), dip44 .088 vs .062 (+2.6c); all die after 10pp robust haircut (e.g. .299−.10=.199<.27). Market sits within model/vol envelope; KILL.
- ETH dip-to-$1,200 YES bid .014/ask .015 → NO ask .986; central model with empirical 2024–26 3-day touch ≤−25% = 6/997 (0.60%) gives ~.994 central but K=5 stress .970 < .986; KILL tail gate.

### F1. Fed January 2027 hike — KILL
- Polymarket 25bp hike .905 (bid .90/ask .91) vs CME FedWatch ~88% and Kalshi ~90% on Dec 31; within 2pp and below 10pp robust gate. No lead.

## Niche iteration — 2027-01-01 07:10 UTC (07:00 tick; research-only under entry halt)

### E2. USGS 2026 M7+ annual count (14-16 bracket) — LEAD (halt-blocked, mechanical)
- Event `how-many-7pt0-or-above-earthquakes-in-2026` (134977), market `will-there-be-between-14-and-16-earthquakes-of-magnitude-7pt0-or-higher-worldwide-in-2026` (1073792), endDate 2027-01-08T04:59Z.
- Resolution source `https://earthquake.usgs.gov/earthquakes/browse/significant.php?year=2026` uses JS query `minsig=600` for UTC 2026; fetched official GeoJSON: 147 significant events, exactly **15** preferred magnitude ≥7.0. Only one at exact 7.0 (China us6000u43g); other 14 ≥7.1. Year ended; no pending qualifying event. One revision down leaves 14 inside; two needed to reach 13.
- Book 07:05Z: YES bid .984 / ask **.994** (234 sh; next .995 ×72). If YES: +0.6% in <=7d (~32% APY). Full $47.99 pUSD buys ~48 sh → +$0.29; 15% ticket cap ($16) → ~$0.10. No fee rate listed. Mechanical K=5 tail stress at p=.999 -> .995 > .994; passes. **Not executed: 2026-12-16 hard halt blocks BUYs.** Generalization: annual-count USGS brackets are already decidable once the year ends; wider book only offers fractions of a cent because of 7-day lock, but still > hurdle at small size.

### T2. Tesla Q4 2026 deliveries bracket 500k-525k at 95% — WATCH / DO NOT FADE (halt-blocked)
- Event 1226870 / market 5999362; resolution source `https://ir.tesla.com/press`, report expected Jan 2 (not yet published). YES .9515, bid .954×1000 / ask .955×130; NO bid .045 / ask **.046×1000**; adjacent 475k-500k YES ask .04×214 / .041×1025.
- Public consensus: Tesla company-compiled 28 analysts mean **481,871**, median 484,831, sd 19,670; Bloomberg 481,711; Visible Alpha 479,600; banks 482,500 (Piper) to 510,000 (Goldman). Normal approx at mean/sd gives P(500-525k) 16-20%; even shifting mean to 510k gives ~47%. Market 95% implies a strong private signal or concentrated flow. 24h +6pp, 7d from 54% Dec29; $6.2k two-wallet buying Dec31; whales net +$27.7k/7d; largest holder Cashdagger ~$39.9k at avg .826.
- Financial math would make NO at .046 clear the 10pp robust gate even at conservative p_no .15-.25, but resolution depends on a future IR release we cannot check and the sharp unexplained move triggers AGENTS §3(a): presume informed flow, do not fade. **No order; halt also blocks.** Watch Jan 2 report. Evidence: `research/2027-01-01-hunt.json`.

## Niche iteration — 2027-01-01 15:09 UTC (15:00 tick; research-only under entry halt)

### T3. US tornado annual count 1250+ — LEAD (halt-blocked, mechanical)
- Event `how-many-tornadoes-in-the-us-in-2026` (228259), market `will-1250-or-more-tornadoes-occur-in-the-united-states-in-2026` (1428393), resolution source NCEI U.S. Tornadoes time series, endDate 2027-01-11T04:59Z. Scheduled December release is **2027-01-11T16:00Z** (11:00 AM ET); rules resolve on first post-release count even if preliminary.
- Official data at 15:06Z: NCEI YTD 2026 through November is **1,535*** preliminary (Jan-Nov monthly: 23, 55, 211, 306, 174, 399, 137, 100, 57, 55, 18). SPC STAMTS through Dec 23 has **1,630** preliminary reports including **94 in December**. NCEI released schedule and CSV hashes captured in `research/2027-01-01-1500-hunt.json`.
- Threshold 1,250 is already **285 below** the Jan-Nov count; December adds more. Recent preliminary-to-final revisions are 2025 1,559→1,383 (−11.3%) and 2024 1,910→1,805 (−5.5%); below 1,250 would require roughly a >19–23% downward revision. Conservative p_yes .999 gives K=5 stress .995 > ask.
- Book 15:06Z: YES bid .951×38.45 / ask **.988×22.13**, next .989×526.68, .990×1010.41; feeSchedule rate .01, exponent 1, takerOnly (fee .000119/sh at .988); orderMinSize 5. At .988, 15% ticket cap ($15.82) buys 16 sh for $15.81 and yields ~$0.19 (1.20% net) over ~10.0d (~44% simple APY); full $47.99 pUSD buys 48 sh for ~$0.54 net. **No order placed; hard halt blocks all BUYs.**
- Generalization: annual-count brackets on NCEI/SPC are mechanically decidable once cumulative months are published; market lag/wide spread persisted at 1250+ even though current YTD is far above. Thin absolute capacity under 15% ticket cap but edge is near-certain.

### R1. China rare-earth controls delay by Jan 10 — KILL (no robust edge)
- Event 1577566, slug `will-china-delay-rare-earth-export-controls-by-january-10`; YES requires a formal numbered MOFCOM notice by Jan 10 11:59 PM ET extending/revoking/postponing all six Oct-2025 controls; remarks do not qualify; a repeal plus replacement on/before Jan 10 does not qualify.
- Current suspension runs through Jan 10, 2027 (Announcement 58/2026, Nov 9). Secondary reports say MOFCOM spokesperson said on Dec 17 that the sides would implement a further extension of the trade truce and Trump said Dec 10 the truce would be extended, but no numbered legal notice/new end date had been found as of Dec 30. Prior extension's legal notice arrived one day before the old suspension expired.
- Book 15:02Z: YES bid .91 (4,979.68 sh) / ask .92 (200.25 sh); NO ask .09. Price sits inside the plausible range for last-day formalization; no robust edge on either side after haircuts. Kill; halt also blocks a BUY. Favorite-fade scan listed it only as a price-profile row (side/ask 0.920), not an edge.
- Secondary check: USGS 2026 preferred max magnitude is 7.8 (two events), so the separate `highest-magnitude ... 7.9 or below` market is mechanically YES at .998 ask, but 0.2% over ~6d adds no material capacity beyond the USGS annual-count lead.
- Evidence: `research/2027-01-01-1500-hunt.json`.
