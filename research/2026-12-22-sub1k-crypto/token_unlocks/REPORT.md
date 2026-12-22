# Sub-$1k Crypto Quant Study: Systematic Token Unlock & Emission Event Positioning on Hyperliquid

**Date:** 2026-12-22  
**Target Bankroll:** <$1,000 ($500–$1,000 account; $50–$100 legs, ≤15% max single bet, 1:1 BTC hedged, no LLM in the loop)  
**Venue:** Hyperliquid Perpetuals (percentage-only fees, $10 minimum leg notional, programmatic API)  
**Verdict:** **PAPER-TEST** (Pre-unlock cliff shorting `[-7d, 0d]` at ≥3% / ≥5% of unlocked supply) — **KILL** (Post-unlock rebound & linear emission step-downs)

---

## 1. Executive Summary

We tested whether systematic, mechanically reproducible positioning around **cliff token unlocks** and **linear emission rate changes** produces a net-positive edge on Hyperliquid perpetuals after **exact historical hourly funding**, **measured live L2 orderbook slippage**, and **taker/maker fees**.

**Core finding:** Contrary to the common belief that crowded negative perp funding eats the pre-unlock drop, **shorting tokens 7 days before large scheduled cliff unlocks (`[-7d, 0d]`), hedged 1:1 with long BTC**, generates a large, statistically significant, out-of-sample-validated net edge on Hyperliquid:

| Tier (`[-7d, 0d]`, 1:1 BTC Hedge, Taker) | Sample (N) | Gross BTC-Hedged | Token Short Funding | BTC Long Funding | Net Funding | Fees + L2 Spread | **Net Taker / Event** | **95% Cluster CI** | Win Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **All ≥ 1%** | 834 | +3.04% | -0.18% | -0.25% | -0.43% | -0.24% | **+2.38%** | [+1.31%, +3.47%] | 63.9% |
| **All ≥ 2%** | 595 | +3.52% | -0.20% | -0.27% | -0.47% | -0.24% | **+2.81%** | [+1.56%, +4.03%] | 64.4% |
| **All ≥ 3%** | 428 | +3.67% | -0.28% | -0.26% | -0.54% | -0.25% | **+2.88%** | [+1.39%, +4.32%] | 64.7% |
| **All ≥ 5%** | 212 | +4.96% | -0.22% | -0.30% | -0.52% | -0.25% | **+4.19%** | [+2.15%, +6.21%] | 67.0% |
| **All ≥ 10%** | 79 | +8.86% | -0.48% | -0.29% | -0.76% | -0.26% | **+7.84%** | [+4.79%, +10.82%] | 82.3% |

**Strict Chronological Out-of-Sample (OOS = Full Year 2026) & <$1k Portfolio Simulation** ($1,000 start, 10% leg size = $100/event, max 5 concurrent positions, taker fees + live L2 spread, exact hourly funding):

| Strategy (`[-7d, 0d]`) | IS (2023–2025) Net/Ev | OOS (2026) Net/Ev [95% CI] | IS Ann. Ret (Sharpe) | **OOS 2026 Ann. Ret** | **OOS Sharpe** | **OOS MaxDD** | OOS Trades |
|---|---:|---:|---:|---:|---:|---:|---:|
| **All ≥ 3%** | +3.52% (N=282) | +1.65% [-0.19%, +3.35%] (N=146) | +41.8% (1.91) | **+23.0%** | **1.18** | -13.6% | 137 |
| **All ≥ 5%** | +4.14% (N=179) | +4.48% [-0.39%, +9.20%] (N=33) | +33.1% (2.08) | **+17.8%** | **1.98** | -4.9% | 33 |
| **All ≥ 10%** | +7.93% (N=63) | **+7.48% [+0.64%, +13.80%]** (N=16) | +23.6% (2.73) | **+14.1%** | **1.99** | -4.9% | 16 |

**Killed sub-strategies:**
- **Post-unlock rebound (`[0, +7d]`, `[+1, +14d]`):** **KILL.** No consistent rebound (Alt-Index-hedged mean `-0.07%` to `-0.42%` full sample; flips sign between IS and OOS).
- **Linear emission step-downs / incentive expiries (LONG):** **KILL.** Going long on ≥25% emission cuts lost `-1.97%` over `[0, +7d]` and `-9.65%` over `[0, +30d]` vs BTC (`-4.78%` vs Alt-Index). Linear step-ups overlapped 40.1% on the exact same day as cliff unlocks and add no independent edge.

---

## 2. Data Sources, Coverage & Bias Audit

### 2.1 Primary Datasets (100% Real Historical Data)
1. **Unlock & Emission Schedules:** DefiLlama public datasets (`https://defillama-datasets.llama.fi/emissionsProtocolsList` and `/emissions/{slug}`), downloaded in full across all **367 protocols**. Each protocol file contains:
   - `metadata.events`: exact event timestamps, token quantities, `unlockType` (`cliff` vs `linear`), recipient `category`, and descriptions.
   - `documentedData.data`: daily cumulative `unlocked` supply per allocation bucket, allowing **strictly ex-ante** calculation of circulating/unlocked supply on `T-2d` before every unlock (`pct_unlocked = cliff_tokens / total_unlocked_pre`).
2. **Hyperliquid Perp Universe, Candles, Funding & Orderbooks:** Queried directly from `https://api.hyperliquid.xyz/info`:
   - `metaAndAssetCtxs`: **235 total perps**, including **57 delisted perps**.
   - `candleSnapshot` (1d): **109/109 matched coins + BTC/ETH/SOL** returned full daily OHLCV history from listing date through Dec 22, 2026 — **including all 12 matched delisted perps** (verified 5/5 spot-check and 12/12 full fetch).
   - `fundingHistory`: exact hourly funding rates downloaded for all event windows `[T-15d, T+8d]` across 68 coins + full-span BTC. **94.9% coverage (834/879)** on clean ≥1% events (100% coverage in 2025 and 2026).
   - `l2Book`: live orderbook snapshots measured across all **96 active matched perps** to compute exact round-trip slippage at $50 and $500 notional.

### 2.2 Universe Mapping & Hygiene Filters
- Matched **108 unique HL perps** to DefiLlama emissions (audited all 35 indirect ticker mappings; dropped 1 false auto-match `velodrome-v3 -> AERO` and replaced with `aerodrome-slipstream -> AERO`).
- Aggregated same-day multi-bucket unlocks per coin to prevent double counting.
- **Ex-ante clean universe rules** (May 2023 – Dec 15, 2026):
  - `pre_unlocked > 0` (excludes TGE / Day-0 launches).
  - `days_listed_pre >= 30` (excludes newly listed HL perps to avoid conflating with the already-killed "short new HL listings" effect).
  - `pct_unlocked <= 100%` (excludes anomalous >100% supply jumps).
  - Result: **879 clean cliff events (≥1%)** across 62 HL coins (**834 with complete hourly funding**), including **7 delisted coins** (18 events in ≥5% tier).

### 2.3 Bias & Artifact Audit
1. **Survivorship Bias:** Eliminated on Hyperliquid — delisted perps remain in `metaAndAssetCtxs` and return full historical candles and funding. Delisted coins in the ≥5% tier (N=18) averaged **+1.77%** net taker (active coins: +4.41%), confirming inclusion is honest and does not artificially inflate returns.
2. **Missing Funding Audit (45/879 events = 5.1%):** 39 occurred in 2023, 6 in early 2024, **0 in 2025–2026**, and **0 were delisted**. Their gross BTC-hedged return for ≥5% (N=12) was **+5.80%** (higher than the covered sample's +4.96%), ruling out adverse selection in missing funding.
3. **Secular Altcoin Bleed & Placebo Test:** To verify the return is genuinely caused by the unlock event rather than secular altcoin underperformance vs BTC, we ran two tests on the **exact same coins**:
   - **Alt-Index Hedge (1:1 vs equal-weight HL alt index):** Strips out all alt-vs-BTC drift. `All ≥ 5%` still delivers **+4.06%** full sample (**+4.94%** OOS 2026); `All ≥ 10%` delivers **+6.85%** (**+7.17%** OOS 2026).
   - **Non-Event Placebo Test (7-day windows ≥14d away from any unlock on the exact same coins):**
     - Tier ≥2% (57 coins): Event `[-7, 0]` = **+3.54%** btc1 (**+2.35%** alt1) vs Placebo (N=3,950) = +0.82% btc1 (+0.14% alt1) -> **Event-specific excess = +2.72% btc1 / +2.21% alt1**.
     - Tier ≥5% (49 coins): Event `[-7, 0]` = **+5.01%** btc1 (**+4.06%** alt1) vs Placebo (N=3,430) = +1.00% btc1 (+0.28% alt1) -> **Event-specific excess = +4.01% btc1 / +3.78% alt1**.
4. **Ex-Ante Schedulability:** Inspected all 33 OOS (2026) ≥5% events individually. Every event is a standard, publicly documented vesting cliff on a mature HL perp (listed 363–1,186 days prior — many are exact 1-year TGE cliffs such as `TRUMP` 364d, `BERA` 365d, `LAYER` 364d, `KAITO` 363d, `PUMP` 367d, `2Z` 365d).
5. **Timestamp / Close-Boundary Check:** Strictly pre-unlock-day exit `[-7d, -1d]` (closing 24 hours before unlock day begins) still yields **+3.70%** net taker for ≥5% (IS +3.68%, OOS +3.80%) and **+7.02%** for ≥10% (IS +6.92%, OOS +7.38%).

---

## 3. Event-Study Dynamics & Why `[-7d, 0d]` Works

Day-by-day Alt-Index-hedged short return from `T-13` to `T+14` (clean universe, cumulative from `T-14`):

| Event Day | ≥2% Daily (alt1) | ≥2% Cum. | ≥5% Daily (alt1) | ≥5% Cum. |
|---|---:|---:|---:|---:|
| `T-13` to `T-7` (7 days) | ~ -0.05%/d | -0.34% | ~ -0.10%/d | -0.72% |
| `T-6` | +0.32% | -0.02% | +0.55% | -0.17% |
| `T-5` | +0.38% | +0.37% | +0.81% | +0.65% |
| `T-4` | +0.40% | +0.76% | +0.81% | +1.46% |
| `T-3` | +0.33% | +1.09% | +0.38% | +1.83% |
| `T-2` | +0.37% | +1.46% | +0.61% | +2.45% |
| `T-1` | +0.38% | +1.84% | +0.58% | +3.02% |
| `T+0` | +0.06% | +1.91% | +0.36% | +3.38% |
| `T+1` | +0.17% | +2.07% | +0.58% | +3.96% |
| `T+2` to `T+14` (13 days) | ~ +0.02%/d | +2.39% | ~ +0.01%/d | +4.15% |

**Mechanism:** Entering at `T-14` wastes 7 days of funding (`-1.09%` vs `-0.52%`) while prices are completely flat. Anticipatory hedging by unlock recipients, OTC desks, and market makers concentrates sharply in **`T-6` through `T+1`**, after which the excess drift immediately stops. Holding `[-7d, +1d]` boosts full-sample ≥5% net return to **+5.29%** (72.6% win rate), though in OOS 2026 `[-7d, 0d]` had higher Sharpe (1.98 vs 1.49).

---

## 4. Funding & Execution Cost Reality Check

### 4.1 Exact Hyperliquid Hourly Funding
- On Hyperliquid, positive funding means longs pay shorts (+ for our short leg, - for our BTC long hedge).
- For `All ≥ 5%` in `[-7d, 0d]` (N=212):
  - **Mean token short funding:** `-0.22%` (median **`+0.04%`**, 25th pct `-0.34%`, 10th pct `-1.06%`, 5th pct `-1.98%`).
  - **Crowding trend over time:** Token short funding shifted from `+0.14%` (2023) and `+0.29%` (2024) to `-0.52%` (2025) and `-0.62%` (2026). Crowding has increased, but remains **8x–10x smaller** than the gross pre-unlock drop (+5.44% in 2026).
  - **Extreme funding tail:** The single most negative funding event was `2025-05-12 LAYER` (`-19.52%` over 7 days), during which LAYER fell 69.02% vs BTC, still netting **+48.70%**. Filtering out events with ex-ante T-8d annualized funding < -50% reduces funding drag to `-0.29%`, but also drops high-conviction drops (net falls from +4.19% to +3.36%).
  - **BTC long hedge funding:** Averaged `-0.30%` per 7-day window (positive BTC funding in bull markets).

### 4.2 Measured Live L2 Spreads & Fees ($50–$100 Leg Size)
Across all 96 active matched HL perps (live `l2Book` snapshot):
- **Round-trip slippage at $50 leg:** Median **3.91 bps**, Mean **6.19 bps**, 75th pct **9.19 bps**, 90th pct **14.33 bps**.
- **Round-trip slippage at $500 leg:** Median **5.60 bps**, Mean **7.46 bps**.
- **HL base fees:** Taker 4.5 bps/leg × 4 executions (entry/exit × token/BTC) = **18.0 bps**; Maker 1.5 bps/leg × 4 = **6.0 bps**.
- **Total round-trip cost:** **24–26 bps** (0.24–0.26%) using aggressive taker orders, or **~8 bps** using maker limit orders.

---

## 5. Year-by-Year Breakdown & Stress Tests

### 5.1 Year-by-Year Net Taker Return (`[-7d, 0d]`)

| Year | ≥2% Net (N, Win%) | ≥5% Net (N, Win%) | ≥10% Net (N, Win%) |
|---|---:|---:|---:|
| **2023** | +0.32% (40, 60.0%) | -0.71% (16, 62.5%) | -0.57% (5, 60.0%) |
| **2024** | +3.38% (169, 65.1%) | +2.85% (71, 62.0%) | +6.84% (26, 84.6%) |
| **2025** | +4.45% (202, 68.8%) | +5.97% (92, 70.7%) | +10.14% (32, 84.4%) |
| **2026 (OOS)** | +1.04% (184, 59.8%) | **+4.48% (33, 69.7%)** | **+7.48% (16, 81.2%)** |

### 5.2 Robustness & Outlier Stress Tests (`All ≥ 5%`, `[-7d, 0d]`, N=212)
- **Baseline Mean / Median:** **+4.19% / +5.09%** (median exceeds mean — NOT driven by a few lucky outliers; slight negative tail skew from occasional short squeezes).
- **Winsorized [±30%]:** +4.19% | **Winsorized [±20%]:** +4.01%
- **Drop top 5 best trades:** +3.49% | **Drop top 10 best trades:** +2.90%
- **Leave-one-coin-out worst (drop USUAL, n=11):** +3.76%
- **2x Taker fees & slippage (~50 bps):** +3.94%
- **3x Funding drag stress:** +3.16%
- **Worst single trade in 3.6 years:** `2025-11-13 STRK` (`-43.33%` on the leg = **-4.33% of account** at 10% leg sizing).

---

## 6. Sub-$1k Live Feasibility, Forward Calendar & Next Steps

### 6.1 Sizing & Risk Constraints (<$1,000 Account)
- **Sizing:** 10% of equity per event ($50–$100 notional per leg on a $500–$1,000 account; strictly ≤15% max single bet; above HL's $10 minimum notional).
- **Concurrency cap:** Max 5 concurrent events (≤50% gross short + ≤50% gross long BTC = ≤1.0x total gross leverage on cross-margin, making liquidation virtually impossible even under simultaneous 40% short squeezes).
- **First live tranche (if promoted after paper-test):** ≤5% of account per event ($25–$50/leg).

### 6.2 Forward Calendar & Frequency Caveat (H1 2027)
Inspecting currently scheduled unlocks in DefiLlama for active HL perps from **Dec 23, 2026 – Jun 30, 2027**:
- **≥5% cliff unlocks:** **10 events (~20/yr)** across 5 coins (`STABLE`, `ONDO` 35.1% on Jan 17, `KAITO` 6.0% on Feb 18, `INIT` 36.0% on Apr 24, `PYTH` 27.0% on May 19).
- **≥3% cliff unlocks:** **37 events (~74/yr)** across 12 coins.
- *Note:* Newly launched 2026 tokens whose 1-year cliffs hit in H2 2026–2027 are added to DefiLlama continuously; a live script should refresh `emissionsProtocolsList` weekly.

### 6.3 Verdict: **PAPER-TEST**
**Why PAPER-TEST (and not immediate GO):**
1. **Ex-ante feed integrity in production:** While our audit confirms historical cliffs are standard TGE vesting schedules, we must verify via a 60–90 day live forward log that DefiLlama's public dataset does not suffer from delayed/retroactive updates before T-7d.
2. **OOS sample size at ≥5%:** 2026 had N=33 events (95% cluster CI `[-0.39%, +9.20%]` barely touches zero, though ≥10% is strictly positive at `[+0.64%, +13.80%]` and full-sample ≥5% is `[+2.15%, +6.21%]`).
3. **Monitoring funding crowding:** Token short funding drifted from +0.29% (2024) to -0.62% (2026); paper-trading will track whether 2027 crowding stays bounded.

**Pre-registered paper-test spec (recommended next step):**
- Run a zero-capital automated paper logger on the NL server tracking all active HL perps with scheduled `pct_unlocked >= 3.0%` (primary tier `>= 5.0%`), entering at T-7d 00:00 UTC and exiting at T+0d 23:59 UTC (1:1 BTC hedged, logging live `l2Book` mid/taker fill and actual hourly HL funding).
- **Promotion criterion to ≤5% live tranche:** After ≥20 paper events (or 90 days), realized live funding drag ≤1.5%/event and realized net taker return > +1.5%/event with zero ex-ante schedule mismatches.

---

## 7. Reproducible Artifacts
All scripts are under `/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/code/`:
- `01_fetch_unlocks_and_match.py`: Downloads all 367 DefiLlama schedules, matches to HL universe (active + delisted), extracts cliff & linear events with ex-ante `pre_unlocked`.
- `02_audit_mapping_and_fetch_candles.py`: Audits ticker mappings, fetches HL 1d candles (109 coins) and live `l2Book` spreads (96 active coins).
- `03b_fetch_funding_targeted.py`: Downloads exact HL hourly `fundingHistory` for all ≥1% event windows + full-span BTC.
- `04_price_and_hedge_study.py`: Gross price & multi-hedge study (unhedged, BTC 1:1, rolling beta, Alt-Index 1:1) for cliffs & linear events.
- `05_audit_events_and_placebo.py`: Data hygiene, OOS 2026 event-by-event inspection, non-event placebo test, day-by-day event-study profile.
- `06_full_net_backtest_and_bootstrap.py`: Full PnL decomposition (exact funding + L2 spread + fees), weekly-cluster bootstrap 95% CIs, and daily mark-to-market <$1k portfolio simulation.
- `07_ruthless_audit_and_stress_tests.py`: Missing-funding audit, `[-7d, -1d]` exit check, winsorization, leave-one-coin-out, 2x cost / 3x funding stress, and H1 2027 forward calendar.
