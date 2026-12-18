# polyclaude quant research log (living document)

Started 16 Dec 2026, the day of the hard cut. Routines read this file twice a day. Keep the top sections current and short; dated round notes go at the bottom.

## Status in one screen

- **Mode:** research and paper only. The discretionary LLM-trading phase ended on 16 Dec 2026. New Polymarket BUYs are blocked by the `halt` key in `notes/entry_review_gate.json` (enforced in `scripts/entry_review_gate.py`, called by `clob_v2.post_order` on every BUY). Open positions are managed to exit only: sells, resting exit orders, cancels and redemptions.
- **What a routine should do with this file:** check the paper loggers are alive (see "Running processes"), run the summary scripts, and append any resolved results below. Do not open positions. Do not tune a pre-registered spec after seeing its forward results.
- **Lifting the halt** for a mechanical strategy needs (1) that strategy meeting its paper criteria below and (2) Philipp's explicit go.

## Verdicts so far (with the number that killed or kept each idea)

| Idea | Verdict | Decisive number | Source |
|---|---|---|---|
| Any public-price-only model (vol surfaces, Greeks, regression, small nets on PM prices) | Dead by construction | Max log-growth = I(Y;G|p) + E[KL(r(p)‖p)]. Measured miscalibration ≈ 0.5 millinats/bet vs costs 6–17 millinats/bet | 2026-12-16-bound §1.3–1.4 |
| Daily crypto "above X" / range markets vs DVOL / RV pricers | Dead | PM beats every pricer on log-loss; apparent gaps were stale snapshots, real fills ~15c worse | 2026-12-15-algo/quant WS1 |
| Liquidity-reward market making | Dead | −$1.23/day/market after adverse selection; rebates need $200k 30-day maker volume | quant WS3, bound §1.2 |
| Hyperliquid funding carry | Dead | below the Aave hurdle | quant WS4 |
| Cross-strike consistency / negRisk sum arb | Dead | 6 events ever < 0.995, all long-dated ≈ 1%/yr | deep negRisk |
| Copy trading (top-PnL, FDR-significant wallets, consensus) | Dead | m(5 s) 0.25c > a − s/2 0.09c; every rule negative both folds, −$70–240/month at our size | copytrade REPORT, bound §1.1 |
| BTC 5m/15m candle spot-lag | Dead at our latency | 59 resolved opps −9.5c/sh; the 35 still open after 0.5 s −11.7c/sh (hit 2.9% vs ask 0.141) | deep B, xvenue/candle_summary.out |
| Pinnacle no-vig vs PM sports | Dead pre-game | best edge after fee +1.13c vs 4–6c needed; 0 of 2,042 snapshots ≥ 2c | deep C (Pinnacle key no longer used) |
| Weather brackets (any) | Dead | earlier "edge" was a final-volume look-ahead; all-bracket retest flips sign with fill proxy | bound §2.1, deep audit 1 |
| Deadline / hazard "by date X" YES | Dead | +19c collapsed to +1.7–3.7c (t<1) with a pre-decision fill proxy | deep audit 2 |
| Near-certain harvesting after deadline | Dead | −1.3%/trade (hit 92.6% vs 93.6% implied) | sniping |
| ECB/BoE, speech "mention" markets, Netflix Top-10, crypto above-X-at-T sniping | Dead | swept in ~2 s or fully priced before the release | sniping |
| **Balanced touch strangle (v1 rule)** | **Not replicated; expected to fail its bar** | Complete universe (4,768 crypto markets, no volume filter): +3.6%/cluster CI90 [-5.3, +12.1], 60 clusters; best of 40 variants FWER p 0.58; 2024-25 pre-sample -16.3%; equities -0.3%. The old +30.6% came from a final-volume >= $5k universe plus future-dependent event weights | round2/REPORT.md |
| **Quake sniping (weekly M6.5+/M5.5+ count brackets)** | **Kill as a money strategy (capacity); logger stays log-only** | Hindsight M6.5 USGS-triggered (decision = first publication + 30 s, median 10.3 min after origin), real NO-buy print fill + 1c + fee: +22.2c/share [CI90 +8.5, +35] over 26 quakes (week-cluster CI [+10, +37]) but raw p(<=+4c) 0.017 -> Bonferroni over 54 variants 0.92, at <= $19/bet capped by print size = ~$143/yr gross, ~$36/yr at 25% uptime vs $96/yr server. M5.5 not significant | quake/snipe_output.txt |
| Directional touch-ladder NO | Regime-dependent | pre-sample Aug 2024–May 2025 pooled −2.8%/$, BTC −15.6% | deep A |
| Touch ladder + perp delta hedge | Dead | hedge pays back the reversion: 2025 +1.2% [−2.5,+4.8], pre-sample −1.0% | deep A' |
| **Odd-lot tender offers (US self-tenders, 99 sh)** | **Survives on edge; capacity-capped; paper logger** | ex-ANEB +5.0%/event CI90 [+2.9,+7.4] (30 events 2008-26, incl. ANEB +12.2%), ~1.5 qualifying/yr, $29-67/event at 99 sh -> ~$1-5/yr at $129, ceiling ~$300-500/yr per owner; 22/33 offers withhold 30% of gross proceeds from non-US holders | 2026-12-17-niche §3 |
| **HIP-3 equity perp short + stock long at IBKR (carry)** | **Weak survivor, not pursued** | top-5 by prior-month funding: +3.9%/yr over 4% cash CI90 [+1.6,+6.4], 11 months, single bull regime; ~$2.5/yr at 50% of $129 | 2026-12-17-niche §4 |
| HIP-3 cross-deployer funding spread | Dead | 10 of 12 variants negative net; best +0.75%/wk CI90 [-0.04,+1.53] (one pre-IPO pair); para spreads 20-35 bp eat the funding | 2026-12-17-niche §2 #3 |
| SKHX vs SKHY (KRX vs ADR perp) carry; Asian HIP-3 carry | Dead | carry +0.35%/wk vs ratio noise sd 3.9%/wk; Asian funding spikes decayed (SKHX +6% APR last 90 d), hedge needs KRX/TSE | 2026-12-17-niche §2 #4-5 |
| HIP-3 weekend gap | Dead | beta +0.02 (t 0.2), 25 weekends; best of 16 variants CI includes 0 | 2026-12-17-niche §2 #6 |
| Short new HL listings | Dead | 30d mean -8.9% CI90 [-25,+7] (median +16%, fat right tail) | 2026-12-17-niche §2 #7 |
| Reverse-split round-up; US CEF/ETF discounts; Betfair; Kalshi | Not available to NL retail | IBKR no round-up, Alpaca fractions; PRIIPs; Betfair left NL 2021; Ksa: prediction markets illegal gambling | 2026-12-17-niche §1 |

## Candidates

1. **Balanced touch strangle** (NO on an untouched up strike + NO on an untouched down strike, same coin, same week, YES 0.50–0.70). **Downgraded 16 Dec (round 2).** The earlier in-sample +30.6% [+20.5, +40.3] is withdrawn: it was computed on markets with final volume ≥ $5k with per-market, future-weighted aggregation. On the complete universe the frozen v1 rule earns +3.6% [−5.3, +12.1] (60 clusters, 5 at −100%); weekly −0.2%, monthly +6.9% (13 clusters); 2024-25 pre-sample −16.3%; no variant survives correction; double-touch weeks are not predictable ex ante (so no v3). The forward paper test keeps running unchanged as the only clean test (P(pass at 12 clusters) ≈ 20% if the truth is +3.6%). Spec v1 stays frozen (`touch_strangle/SPEC.md`, hash in `SPEC.sha256`).
2. **Touch-ladder NO, path-model selector** (NO where an empirical Binance path model puts touch >= 10 pts below the mid after cost). In-sample with decision at the print time: gate 0.10, 379 legs / 63 weeks, +21.3%/$ week-mean CI90 [+7.9, +35.4]; per-leg 2025 +20%, 2026 +22%. Red flags: model log-loss worse than market (0.6661 vs 0.6583), fresh-print subset ~0 at looser gates. Status: pre-registered spec v2 (touch_strangle/SPEC_v2_pathmodel.md, hash b793af3c...), scored offline on the v1 candidate log; no extra daemon.
3. **Quake brackets** (weekly M6.5+ count markets). **Round 3 (16 Dec): killed as a money strategy** (see round note); logger kept log-only at no cost. Log-only latency/book logger: research/2026-12-16-quant/quake/quake_watch.py (scripts/quake_watch.py).
4. **SCOTUS opinions** (first informed fills 70–110 s after 10:00 ET; no dominant bot). A few $ per ruling; needs a server.
5. **Macro releases** (CPI/jobs/PCE at 08:30 ET). Window ~0–5 s, top wallet takes ~78%. ≤$5–20/month if we win fills; needs a NL server.
6. **Odd-lot tenders** (17 Dec, niche round). Paper only: research/2026-12-17-niche/oddlot_paper (SPEC.md sha256 c1988258...). Pass bar: >= 6 forward qualifying events, mean >= +2%/event, CI90 lower > 0, <= 1 event below -10%, plus written broker answers on NL retail odd-lot elections and US withholding on tender proceeds. Not worth an IBKR account below ~$10k account size.

## Paper criteria before any live money (all must hold)

Common to every strategy: forward paper results only (never in-sample); fills computed by walking the real ask depth recorded at decision time with the 2026 fee formula; the spec unchanged since registration (hash matches); no open data faults; then a first live tranche ≤ 5% of the account (stage 1, to validate fills) with its kill switch, and Philipp's explicit go. Scaling after that follows the scale-up rule below.

| Strategy | Minimum forward evidence | Pass bar |
|---|---|---|
| Touch strangle | ≥ 12 week-clusters with a paper basket | mean ≥ +10%/$ per cluster, week-bootstrap CI90 lower bound > 0, realised touch rate ≤ 0.95 × mean entry YES, ≤ 1 week at −100% |
| Quake brackets | ≥ 8 qualifying quakes with a logged would-be fill | measured source→decision latency recorded per quake; mean net ≥ +4c/share after fee and a 1c haircut; no magnitude-revision loss unaccounted |
| SCOTUS | ≥ 3 rulings timed live from an NL host | our decision time < first informed fill in ≥ 2 of 3; net ≥ +4c/share |
| Macro | ≥ 3 releases polled live from an NL host | source visible ≤ 1 s after 08:30:00 ET and a would-be fill price better than the 5 s print by ≥ 4c |

Round-2 note on the touch bar: with the historical cluster distribution a 12-cluster pass happens by chance 11% of the time at a true mean of 0 (9% at 26 clusters, 1% at 52), so treat 12 clusters as the earliest *look*, and ask for the 26-cluster confirmation (stage N2) before scaling. The bar itself (frozen with the spec) is unchanged.

## Scale-up rule (16 Dec addition from Philipp: a winner is not capped at 5%)

The 5% figure applies only to the **first live tranche**, whose job is to validate real fills. A strategy that keeps passing scales up by formula, and a strategy's allocation may reach **50% or more of the account**. The standing limit of **≤ 15% of the account per single bet** never changes, so a large allocation is spread across several bets (more legs, more underlyings, more events, or staggered entries).

Allocation stages (period = the strategy's natural cluster: a week for touch, an event for sniping):

| Stage | Entry condition | Allocation per period |
|---|---|---|
| 0 Paper | spec frozen and hashed | 0 (log only) |
| 1 Validation | paper pass bar met **and** Philipp's go | ≤ 5% of the account |
| 2 Scale | ≥ N1 live periods with mean live fill within 1c/share of the paper fill model, no execution faults, live return CI not significantly below paper (one-sided p > 0.1) | ¼ × Kelly on the shrunk distribution, capped at 25% |
| 3 Full | ≥ N2 forward periods (paper + live) with CI90 lower bound > 0, and no kill switch | ½ × Kelly on the shrunk distribution, capped at 50%; above 50% only with Philipp's explicit go |

**Kelly on the shrunk distribution.** Take every forward per-period return R_i (paper and live, never in-sample). Shrink the edge for uncertainty by shifting all R_i down by (mean − lower bound of the period-bootstrap CI80), so the mean becomes its pessimistic estimate and the tail shape is kept, including −100% weeks. f* = argmax_f mean(ln(1 + f·R_i,shrunk)). If the shrunk mean is ≤ 0, f* = 0 and the strategy drops back to stage 1. Recompute after every period.

**Speed limits.** The allocation at most doubles per 4 periods. Halve it after a drawdown of 25% of the strategy's peak capital. The kill switches in each spec override everything. With several strategies live at once, the sum of allocations is capped at 100% of the account, and strategies sharing an underlying (e.g. touch strangle and a crypto sniping rule) count against one combined cap equal to the larger of their own caps.

**Per-candidate parameters.**

| Candidate | Period | N1 (to stage 2) | N2 (to stage 3) | How a big allocation is split under the 15%/bet limit |
|---|---|---|---|---|
| Touch strangle | week-cluster | 4 | 26 | each leg is one bet ≤ 15%; spread over BTC/ETH/SOL/XRP weekly and monthly pairs plus equity ladders; a single pair basket stays ≤ 30% (two legs) and a single underlying-week ≤ 30% |
| Quake brackets | qualifying quake | 5 | 20 | each bracket order is one bet ≤ 15%; one quake per event, so the stage cap per quake is 15% and the allocation is reached across concurrent weekly/monthly count markets |
| SCOTUS | ruling | 3 | 12 | ≤ 15% per ruling market; split across related markets of the same ruling only if their outcomes are distinct bets |
| Macro releases | release | 3 | 12 | ≤ 15% per market; split across the release's markets (headline, core, brackets) |

Capacity check at each step-up: the planned bet must fill within the edge bar when walking the recorded book (taker); if depth binds, the allocation stays where it is regardless of Kelly.

## Agenda (priority order)

1. ~~Quake sniping~~ done 16 Dec afternoon (killed, see round 3). Old text: the touch strangle needs nothing more offline; v1 runs to its 12/26-cluster looks. Work: EMSC / GFZ / USGS feed latency and magnitude-revision rates from `quake_watch.py` logs, and the would-be fill review. Success = a measured source→decision latency per quake and a net ≥ +4c/share estimate with a CI, or a kill.
2. ~~Strangle housekeeping~~ done 16 Dec afternoon (`touch_strangle/candidates_dedup.py`; summarize prints the dedup count). Old text: `candidates.jsonl` has duplicate rows for the 00:00Z slot (scan re-run after a suspend); the v2 offline scorer must keep the first row per (slot, market_id). Check at the first v1 pair/settlement that live and backfill series are scored separately.
3. ~~Structural niche scan~~ done 17 Dec (research/2026-12-17-niche/REPORT.md): two capacity/carry-bound survivors, nothing worth money at $129.
3b. **NEXT:** run oddlot_paper/logger.py 10 in each research routine; revisit HIP-3 carry only if an IBKR account exists; small-deal merger arb needs delisted price data (paid or an Alpaca data key) before it can be tested. LEGAL: Ksa order vs Polymarket plus Wok art. 1(1)(c)/36a (offence for the user too) flagged to Philipp.
4. SCOTUS and macro timing: only worth more effort if Philipp approves an NL server (not justified by the strangle; see round 2).
5. Housekeeping: `_data_api.py` (`market=` → `condition=`), old gitleaks history hits, duplicate Pendle section.

## Running processes (log-only, no orders)

- Quake logger scripts/quake_watch.py (EMSC/GFZ/USGS sightings + Polymarket quake books through the [redacted]; log-only). The old quake_paper.py and paper_scanner.py are retired (they called Polymarket directly).
- **Touch-strangle paper trader** `scripts/paper_strangle.py start` (wrapper for `research/2026-12-16-quant/touch_strangle/paper_strangle.py`). Revived every 10 min and right after a box resume by `scripts/daemon_keepalive.sh` (run by box_supervisor; boot_ensure restarts the supervisor). Scans every 3h UTC slot from 16 Dec 00:00 UTC; idempotent (each slot once, keyed in `log/slots.jsonl`); slots missed by >90 min are backfilled from trade prints strictly before the slot (separate series). Raw log in `touch_strangle/log/` (gitignored). Summary: `.venv/bin/python research/2026-12-16-quant/touch_strangle/summarize.py`. Stop: `scripts/daemonctl.sh stop paper_strangle.py`. Spec v1 hash 92980103b2ee… (SPEC.sha256); the trader refuses to run if SPEC.md changes. Box asleep ~75% of the time (since 3 Nov) ⇒ expected ~56% live / ~44% backfill slots; backfill sees only ~11% of markets (those with a print in the prior 3h).

- Odd-lot tender paper logger: /workspace/quant-venv/bin/python research/2026-12-17-niche/oddlot_paper/logger.py 10 (log-only, idempotent, EDGAR + yfinance, no Polymarket traffic; run from the research routine, no daemon). Log in oddlot_paper/log/ (gitignored).

## Round notes

### 16 Dec 2026, 01:15 CET: stale-print audit of the path-model selector
- Re-ran the empirical path model with spot, RV, tau and the model all evaluated at the moment of each trade print (results/empirical_fair.out, AUDIT section). The edge shrinks but survives in aggregate: gate 0.06 +16.0%/$ week-mean CI90 [+5.9, +26.6] (was +21.3%); gate 0.10 +21.3% [+7.9, +35.4] (was +39.6%). About half of the earlier number was stale-print gap.
- Fresh prints only (age <= 15 min): gate 0.03 per-leg 2025 -3%, 2026 +7%; gate 0.06 -3% / -2%, week-mean CI90 [-5.6, +25.3]. Only gate 0.10 stays positive on fresh prints (132 legs, +27% [+9, +46]). Read: most of the edge is touch being overpriced on average in a 71-week sample, not a better model (model log-loss 0.6661 > market 0.6583).
- Decision: no money. Registered v2 (path-model selector, gate 0.10) as an offline score on the v1 live candidate log; the v1 logger now logs candidates for every slot even after its event already has a pair (pair rule unchanged, spec v1 hash unchanged).
- Paper status at 01:15 CET: v1 daemon alive, first slot (00:00 UTC) scanning; 0 pairs, 0 settled. First forward verdict needs >= 12 week-clusters (about mid-March 2027).


### 16 Dec 2026, 09:20 CET: round 2, touch strangle on the complete universe (research/2026-12-16-quant/round2/REPORT.md)
- **Result: the strangle's in-sample edge was an artifact.** Frozen v1 rule on all 4,768 crypto ladder markets (339 events, no volume filter, last print before the slot + 1c, 2026 fee): +3.6%/week-cluster, CI90 [−5.3, +12.1], 60 clusters, 135 pairs, 5 clusters at −100%. Old +30.6% = final-volume ≥ $5k universe (final volume predicts the outcome: up-leg touch rate 0.62/0.45/0.32 by low/mid/high tercile) + per-market aggregation whose event weights depend on how many strikes ever enter the band (future path). Emulating that construction on the complete universe gives +31–34%; every causal construction gives −3% to +7%.
- (a) Path model: pair legs priced 0.585, model 0.545, realised touch 0.559; model-expected pair return +6.1%, realised +3.6% (difference −2.5% [−11.8, +6.6]). The edge is a ~2.6-point average touch overpricing, about equal to the fill cost; up/down legs are mispriced in opposite directions (trend), which the pair cancels.
- (b,c,d) 40 variants jointly (bands × gates × 4 strike picks, coins, periods, halves): best t = 1.35 (XRP, 16 pairs), Westfall–Young FWER p 0.58, none < 0.10; Bonferroni over ≤ 99 variants ever tried: nothing. 2024-25 crypto monthly pre-sample −16.3% [−49, +14] (19 pairs, 6 clusters, 5 double-touches); equities −0.3% [−7.9, +7.4] (236 pairs, approximate touch state).
- (e) Double-touch 14.8% (20/135) is not predictable: 11 ex-ante features (RV level/regime/spike, DVOL, funding, FOMC/NFP, strike width, 24h move, tau) best Holm p 0.53, leave-one-week-out CV AUC 0.44. No v3 spec drafted.
- (f) Logger: 74.9% asleep since 3 Nov ⇒ ~56% live / 44% backfill slots; live-only replay costs ~19% of pairs (+2 weeks to 12 clusters). Backfill sees 11% of markets (6 of 54 had a print in the prior 3h). Crypto proxy fill is not optimistic (live NO VWAP +0.55c over 1−mid, spread 1–2c, n = 5); equity proxy is 4c+ optimistic (live spread median 10.5c). Fault found: slot 00:00Z scanned twice (93 rows / 54 markets). **Server: not needed for the strangle, do not buy** (the candidate is unlikely to pass; +3.6% ≈ $12/yr at the 5% cap vs $96/yr server).
- Adversarial audit (look-ahead, survivorship, stale prints, overlap/block bootstrap, regime, fill/fee/latency, capacity): nothing rescues the edge; it is a short-vol structure (BTC-flat weeks +17.8%, trending weeks ≈ −1…−7%). Details in REPORT.md.
- Status: no strategy meets its paper bar (forward data < 1 day: slots 00:00 live, 03:00 and 06:00 backfill, 0 pairs, 0 settled). Spec v1/v2 and halt untouched. Next: agenda item 1 (quake sniping).


### 16 Dec 2026, afternoon: round 3, quake sniping (research/2026-12-16-quant/quake/quake_snipe.py, output snipe_output.txt)
- Data: all 75 closed weekly M5.5+/M6.5+ count events of the two series (no volume filter), their 569 market tapes, USGS catalog 2025-01..2026-12 with first publication and first magnitude (ComCat versions). Windows are **ET** (12:00 AM ET first day .. 11:59 PM ET last day, per the market rules); the earlier round used UTC, fixed here. USGS final count falls in the resolved-YES bracket for 51/64 events (13 mismatches: market-side count/boundary differences; outcomes always taken from the market resolution).
- Latency: USGS first publication after origin, final M>=6.5 (n 90): median 10.3 min, p25 6.9, p75 14.4, only 21% within 5 min; M>=5.5 (n 961): median 17.1 min. **EMSC and GFZ historical first-publication times are not available** (their catalogs expose only the last update), so source->decision latency is measurable only forward. The live logger has 1 sighting so far (M5.4 Mexico: EMSC sighted 7,189 s after origin because the box was asleep), i.e. 0 valid latency samples; a sleeping box cannot measure this.
- Revisions (USGS first->final): trigger first M>=6.5 has 20.4% false positives (final < 6.5, 22/108); first M>=6.7 9.3%; first M>=6.8 1.8% but misses 38% of real M6.5+; |first-6.5|<=0.25: mean revision -0.115, sd 0.23, 61% revised by >= 0.1. M5.5: 7.8% at first>=5.5.
- Repricing (killed bracket, pre-quake YES >= 0.10, M6.5, n 39): median share of the pre-price already gone 0% at +1/+2 min, 1% at +3, 44% at +5, 67% at +10; time to half-price median 3.9 min, p25 2.3; half-price already before USGS first publication in 54%. M5.5 (n 24): median 11.8 min. So the book follows other sources/USGS within minutes, not instantly.
- Would-be fills (buy NO on the bracket the quake kills, first print where a taker bought NO at/after decision time, +1c haircut, fee rate from each market's feeSchedule x c(1-c); fee impact < 1c): M6.5, USGS-triggered, delta 0: +22.2c/share, 26 quakes, hit 85%, mean cost 0.62, bootstrap by quake CI90 [+8.5, +35.1], week-cluster [+10.1, +36.9]; halves +23.9 / +20.4; leave-top-3-out +15.4. Hypothetical source latency 1/3/5/8/12 min: +39.5/+33.9/+22.1/+22.0/+18.9c (CI lower ends +29.5/+24.5/+12.6/+12.3/+7.7). M5.5: +21.8c at <= 3 min, +10.1c at USGS timing (n 6, CI [-19.6, +38.4]). 54 variants (thr x fill A/B/D x delta x latency); Bonferroni on P(mean <= 4c): realistic USGS-timed variant 0.92; only latency <= 3 min survives. Those need a source faster than the ones the market already uses, which we cannot show.
- Audit: (look-ahead) decision uses only first magnitude/time and prints at or after decision time; outcome = market resolution; the trigger set includes false positives (survivorship fixed vs the old Q table, which only had final qualifying quakes). (stale prints) fill D only counts prints in which a taker really bought NO; median print age 81 s. (latency) the 1-3 min rows assume an EMSC/GFZ-like source we never measured; USGS-timed rows are the only measured latency. (revisions) 15% of USGS-timed trades lose, mean loser -56c. (capacity) median qualifying print 36 shares (p25 10, p75 65); at <= $19/bet capped by that size: about $97 over the sample, ~$143/yr; at ~25% box uptime ~$36/yr; a server is $96/yr. (fees) irrelevant (rate 0.01 mostly). (selection) 26 quakes, 14 weeks, single regime, hypothesis formed after seeing the old exploratory tables.
- **Verdict: kill as a money strategy.** Possibly a real slow-market lag in a very thin niche, but expected gross <= ~$150/yr at the 15% bet cap, less than the server needed to capture it, and nothing to pre-register that could pass the paper bar (>= 8 forward quakes with measured latency) on a box that sleeps. quake_watch.py stays running as a free log; no spec hash. Only revisit if Philipp buys a server for other reasons (SCOTUS/macro).
- Housekeeping (agenda 2): slot 00:00Z live was scanned twice (00:02 and 00:05 UTC; 39 duplicate rows, 120 unique). Added `touch_strangle/candidates_dedup.py` (first row per (slot, market_id, mode)); `summarize.py` prints the counts; v2 scorer must use it. Paper trader and spec v1 unchanged. Live and backfill remain separate series (summarize already keys on mode).
- Positions (A): sold Anthropic Nasdaq-100 by Dec 18 NO 14 sh at .997 (taker FAK, $13.958; Nasdaq effective date Dec 21 is after the deadline, bid ~ fair). No other exit: remaining bids are below stressed hold value; Kimi SELL 20@.25 still resting. Halt untouched.
- Next: agenda item 3 (structural niche scan).

### Evening critique, 16 Dec 2026 (~19:05 CET)
Learned today: the +30.6% touch-strangle headline did not replicate on the complete universe (+3.6%, CI90 [-5.3, +12.1]), so the only live candidate is now a forward-paper question, not an offline one; quake sniping was killed on capacity (~$143/yr), not on edge. Possible artefacts: the path-model selector's +21%/$ after the stale-print audit still rests on backfilled prints and a selector fitted on the same family (that is why spec v2 is offline-only on the v1 log), and the paper logger itself is mostly backfill. The box was suspended at 4 of 6 slot times (03, 06, 09, 15Z ran late, with lags of 2.0–5.0 h). Paper stats so far: touch-strangle v1 has 6 slots (2 live, 4 backfill), 132 candidates, 24 eligible, **0 pairs**, 0 faults. quake_watch.jsonl has 23 rows: 14 book snapshots, 2 sightings, 5 source errors (EMSC/GFZ timeouts) and 2 starts. The retired paper_scanner.log logged 10 scans (15 Dec 21:18 to 16 Dec 00:12 CET). paper_harvest.jsonl holds 326 rows on 115 unique slugs, all `unverified` with no verifier and no UMA outcome, so the median 1.9c "edge" (max 10c, median ask size 84 sh) is the quoted price gap only, not realised P&L, and it shows nothing yet. Backfill slots must be scored separately from live ones before any N1 look. Next: agenda item 3, the structural niche scan (small or odd markets with a slow, machine-readable resolution path). Box suspends stay a confound for every logger.


### 17 Dec 2026, ~23:00 CET: niche round (research/2026-12-17-niche/REPORT.md)
- Brief: overlooked niches too small for big players, tradfi allowed. Venue map verified from primary sources: IBKR yes (US stocks; PRIIPs blocks US ETFs/CEFs; US tenders free; no round-ups); Alpaca $100 per voluntary corporate action; Betfair gone; Kalshi not on its restricted list but the Ksa calls prediction markets illegal gambling. **The Ksa order vs Polymarket (17 Feb 2026) targets the operator, but Wok art. 1(1)(c) + 36a make knowingly using an unlicensed game a third-category fine for the player.**
- Tested 7 families on data. Survivors: odd-lot tenders (ex-ANEB +5.0%/event [+2.9,+7.4], ~1.5/yr, 99-share cap -> immaterial at $129) and HIP-3 equity cash-and-carry (+3.9%/yr over cash [+1.6,+6.4], 11 months, one regime). Dead: cross-deployer funding, KRX/ADR carry, weekend gap, new-listing shorts; HIP-4 untestable (no history); round-ups, CEFs, Betfair unavailable.
- Built: oddlot_paper SPEC + logger (first run: SEER qualifies, in flight). No server, no account recommended now.

### 17 Dec 2026, ~19:05 CET: evening critique (over pace, one paragraph)
Today's 4-niche deep study (research/2026-12-17-niche2) mostly killed things, which is the useful outcome: DeFi (Pendle YT/rolls, L2 liquidations from an NL VM, LST peg arb) dead; UK/Swedish trust-discount rotation, German Spruchverfahren and Dutch squeeze-outs dead at this size; small-cap merger arb "size alone" dead. Three PAPER-TEST survivors: a ≥2% spread rule on negotiated cash-only US deals (Holm p 0.013 in tenders, but from one snapshot per deal; daily survivorship-free prices need a Tiingo key that needs an email sign-up), Morpho USDC vault rotation with an ex-ante APY cap (+1.3–1.8%/yr over the largest vault: real but small, and the cap was chosen after seeing the uncapped version blow up, so that is a likely artefact), and micro-cap CEO/CFO Form 4 buys (+34%/yr net CI90 [+13,+55], but family-wise Holm p 0.089 fails, the 1% round-trip cost is a guess for $20–300M names, and it needs a US broker account we don't have). Treat all three as hypotheses. Paper loggers: touch-strangle v1 has 13 slots (5 live, 8 backfill), 296 candidates, **0 pairs**, 0 faults; quake_watch has 53 rows; the odd-lot logger has 8 candidates and nothing new today. The box suspended twice for ~4.7 h and ~4.3 h (resumes 12:51Z and 18:01Z), so live-slot coverage is still poor. Next: put the Form 4 and merger-spread rules on forward paper loggers using only free EDGAR data (no account), and keep backfill slots scored separately.

### 18 Dec 2026, ~09:05 CET: morning light run (over pace)
Usage remains over pace (72% vs 30.8%, reset Tue 22 Dec 15:14 CET), so health, held positions and paper loggers only. Infrastructure healthy (supervisor, watchers, `pm_net` [redacted], `quake_watch.py`, `paper_strangle.py` all up). Redeemed $5.00 winning Obama Democracy Forum NO shares; no other exits (Anthropic rallied to $137.50 / ~$1.82–1.88T, compressing 2.00–2.25T NO mark to .753, but thin bids .706 / .882 remain well below fair; Clarity monotonicity pair held to Jan 1 resolution; Kimi SELL 20@.25 still resting). Paper loggers: touch-strangle v1 at 19 slots (7 live, 12 backfill, last 06:00Z), 371 unique candidates, **0 pairs**, 0 faults, spec hash intact; `quake_watch.jsonl` 65 rows; `oddlot_paper/logger.py 10` scanned 1 filing with no new qualifiers (8 rows total, SEER still in flight).

### 18 Dec 2026, ~14:05 CET: afternoon light run (over pace)
Usage remains over pace (72% vs 30.8%, reset Tue 22 Dec 15:14 CET), so health, held positions and paper loggers only. Infrastructure healthy (supervisor, watchers, `pm_net` [redacted], `quake_watch.py` 70 rows, `paper_strangle.py` alive and awaiting next 300s loop wake after 13:00Z resume). No exits or redemptions (open MTM $60.57, realizable $55.49; Clarity monotonicity pair held to Jan 1; Anthropic 2.00–2.25T / 2.25–2.50T NO avg-fills .681 / .877 well below fair ahead of US open; Kimi SELL 20@.25 resting). Paper loggers: touch-strangle v1 19 slots (7 live, 12 backfill, last 06:00Z), 371 unique candidates, **0 pairs**, 0 faults, spec hash intact; `oddlot_paper/logger.py 10` scanned 1 filing with no new qualifiers (8 rows total).

### 18 Dec 2026, ~19:08 CET: evening review critique (over pace)
Usage is over pace (74.1% used vs 45.2% expected, +28.9 pts; resets Tue 22 Dec 15:14 CET), so today stayed on light runs with no new backtests. Paper-logger telemetry so far is a useful reality check: `touch_strangle` v1 has logged 22 slots (last 2026-12-18T15:00:00+00:00, spec `92980103b2ee`) with **0 qualifying pairs** and 0 faults, suggesting either that the v1 filter is too tight or that live books rarely produce the edge assumed in backtests; `quake_watch.jsonl` reached 102 rows, but repeated box suspends (12.8h, 4.1h, 3.7h today) introduce large sampling gaps that would artefactually miss fast post-quake repricing windows if treated as continuous coverage; and `oddlot_paper` remains flat at 8 candidates (1 filing scanned, 0 new qualifiers). Next agenda item once weekly usage resets Tuesday afternoon: run the <$1k-native crypto/perp screen (Hyperliquid alt-perp funding mechanics, token unlock/emission events, and L2 DEX CL fee harvesting) per Philipp's 17 Dec capital constraint, and diagnose the 0-pair bottleneck in `touch_strangle` v1.
