# Hyperliquid TSMOM, Volatility-Managed Trend & Breakout Study (<$1k Bankroll)

**Date:** 23 December 2026  
**Status / Verdict:** **KILL (standalone alpha claim) / WATCH (crisis-alpha diversifier only — optional zero-capital paper track)**  
**Code:** `code/` (`01_fetch_extra_data.py`, `02_run_trend_study.py`, `03_deep_audit.py`, `audit_loggers.py`)  
**Results:** `results/` (`grid_28_variants.csv`, `benchmarks.csv`, `stress_tests.csv`, `quarterly_returns.csv`, `sensitivity_caps.csv`, `summary_meta.json`)  
**Data:** `data/` (gitignored; reuses `hl_stat_arb_ml/data/panel_4h_unified.pkl` + incremental HL public API majors 1d & missing Top-20 funding)

---

## 0. Executive Summary & Brutally Honest Verdict

**Headline verdict:** **Do NOT deploy standalone capital.** Across **28 pre-declared, low-turnover mechanical trend variants** on Hyperliquid native crypto perpetuals (strict causality: signal at daily `close[t]` -> entry at `open[t+1]`, exact Tier 0 fees 4.5 bps taker / 1.5 bps maker, live L2 empirical half-spreads, exact hourly HL funding, survivorship-free with 45 delisted perps included):

- **0 / 28** variants clear **DSR >= 0.95** (best OOS DSR = **0.696**, best Full DSR = **0.892**).
- **0 / 28** variants have an **OOS 95% week-cluster bootstrap CI strictly above zero** (only **1 / 28**, `B10_EMA_10_30_LS`, clears CI90 `[+2.3%, +77.9%]` OOS; only **2 / 28** clear Full CI90: `A_TSMOM_ENS_LS` `[+0.2%, +34.8%]` and `A_TSMOM_ENS_LF` `[+2.9%, +30.5%]`).
- **0 / 28** variants clear **OOS BTC regression `alpha_t >= 2.0`** (best OOS `alpha_t = +1.13`).

**Why the headline 2026 OOS numbers look tempting — and why we still refuse a live GO:**  
In **2026 OOS**, BTC perpetual crashed **-52.4% CAGR** (`-47.1%` in 2026Q4 alone), `EW_TOP10` fell **-36.4%**, and `EW_TOP20` fell **-44.6%**. Every **Long-Short (LS)** trend rule profited heavily from shorting the secular bear market (**median LS OOS CAGR = +26.8%**, vs **median Long-Flat (LF) OOS CAGR = +2.4%**):

| Candidate | IS CAGR (SR) | 2026 OOS CAGR (SR) | OOS MaxDD | OOS CI90 / CI95 | OOS DSR (28) | OOS `alpha_t` | `corr_BTC` | Full CAGR (SR) | Discrete $500 / $1k OOS |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| **`B10_EMA_10_30_LS`** | +5.8% (0.37) | **+44.9% (1.59)** | -14.9% | `[+2.3%, +77.9%]` / `[-4.3%, +85.8%]` | 0.696 | +1.13 | -0.45 | +21.6% (0.96) | +44.3% / +44.8% |
| **`B10_TSMOM_ENS_LS`** | +8.5% (0.52) | **+29.8% (1.32)** | -12.2% | `[-4.6%, +62.9%]` / `[-10.4%, +70.7%]` | 0.592 | +0.87 | -0.41 | +17.4% (0.89) | +31.6% / +29.9% |
| **`A_TSMOM_ENS_LS`** | +12.3% (0.68) | **+28.6% (1.21)** | -13.6% | `[-6.6%, +61.5%]` / `[-11.9%, +68.7%]` | 0.547 | +0.75 | -0.41 | +16.6% (0.84) | +27.3% / +28.6% |
| **`A_TSMOM_14d_LS`** | +9.2% (0.49) | +39.6% (1.36) | -18.8% | `[-7.6%, +82.6%]` / `[-14.8%, +91.1%]` | 0.606 | +0.98 | -0.34 | +17.0% (0.76) | +38.6% / +40.4% |
| **`A_TSMOM_ENS_LF`** | +22.4% (1.48) | +3.4% (0.32) | -7.1% | `[-19.6%, +31.8%]` / `[-23.3%, +38.1%]` | 0.219 | +1.03 | +0.48 | +16.7% (1.17) | +3.3% / +3.2% |
| **`BM_BTC_PERP`** | +28.5% (0.77) | -52.4% (-1.25) | -57.7% | — | — | — | +1.00 | -2.6% (0.18) | — |
| **`BM_EW_TOP10`** | -21.8% (0.16) | -36.4% (-0.29) | -57.9% | — | — | — | — | -28.6% (-0.02) | — |
| **`BM_CASH_4.5`** | +4.5% (0.00) | +4.5% (0.00) | 0.0% | — | — | — | 0.00 | +4.5% (0.00) | — |

*(Note: IS for Universe A = `2023-07-01..2025-12-31` (915d); IS for Universe B = `2024-10-09..2025-12-31` (449d); OOS for all = `2026-01-01..2026-12-21` (355d). `SR*_OOS(28) = 1.09`, `SR*_Full(28) = 0.53`. Uninvested cash earns 0% in strategy runs.)*

**The reality check:**
1. **Regime-dependent crisis convexity, not unconditional alpha:** In **2024** (bull + summer chop), `A_TSMOM_ENS_LS` **lost -3.9%** because **-6.0%/yr funding drag** wiped out its +5.3% price edge. In **2025** (choppy sideways/bear), `B10_EMA_10_30_LS` **lost -5.2%** and `B10_TSMOM_ENS_LS` was flat (**+0.7%**). In **2026** (-52% BTC bear), **~70% of LS profits came from the short side** (`B10_EMA_10_30_LS`: Long +8.6%, Short +30.6%; `B10_TSMOM_ENS_LS`: Long +7.3%, Short +20.4%).
2. **Genuine structural merits (if kept on WATCH as a crisis-alpha hedge alongside Pillar 1B):**
   - Extremely **low turnover & cost drag**: `B10_EMA_10_30_LS` = **11.1x/yr** (**-1.08%/yr** fee+spread), `B10_TSMOM_ENS_LS` = **23.3x/yr** (**-2.29%/yr**), `A_TSMOM_ENS_LS` = **23.2x/yr** (**-2.16%/yr**).
   - **Zero lookahead / delay fragility:** 1-day delayed entry (`open[t+2]`) leaves `B10_EMA_10_30_LS` at **+43.4% (SR 1.57)**, `B10_TSMOM_ENS_LS` at **+27.2% (SR 1.22)**, and `A_TSMOM_ENS_LS` at **+27.8% (SR 1.17)**.
   - **Zero <$1k / min-notional trap:** Discrete `$500` and `$1,000` simulations with HL's `$10` minimum leg & rebalance threshold closely match (or slightly *beat* via noise reduction!) continuous returns.
   - **Cross-margin liquidation safety:** Even during **-70% to -74%** single-4h adverse wicks on held Top-10 coins, max single-leg portfolio hit was only **-1.8% to -3.2%**.
   - **Clean coin attribution (no meme fluke):** Top contributors over the full sample for `B10_EMA_10_30_LS` and `B10_TSMOM_ENS_LS` were **ETH, BTC, SOL, ZEC, PUMP/XRP**; for `A_TSMOM_ENS_LS`, **SOL (+24.3%), ETH (+20.9%), BTC (+16.7%), HYPE (-1.0%)**.

**Bottom line:** Kill as a standalone alpha pitch (fails DSR, CI95, and `alpha_t`). Only consider **zero-capital paper tracking** of `B10_EMA_10_30_LS` or `A_TSMOM_ENS_LS` if Philipp explicitly wants a **crisis-alpha / bear-market diversifier** to pair with `Pillar 1B` long-alt carry.

---

## 1. Pre-Flight Reality Check, Data Integrity & Cost Model

### 1.1 Datasets & Survivorship-Free Universe
- **Universe A (Majors, extended 1d):** `BTC, ETH, SOL` from `2023-05-01..2026-12-21` (1,331 days, 1h HL funding merged seamlessly from `2023-05-12..2026-12-21`) + `HYPE` from `2024-12-05..2026-12-21` (enters after listing age >= 30d). Cross-check against 4h-resampled `panel_4h_unified.pkl` (`2024-10-09..2026-12-21`): daily return correlation = **0.9922** (`+19.2%` vs `+17.4%` CAGR).
- **Universe B (All HL Perps, resampled 4h -> 1d UTC):** **214 perpetuals** (`2024-09-10..2026-12-21`, 833 days), including **45 delisted/ended-early perps**.
  - Strictly ex-ante Top-N selection by **trailing 30d average daily USD volume** and **listing age >= 30d** evaluated at `close[t]`.
  - Delisted coins actually selected ex-ante: **Top-10 = `['FTM', 'TON']`** (both 100% funding-covered); **Top-20 = `['AI16Z', 'FTM', 'IP', 'LAUNCHCOIN', 'MKR', 'OM', 'TON', 'VINE']`** (all 8/8 100% funding-covered). Delisted coins are force-closed on their final valid bar `close` paying exit taker fee + half-spread.
  - Incremental hourly funding fetched for missing Top-20-ever coins (`extra_top20_fund_4h.pkl`, 2.1 MB) pushed active-slot funding coverage to **93.91% (Top-10)** and **93.35% (Top-20)**.

### 1.2 <$1,000 Arithmetic & Pre-Flight Constraint Math
- **Bankroll:** `$500` and `$1,000` discrete sims; HL `$10` min leg & min rebalance notional (2% of `$500`, 1% of `$1,000`).
- **Max single leg cap:** **15%** (`$75` max on `$500`, `$150` max on `$1,000`).
  - *Structural consequence on Majors A:* With only 3–4 eligible majors, `<=15%/leg` mechanically caps max gross exposure at **0.45x (3 majors) to 0.60x (4 majors)** (avg gross **0.35x–0.55x**). Unconstrained memo (`33%/leg, 1.0x gross cap`) is reported separately below.
- **Target vol:** `40% ann` inverse-vol weighted (`sigma_i` = 30d lagged daily vol, floored at 20% ann), portfolio gross cap **1.00x** base (**1.50x** sensitivity memo).
- **Exact Costs:** HL Tier 0 taker **4.5 bps/side** (maker **1.5 bps/side** sensitivity) + coin-specific live L2 half-spread from `l2_spreads.csv` (fallback 5.0 bps half-spread if missing; 0 missing across Top-20-ever).
- **Turnover & Fee Drag Pre-Flight:** At `10x–27x/yr` one-way turnover on liquid Top-10/Majors (half-spreads `0.1–2.0 bps`), annual cost drag is only **-0.9% to -2.5%/yr** — **10x cheaper** than high-turnover 4h stat-arb!
- **Funding Drag Pre-Flight:** In 2026 (bear/flat), net funding drag on LS trend was mild (**-0.5% to -1.0%/yr**). In 2024 (bull), net funding drag on `A_TSMOM_ENS_LS` hit **-6.04%/yr** — a real drag that matters in prolonged bull markets.
- **Liquidation Safety:** At `<=1.0x` gross cap and `<=15%` single-leg cap, worst daily portfolio loss across all 28 base variants was mild; even **-69.9% to -74.0%** single-4h coin wicks caused at most **-1.79% to -3.21%** portfolio impact (`B10_TSMOM_ENS_LS`, `B10_EMA_10_30_LS`).

---

## 2. Full Pre-Declared 28-Variant Grid Results (Sorted by OOS Sharpe)

*All 28 variants included in DSR (`SR*_OOS = 1.09`, `SR*_Full = 0.53`).*

| Variant | IS CAGR | IS SR | OOS CAGR | OOS SR | OOS SR_ex | OOS MDD | OOS DSR | OOS `alpha_t` | `corr_BTC` | OOS Px | OOS Fund | OOS Cost | Turn/yr | Gross |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `B10_EMA_10_30_LS` | +5.8% | 0.37 | **+44.9%** | **1.59** | 1.41 | -14.9% | 0.696 | +1.13 | -0.45 | +42.3% | -0.9% | -1.1% | 11.1x | 0.50x |
| `A_TSMOM_14d_LS` | +9.2% | 0.49 | +39.6% | 1.36 | 1.19 | -18.8% | 0.606 | +0.98 | -0.34 | +40.1% | -0.5% | -2.5% | 27.2x | 0.55x |
| `B10_TSMOM_ENS_LS` | +8.5% | 0.52 | +29.8% | 1.32 | 1.11 | -12.2% | 0.592 | +0.87 | -0.41 | +31.6% | -0.9% | -2.3% | 23.3x | 0.35x |
| `B10_TSMOM_ENS_LS_FUND50` | +8.0% | 0.52 | +28.9% | 1.29 | 1.08 | -12.2% | 0.580 | +0.83 | -0.41 | +30.6% | -0.6% | -2.3% | 23.4x | 0.34x |
| `A_TSMOM_ENS_LS_FUND50` | +9.5% | 0.58 | +28.6% | 1.21 | 1.01 | -13.6% | 0.547 | +0.75 | -0.41 | +30.4% | -0.5% | -2.2% | 23.2x | 0.39x |
| `A_TSMOM_ENS_LS` | +12.3% | 0.68 | +28.6% | 1.21 | 1.01 | -13.6% | 0.547 | +0.75 | -0.41 | +30.4% | -0.5% | -2.2% | 23.2x | 0.39x |
| `A_DON_14_7_LS` | -5.4% | -0.15 | +26.8% | 1.12 | 0.93 | -17.2% | 0.511 | +0.64 | -0.43 | +27.9% | -0.5% | -0.9% | 9.6x | 0.42x |
| `A_TSMOM_60d_LS` | +6.0% | 0.36 | +28.5% | 1.09 | 0.91 | -13.5% | 0.496 | +0.64 | -0.39 | +30.4% | -0.6% | -1.3% | 13.7x | 0.55x |
| `A_EMA_10_30_LS` | +9.6% | 0.49 | +26.4% | 1.02 | 0.85 | -21.5% | 0.472 | +0.56 | -0.41 | +28.5% | -0.7% | -0.9% | 9.8x | 0.56x |
| `B20_TSMOM_ENS_LS` | +5.9% | 0.42 | +18.0% | 0.93 | 0.71 | -12.9% | 0.433 | +0.39 | -0.46 | +21.8% | -1.0% | -2.3% | 22.6x | 0.32x |
| `A_TSMOM_30d_LS` | +16.1% | 0.74 | +22.3% | 0.91 | 0.73 | -17.0% | 0.425 | +0.49 | -0.35 | +26.0% | -0.6% | -1.9% | 20.6x | 0.55x |
| `A_TSMOM_7d_LS` | +0.5% | 0.14 | +18.6% | 0.78 | 0.61 | -18.4% | 0.376 | +0.39 | -0.33 | +24.5% | -0.4% | -3.6% | 39.0x | 0.55x |
| `A_TSMOM_14d_LF` | +17.8% | 1.01 | +11.2% | 0.69 | 0.43 | -9.5% | 0.337 | +1.54 | +0.52 | +15.2% | -1.7% | -1.2% | 13.2x | 0.26x |
| `A_DON_30_15_LS` | +3.8% | 0.28 | +12.5% | 0.61 | 0.43 | -18.4% | 0.316 | +0.11 | -0.41 | +15.8% | -0.6% | -0.7% | 7.0x | 0.39x |
| `B10_TSMOM_ENS_LF` | +9.8% | 0.81 | +6.8% | 0.57 | 0.22 | -7.9% | 0.295 | +1.26 | +0.46 | +9.8% | -1.3% | -1.0% | 10.1x | 0.15x |
| `A_DON_20_10_LS` | -0.9% | 0.06 | +8.7% | 0.47 | 0.28 | -20.4% | 0.268 | -0.02 | -0.39 | +12.6% | -0.6% | -0.8% | 8.6x | 0.40x |
| `A_TSMOM_60d_LF` | +15.6% | 0.82 | +6.8% | 0.47 | 0.20 | -11.6% | 0.266 | +1.27 | +0.51 | +10.3% | -1.8% | -0.5% | 5.9x | 0.25x |
| `A_EMA_10_30_LF` | +17.8% | 0.95 | +6.7% | 0.47 | 0.20 | -11.7% | 0.266 | +1.31 | +0.53 | +10.2% | -1.9% | -0.4% | 3.9x | 0.26x |
| `B10_TSMOM_30d_LS` | +12.3% | 0.60 | +6.3% | 0.36 | 0.19 | -24.2% | 0.233 | -0.09 | -0.36 | +13.2% | -1.3% | -2.4% | 24.2x | 0.55x |
| `A_TSMOM_ENS_LF` | +22.4% | 1.48 | +3.4% | 0.32 | -0.02 | -7.1% | 0.219 | +1.03 | +0.48 | +6.5% | -1.3% | -1.0% | 10.3x | 0.17x |
| `A_TSMOM_30d_LF` | +21.3% | 1.12 | +4.0% | 0.32 | 0.05 | -13.1% | 0.221 | +1.17 | +0.54 | +8.2% | -1.8% | -0.9% | 9.7x | 0.28x |
| `B20_TSMOM_ENS_LF` | +4.5% | 0.46 | +2.4% | 0.26 | -0.13 | -9.2% | 0.202 | +0.91 | +0.45 | +5.4% | -1.4% | -0.9% | 9.2x | 0.12x |
| `A_TSMOM_7d_LF` | +13.2% | 0.81 | +2.4% | 0.22 | -0.03 | -13.3% | 0.192 | +1.06 | +0.54 | +7.4% | -1.7% | -1.8% | 19.0x | 0.24x |
| `B10_DON_20_10_LF` | +4.0% | 0.33 | +0.8% | 0.12 | -0.18 | -12.5% | 0.169 | +0.78 | +0.46 | +3.9% | -1.6% | -0.5% | 5.1x | 0.19x |
| `A_DON_14_7_LF` | +9.4% | 0.64 | -0.6% | 0.02 | -0.33 | -9.9% | 0.144 | +0.68 | +0.48 | +2.0% | -1.4% | -0.4% | 4.4x | 0.19x |
| `A_DON_20_10_LF` | +9.3% | 0.64 | -3.6% | -0.20 | -0.54 | -10.8% | 0.102 | +0.48 | +0.50 | -1.0% | -1.4% | -0.4% | 4.0x | 0.20x |
| `B10_TSMOM_30d_LF` | +11.0% | 0.64 | -6.1% | -0.24 | -0.47 | -18.9% | 0.096 | +0.48 | +0.52 | -1.2% | -2.1% | -1.1% | 11.6x | 0.27x |
| `A_DON_30_15_LF` | +12.3% | 0.80 | -7.0% | -0.46 | -0.78 | -15.0% | 0.065 | +0.13 | +0.46 | -4.7% | -1.3% | -0.3% | 3.2x | 0.19x |

**Key takeaway on the Funding-Aware Overlay (`FUND50`):** Skipping longs paying `>+50%/yr` or shorts paying `<-50%/yr` **did not improve returns**. It left `A_TSMOM_ENS_LS` identical in 2026 OOS (`+28.6%`) and dragged Full CAGR down (`+16.6% -> +14.5%`); on `B10_TSMOM_ENS_LS` it slightly reduced OOS (`+29.8% -> +28.9%`) and Full (`+17.4% -> +16.8%`).

**Key takeaway on `LF` & Donchian:** All 6 Donchian variants and nearly all Long-Flat rules failed OOS (`-7.0%..+11.2%`). Even `A_TSMOM_ENS_LF` (highest Full-sample SR `1.17`, DSR `0.892`, `alpha_t +2.42`) collapsed from `+22.4%` IS to `+3.4%` OOS (**-0.6%** with 1d delay!).

---

## 3. Regime, Calendar-Year, Quarterly & Adversarial Stress Tests

### 3.1 Calendar-Year Breakdown (Reveals Exact Regime Dependency)
- **`A_TSMOM_ENS_LS` (`2023-07..2026-12`):** `2023H2`: **+31.3%** (px +32.9%, fn -4.1%, cs -0.7%) | `2024`: **-3.9%** (px +5.3%, fn **-6.0%**, cs -1.8%) | `2025`: **+6.0%** (px +12.0%, fn -1.6%, cs -1.9%) | `2026`: **+27.7%** (px +29.6%, fn -0.5%, cs -2.1%).
- **`B10_EMA_10_30_LS` (`2024-10..2026-12`):** `2024Q4`: **+13.0%** (L +18.4%, S -5.7%) | `2025`: **-5.2%** (L -2.6%, S -0.5%) | `2026`: **+43.5%** (L +8.6%, S **+30.6%**). Full ann: Long +11.1%, Short +11.1%.
- **`B10_TSMOM_ENS_LS` (`2024-10..2026-12`):** `2024Q4`: **+9.7%** (L +9.1%, S +0.6%) | `2025`: **+0.7%** (L +3.4%, S -0.8%) | `2026`: **+28.9%** (L +7.3%, S **+20.4%**). Full ann: Long +9.0%, Short +9.1%.

### 3.2 Quarterly Breakdown (2025 Q1 .. 2026 Q4)

| Strategy | 2025Q1 | 2025Q2 | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 | 2026Q4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BM_BTC_PERP` | -14.0% | +26.6% | +2.8% | -24.8% | -22.8% | -14.7% | +39.5% | -47.1% |
| `BM_EW_TOP10` | -45.6% | +45.3% | +18.4% | -44.7% | -21.2% | -4.7% | +74.0% | -50.7% |
| `A_TSMOM_ENS_LS` | +2.0% | +2.8% | -1.2% | +2.4% | -1.8% | +10.1% | +1.9% | +15.9% |
| `A_TSMOM_ENS_LF` | -2.0% | +9.5% | +5.9% | -3.1% | -4.9% | +3.7% | +8.5% | -3.5% |
| `B10_TSMOM_ENS_LS` | +1.5% | -3.8% | -0.5% | +3.6% | -2.2% | +6.6% | +8.5% | +14.0% |
| `B10_EMA_10_30_LS` | +3.6% | -3.4% | -4.5% | -0.7% | -8.0% | +11.8% | +13.4% | +23.0% |
| `B20_TSMOM_ENS_LS` | +0.6% | -4.4% | -2.1% | +5.3% | -1.0% | +3.3% | +4.8% | +9.6% |

### 3.3 Stress Tests & Discrete $500 / $1,000 Simulations (2026 OOS)

| Strategy | Base Taker 1x | 1d Delay (`open[t+2]`) | 2x Spread | Maker (1.5bp, 0 spr) | Discrete $500 ($10 min) | Discrete $1,000 ($10 min) |
|---|---:|---:|---:|---:|---:|---:|
| `B10_EMA_10_30_LS` | +44.9% (1.59) | +43.4% (1.57) | +44.8% (1.59) | +46.0% (1.62) | +44.3% (**$714.48**) | +44.8% (**$1,433.67**) |
| `B10_TSMOM_ENS_LS` | +29.8% (1.32) | +27.2% (1.22) | +29.5% (1.31) | +31.9% (1.39) | +31.6% (**$652.85**) | +29.9% (**$1,289.44**) |
| `A_TSMOM_ENS_LS` | +28.6% (1.21) | +27.8% (1.17) | +28.5% (1.21) | +30.5% (1.28) | +27.3% (**$632.34**) | +28.6% (**$1,277.49**) |
| `A_TSMOM_14d_LS` | +39.6% (1.36) | +32.2% (1.15) | +39.5% (1.36) | +42.0% (1.42) | +38.6% (**$686.72**) | +40.4% (**$1,391.19**) |
| `B20_TSMOM_ENS_LS` | +18.0% (0.93) | +17.9% (0.94) | +17.7% (0.92) | +19.9% (1.01) | +22.7% (**$609.98**) | +20.7% (**$1,201.25**) |
| `A_TSMOM_ENS_LF` | +3.4% (0.32) | **-0.6% (0.02)** | +3.4% (0.32) | +4.1% (0.37) | +3.3% ($516.16) | +3.2% ($1,031.05) |

### 3.4 Cap Sensitivity Memo (Non-DSR Reference Only)
- `A_TSMOM_ENS_LS_33cap_1x` (33% leg cap, violates 15% cap): OOS **+52.8% (SR 1.60, MDD -15.9%)**, Full **+25.1% (SR 0.98, MDD -27.7%, worst day -7.7%)**.
- `B10_TSMOM_ENS_LS_1.5x` (1.5x gross cap): OOS **+43.0% (SR 1.28, MDD -17.9%)**, Full **+24.7% (SR 0.89, MDD -20.7%, worst day -9.3%)**.
- `B20_TSMOM_ENS_LS_1.5x`: OOS **+26.4% (SR 0.93, MDD -19.0%)**, Full **+15.6% (SR 0.66, MDD -20.1%, worst day -7.8%)**.

---

## 4. Deliverable 2 — Read-Only Surgical Paper-Logger Audits (`code/audit_loggers.py`)

*No frozen specs (`SPEC.md`, `SPEC_v2_pathmodel.md`, `hl_paper_spec.json`), loggers, or log files were modified.*

### 4.1 Audit 2(a): Touch-Strangle `SPEC_v2_pathmodel.md` Offline Score
- **Hash verification:** `empirical_fair.py` SHA256 prefix = `d40e74c3a83903b1` (**exact match** to spec).
- **Log inventory:** `candidates.jsonl` has **999 rows** (`live=836`, `backfill=163`; `primary=165`, `secondary=834`); `outcomes.jsonl` has **1 row**.
- **Deduplicated live rows** (first row per `(slot, market_id, mode)`): **797 rows** across 25 slots (`2026-12-16T00:00Z..2026-12-22T21:00Z`), **89 primary 4-coin rows** (all 89 pass `0.40<=p<0.90`, `coarse_touch=False`, `tau_h>=6h`, and all 89 have fillable $10 NO ask books).
- **Exact RV note:** `kllong_*.npz` ends `2026-12-14 23:59Z`, so trailing 7d 1m RV and touch verification for Dec 16–23 used live read-only Binance 1m klines (`BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT`).
- **Frozen gate `g >= 0.10` result:**
  - **Qualifying legs:** **8 legs** (8 unique markets; identical under fee-inside-walk cost sensitivity).
  - **Weeks:** **2 entry-weeks** (`2026-W51`, `2026-W52`) / **2 end-weeks** (far below the 8-week kill / 12-week pass bars).
  - **Open vs Settled (as of 2026-12-23 08:58 CET):** **6 settled** (5 expired untouched/touched on `2026-12-21T05:00Z`, 1 early-touched on `xrp weekly up $0.8` ending `2026-12-28T05:00Z`), **2 open** (BTC monthly `$40k down` and `$37.5k down`, ending `2027-01-01T05:00Z`).
  - **Settled returns per $:** `+1.2101`, `+0.7886`, `+1.0726`, `+1.3124`, `-1.0000`, `-1.0000` -> **unweighted settled mean = +39.7%/$** (`2026-W51` 5-leg mean = **+67.7%/$**; `2026-W52` 1 early-touch leg = **-100.0%/$**).
  - *Diagnostic reference only:* `g >= 0.06` yields 14 legs (9 settled, mean **+8.8%/$**, 5 open); `g >= 0.03` yields 16 legs (10 settled, 6 open).

### 4.2 Audit 2(b): `hl_negfund_paper.py` Selection, Ranking, `capped=` Label & `INIT` Floor Audit
- **Why did `INIT` at `ann_f4h = -2912.4%` pass on `2026-12-23T04:00:00Z`?**
  - **Intentional spec design, NOT a leak into primary variants:** `notes/hl_paper_spec.json` defines **4 variants**:
    - `primary_capped_filtered` & `primary_capped_raw`: **`-200% <= ann_f4h <= -75%`** (matches `hl_alt_perps` Pillar 1C death-spiral filter). **`INIT` had `in_capped_band=False` on all 6 logged bars and was EXCLUDED from both primary variants.**
    - `shadow_uncapped_filtered` & `shadow_uncapped_raw`: **`min_ann_f4h: null, max_ann_f4h: -0.75`** (intentionally mirrors original `DynLong <= -75%` with no lower floor as a live shadow comparison). `INIT` **only** entered the two shadow variants (at `2026-12-22T08:00:00Z`, `ann=-4129.7%`, `spr=10.81bp`, still open).
- **What does `capped=2/4/5` mean in the log line?**
  - **It does NOT mean slot-capped!** It logs `n_signals_capped`, the count of signals inside the `[-200%, -75%]` funding band. Open positions across all 6 bars only reached 4–5 of `max_concurrent_slots=10`, so the 10-slot cap has never triggered yet.
- **Ranking / tie-breaking when signals exceed `max_concurrent_slots=10`:**
  - `hl_negfund_paper.py` sorts **most negative funding first** (`raw_entry_cands.sort(key=lambda x: x[1])`). This **matches** the backtest (`study1_extreme_funding.py` lines 151–155: `score = abs(fund[t, j]); cands.sort(reverse=True)`). *Flag:* For `shadow_uncapped_*`, if slots ever fill up, this prioritizes extreme `-3000%` death spirals over moderate `-100%` carry.
- **Two genuine operational bugs found (reported, NOT fixed):**
  1. **Skipped 4h bar:** `2026-12-23T00:00:00Z` was skipped (8h gap from `2026-12-22T20:00Z` to `2026-12-23T04:00Z`) because `main()` only evaluates `last_completed_4h_bar_end_ms(now_ms)` without backfilling missed bars.
  2. **Universe jump `65 -> 102`:** Qualifying universe jumped at `2026-12-22T16:00:00Z` when `vol7d_cache` refreshed.
- **Current paper-logger state (as of `2026-12-23T08:01Z`):** All 4 variants have `equity=$995.54` (4 closed trades); primary variants hold 4 open (`AERO, GALA, KAITO, TRUMP`); shadow uncapped variants hold 5 open (same 4 + `INIT`).
