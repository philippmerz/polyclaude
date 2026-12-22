# On-Chain & Exchange Forced-Flow Events on Hyperliquid (<$1k Sub-Scale Quant Study)

**Date:** 2026-12-22  
**Venue / Cost Model:** Hyperliquid perpetuals (Tier 0 taker 4.5 bps/leg = 18.0 bps round-trip across 2 legs + live L2 orderbook half-spreads from `l2_spreads.csv` + exact hourly Hyperliquid funding rates, BTC-hedged 1:1).  
**Scope:** Strictly mechanical, zero-LLM, sub-$1k-native forced-flow strategies ($50–$100 legs, percentage-only fees).  
**Overall Verdict:** **KILL across all 4 mechanisms** as standalone strategies (one secondary finding: on-chain `sENA`/`EIGEN` 7-day cooldown expiries strongly confirm—but do not add OOS alpha independent of—our live pre-unlock cliff short logger `hl_unlock_paper.py`).

---

## Executive Summary

| # | Mechanism | Universe & Sample | Date Range | Headline All-Sample Net (95% Cluster CI) | IS (≤2025) Net | OOS (2026) Net (95% CI) | Funding Drag | Verdict |
|---|---|---|---|---|---|---|---|---|
| **1A** | **Staking Unbonding — Front-Run** (`[0,+7d]` pooled) | 5 assets (`ETH` Lido, `ENA` sENA, `EIGEN`, `AAVE`, `SOL`), N=133 | Nov 2024 – Dec 2026 | **−0.53%** `[−2.90%, +1.51%]` | −0.51% (N=71) | **−0.54%** `[−3.61%, +1.47%]` (N=62) | +0.01% | **KILL** |
| **1B** | **Staking Unbonding — Cooldown Expiry** (`[+5,+9d]/[+5,+10d]`, standalone ex-unlock) | `ENA` + `EIGEN` + `AAVE`, N=64 total (**N=42 standalone**, N=22 unlock-coincident) | Nov 2024 – Dec 2026 | All: +2.80% `[+0.25%, +5.01%]`<br>**Standalone: +1.86%** `[−0.67%, +4.02%]` | Standalone: +3.09% (N=26) | **Standalone: −0.14%** `[−4.13%, +3.98%]` (N=16)<br>Unlock-coinc: +6.45% `[+3.31%, +9.45%]` (N=12) | +0.01% | **KILL** (standalone; already captured by `hl_unlock_paper.py`) |
| **2** | **Airdrop Claim-Window Openings** (`[0,+3d]` & `[0,+7d]`, ≥7d pre-listed) | 23 HL perps (incl. 30 delisted-coin events), N=146 | May 2023 – Dec 2026 | `[0,+3d]`: **+0.33%** `[−1.51%, +1.96%]`<br>`[0,+7d]`: **+0.19%** `[−3.05%, +2.67%]` | +0.22% / +0.19% (N=139) | `[0,+7d]`: **+0.27%** `[−2.44%, +3.19%]` (N=6)<br>`[-1,+7d]`: **−1.58%** `[−4.49%, +1.16%]` | −0.15% to −0.37% | **KILL** |
| **3** | **CEX Delisting Drift** (Binance + OKX → HL) | 426 Binance HL-matched events (92 margin, 187 spot-pair control, 10 unique severe) + 27 OKX articles (1 HL delist) | May 2023 – Dec 2026 | Margin `+4h→+72h`: **+0.53%** `[−1.48%, +2.45%]`<br>Severe (N=10): **+10.84%** `[−0.87%, +24.42%]` | Margin: +0.56% (N=47)<br>Severe: +6.92% (med −4.78%, N=7) | Margin: **+0.50%** `[−1.16%, +2.14%]` (N=45)<br>Severe: **+19.99%** (N=3; 6/10 HL co-delisted) | −0.05% (margin), −0.64% avg (severe) | **KILL** |
| **4** | **Protocol Buyback / Burn Surges** (DefiLlama `dailyHoldersRevenue`) | 22 HL perps (17 pure protocol ex-L1 burns), 21,716 coin-days, 141 weeks | Jan 2024 – Dec 2026 | Pure `3d≥2×, H=7d`: **+0.53%** `[−1.11%, +2.54%]`<br>Weekly L/S: **+0.02%/wk** `[−0.62%, +0.69%]` | Event: +1.08% (N=202)<br>L/S: +13.3% CAGR (SR +0.56) | Event: **−0.44%** `[−2.23%, +1.44%]` (N=114)<br>L/S: **−27.3% CAGR (SR −1.15)** | −0.01% | **KILL** |

---

## Common Methodology & Execution Assumptions

- **Zero Survivorship Bias:** Delisted Hyperliquid perps are included in every mechanism (30 delisted-coin events in Mechanism 2; 48 delisted-coin events including 7/7 `futures_usdt` and 3/4 `spot_full_delist` in Mechanism 3).
- **Strict Causality:**
  - Mechanism 1 (ETH/SOL on-chain state): state queried at historical archive blocks; forward-fill onto daily UTC grid is strictly backward-looking (no future interpolation).
  - Mechanism 2 (Airdrop claims): restricted to HL perps listed at least 7 trading days prior to `T0`.
  - Mechanism 3 (Binance/OKX announcements): entries strictly at first bar opening `≥ T_announce + 4h` (and `+15m` where 5m data exists); never pre-announcement.
  - Mechanism 4 (DefiLlama `dailyHoldersRevenue`): 1-day reporting lag enforced (`close[t+1] → close[t+1+H]`) so day-`t` revenue is fully published before entry.
- **Exact Cost & Funding Model:** Round-trip taker fees = `4 × 4.5 bps = 18.0 bps` (enter/exit alt + enter/exit BTC hedge) + live L2 full spread on alt + BTC (`~20–35 bps` total round-trip), plus exact summed hourly Hyperliquid funding rates over the exact holding interval `(t_entry, t_exit]`.
- **Inference:** All 95% confidence intervals use cluster bootstrap (4,000 resamples clustered by year-month `YYYY-MM`, or by event date for Mechanism 3 severe delistings) to account for cross-sectional correlation. Chronological split is fixed at **IS ≤ 2025-12-31** vs **OOS = 2026-01-01 to 2026-12-22**.

---

## Mechanism 1: On-Chain Staking Unbonding Queues — **KILL** (Standalone)

### Data & Contracts Pulled
- **Ethereum Mainnet Archive RPC (`05b_pull_eth_gentle.py`):** 761/761 daily snapshots (`2024-11-22` to `2026-12-22`, sampled every 2 days and causally forward-filled) querying:
  - **Lido WithdrawalQueue** (`unfinalizedStETH()`): median 20,858 stETH, P90 154,333, max 613,375.
  - **Ethena `sENA` 7-Day Cooldown Silo** (`ENA.balanceOf(silo)` & `sENA.totalAssets()`): median 41.9M ENA queued, max 320.1M.
  - **EigenLayer `EIGEN` Strategy** (`totalShares()`): median 401.3M, range 212.7M–473.9M.
  - **Aave Safety Module `stkAAVE`** (`totalSupply()`): median 2.69M, range 1.95M–3.03M.
- **Solana Trillium Epoch API (`05_pull_unbonding_queues.py`):** Epoch-boundary net active-stake changes matched to HL `SOL` daily candles & funding (`2024-04-01` to `2026-12-22`).

### Stage 1 Results: Front-Run Windows (`[0, +5d]` / `[0, +7d]`, Short Alt / Long BTC)

| Asset & Signal | Window | All N | All Net (95% CI) | Gross | Funding | WR | IS (≤2025) | OOS (2026) (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ETH` Lido queue ≥ 2× 30d-med | `[0,+5d]` | 44 | −0.10% `[−1.78, +1.40]` | +0.01% | +0.08% | 59.1% | −0.15% (15) | −0.07% `[−1.03, +0.77]` (29) |
| `ETH` Lido queue ≥ 3× 30d-med | `[0,+7d]` | 28 | −0.43% `[−2.68, +1.48]` | −0.35% | +0.11% | 57.1% | −2.13% (8) | +0.25% `[−0.88, +1.30]` (20) |
| `ENA` sENA silo ≥ 1.5× 30d-med | `[0,+7d]` | 21 | −5.37% `[−15.20, +1.36]` | −5.24% | +0.07% | 47.6% | +1.29% (10) | −11.43% `[−29.83, −1.18]` (11) |
| `ENA` sENA 3d jump ≥ +2% staked | `[0,+7d]` | 15 | −3.35% `[−14.29, +6.70]` | −3.02% | −0.13% | 66.7% | −4.91% (11) | +0.94% `[−17.03, +11.83]` (4) |
| `EIGEN` 3d unstake ≥ 1.0% | `[0,+7d]` | 25 | −0.79% `[−5.98, +3.41]` | −0.43% | −0.03% | 60.0% | +2.42% (8) | −2.29% `[−8.63, +2.45]` (17) |
| `AAVE` stkAAVE 7d drop ≥ 1.0% | `[0,+7d]` | 20 | +2.19% `[−1.34, +5.92]` | +2.31% | +0.06% | 65.0% | +2.44% (15) | +1.41% `[−2.64, +4.77]` (5) |
| `SOL` epoch net drop > 2M SOL | `[0,+3d]` | 56 | +0.30% `[−0.71, +1.46]` | +0.50% | −0.01% | 57.1% | +0.28% (39) | +0.37% `[−0.74, +1.89]` (17) |
| `SOL` epoch net drop > 2M SOL | `[0,+7d]` | 49 | +0.87% `[−0.71, +2.59]` | +1.08% | −0.03% | 65.3% | +0.96% (35) | +0.65% `[−1.24, +3.24]` (14) |
| **POOLED Front-Run (`ETH+ENA+EIGEN+SOL`)** | `[0,+7d]` | **133** | **−0.53%** `[−2.90, +1.51]` | −0.32% | +0.01% | 59.4% | −0.51% (71) | **−0.54%** `[−3.61, +1.47]` (62) |

### Stage 2 Self-Audit: Why Cooldown Expiry (`[+5,+9d]` / `[+5,+10d]`) Looked Good — And Why It Was Killed
Initial inspection of the **exact 7-day cooldown expiry** windows for `ENA` (`[+5,+9d]`, +3.30% / +3.76% net, +4.39% over unconditional −0.63% non-signal days), `EIGEN` (`[+5,+10d]`, +2.56% net, +1.83% over +0.73% non-signal days), and `AAVE` (`[0,+7d]`, +2.19% net, +3.04% over −0.86% non-signal days) looked genuinely promising:
- **Pooled 3-coin expiry (N=64):** **+2.80% `[+0.25%, +5.01%]`** (IS +2.89%, OOS26 +2.69%); survived 2× costs (+2.56% `[+0.02%, +4.77%]`), leave-one-coin-out (+2.40% to +3.08%), and showed a textbook physical lag peak on `ENA+EIGEN` (`lag +0..+4d` negative/flat → `lag +5d = +3.08%`, `+6d = +1.88%`, `+7d = +0.57%`, `+9d = −2.03%` rebound). Calendar-time $1k simulation ($100/leg) produced **+8.54% CAGR, Sharpe 1.43, MaxDD −5.14%** (OOS26: **+8.20% CAGR, Sharpe 1.91, MaxDD −2.76%**).

**However, the unlock-overlap audit (`11_unbonding_expiry_audit.py`) exposed the true driver:**
- **Unlock-coincident expiry (`±7d` of a scheduled DefiLlama cliff unlock, N=22):** **+4.59% `[+0.30%, +8.57%]`** (IS +2.37%, **OOS26 N=12 = +6.45% `[+3.31%, +9.45%]`**, WR 72.7%).
- **Standalone on-chain unbonding (`near_unlock=False`, N=42):** **+1.86% `[−0.67%, +4.02%]`** (IS N=26 = +3.09%, **OOS26 N=16 = −0.14% `[−4.13%, +3.98%]`**).

**Mathematical Diagnosis:** Stakers/insiders unbond `sENA` and `EIGEN` right around scheduled cliff unlocks; once those unlock-coincident events are removed, **standalone on-chain unbonding has zero OOS edge (−0.14%)**. Verdict: **KILL** as an independent strategy (at most a future confirmation/sizing overlay on top of `hl_unlock_paper.py`).

---

## Mechanism 2: Airdrop Claim-Window Openings on Already-Listed HL Perps — **KILL**

### Data & Design (`10_airdrop_claims_backtest.py`)
To avoid cherry-picking famous TGE airdrops (which mostly lack pre-T0 perps anyway), we extracted every airdrop/retroactive/season/claim cliff from the cached DefiLlama universe (`dl_cliff_events_raw.csv`: 274 raw rows across 42 HL coins) and required the HL perp to be **already listed ≥7 trading days before `T0`**. This yielded **146 tradable events across 23 HL coins** (including 30 delisted-coin events; 2023: 13, 2024: 62, 2025: 64, 2026: 7).

### Results (Short Token / Long BTC, Exact Hourly HL Funding + Taker Fees & L2 Spreads)

| Tier | Window | All N | All Net (95% CI) | Gross | Funding | WR | IS (≤2025) | OOS (2026) (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **All Airdrop Claims** | `[0d, +3d]` | 146 | **+0.33%** `[−1.51%, +1.96%]` | +0.73% | −0.15% | 58.9% | +0.22% (139) | +2.48% `[−0.06%, +5.01%]` (7) |
| **All Airdrop Claims** | `[0d, +7d]` | 145 | **+0.19%** `[−3.05%, +2.67%]` | +0.81% | −0.37% | 53.8% | +0.19% (139) | +0.27% `[−2.44%, +3.19%]` (6) |
| **All Airdrop Claims** | `[−1d, +7d]` | 145 | **+0.84%** `[−2.86%, +3.66%]` | +1.52% | −0.43% | 55.9% | +0.94% (139) | **−1.58%** `[−4.49%, +1.16%]` (6) |
| *Pre-Claim Control* | `[−7d, 0d]` | 146 | *+3.97%* `[+1.37%, +6.26%]` | +4.79% | −0.58% | 69.2% | +4.19% (139) | −0.47% `[−5.48%, +4.94%]` (7) |
| **Material (≥1% unlocked)** | `[0d, +7d]` | 53 | **+0.22%** `[−4.05%, +3.83%]` | +0.99% | −0.52% | 54.7% | +0.19% (51) | +1.11% (2) |
| **Large (≥3% unlocked)** | `[0d, +3d]` | 28 | **−0.44%** `[−6.41%, +4.69%]` | +0.00% | −0.16% | 60.7% | −0.62% (26) | +1.81% (2) |
| **Large (≥3% unlocked)** | `[0d, +7d]` | 28 | **+0.45%** `[−5.38%, +5.63%]` | +1.09% | −0.35% | 57.1% | +0.40% (26) | +1.11% (2) |
| *Large Pre-Claim Control* | `[−7d, 0d]` | 28 | *+10.44%* `[+6.60%, +13.88%]` | +11.36% | −0.64% | 82.1% | +11.11% (26) | +1.71% (2) |

**Mathematical Diagnosis:** 100% of the airdrop selling pressure is front-run *before* `T0` (`[−7d, 0d]` earns +3.97% overall and +10.44% on ≥3% claims). Once the claim window opens at `T0`, post-claim gross drift (+0.73% to +0.81%) is consumed by negative short funding (−0.15% to −0.52%) and taker/spread costs (~0.25%), leaving statistically zero net alpha. Moreover, recurring already-listed airdrop claims largely dried up in 2026 (only 7 events). Verdict: **KILL**.

---

## Mechanism 3: CEX Delisting Forced-Liquidation Drift (Binance & OKX → Hyperliquid) — **KILL**

### Data Pulled (`03_delist_extract.py`, `04_delist_pull_hl.py`, `06_delist_analyze.py`, `06b_delist_audit_severe.py`)
- **Binance Announcements (`catalogId=161`, May 2023 – Dec 2026):** 426 deduplicated HL-tradable events across 5 categories:
  - `spot_pair_removal` (control — e.g. removing BTC/FDUSD pair while USDT stays): 261 events (127 coins, 22 HL-delisted)
  - `margin` delistings: 143 events (94 coins, 14 HL-delisted)
  - `futures_secondary` (COIN-M / BUSD): 11 events (10 coins)
  - **Severe (`futures_usdt` + `spot_full_delist`):** 17 raw HL-matched announcements → 6 not listed on HL prior to announcement → **11 tradable announcements = 10 unique coin-dates** (`PNUT` had both USDT-perp and spot delisting 6h apart on 2026-12-15).
- **OKX Announcements (`okx_delistings_raw.json`):** 27 delisting/migration articles; only 5 matched HL coins (2 EEA migrations `OM`/`FXS`, 1 ticker migration `RNDR`, 1 expiry-futures removal `ETC`, and only **1** actual spot delisting `BSV` on 2025-06-30). Too sparse to form a sample.

### Results: Margin Delistings vs. Spot-Pair-Removal Control (Short Alt / Long BTC, Strictly Causal `+4h` Entry)

| Category | Window | All N | All Net (95% CI) | Gross | Funding | IS (≤2025) Net | OOS (2026) Net (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Margin Delist** | `+4h → +24h` | 93 | +0.17% `[−1.04%, +1.76%]` | +0.51% | −0.02% | — | — |
| **Margin Delist** | `+4h → +72h` | 92 | **+0.53%** `[−1.48%, +2.45%]` | +0.89% | −0.05% | +0.56% `[−3.08%, +3.47%]` (47) | **+0.50%** `[−1.16%, +2.14%]` (45) |
| **Margin Delist** | `+4h → +168h` | 92 | **+0.61%** `[−2.38%, +3.26%]` | +1.07% | −0.15% | −0.54% `[−6.28%, +3.28%]` (47) | **+1.82%** `[−1.34%, +5.07%]` (45) |
| **Spot-Pair Removal (Control)** | `+4h → +72h` | 188 | **−0.86%** `[−2.60%, +0.66%]` | −0.47% | −0.09% | −1.92% `[−5.32%, +0.90%]` (70) | **−0.24%** `[−2.05%, +1.33%]` (118) |
| **Spot-Pair Removal (Control)** | `+4h → +168h` | 187 | **+0.75%** `[−1.91%, +2.83%]` | +1.31% | −0.26% | −0.59% `[−6.11%, +3.91%]` (70) | **+1.55%** `[−0.74%, +3.27%]` (117) |

### Audit of All 10 Unique Severe Binance Delistings (`+4h → min(+168h, last_HL_bar)`, `06b_delist_audit_severe.py`)

| Date (UTC) | Type | Coin | Hold (h) | HL Co-Delisted? | Gross | Funding | Net |
|---|---|---|---:|:---:|---:|---:|---:|
| 2024-02-06 | `spot_full` | `XMR` | 144h | Yes (+257h) | −5.66% | −0.55% | **−6.49%** |
| 2024-11-29 | `fut_usdt` | `ORBS` | 163h | No | −17.20% | +0.61% | **−16.87%** |
| 2024-11-29 | `fut_usdt` | `LOOM` | 163h | No | −8.06% | +2.77% | **−5.57%** |
| 2024-12-06 | `fut_usdt` | `MAVIA` | 160h | No | +21.58% | +0.26% | **+21.56%** |
| 2024-12-18 | `spot_full` | `BLZ` | 91h | **Yes (+96h)** | +21.02% | −0.05% | **+20.69%** |
| 2025-04-08 | `spot_full` | `BADGER` | 73h | **Yes (+78h)** | −3.02% | −1.48% | **−4.78%** |
| 2025-09-22 | `fut_usdt` | `NEIROETH` | 69h | **Yes (+73.5h)** | +38.23% | +1.96% | **+39.92%** |
| 2026-04-24 | `fut_usdt` | `VINE` | 163h | No | +6.51% | +0.46% | **+6.70%** |
| 2026-06-25 | `fut_usdt` | `IP` | 84h | **Yes (+89h)** | +19.91% | −1.52% | **+18.11%** |
| 2026-12-15 | `fut_usdt` | `PNUT` | 42h | **Yes (+46.8h)** | +39.30% | −3.87% | **+35.15%** |

- **Aggregate (10 unique events, 9 date clusters):** Mean **+10.84%**, median +12.41%, **95% cluster CI `[−0.87%, +24.42%]`** (crosses zero), WR 60.0%.
- **IS 2024–2025 (N=7):** Mean +6.92%, **median −4.78%**, **WR 42.9%**.
- **OOS 2026 (N=3):** Mean +19.99% (3 events total in a full year).
- **Why KILL:** (1) Margin delistings have zero excess return over the spot-pair-removal control (+1.82% vs +1.55% at +168h OOS; CI spans zero). (2) Severe delistings fail statistical significance (`[−0.87%, +24.42%]`), had a negative IS median (−4.78%, 42.9% WR), occur only ~3×/year (impossible to diversify short-squeeze tail risk like `ORBS −16.87%` at <$1k), and **6 of 10 events were co-delisted by Hyperliquid itself within 42h–96h**, exposing a live trader to forced oracle settlement and collapsing orderbooks.

---

## Mechanism 4: Protocol Buyback / Burn Flow Surges — **KILL**

### Data & Design (`07_pull_buybacks.py`, `08_buybacks_backtest.py`)
Pulled DefiLlama `dailyHoldersRevenue` for all 22 matching Hyperliquid perps (17 pure protocol buybacks/fee-shares excluding 5 L1 base-fee burns `ETH, SOL, TRX, AVAX, POL`) merged with HL 1d candles and exact hourly funding: **21,716 coin-days** (`2024-01-01` to `2026-12-22`), with a strict 1-day publication lag (`close[t+1] → close[t+1+H]`).

### Results (Long Alt / Short BTC)

| Strategy / Cohort | Signal & Hold | All N | All Net (95% CI) | Gross | Funding | IS (≤2025) Net | OOS (2026) Net (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|
| **All 22 Coins** | `surge_3d ≥ 2×`, `H=3d` | 554 | **−0.06%** `[−0.66%, +0.63%]` | +0.17% | −0.02% | +0.33% (356) | **−0.75%** `[−1.52%, −0.03%]` (198) |
| **All 22 Coins** | `surge_3d ≥ 2×`, `H=7d` | 404 | **+0.44%** `[−0.99%, +2.12%]` | +0.68% | −0.02% | +1.02% (263) | **−0.65%** `[−2.10%, +0.96%]` (141) |
| **All 22 Coins** | `surge_7d ≥ 2×`, `H=7d` | 290 | **−0.05%** `[−1.71%, +2.08%]` | +0.18% | −0.02% | +0.41% (191) | **−0.93%** `[−2.69%, +0.81%]` (99) |
| **Pure Protocol (17 ex-L1)** | `surge_3d ≥ 2×`, `H=3d` | 422 | **−0.12%** `[−0.87%, +0.69%]` | +0.12% | −0.01% | +0.29% (266) | **−0.80%** `[−1.76%, +0.10%]` (156) |
| **Pure Protocol (17 ex-L1)** | `surge_3d ≥ 2×`, `H=7d` | 316 | **+0.53%** `[−1.11%, +2.54%]` | +0.77% | −0.01% | +1.08% (202) | **−0.44%** `[−2.23%, +1.44%]` (114) |
| **Pure Protocol (17 ex-L1)** | `surge_3d ≥ 3×`, `H=7d` | 214 | **+0.52%** `[−1.50%, +3.03%]` | +0.75% | −0.01% | +1.19% (137) | **−0.66%** `[−2.85%, +1.39%]` (77) |
| **Pure Protocol (17 ex-L1)** | `surge_7d ≥ 2×`, `H=7d` | 229 | **−0.07%** `[−2.00%, +2.41%]` | +0.15% | −0.00% | +0.34% (150) | **−0.85%** `[−3.12%, +1.26%]` (79) |
| **Cross-Sectional Weekly L/S** | Long Top-3 / Short Bot-3 | 141 wks | **+0.02%/wk** `[−0.62%, +0.69%]`<br>(CAGR −3.2%, SR +0.03) | +0.17%/wk | −0.01%/wk | +0.33%/wk<br>(**+13.3% CAGR, SR +0.56**, 91 wks) | **−0.55%/wk** `[−1.39%, +0.25%]`<br>(**−27.3% CAGR, SR −1.15**, 50 wks) |

**Mathematical Diagnosis:** 12 of 18 event-study cells are negative in 2026 OOS (with `All 22, surge_3d≥2×, H=3d` significantly *negative* at `−0.75% [−1.52%, −0.03%]`), and the weekly cross-sectional L/S basket flips from +13.3% CAGR IS to **−27.3% CAGR (SR −1.15) OOS**. Protocol fee/buyback surges occur during local spikes in speculative volume and attention; entering after the 1-day reporting lag buys exhaustion rather than persistent buyback drift. Verdict: **KILL**.

---

## Reproducibility

All scripts live under `research/2026-12-22-sub1k-creative/forced_flows/code/` (raw data in `data/` is gitignored):
- Mechanism 1: `05_pull_unbonding_queues.py`, `05b_pull_eth_gentle.py`, `09_unbonding_backtest.py`, `11_unbonding_expiry_audit.py`
- Mechanism 2: `10_airdrop_claims_backtest.py` (uses cached DefiLlama & HL files from `research/2026-12-22-sub1k-crypto/token_unlocks/data/`)
- Mechanism 3: `01_discover_and_pull.py`, `03_delist_extract.py`, `04_delist_pull_hl.py`, `04b_delist_backfill_4h1d.py`, `06_delist_analyze.py`, `06b_delist_audit_severe.py`
- Mechanism 4: `07_pull_buybacks.py`, `08_buybacks_backtest.py`, `08b_buybacks_backfill.py`
