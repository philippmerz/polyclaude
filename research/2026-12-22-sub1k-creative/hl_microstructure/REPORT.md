# Hyperliquid Perp Microstructure, Cross-Venue Basis Dislocations & Liquidation-Cascade Reversion (Sub-$1k Study)

**Date:** 2026-12-22  
**Scope:** Mechanically reproducible, no-LLM-in-the-loop microstructure strategies on Hyperliquid perpetuals deployable on a **$500–$1,000 bankroll** ($10–$100 legs, percentage-only fees). Strictly orthogonal to prior killed/paper-tested funding and token-unlock studies.  
**Data & Code:** `research/2026-12-22-sub1k-creative/hl_microstructure/code/` (`01_fetch_data.py` through `08_h4d_premium_volcomp.py`).

---

## Executive Summary & Verdicts

Across **4 primary hypotheses (11 sub-strategies)** tested over **4 timeframes (`5m`, `15m`, `1h`, `4h`)**, **214 active + delisted Hyperliquid perps**, and aligned **Binance Perp & Spot** history with exact **Hyperliquid Tier 0 fees (4.5 bps taker / 1.5 bps maker)**, **empirical live L2 $50 half-spreads**, and **exact hourly HL funding**, **all four hypotheses are cleanly KILLED**.

| # | Hypothesis | Universe & Split | Headline OOS Net (Taker) & 95% Block-Bootstrap CI | Verdict | Precise Mathematical Reason for Failure |
|---|---|---|---|---|---|
| **H1** | **HL vs. Binance Perp/Spot Basis Dislocation & Snapback (1h & 15m)** | 81 coins (1h, 208d: IS May–Sep / OOS Sep–Dec 2026); 41 coins (15m, 52d); 65 Spot overlaps | 1h `hl_bn` thr=40 h=1: **−34.1 bps** `[−39.8, −28.7]` (gross +4.7); 15m thr=40 h=1: **−37.8 bps** `[−42.3, −33.6]` (gross −1.8); optimistic maker **−2.4 to −9.3 bps** | **KILL** | **85–90% sub-second arb & bid-ask bounce decay**: naive `c(t)` entry shows +52.3 IS / +36.3 OOS bps, but causal `o(t+1)` entry collapses to +9.4 / +4.7 bps. Residual snapback cannot clear 11–36 bps taker costs (or even maker fees); delisted coins lose −42.9 bps gross. |
| **H2** | **Forced Liquidation-Cascade & Extreme Wick Reversion (4h & 1h)** | 214 coins incl. 45 delisted (4h, 2.3yr: IS Sep 2024–Dec 2025 / OOS Jan–Dec 2026); 82 coins (1h, 208d) | 4h Crash `z<−4, vol>2.5×` (BTC-hedged, 24h): Naive trade-level +177.3 bps OOS, **but** calendar-time 4h-bar EW = **−69.9 bps** `[−182.2, +58.1]` (WR 45.4%), **$1k 5-slot portfolio = −14.1% CAGR (Sharpe −0.77)**. Breadth-synchronized (`≥15%` universe): **−119.3 bps IS** vs +214.8 bps OOS → combined **+23.9 bps** `[−204.4, +218.1]`. | **KILL** | **Cross-sectional clustering illusion + falling-knife multi-bar cascades**: 38% of naive OOS trades fall on 4 flash-crash days; normal single-coin crashes lose −77.4 bps/bar OOS (informed selling). Conditioning on synchronized breadth fails IS (−119.3 bps, 37.5% WR) due to multi-bar cascades (e.g., Oct 10, 2025 −16.4% vs BTC). |
| **H3** | **Hourly Funding-Settlement & Session-Boundary Microstructure (15m & 1h)** | 26 funding-aligned coins (15m, 52d); 41 coins (CEX 00/08/16 UTC); 82 coins (1h, 208d) | 15m `:00`/`:15` extreme funding: max +11.2 bps gross (<15–20 bps RT taker); CEX 00/08/16 UTC: IS +8.57 → OOS −1.48 bps; 24 UTC hours IS-vs-OOS corr **`r = −0.022`** | **KILL** | **No persistent temporal edge**: hourly funding settlement drift (<12 bps gross) is trapped inside HL fees + spread; CEX 8h timestamps show zero basis sawtooth (±0.5 bps); UTC hour seasonality is pure white noise (9/24 same sign). |
| **H4** | **Creative Angles: CEX→HL Lead-Lag (5m/15m), Perp-Spot Momentum, Venue Flow Imbalance, Premium-FR Divergence, Vol-Compression Breakout** | 20 coins (5m, 17d), 41 coins (15m, 52d), 63 coins (1h, 208d), 51–214 coins (4h, 2.3yr) | 5m Lead-Lag `≥25bps`: **−24.0 bps** `[−31.8, −17.2]` (naive +9.7 → causal −3.2); Perp-Spot `|dm|≥100`: +36.4 bps `[−178.4, +217.3]`; VolComp breakout: **−90.7 bps** `[−192.1, +15.2]` | **KILL** | **Sub-second arbitrage efficiency & noise dominance**: 100% of Binance→HL 5m/15m lead-lag closes between `c(t)` and `o(t+1)` (negative even at optimistic maker fees: −2.1 to −23.4 bps). Perp-spot, volume-share, premium-divergence, and vol-compression signals show no OOS-stable alpha after costs. |

---

## 1. Universe, Data Integrity & Cost Model

- **Multi-Resolution Aligned Dataset (114 MB local cache + existing 2.3-year 4h panel):**
  - **4h Survivorship-Free Panel:** 214 Hyperliquid perps (incl. **45 delisted coins**), Sep 2024 – Dec 22, 2026 (830,861 bars). Split: **IS = Sep 2024 – Dec 2025**, **OOS = Jan – Dec 2026**.
  - **1h Cross-Venue Panel:** 83 HL perps (incl. all **5 delisted coins** active after May 28, 2026: `ARK`, `TON`, `PNUT`, `VINE`, `IP`) matched to **83 Binance USDT-M Perps**, **65 Binance Spot pairs**, and **62 exact hourly HL `fundingHistory` series** (`fundingRate` + `premium`), May 21 – Dec 22, 2026 (5,000 bars/coin = 208 days). Split: **IS < Sep 15, 2026**, **OOS ≥ Sep 15, 2026**. (`VINE` was flagged and excluded from cross-venue basis tests due to a 0.60× price-scale divergence around delisting.)
  - **15m Microstructure Panel:** 41 matched HL + Binance Perp coins, Oct 31 – Dec 22, 2026 (5,000 bars/coin = 52 days). Split: **IS < Nov 26, 2026**, **OOS ≥ Nov 26, 2026**.
  - **5m Lead-Lag Panel:** 20 matched HL + Binance Perp coins, Dec 5 – Dec 22, 2026 (5,000 bars/coin = 17 days). Split: **IS < Dec 13 12:00 UTC**, **OOS ≥ Dec 13 12:00 UTC**.
- **Exact Cost & Execution Model (Zero Lookahead):**
  - Signal computed strictly from data available at bar `t` close; causal entry at bar `t+1` **open** (with 1-bar delayed entry `t+2` open and 2× cost stress tests).
  - **Hyperliquid Tier 0 Fees:** 4.5 bps taker / 1.5 bps maker per side. **Binance Perp VIP0:** 5.0 bps taker / 2.0 bps maker per side.
  - **Empirical Live L2 Half-Spreads ($50 leg):** Measured from live HL L2 orderbooks (`l2_spreads.csv`): majors 0.10 bps, `$10M–$100M` 1.04 bps, `$1M–$10M` 1.04 bps, `$100k–$1M` 3.42 bps, `<$100k` 5.88 bps (6.0 bps conservative fallback for delisted coins without live L2).
  - **Funding:** Exact hourly HL `fundingRate` accrued during every hold window.

---

## 2. Hypothesis 1: HL Perp vs. Binance Perp/Spot Basis Dislocation & Snapback — **KILL**

### Mechanism & Setup
Measure `basis_bps(t) = (HL_close(t) / BN_close(t) − 1) × 10,000`, demeaned by its causal 72-bar rolling median to remove structural USDC/USDT drift (+3.12 bps median). When `|basis_dm| ≥ T` (25, 40, 60, 100 bps), fade the HL overshoot via three modes: (a) `hl_only`, (b) `hl_btc` (1:1 BTC hedged), and (c) `hl_bn` (cross-venue market-neutral HL vs. Binance Perp).

### Key Audit Finding: The Bid-Ask Bounce / Sub-Second Arb Mirage
A naive close-to-close backtest (`c(t) → c(t+1)`) on 1h `hl_bn` (`thr=40 bps`, `h=1`) reports **+52.3 bps IS** and **+36.3 bps OOS** gross. Shifting entry to the causal `t+1` **open** collapses gross returns by **85–87%**:
- **Naive `t` close entry:** IS **+52.3 bps**, OOS **+36.3 bps**
- **Causal `t+1` open entry:** IS **+9.4 bps**, OOS **+4.7 bps**

Cross-venue HFT arbitrageurs and bid-ask bounce close 85–90% of any dislocation instantaneously between `c(t)` and `o(t+1)`.

### Results Summary (Causal `t+1` Open Entry)
| Timeframe & Mode | Threshold / Hold | IS N | IS Gross | IS Net Taker | OOS N | OOS Gross | OOS Net Taker | OOS 95% CI | OOS Optimistic Maker |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1h `hl_only` | 40 bps / 1h | 722 | −4.9 | −28.6 | 1,375 | +14.4 | −11.5 | `[−28.9, +7.4]` | +11.3 |
| 1h `hl_btc` | 40 bps / 4h | 606 | −1.2 | −32.4 | 832 | +25.8 | −7.8 | `[−34.1, +25.5]` | +20.2 |
| 1h `hl_bn` (Perp) | 40 bps / 1h | 722 | +9.4 | −27.3 | 1,375 | +4.7 | **−34.1** | `[−39.8, −28.7]` | **−2.4** |
| 1h `hl_bn` (Perp) | 60 bps / 4h | 176 | +10.0 | −22.2 | 310 | +9.8 | **−28.9** | `[−41.5, −13.9]` | +2.7 |
| 1h `hl_bn` (Perp) | 100 bps / 4h | 20 | +37.2 | +2.1 | 101 | +44.8 | +8.2 | `[−24.8, +40.4]` | +41.0 |
| 1h `hl_bn` (Spot) | 60 bps / 4h | 285 | +15.0 | −14.3 | 637 | +17.9 | **−15.7** | `[−32.4, +1.9]` | — |
| 15m `hl_bn` (Perp) | 40 bps / 15m | 1,081 | +0.3 | −43.0 | 773 | −1.8 | **−37.8** | `[−42.3, −33.6]` | **−9.3** |
| 15m `hl_bn` (Perp) | 60 bps / 1h | 230 | +2.7 | −42.5 | 162 | +1.3 | **−36.2** | `[−52.0, −23.8]` | **−8.2** |

- **Concentration & Delisted Audit:** The single positive cell (`1h hl_bn thr=100 h=4`, +8.2 bps OOS) has a wide zero-straddling CI `[−24.8, +40.4]` and 62% of its trades concentrated in just two coins (`INIT` 45, `RESOLV` 18) plus delisted `PNUT` (6). Across all `thr=40 h=4` trades, **delisted coins lost −42.9 bps gross (−76.9 bps net taker)** as basis widened into delisting.
- **Verdict:** **KILL.**

---

## 3. Hypothesis 2: Forced Liquidation-Cascade & Extreme Wick Reversion — **KILL**

### Initial Signal vs. Ruthless Clustering Audit
On the 2.3-year 214-coin survivorship-free 4h panel, **short squeezes (`z>+3/+4/+5`)** and **rejection wicks (`lower_wick>4%`, `upper_wick>4%`)** failed immediately in IS/OOS. However, **longing extreme crashes (`z_ret < −4σ & vol > 2.5×`, BTC-hedged, 24h hold)** initially produced eye-popping naive trade-level numbers:
- **Naive trade-level IS (2024–25, N=1,104):** **+263.8 bps** net taker
- **Naive trade-level OOS (2026, N=846):** **+177.3 bps** net taker (66.8% WR)

**Deep Calendar-Time Audit (`06_h2_deep_audit.py`) Exposed Two Fatal Traps:**
1. **Cross-Sectional Event Clustering Illusion:** Those 846 OOS trades occurred across only 251 4h bars, with **323 trades (38%) concentrated on just 4 market-wide flash-crash days** (`2026-12-04`: 129 coins, +516 bps; `2026-10-29`: 99 coins, +393 bps; `2026-11-05`: 64 coins, +448 bps; `2026-09-23`: 31 coins, +439 bps). On the remaining 240 normal 4h bars where 1–3 coins crashed idiosyncratically, **buying the crash lost −87.7 bps/bar** (informed selling / bad news).
   - **Calendar-time 4h-bar EW mean (OOS):** **−69.9 bps** `[−182.2, +58.1]` (WR 45.4%).
   - **Realistic $1,000 Portfolio (max 5 concurrent slots, $100/leg):**
     - All coins: IS **+23.1% CAGR** (Sharpe +0.98) → **OOS −14.1% CAGR** (EndEq $862.26, Sharpe **−0.77**, MaxDD −15.3%, AnnRet 95% CI `[−47.0%, +18.9%]`).
     - Liquid only (`>$1M/day`): IS +8.7% → **OOS −5.6% CAGR** (Sharpe −0.52).
     - Idiosyncratic crashes (`z_rel < −4`): IS +4.9% → **OOS −15.8% CAGR** (Sharpe −0.87).
   - **4h Execution-Delay Stress (`t+2` open):** IS naive mean collapses from +263.8 bps to **−30.9 bps**.

2. **Testing the Synchronized Breadth-Cascade Hypothesis (`07_h2_breadth_cascade_test.py`):**
   We explicitly tested restricting entry ONLY to **synchronized systemic cascades** (when `≥15%` of the active HL universe simultaneously prints `z_ret < −3.5` & `vol > 2×` in the same 4h bar, 24h hold, BTC-hedged):
   - **IS (2024–25, N=16 events):** **−119.3 bps** mean (median −90.7 bps, WR **37.5%**, 95% CI `[−471.7, +200.6]`). Multi-bar cascades crushed first-bar buyers: `2025-10-10 12:00` (**−1,636.4 bps = −16.4% vs BTC**), `2025-02-02 16:00` (**−802.9 bps**), `2024-11-12` (**−665.6 bps**), `2025-11-03` (**−411.3 bps**).
   - **OOS (2026, N=12 events):** **+214.8 bps** mean (WR 83.3%, CI `[+99.4, +295.5]`) — 2026 happened to feature single-bar V-shaped flushes.
   - **Combined 2.3-Year Result (N=28 events):** **+23.9 bps** `[−204.4, +218.1]` (WR 57.1%), flipping negative at 2× costs (**−4.8 bps**) and 4h delay (**−38.4 bps**).
- **Verdict:** **KILL.** You cannot tell ex-ante whether the first −3.5σ systemic crash bar is a single-bar V-bounce (2026) or the first leg of a −16.4% multi-bar liquidation cascade (Oct 10, 2025).

---

## 4. Hypothesis 3: Hourly Funding-Settlement & Session-Boundary Microstructure — **KILL**

- **H3A — 15m Hourly Funding-Settlement Microstructure (26 coins, 52d):**
  - High positive funding (`prev > +50%/yr`): `:00` bar = −1.07 bps IS / −14.19 bps OOS `[−47.1, +19.2]`; `:15` bar = −3.64 bps IS / −15.19 bps OOS `[−34.7, +5.8]`.
  - High negative funding (`prev < −50%/yr`): `:15` bar = +5.10 bps IS / +11.21 bps OOS `[+2.4, +20.6]`. Gross drift is below HL's 11–20 bps round-trip taker cost (and vulnerable to adverse selection on passive fills).
- **H3B — CEX 8h Funding Timestamps (00:00, 08:00, 16:00 UTC, 41 coins, 15m):**
  - Pre-CEX (`:45`): IS +8.57 bps → OOS **−1.48 bps** (sign flip), `Δbasis = +0.54 bps`.
  - At-CEX (`:00`): IS −3.67 bps → OOS **+0.99 bps** (sign flip), `Δbasis = −0.47 bps`. Zero sawtooth.
- **H3C — UTC Hour-of-Day & Session Seasonality (82 coins, 1h, 208d, calendar-time EW):**
  - Asia (00–08), EU (08–16), and US (16–24) sessions all sit within ±1.7 bps/hr OOS with 95% CIs straddling zero.
  - Across all 24 UTC hours, **IS-vs-OOS correlation is `r = −0.022`** (9/24 same sign — pure noise).
- **Verdict:** **KILL.**

---

## 5. Hypothesis 4: Creative Microstructure Angles — **KILL**

- **H4A — CEX-to-HL Lead-Lag (5m 17d / 20 coins; 15m 52d / 41 coins):**
  - Exact same sub-second decay as H1. At 5m `|r_BN − r_HL| ≥ 25 bps`, naive `c(t)` entry shows +12.9 IS / +9.7 OOS bps, but causal `o(t+1)` entry drops to **−0.5 IS / −3.2 OOS bps** (**−24.0 bps** net taker `[−31.8, −17.2]`, **−6.2 bps** even at optimistic maker). At 15m `≥40 bps`, naive +19.6 bps collapses to **−2.1 bps** causal (**−20.9 bps** net taker, **−5.1 bps** maker).
- **H4B — Perp-vs-Spot Basis Momentum (1h, 63 coins, 208d):**
  - Following perp-vs-spot basis (`|ps_dm| ≥ 100 bps`, 12h, BTC-hedged) yields +72.7 IS / +36.4 OOS bps with massive noise (**95% CI `[−178.4, +217.3]`**). Longing perp premiums (`dm ≥ +50`) loses −52.8 IS / −56.2 OOS bps; shorting discounts (`dm ≤ −50`) loses −9.4 bps IS and has CI `[−57.4, +119.0]` OOS.
- **H4C — Venue-Originating Flow Imbalance (HL vs. Binance relative volume share, 1h, 63 coins):**
  - HL-led pump fade (`ret4h > 5% & hl_share_z > 2`): −66.3 IS / −61.7 OOS bps. HL-led dump buy flipped sign (−36.7 IS → +163.8 OOS). BN-led dump buy (+64.5 IS / +60.5 OOS) has 95% CI `[−113.2, +274.2]`.
- **H4D — HL Hourly Premium-vs-Funding Divergence & Vol-Compression Breakout (4h, 2.3yr, calendar-time bar-EW):**
  - Premium-vs-funding divergence (51 coins incl. 14 delisted): every specification either flips sign IS→OOS (`prem−fr < −25`: −182 IS → +97 OOS) or loses in both (−15 to −140 bps OOS, CIs ±200–500 bps).
  - Volatility-compression breakout (214 coins incl. 45 delisted, `vol_6 / vol_180 < 0.45` + `|z| > 2` + `vol > 2.5×`): Up-breakout long loses **−5.5 IS / −90.7 OOS bps** `[−192.1, +15.2]`; Down-breakout short loses **−40.6 OOS bps** `[−210.3, +89.7]`.
- **Verdict:** **KILL.**

---

## 6. Bottom-Line Takeaway for Sub-$1k Deployment

Hyperliquid's short-horizon (5m–4h) price-and-basis microstructure is **far more efficient than casual intuition suggests**: cross-venue bots close 85–100% of Binance↔HL basis and lead-lag gaps within seconds, hourly funding settlement leaves no post-fee drift, and liquidation cascades suffer from unhedgeable multi-bar falling-knife risk.

The **only** two Hyperliquid perp edges that have survived full OOS and cost audits remain the two slower-horizon **structural flow / crowding** anomalies already entering paper testing: (1) **pre-unlock cliff shorts (`[−7d, 0d]`)** and (2) **BTC-hedged moderate negative-funding longs (`−200%` to `−75%/yr`)**.
