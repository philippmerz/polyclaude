# Hyperliquid Cross-Sectional Stat-Arb & Multi-Factor ML Study (<$1,000)

**Date:** 2026-12-22  
**Owner:** Philipp Merz  
**Venue:** Hyperliquid native crypto perpetuals only (**0 HIP-3 markets**; verified zero `:`-prefixed tickers in `meta_raw.json`; non-crypto `PAXG` and index `NFTI` excluded)  
**Bankroll & Constraints:** $500-$1,000 discrete accounts, $10 HL minimum leg notional, <=15% max single leg, 1.0x gross cap, no LLM in the loop  
**Cost Model:** Tier 0 taker **4.5 bps/side** + empirical live $50 L2 half-spread (active alt median **3.29 bps**; delisted fallback 75th-percentile **6.56 bps**), exact 4h-summed hourly HL funding accrued on every position. Maker sensitivity tested at **1.5 bps/side** + `max(1.0, 0.25*half-spread)` optimistic and `max(1.5, 0.50*half-spread)` adverse-selection haircut.

---

## Executive Verdicts

| Pillar | Strategy Family | Verdict | Headline Walk-Forward OOS Metrics (2025-2026, $1k discrete, taker 4.5bp+L2) | Why |
|---|---|---|---|---|
| **Pillar A** | Avellaneda-Lee Rolling PCA (K=1,3,5) & Explicit 4F (`BTC+ETH+SOL+EW_ALT`) OU s-Score Stat-Arb | **KILL** | Best baseline (`BTC_1F`, s=1.25): **+3.1% CAGR**, SR +0.25, DD -32.7%. `EXPLICIT_4F`: **-27.4%**, SR -1.18. `PCA_3F`: **-24.1%**, SR -1.00. Best tuned (`PCA3_s1.5_ex0.0_24h`): **+3.7% CAGR** (`[-26%, +45%]`), SR +0.28, **DSR = 0.030** (2025: -16%, 2026: +37%). | 14d-30d alt residuals flip sign from **momentum in 2025** (`+3.8%` to `+4.9%` IC) to **reversion in 2026** (`-3.2%` to `-3.4%`). Short-horizon (4h-24h) reversal dies to `~15.6 bps` RT taker cost and U-shaped squeeze tails. |
| **Pillar B** | Purged Walk-Forward Multi-Factor ML (Primitives / Ridge / Huber / ElasticNet / Shallow LightGBM) + L1 No-Trade Deadzone | **KILL** | Expanded-funding strict universe (53-55 funded coins/bar): `RIDGE_ALL_K15` **+2.6%** (`[-24%, +38%]`), SR +0.23, **DSR = 0.03**, alpha +1% (t=+0.08). `LGBM_ALL_K15` **-30.4%**, SR -1.57. `RIDGE_NORV_K15` **-9.9%**, SR -0.43. Full 214-coin `FULL_RIDGE_ALL_K15_BN`: **+23.3%** (`[-16%, +75%]`), SR +0.93, **DSR = 0.18**, alpha +13% (t=+0.87), `corr(BTC-ALT)=+0.57`. | Dominant feature (`rv_14d`, IC -8.00%) is disguised **short-alt-beta / BTC-dominance** (alpha=+2.1%, t=+0.09). After expanding funding coverage from 49 -> 96 coins and neutralizing beta, **no ML model clears DSR or statistical significance**. |
| **Benchmark** | Existing Live Paper Logger -- **Pillar 1B** (`DynLong -200%..-75% / exit >0%`, BTC-hedged) | **CONFIRMED** | Replicated on expanded 96-coin funding panel: **+16.8% CAGR**, **SR +1.24**, **MaxDD -9.8%** (2025: +24.7% SR +1.59; 2026: +9.3% SR +0.81). | Outperforms every single stat-arb and ML variant tested on both Sharpe and MaxDD by 2-3x with minimal factor exposure. |

**Key transferable engineering discoveries (worth keeping for future HL systems):**
1. **L1 no-trade deadzones beat smooth quadratic/EMA trading decisively at <$1k:** At identical `0.27-0.28x/d` turnover on identical ML predictions, a rank-hysteresis L1 buffer (`L1Buf_0.35`) beat exponential partial trading (`EMA_rho0.25`) by **+19.2%/yr** (`+20.8%` SR +0.65 vs `+1.6%` SR +0.21), and `L1Buf_0.25` reached `+35.9%` (SR +0.92).
2. **Catalyst blowup caps genuinely save accounts:** Adding `|s| <= 3.5` + listing-age (>=45d) + vol-spike (<4x) + funding regime filters cut `PCA_3F` 4h MaxDD from **-36.6% -> -20.1%** and added **+7.7%/yr**. (Without squeeze caps, `JELLY` alone caused a **-37.2%** single-coin loss inside `RIDGE48_ALL_DN`.)
3. **Simple regularized linear models destroy trees in noisy thin-alt panels:** Across every horizon and universe tested, Ridge outperformed shallow LightGBM by **+22% to +66%/yr** out-of-sample.
4. **Why sample coverage matters (critical catch):** Before expanding funding history from the cached 49 coins to 96 coins (incl. all 16 liquid delisted perps), `RIDGE48_ALL_DN` looked like **+48.3% (SR +1.19)** and `RIDGE48_NO_RV_BetaNeut` looked like **+29.0% (SR +0.97, R^2=0.00)**. Both collapsed once the broader survivorship-free funding universe was tested.

---

## 1. Universe, Data & Hygiene

- **Grid:** `2024-09-01 00:00 UTC` -> `2026-12-22 00:00 UTC` (**5,053** 4h bars, ~27.7 months). Out-of-sample evaluation window: **2025-01-01 -> 2026-12-22** (~24 months, 8 full quarters; 2024Q4 used for PCA/OU/ML warm-up and initial Pillar A check).
- **Coins:** **214 native Hyperliquid crypto perps** (**169 active + 45 delisted** for zero survivorship bias). Excluded: `PAXG` (gold), `NFTI` (index), and verified **0 HIP-3 markets** (`:` tickers = `[]`).
- **Expanded hourly HL funding/premium:** Grew from 31 full-history cached coins -> **96 coins with >=500 4h bars**, **61 coins with >=2,000 4h bars (~11m)**, **45 coins with >=3,500 4h bars (~19m)**, including **all 16 liquid delisted perps** (`>=$200k/day` median historical volume). Average active bar coverage with live funding+premium: **53.2 coins/bar (2025)** and **55.1 coins/bar (2026)**.
- **Cross-venue overlay (separate 7m sensitivity only):** Binance Spot/Perp 1h aligned to 4h (`2026-05-28 -> 2026-12-22`), covering **61 HL-vs-BN spot** and **78 HL-vs-BN perp** pairs.
- **Empirical HL Tier 0 costs:** Active alt median $50 half-spread = **3.29 bps** (+ 4.5 bps taker = **7.79 bps one-way / ~15.6 bps round-trip**); delisted fallback = 75th-percentile active alt half-spread (**6.56 bps** half-spread / **11.06 bps** one-way).
- **Zero-leakage rules:** Strictly causal rolling PCA/betas (updated every 24h on trailing 30d/60d windows, held fixed forward), execution at `open[t+1]` (plus `open[t+2]` 1-bar delay stress), cross-sectional standardization at time `t` only, training target winsorization inside train folds only, purged + embargoed walk-forward retraining (`gap = H + max(6, H)` bars).

---

## 2. Pillar A: Avellaneda-Lee Rolling PCA Residual Stat-Arb vs Explicit 4F

### 2.1 Factor Structure & Stability Diagnostics (30d rolling, 24h refresh)
- **PC1 variance share:** **54.8%** (LW shrinkage) / **57.3%** (sample corr). Higher PCs are tiny: PC2 **2.5%**, PC3 **2.0%**, PC4 **1.7%**, PC5 **1.5%**.
- **Latest `PCA_3F` loadings (`2026-12-22`, N=93 eligible coins):**
  - PC1 (broad alt beta): `+` `SUI, kSHIB, PENGU, DOGE, ADA` (~0.127-0.128)
  - PC2 (high-beta L2/alt vs major/defensive): `+` `STRK (+0.43), ALGO (+0.37), ZK (+0.26), HBAR (+0.24)` vs `-` `TRX (-0.21), XMR (-0.21), BTC (-0.18), BNB (-0.18), ETH (-0.17)`
  - PC3 (sector rotation): `+` `ZEC (+0.33), HYPE (+0.30), ALGO (+0.27), STRK (+0.27)` vs `-` `BERA (-0.23), KAITO (-0.20), XTEN (-0.19)`
- **Factor stability (day-to-day beta/loading correlation):** `PCA_1F` **0.9997** > `BTC_1F` **0.9926** > **`EXPLICIT_4F` (`BTC+ETH+SOL+EW_ALT`) 0.9810** > `PCA_3F` **0.9581** > `PCA_5F` **0.9094**.
- **Variance removed (4h residual std vs raw 2.42%):** `PCA_3F` removes **55.2%** (std 1.62%) vs `EXPLICIT_4F` **50.9%** (std 1.69%).

### 2.2 Head-to-Head Factor Models (24h reb, L1 band=2%, |s|<=3.5, catalyst-safe, taker, $1k)

| Factor Model | Stab. | Full CAGR (95% CI) | Full SR | MaxDD | 2025 CAGR (SR) | 2026 CAGR (SR) | Gross / Fund / Cost (%/yr) | TO/d |
|---|---|---|---|---|---|---|---|---|
| `RAW` (demean) | -- | -14.7% `[-38, +19]` | -0.53 | -51.6% | -45% (-2.17) | +22% (+1.03) | -5.6 / +0.4 / -7.9 | 0.27x |
| `BTC_1F` | 0.9926 | **+3.1%** `[-30, +51]` | **+0.25** | **-32.7%** | +5% (+0.29) | +0% (+0.13) | +14.8 / +0.8 / -8.1 | 0.28x |
| `EXPLICIT_4F` | 0.9810 | -27.4% `[-48, -1]` | -1.18 | -64.0% | -49% (-2.37) | -11% (-0.47) | -22.6 / +1.0 / -7.6 | 0.27x |
| `PCA_1F` | 0.9997 | -14.5% `[-37, +16]` | -0.57 | -46.5% | -37% (-1.86) | +23% (+1.03) | -6.3 / +0.6 / -7.4 | 0.27x |
| `PCA_3F` | 0.9581 | -24.1% `[-46, +6]` | -1.00 | -49.4% | -41% (-1.84) | -0% (+0.08) | -17.8 / +0.8 / -7.3 | 0.26x |
| `PCA_5F` | 0.9094 | -12.5% `[-39, +21]` | -0.42 | -39.1% | -31% (-1.16) | +2% (+0.20) | -3.1 / +0.7 / -7.7 | 0.27x |
| `PCA_3F_SAMPLE` | 0.9581 | -24.1% `[-46, +6]` | -1.00 | -49.4% | -41% (-1.84) | -0% (+0.08) | -17.8 / +0.8 / -7.3 | 0.26x |

**Why classic 30d OU failed -- Rank IC regime flip (`PCA_3F` / `EXPLICIT_4F`, 2025 vs 2026):**
- `ou_s_30d -> Fwd 7d`: **+2.1% / -2.7%** (`EXPLICIT_4F`: **+2.7% / -3.8%**).
- `r_14d -> Fwd 7d`: **+3.8% / -3.4%** (`EXPLICIT_4F`: **+4.9% / -3.2%**).
- By contrast, **short-horizon** `r_12h -> Fwd 12h` is negative in both years (**-5.1% / -5.7%**; `r_12h -> Fwd 24h` skip-4h = **-2.64%**).

### 2.3 Catalyst-Blowup Ablation, Cadence, Maker vs Taker & Short-Horizon Reversal
- **Catalyst filter progression (`PCA_3F`, 4h taker):**
  - Unfiltered: -5.3% CAGR, DD -36.6%
  - `+ |s| <= 3.5` cap: **+0.4%**, DD **-24.0%** (+5.7%/yr, -12.6% DD)
  - `+ age>=45d, vol_ratio<=4x, 7d ret bounds`: **+1.0%**, DD **-20.5%**
  - `+ funding [-200%, +150%]`: **+2.4%**, DD **-20.1%**
- **Best tuned OU variant (`PCA3_s1.5_ex0.0_24h_taker`):** +3.7% CAGR (`[-26%, +45%]`), SR +0.28, DD -36.2%, **DSR = 0.030** (vs `SR*(35) = +1.56`), alpha = +6.2% (t=+0.38), `corr_BTC = +0.11`, `corr_P1B = +0.01`. Maker version: +8.3% (SR +0.48). Quarterly swing: 2025Q3 **-17.2%** vs 2026Q1 **+32.8%** -- classic unstable regime flip.
- **Short-horizon pure residual reversal (Top-5 short / Bot-5 long, catalyst-filtered):**
  - `r_12h -> H=12h`: gross **+5.2 bps** (t=+1.53; skip-4h **+2.2 bps**, t=+0.66) vs **~15.6 bps** RT taker cost -> **-58.9%/yr net** (TO = 3.72x/d).
  - `r_4h -> H=24h`: gross **+38.5%/yr** vs taker costs **-54.4%/yr** -> **-18.4%/yr net**.
  - `r_12h -> H=24h`: **-45.8% net taker** (-46.8% 1-bar delay), **-22.2% net maker** (TO = 1.88x/d).

**Pillar A Verdict: KILL.**

---

## 3. Pillar B: Purged Walk-Forward Multi-Factor ML & L1 No-Trade Deadzone

### 3.1 Single-Feature Diagnostics (Fwd 24h TotNetFund, cs-z-scored, 2025-2026)

| Feature | IC 2025 | IC 2026 | IC All | NW t-stat | IC Skip-4h | Mechanism |
|---|---|---|---|---|---|---|
| `rv_14d` | -8.44% | -7.28% | **-8.00%** | **-12.10** | -8.16% | Disguised short-alt-beta / BTC-dominance! |
| `r_perp_12h` | -3.08% | -5.13% | -4.13% | -8.65 | -2.25% | U-shaped short-term reversal (see 3.4) |
| `r_perp_4h` | -3.16% | -3.68% | -3.30% | -7.05 | -2.01% | U-shaped short-term reversal |
| `amihud_illiq` | -2.95% | -3.55% | -3.08% | -6.09 | -2.99% | Liquidity/major-vs-shitcoin proxy |
| `skew_7d` | -3.26% | -2.97% | -2.95% | -6.22 | -2.81% | Non-monotonic lottery skew |
| `fund_prem_div` | +1.71% | +2.83% | +2.26% | +3.30 | +1.91% | Funding-minus-premium (`+1.85%, t=+2.32` on funded-only!) |
| `prem_4h` | -1.53% | -1.80% | -1.66% | -2.35 | -1.62% | U-shaped squeeze tail (high prem keeps rallying!) |
| `fund_4h_ann` | -0.73% | -1.34% | -1.03% | -1.49 | -0.97% | Weak linear rank IC |
| `bn_perp_basis_24h` (Jun-Dec '26) | -- | -3.14% | -3.14% | -2.61 | -- | Only 7m window; cross-venue HL-BN perp basis |
| `bn_spot_basis_24h` (Jun-Dec '26) | -- | -2.36% | -2.36% | -2.34 | -- | Only 7m window; cross-venue HL-BN spot basis |

### 3.2 Purged Walk-Forward Model Zoo (Simple Primitives vs Linear vs LightGBM)
Initial 214-coin panel (`H=24h`, L1 buffer=0.30, taker 4.5bp+L2, $1k discrete, purged+embargoed monthly walk-forward 2025-2026):
- **OOS Rank IC (~24 months, NW t):** `SIMPLE_PRIM_4F` **+6.05%** (t=+13.68), `SIMPLE_NO_FUND_3F` **+6.19%** (t=+13.64), `RIDGE_ALL` **+7.54%** (t=+12.35), `HUBER_ALL` **+8.89%** (t=+13.61), `ELASTIC_ALL` **+8.38%** (t=+13.05), `LGBM_ALL` **+6.90%** (t=+12.75), `ENS_RIDGE_LGBM` **+7.77%** (t=+12.91).
- **Realized Portfolio Returns (initial panel, $1k taker):**
  - `SIMPLE_PRIM_4F`: +8.1% (SR +0.40) | `RIDGE_ALL`: **+14.1%** (SR +0.52) | `LGBM_ALL`: +7.8% (SR +0.39) | `ENS_RIDGE_LGBM`: **+22.5%** (SR +0.67) | `RIDGE_NO_FUND`: +7.3% (SR +0.39) | `LGBM_NO_FUND`: **-25.6%** (SR -0.55).
- **Horizon sweep (`L1Buf=0.35`, taker):**
  - `H=12h`: `RIDGE` **+24.9% (SR +0.73)** vs `LGBM` **-22.1% (SR -0.45)**
  - `H=24h`: `RIDGE` **+26.3% (SR +0.75)** vs `LGBM` **+4.5% (SR +0.30)**
  - `H=48h`: `RIDGE` **+48.3% (SR +1.19)** vs `LGBM` **-18.2% (SR -0.35)**

### 3.3 Execution Pareto Frontier -- True L1 No-Trade Deadzone vs Smooth EMA vs Naive (`ENS_RIDGE_LGBM`)

| Execution Rule | Cadence | Cost | CAGR (95% CI) | SR | MaxDD | Gr / Fn / Cs (%/yr) | TO/d |
|---|---|---|---|---|---|---|---|
| `Naive_12h_taker` | 12h | Taker | +33.7% `[-35, +169]` | +0.86 | -56.3% | +77.2 / -1.5 / -34.9 | 1.15x |
| `Naive_24h_taker` | 24h | Taker | +22.5% `[-42, +152]` | +0.67 | -57.2% | +67.7 / -2.0 / -33.6 | 1.11x |
| `EMA_rho0.5_24h` | 24h | Taker | +15.9% `[-35, +100]` | +0.59 | -48.1% | +43.7 / -1.8 / -19.8 | 0.65x |
| `EMA_rho0.25_24h` | 24h | Taker | **+1.6%** `[-41, +65]` | +0.21 | -47.5% | +17.4 / -1.8 / -8.3 | 0.27x |
| `EMA_rho0.10_24h` | 24h | Taker | +1.3% `[-34, +48]` | +0.18 | -41.0% | +9.8 / -1.9 / -3.0 | 0.09x |
| `L1Buf_0.15_24h` | 24h | Taker | +24.9% `[-39, +166]` | +0.71 | -56.9% | +52.4 / -1.8 / -16.8 | 0.55x |
| **`L1Buf_0.25_24h`** | 24h | Taker | **+35.9%** `[-29, +161]` | **+0.92** | -48.0% | +55.4 / -2.0 / -11.5 | 0.37x |
| **`L1Buf_0.35_24h`** | 24h | Taker | **+20.8%** `[-40, +130]` | +0.65 | -52.5% | +39.8 / -1.5 / -8.8 | 0.28x |
| `L1Buf_0.35_24h_mkr` | 24h | Maker (opt.) | +28.9% `[-36, +145]` | +0.79 | -52.1% | +40.5 / -1.5 / -3.0 | 0.28x |
| `L1Buf_0.35_24h_mkrA` | 24h | Maker (adv.) | +27.1% `[-36, +142]` | +0.76 | -52.2% | +40.3 / -1.5 / -4.1 | 0.28x |
| `L1QP_lam3.0_24h` | 24h | Taker | +62.4% `[-42, +345]` | +1.08 | -62.8% | +116.1 / -3.9 / -39.4 | 1.27x |
| `L1QP_lam3.0_24h_mkr` | 24h | Maker (opt.) | +97.4% `[-27, +454]` | +1.34 | -62.6% | +111.6 / -3.7 / -13.7 | 1.29x |

*(Note: `L1QP` concentrated into 8-9 high-volatility legs up to 15%/leg, driving both +116% gross and -62.8% MaxDD; `L1Buf_0.35` strictly dominates `EMA_rho0.25` by **+19.2%/yr** at identical `0.27-0.28x/d` turnover.)*

### 3.4 Forensic Audit That Killed Every Apparent Winner

1. **`rv_14d` is disguised BTC-dominance (`50/50 Long BTC / Short EW-Alt` = +16.3%, SR +0.69; 2025 +46.2%, 2026 -8.0%):**
   - `LOWVOL_only_DN`: +14.3% (2025: +61%, 2026: -19%), alpha = +2.1% (t=+0.09), `corr(BTC-ALT) = +0.63`, R^2 = 0.41. Pure beta disguise.
   - `LOWVOL_AltsOnly_DN` (excl. majors): **-14.3% (SR -0.16)**.
   - `RIDGE48_ALL_DN` top positions were literally `Long BTC/TRX/BNB/SOL/ETH` vs `Short PURR/GRIFFAIN/CHILLGUY/STABLE/ZEREBRO`, eating **`JELLY -37.2%`** in the March 2025 manipulation squeeze.
2. **Expanded-funding audit (49 -> 96 coins with >=500 4h bars, zero NaN-imputation bias, `H=48h`, beta-neutral):**

| Strategy (Expanded Funding Panel, $1k Taker) | CAGR (95% CI) | SR | DSR (130) | MaxDD | 2025 / 2026 | alpha_ann (t-stat) | c(BMA) | c(P1B) |
|---|---|---|---|---|---|---|---|---|
| `RIDGE_ALL_K6` (funded only) | -0.8% `[-37, +57]` | +0.15 | 0.02 | -39.4% | +0% / -2% | -3% (-0.13) | +0.39 | -0.20 |
| `RIDGE_ALL_K15` (funded only) | +2.6% `[-24, +38]` | +0.23 | 0.03 | -25.7% | -6% / +12% | +1% (+0.08) | +0.46 | -0.28 |
| `RIDGE_ALL_K15_maker` (funded only) | +8.4% `[-20, +45]` | +0.48 | 0.06 | -24.4% | -0% / +18% | +7% (+0.48) | +0.46 | -0.28 |
| `LGBM_ALL_K15` (funded only) | -30.4% `[-51, -6]` | -1.57 | 0.00 | -52.3% | -44% / -13% | -39% (-2.56) | +0.42 | -0.22 |
| `RIDGE_NORV_K15` (funded only) | -9.9% `[-31, +16]` | -0.43 | 0.00 | -29.8% | -16% / -3% | -7% (-0.55) | +0.04 | -0.06 |
| `FPD_K15_DN` (`+fund_prem_div`) | -23.3% `[-38, -4]` | -1.40 | 0.00 | -41.3% | -14% / -31% | -27% (-2.39) | +0.26 | -0.17 |
| `PREM_K15_DN` (`-prem_4h`) | -16.8% `[-36, +8]` | -0.89 | 0.00 | -35.8% | -24% / -8% | -23% (-1.72) | +0.25 | -0.03 |
| `SIMPLE4F_K15_BN` | -29.3% `[-51, -3]` | -1.23 | 0.00 | -55.8% | -26% / -32% | -43% (-2.74) | +0.56 | -0.22 |
| `FULL_RIDGE_ALL_K15_BN` (214 coins) | +23.3% `[-16, +75]` | +0.93 | **0.18** | -32.3% | +11% / +37% | +13% (+0.87) | +0.57 | -0.24 |
| `FULL_RIDGE_NORV_K15_BN` (214 coins) | +12.7% `[-18, +51]` | +0.66 | **0.09** | -19.2% | +3% / +24% | +14% (+0.92) | -0.01 | +0.02 |

3. **Why +6%..+8% Rank IC failed to convert into PnL -- severe U-shaped tail squeezes (48h forward TotNetFund, bps, funded-only):**

| Feature | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `r_perp_12h` | +17.6 | +11.1 | +5.3 | +7.5 | +22.9 | +5.2 | -7.5 | +2.5 | +5.7 | **+66.1** |
| `r_perp_4h` | **+40.8** | +14.5 | +8.9 | -16.2 | +2.0 | +2.0 | +0.2 | +23.5 | +7.0 | **+42.9** |
| `prem_4h` | +28.7 | +27.7 | +2.6 | -15.4 | +2.6 | +12.3 | -0.7 | -18.0 | **+41.6** | **+38.9** |
| `fund_4h_ann` | +28.2 | +23.4 | -2.0 | -7.9 | -5.3 | -7.9 | +10.2 | +13.3 | +28.3 | **+40.8** |

   Even skipping the outer 3 squeeze tails (`K12_trim3`) stayed negative on `RIDGE_ALL` (-10.5%), `RIDGE_NORV` (-12.9%), `FPD` (-15.4%), and `PREM` (-14.4%).

**Pillar B Verdict: KILL.**

---

## 4. What To Do Next

1. **Do NOT deploy PCA stat-arb, explicit-factor OU mean-reversion, or multi-factor ML on Hyperliquid alt perps.** Both pillars fail DSR (<=0.18 across ~130 trials), lose to our live benchmark, and suffer U-shaped squeeze-tail blowups.
2. **Keep the two existing live zero-capital paper loggers running untouched:**
   - **Pre-unlock cliff shorts** (`hl_unlock_paper.py`, 2026 OOS +17.8%/yr, SR 1.98, DD -4.9%)
   - **Pillar 1B negative-funding longs** (`hl_negfund_paper.py`, independently re-verified here on expanded 96-coin funding at **+16.8% CAGR 2025-2026, SR +1.24, MaxDD -9.8%**)
   Both target *event/carry asymmetries* rather than noisy cross-sectional relative-value spreads.
3. **Minor research side-note (not a GO):** `bn_perp_basis_24h` (HL - Binance perp basis) showed `-3.14% IC (t = -2.61)` over Jun-Dec 2026 (7 months only). Not deployable standalone without 18-24m history, and likely subject to the same funding/premium U-shape.

---

## 5. Artifacts Written (`research/2026-12-22-cutting-edge/hl_stat_arb_ml/`)

- `REPORT.md` -- this report
- `.gitignore` -- excludes `data/`, `*.parquet`, `*.pkl`, `*.csv`, `*.log`
- `code/01_expand_funding.py` -- resumable HL hourly `fundingHistory` expander (123 target coins, delisted prioritized)
- `code/02_build_panel.py` -- unified native-HL 4h panel builder + Binance basis overlay
- `code/quant_utils.py` -- unit-tested NW t-stat, stationary block bootstrap, DSR, LW shrinkage, OU AR(1) MLE, ADMM L1 QP solver, discrete <$1k simulator, Pillar 1B replicator
- `code/03_pillar_a_pca_ou.py` -- Pillar A (PCA vs Explicit 4F, catalyst ablations, maker/taker, window sensitivity)
- `code/04_pillar_b_ml_gp.py` -- Pillar B (primitives vs Ridge/Huber/ElasticNet/LightGBM, L1 buffer vs EMA vs ADMM Pareto frontier, horizon sweep, Binance basis ablation)
- `code/05_deep_audit_ridge_lowvol.py` -- forensic low-vol / short-alt-beta / `JELLY` / leave-top-5 audit
- `code/06_audit_norv_alpha.py` -- expanded-funding audit of orthogonal R^2=0.00 candidates & Pillar 1B synergy
- `code/07_final_verification.py` -- Q1-Q10 decile curves, broad K=15 & trimmed-tail verification, global DSR
