# Deep hunt for a non-LLM strategy at polyclaude's scale (15 Dec 2026, 22:15–23:50 CET)

Read-only. **No orders were placed.** Polymarket traffic went only over the [redacted] [redacted] (pm_net.py exit 0, country NL). Binance, Pinnacle and data.binance.vision were reached directly (they aren't Polymarket).
This round builds on research/2026-12-15-algo/{sniping,copytrade,quant} and on the sibling bound study (research/2026-12-16-bound), and follows its steer to targets A, B and C.

## Verdict

**No strategy survives the audit as a reason to put money in now.** One structure survives as a candidate for a paper or 5% tranche: a **balanced touch-ladder strangle** (NO on an untouched up-strike and an untouched down-strike of the same underlying and week). Every other area fails, and the quantitative reason for each is below.

| Area | Verdict | Decisive number |
|---|---|---|
| A. Touch-ladder NO, directional (quant WS6) | **Regime-dependent, not a stable edge** | Pre-sample Aug 2024–May 2025 (168 crypto monthly markets, data never used before): average YES price 0.675 vs realised touch 0.637. Pooled NO return −2.8%/$ (fee 0.01). Month-cluster mean +11.5%, CI90 [−10%, +36%]. BTC alone −15.6%. In 2025-06→2026-11 the same rule makes +31%/week, but splits into +16% in 2025 and +42% in 2026 (the crypto bear). |
| A'. Touch ladder + hourly HL-perp delta hedge | **Cuts the tail but pays away most of the edge** | 2025–26: mean +5.5%/week [CI90 +2.4, +8.5], worst week −21% (unhedged: −100%). Split: 2025 +1.2% [−2.5, +4.8], 2026 +8.6%. Pre-sample: −1.0%. Why: the edge is a path property (mean reversion near the barrier), and a delta hedger buys into the approach and sells the reversion, so the hedge pays it back. |
| **A''. Balanced up+down pairs (touch strangle)** | **Only survivor: candidate for paper / ≤5% tranche** | 2025-06→2026-11: 59 pairs, 37 weeks, mean +30.6%/cluster, CI90 [+20.5, +40.3], 92% of weeks positive, p10 +4.4%, one −100% week (BTC 1–7 Dec 2025, both sides touched). Stable by half (2025 +31.8%, 2026 +28.9%), unlike the directional rule. Pre-sample: 20 pairs over 6 months, +14.6% [−7.3, +36.0], worst month −45%. Equity/commodity ladders (quant prints): 49 pairs over 11 weeks, +43% [+27, +59], worst −8%. |
| B. BTC 5m/15m candle spot-lag (live, this box) | **Dead at our latency** | Final numbers (logger stopped 16 Dec; corrected 16 Dec, replacing an interim snapshot of 90 opps / −12.9c / −6.2c). 95 opportunities logged; an opportunity means a model fair at least 4c above the ask with ≥$19 of depth, after fees. **All 59 resolved: hit rate 15.3% vs average ask 0.241, −9.5c/share.** The 35 resolved ones still open after 0.5 s: hit rate 2.9% vs average ask 0.141, **−11.7c/share**. What survives our ~0.2–0.5 s is adverse selection, not stale quotes. Source: xvenue/candle_summary.out. |
| C. Pinnacle no-vig vs PM moneylines (live) | **Dead pre-game** | 2,042 outcome snapshots, 76 events (NHL, NFL, EPL, La Liga, Bundesliga, Ligue 1). The p95 of |fair − PM mid| is 1.64c and the max is 1.95c. The best buy edge after the sports fee is **+1.13c**, against the 4–6c needed. Zero rows ≥ 2c. NBA wasn't matched (a gamma paging limitation). |
| Maker-side with adverse-selection filters | **Dead / unidentifiable** | The tape-based segment grid (298 cells) sits on the ≥$20k final-volume universe and is contaminated (sibling §2.1). Rebates need $200k of 30-day maker volume. No historical books exist for queue modelling. |
| Weather brackets, all brackets (1,500 random city-days, 16,455 markets) | **Unidentifiable from prints → dead** | The sign flips with the fill proxy. First buy print after the decision: favourites +10c, t=+20. Worst buy print in 30 min + 1c: favourites −16c, t=−25. In thin bracket books the print stream is outcome-correlated. Sibling (mid-based) and PolyTrading also find no edge. |
| Hazard / "by date X" theta (1,007 markets, ≥$1k traded before the decision) | **Dead** | Calibration is tight (YES rate vs price: .015/.015, .077/.089, .225/.210, .485/.394, .659/.609, .919/.907). An apparent YES +19c (t 3.4) came from conditioning on a later YES buy print. With the pre-decision price + 2c it's +3.7c (t 0.7), and + 4c gives +1.7c (t 0.3). Longshot YES 0.05–0.15: −3.3c (t −2.3). |
| negRisk sum arbitrage (live, 19 loops × ~1,900 complete events) | **Dead** | Only 6 events ever had buy-all-YES < 0.995. All are long-dated (World Cup 2030 0.963, P vs BQP 2027 0.979, RBA Mar-2027 0.9875), which works out to about 1%/yr, below Aave. Buy-all-NO below payout: 0 rows. |
| UMA / resolution-window | Not re-run | Covered by sniping's post-deadline harvest (−1.3%/trade, calibrated). No new angle was worth the time after the steer. |

## A'' — the candidate, in detail

**Why it can be real.** The quant study found PM prices one-touch strikes like a Gaussian-diffusion trader. Realised paths have fat tails and revert intraday, so moderate excursions happen less often than the price implies. A directional NO leg carries that edge plus a large bet on the trend, which is the regime part: the 2026 bear paid UP-strike NO handsomely. Pairing an up strike with a down strike on the same underlying cancels most of the trend exposure and keeps the excursion-overpricing part. The 2025-vs-2026 stability (+31.8% vs +28.9%) is what you'd expect if that story is right. The directional rule (+16% vs +42%) is not stable.

**Why it isn't proven.**
- n is small: 37 + 6 clusters.
- The pre-sample mean is half the main-sample mean, and its CI includes 0.
- The two live data points (2-week OOS +3.4%; one live week −71%) were directional.
- I picked the pairing after seeing the 2025–26 data. It's 1 of 4 variants I tried on the touch data: hedged, balanced, and two price bands. A Bonferroni ×4 on the pre-sample test leaves it insignificant.
- The pair legs come from in-band prints during the week, not necessarily at the same moment, so the hedge is approximate.

**Expected $/month at our capital.**
- At f = 5% of $125 per weekly basket, i.e. $6.25: historical +30%/week gives ≈ $8/month, and the pre-sample +15% gives ≈ $4/month.
- At the 15% cap: ≈ $24 and ≈ $12/month.
- Proving +15%/week at t=2 with weekly sd ≈ 0.35 takes ~22 weeks.

**Capacity.** Tickets of $2.5–10 per leg are far below the depth of the weekly crypto ladders (hundreds of $ at the NO ask), so capacity doesn't bind below ~$1–5k.

**Tail.** Both legs touch in a whipsaw week, which lost −100% of the pair basket once in 37 weeks. Size so that a −100% week costs ≤ 5% of the account.

**Bot spec (paper first; no code places orders):**
- Universe: PM weekly "What price will {BTC, ETH, SOL, XRP} hit" ladders, plus SPY/equity weekly ladders once a 1m RTH source is wired in.
- Entry, taker FAK BUY NO, scanned every 3h:
  - Only when the same underlying-week has **both** an untouched up strike and an untouched down strike, each with YES mid in [0.50, 0.70).
  - Equal $ per side.
  - Net edge ≥ 5c vs the quant shaded fair on each leg.
  - pm_net.require_nl() before any order; never cancel FAK.
- Size: pair basket ≤ 5% of the account per week, leg ≥ 5 shares. Hold to resolution.
- Kill switch:
  - two pair-weeks at −100%, or
  - cumulative −50% of allocation after ≥ 6 weeks, or
  - rolling 8-week realised touch rate ≥ 0.95 × average entry YES.
- Monitoring: extend quant/scripts/touch_oos_live.py to log candidate *pairs* (log-only) and score weekly.

## B — measurement details

Logger: xvenue/candle_lag_logger.py, ran from 23:05 CET on 15 Dec until it was stopped on 16 Dec. Final summary in xvenue/candle_summary.out (numbers in the verdict table).
- Binance bookTicker comes in directly. PM market websocket goes over the [redacted] (+90–150 ms vs direct).
- Settle model: Chainlink **60 s TWAP** (resolutionSource btc-usd-twap-60s; priceToBeat in eventMetadata), modelled on Binance ratios.
- The Binance-vs-Chainlink basis was 13 bp (USDT vs USD) in the one window checked, which is why ratios are used.

The first model version (spot instead of TWAP, ignoring the basis) gave fake "opportunities" right after window start. They're kept in data/candle_opps_v1_spotmodel.jsonl and excluded.

What remains says the same as the sibling's tape (follower at +5 s ≈ 0): edge in these markets exists only below our reaction time. A server in NL would cut the proxy hop but not the ~100–300 ms the incumbents are ahead (PolyTest: profit taken in < 1 s).

Caveat: one hour of data, 6 windows, and opportunities cluster within a window. The sign is clear; the magnitude isn't precise.

## Audit log (what I tried to break, and what changed)

1. **Final-volume look-ahead.** My first maker grid and weather dive (+10c/share for cheap weather tokens, both folds) sat on the ≥$20k universe. I re-pulled all brackets of 1,500 random city-days and the result flipped sign with the fill proxy, so it's dropped. The maker grid was discarded too.
2. **Fill-proxy selection.** Hazard YES +19c (t 3.4) collapsed to +1.7–3.7c (t < 1) when I used the pre-decision price + slippage instead of a post-decision print. Every print-based positive in thin markets was tested with ≥ 2 proxies.
3. **Regime.** The touch rule was tested on a never-used pre-sample (Aug 2024–May 2025) and by half. The directional rule failed the pre-sample (pooled −2.8%). The pair construction kept its sign (+14.6%) but halved.
4. **Hedge as tail fix.** The hedge cut the worst week from −100% to −21% but the mean fell to +5.5% (2025: +1.2%, pre-sample −1.0%), so hedging doesn't rescue the directional rule.
5. **Model artefacts in live B.** A spot-vs-TWAP mismatch produced fake gaps, so I switched to the TWAP + ratio model and excluded the v1 log. Opportunities that persist are the losing ones.
6. **Matching artefacts in live C.** Time-only matching produced fake 10–19c "edges" (wrong league at the same kickoff). I required both team names in the PM title, and the max edge fell to 1.13c.
7. **negRisk completeness.** Events with closed or inactive legs (n < nall) gave fake sub-1 sums (0.017), so I restricted to complete events.
8. **Multiple testing.** Variants tried in total:
   - maker grid 298 cells (discarded)
   - weather 2 proxies × 28 cells
   - hazard 6 bands × 3 times × 2 sides × 3 proxies
   - touch 4 variants × 2 periods + equity pairs
   - B, C and negRisk once each

   Only the touch-pair result has a CI excluding 0 in-sample. Its pre-sample confirmation is not significant.
9. **Costs used:**
   - current fees (crypto non-candle 0.01, candles and sports 0.05)
   - +1c slippage on touch legs
   - HL taker 4.5 bp plus funding on hedges
   - makers: 0 fee and 0 rebate

## Files
- touch/: hedge_sim.py, old_touch.py, fetch_old_ladders.py and outputs (hedge.out, old_touch.out, old_balanced.out, balanced.out, balanced_equity.out)
- xvenue/: candle_lag_logger.py, candle_summary.py(.out), sharp_logger.py, sharp_summary.py(.out)
- hazard/: hazard_test.py and outputs; maker/: weather_allbrackets.py and outputs (plus the discarded tape grid); negrisk/: scan.py, loop_summary.out
- data/ (gitignored): tapes, Binance klines, live logs
- Live log-only processes are still running (stop with: pkill -f candle_lag_logger.py; pkill -f sharp_logger.py). negrisk/scan.py stops by itself after 80 loops.
