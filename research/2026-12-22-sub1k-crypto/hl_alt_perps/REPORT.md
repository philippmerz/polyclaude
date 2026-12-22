# Hyperliquid Crypto-Alt Perp Mechanics (<$1k Bankroll Study)

**Date:** 22 December 2026  
**Scope:** Mechanically reproducible, no-LLM-in-the-loop strategies on Hyperliquid crypto-alt perpetuals deployable at a **$500–$1,000 bankroll** ($10–$50 legs, ≤15% max single position, ≤5% initial live tranche).  
**Code:** `code/` (`fetch_meta_and_candles.py`, `fetch_funding.py`, `build_panel.py`, `stats_utils.py`, `study1_extreme_funding.py`, `study2_xsec_funding.py`, `study3_spot_perp_carry.py`, `deep_audit.py`, `torture_test_survivors.py`, `verify_90coin_150d.py`).  
**Data:** `data/` (gitignored; fully rebuildable from public Hyperliquid `/info` API).

---

## 0. Executive Summary & Verdicts

| Pillar | Strategy Family | Verdict | Headline OOS (2026) Net Result | Mathematical Verdict |
|---|---|---|---|---|
| **1A** | Short Extreme Positive Funding (`>= +50%..+200%/yr`) | **KILL** | **-4.3% to -14.6% CAGR** (SR -0.26 to -0.72) | 2025 IS gains (+40–67%) were pure altcoin bear-market beta (`EW-Short-Alts = +26.9%` in 2025). Collapsed in 2026 OOS; 94.5% single-bar short-squeeze liquidation risk. |
| **1B** | **Dynamic BTC-Hedged Negative-Funding Carry/Reversion** (`DynLong <= -75%/yr`, exit `> 0%/yr`, BTC-hedged) | **PAPER-TEST** | **+26.7% CAGR** (SR **+1.16**, DD -13.1%, N=267); **2-Yr: +30.3% CAGR** (SR +1.30, 95% CI `[-2.6%, +79.9%]`, p=97.3%; per-trade **+94.9 bps**, CI `[+8.1, +193.8]` bps) | Collects **+21.4%/yr funding** + **+15.8%/yr alt-vs-BTC short-covering reversion** vs **-8.2%/yr taker+L2 costs**. Holds across 2025 IS (+33.8%, SR +1.44), 2026 OOS (+26.7%), 6/8 quarters, 86-coin Jul–Dec 2026 cross-check (+30.2%, SR +1.04), 4h execution delay (+20.4%), and 2× spread stress (+26.9%). Needs 30–60d pre-registered paper-test due to multiple-testing discipline. |
| **1C** | Unhedged or Extreme (`<= -150%..-400%/yr`) Negative-Funding Longs | **KILL** | **-1.5% to -13.5% CAGR** (86-coin unhedged: **-27.0%**) | Extreme `<= -150%/yr` negative funding reflects informed shorting / unlock / delisting death spirals where price drops (`-18% to -26%/yr`) overwhelm funding received (`+18% to +20%/yr`). |
| **2** | Cross-Sectional Funding Long-Short Dollar-Neutral Basket (Carry & Momentum) | **KILL** | Carry med: **-9.8% CAGR** (SR -0.12); Mom med: **-11.5% CAGR** (SR -0.27) | Hyperliquid cross-sectional funding is ~100% informationally efficient in expectation: in 2026 OOS, Carry earned **+22.3%/yr funding** and lost **-22.3%/yr adverse price drift** (exact 1:1 offset), leaving **-4.4%/yr** in taker+spread drag. |
| **3** | Delta-Neutral HL Spot + HL Perp Funding Carry | **KILL** | **+6.4% to +6.8% CAGR** (taker/maker) | Only **2 of 19** Spot–Perp overlap pairs (`PURR/USDC` $703k/d, `UZEC/USDC` $390k/d) have real spot liquidity; Tier 0 round-trip taker cost is **23–57 bps**; 1.5–2.0× capital buffer needed against +63%–+211% 7d short squeezes caps net ROE at ~2% over risk-free cash (~$15–$30/yr on <$1k). |

**Bottom line:** One genuine, mechanically reproducible sub-$1k lead survived every audit — **Pillar 1B (Dynamic BTC-Hedged Negative-Funding Carry/Mean-Reversion)** — warranting a **30–60 day pre-registered PAPER-TEST** (not immediate live deployment). Everything else is cleanly killed on real numbers.

---

## 1. Data, Universe, Cost Model & Anti-Lookahead Standards

### 1.1 Real Historical Data & Survivorship Audit
- **Primary 2-Year Survivorship-Free Panel (`panel_4h.pkl`):** **51 Hyperliquid perpetuals** (37 active spanning top-28 liquid coins + 4 micro-alts + Spot–Perp overlaps, plus **14 delisted perps** that traded in 2025–2026: `FTM, MYRO, HPOS, ORBS, NTRN, RDNT, PIXEL, LISTA, LAUNCHCOIN, REQ, kDOGS, YZY, NEIROETH, FXS`).
  - **Date range:** 4h OHLCV candles (`candleSnapshot`) + hourly `fundingRate` and mark-index `premium` (`fundingHistory`) spanning **2025-01-01 to 2026-12-22** (4,321 4h bars = 23.7 months).
  - **Strict chronological split:** **IS = 2025-01-01 to 2025-12-31** (2,190 bars); **OOS = 2026-01-01 to 2026-12-22** (2,131 bars).
  - **Benchmarks:**
    - IS (2025): BTC **-6.4% CAGR** (SR +0.07) | Equal-Weight Long Alts **-62.7% CAGR** (SR -0.70) | Equal-Weight Short Alts **+26.9% CAGR** (SR +0.70).
    - OOS (2026): BTC **-49.5% CAGR** (SR -1.25) | Equal-Weight Long Alts **-13.9% CAGR** (SR +0.11) | Equal-Weight Short Alts **-25.1% CAGR** (SR -0.11).
- **Broad Breadth Verification Panel (`verify_90coin_150d.py`):** **86 Hyperliquid perpetuals** (83 alt-perps) over **2026-07-10 to 2026-12-07** (901 4h bars = 150 days), combining cached hourly funding with freshly downloaded 4h candles to verify that results are not artifacts of the 51-coin universe.
- **Zero Lookahead:** All signals at bar `t` use strictly data available at `close[t]` (funding prints in `(t, t+4h]`). Positions enter at `close[t]` / `open[t+1]`, realize `ret[t+1] = close[t+1]/close[t] - 1` and funding `-w * fund_4h[t+1]` (Hyperliquid convention: positive funding = longs pay shorts). Delisted coins are force-closed at their final valid bar `close` paying exit taker fee + spread.

### 1.2 Exact Hyperliquid Tier 0 Fees & Live L2 Spreads (Measured 22 Dec 2026)
Verified directly from Hyperliquid Docs (`hyperliquid.gitbook.io/hyperliquid-docs/trading/fees`, Tier 0, <$5M 14d volume):
- **Perps Tier 0:** **4.5 bps taker / 1.5 bps maker** per side (9.0 bps RT taker / 3.0 bps RT maker).
- **Spot Tier 0:** **7.0 bps taker / 4.0 bps maker** per side (14.0 bps RT taker / 8.0 bps RT maker).
- **Live L2 Orderbook Spreads across all 178 active perps (`l2_spreads.csv`, $50 leg VWAP slippage):**

| Volume Rank | N Coins | Median 24h Vol ($M) | Median Spread (bps) | P90 Spread (bps) | Median $50 Buy Slip (bps) | Median $50 Sell Slip (bps) |
|---|---:|---:|---:|---:|---:|---:|
| 1–20 | 20 | $16.96M | 1.16 | 4.20 | 0.84 | 0.58 |
| 21–50 | 30 | $1.77M | 1.97 | 5.82 | 1.08 | 0.98 |
| 51–100 | 50 | $0.43M | 5.47 | 13.98 | 3.01 | 2.95 |
| 101–150 | 50 | $0.08M | 10.72 | 20.70 | 5.38 | 5.41 |
| 151–178 | 28 | $0.02M | 14.90 | 31.41 | 7.45 | 8.19 |

All primary backtests charge **4.5 bps taker + exact coin-specific empirical $50 half-spread** on both entry and exit (plus BTC hedge taker 4.5 bps + 0.5 bps half-spread when BTC-hedged). Minimum liquidity filter: trailing 7-day volume `>= $200k/day`.

---

## 2. Pillar 1: Extreme Funding-Rate Mean-Reversion / Contrarian Crowding

### 2.1 Why Shorting Extreme Positive Funding & Extreme Negative Longs Fail (KILL)
- **Shorting extreme positive funding (`Short_f4h >= +50%..+200%/yr`):**
  - Looked dazzling in 2025 IS (+40% to +67% CAGR, SR +1.26 to +1.60) purely because 2025 was an altcoin bear market (`EW-Short-Alts = +26.9%`, `EW-Long-Alts = -62.7%`).
  - **Collapsed in 2026 OOS:** `Short_f4h>=100%_H168h` fell from **+67.1% IS** to **-4.3% OOS** (SR -0.02, DD -24.5%); `Short_f4h>=50%_H24h` fell from **+60.7% IS** to **-14.6% OOS** (SR -0.54, DD -37.5%).
  - **Tail risk:** Worst single 4h bar adverse short squeeze was **+94.5%** — lethal for any leveraged isolated short.
- **Extreme negative funding longs (`<= -150%..-400%/yr`):**
  - In 2026 OOS, `DynLong <= -150%_ex0%` lost **-8.1% CAGR** (Price **-24.7%/yr**, Funding **+19.9%/yr**, Cost **-2.0%/yr**); `<= -200%_ex0%` lost **-9.7% CAGR** (Price **-26.1%/yr**, Funding **+18.8%/yr**).
  - Extreme negative funding (`< -150%/yr`) signals informed shorting / token unlock / delisting / exploit cascades where adverse price drift exceeds funding received.
- **Z-score negative funding (`Long_z <= -3.5_H24h`):**
  - Survived on the 51-coin panel (IS +33.3%, OOS +23.1%, SR +1.03), **but failed the 86-coin broad Jul–Dec 2026 cross-check** (Unhedged: **-34.2% CAGR**, SR -0.77, DD -34.9%; BTC-hedged 48h: **-43.3% CAGR**, SR -1.38). Rejected.

### 2.2 The Survivor: Dynamic BTC-Hedged Negative-Funding Carry/Reversion (`PAPER-TEST`)
**Rule:** Whenever an eligible alt-perp (trailing 7d vol `>= $200k/day`) prints trailing 4h annualized funding `<= -75%/yr`, enter **Long Alt + Short BTC** equal notional (**10% of account per leg** = $50–$100 on a $500–$1,000 account; max 10 slots; pilot tranche 5% per leg). **Exit dynamically** at the first 4h bar close where annualized funding normalizes `> 0%/yr` (or after max hold 7 days / 42 bars).

#### Parameter Neighborhood (51-Coin Survivorship-Free Panel, Taker 4.5bp + Empirical L2 Spread)

| Config | IS N (2025) | IS CAGR | IS SR | OOS N (2026) | OOS CAGR | OOS SR | OOS MaxDD | OOS Price | OOS Fund | OOS Cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `DynLong<=-50%_ex0%_BTC` | 544 | +38.8% | +1.39 | 441 | +33.3% | +1.29 | -15.0% | +16.9% | +26.3% | -11.4% |
| `DynLong<=-50%_ex-20%_BTC` | 691 | +28.2% | +1.22 | 550 | +32.2% | +1.36 | -15.2% | +19.7% | +25.0% | -14.3% |
| **`DynLong<=-75%_ex0%_BTC` (Primary)** | **334** | **+33.8%** | **+1.44** | **267** | **+26.7%** | **+1.16** | **-13.1%** | **+9.3%** | **+24.1%** | **-7.2%** |
| `DynLong<=-75%_ex-20%_BTC` | 406 | +18.5% | +0.99 | 314 | +25.4% | +1.21 | -14.4% | +10.2% | +22.9% | -8.4% |
| `DynLong<=-100%_ex0%_BTC` | 229 | +24.6% | +1.22 | 182 | +20.4% | +0.97 | -14.9% | +3.3% | +22.5% | -5.0% |
| `DynLong<=-150%_ex0%_BTC` | 129 | +25.9% | +1.48 | 107 | -1.5% | +0.01 | -16.8% | -17.0% | +20.2% | -3.1% |

#### Full Adversarial Audit of `DynLong<=-75%_ex0%_BTC` (2-Year Combined 2025–2026)

| Audit Check | CAGR | 95% Block-Bootstrap CI | Sharpe | MaxDD | N Trades | Notes |
|---|---:|---|---:|---:|---:|---|
| **Base (Taker 4.5bp + 1× L2 spr, Full 51)** | **+30.3%** | `[-2.6%, +79.9%]` (p=97.3%) | **+1.30** | -13.1% | 602 | Px +15.8%/yr, Fn +21.4%/yr, Cs -8.2%/yr; Avg gross **0.33×** |
| **Per-Trade Net Return** | **+94.9 bps** | **`[+8.1, +193.8]` bps** (p=98.7%) | — | — | 602 | Median +27.6 bps, WR 53.8%, Avg hold 47.8h |
| **Capped Entry (`-200% <= f <= -75%`)** | **+31.4%** | **`[+0.6%, +75.8%]`** (p=98.4%) | **+1.47** | -12.8% | — | Avoids extreme death spirals; IS +33.3% (SR 1.50), OOS +29.2% (SR 1.43) |
| **4-Hour Execution Delay (1-bar lag)** | **+20.4%** | `[-9.0%, +63.2%]` (p=92.0%) | +0.96 | -13.8% | — | IS +17.3%, OOS +23.7% — proves zero timestamp/lookahead artifact |
| **Broad 86-Coin Cross-Check (Jul–Dec 2026)** | **+30.2%** | `[-45.3%, +229.7%]` | **+1.04** | -12.5% | 166 | Px +4.6%/yr, Fn +38.7%/yr, Cs -12.5%/yr (Unhedged lost -27.0%) |
| **Survivorship Check (Active-Only 37)** | **+24.3%** | `[-6.4%, +68.2%]` | +1.10 | -13.1% | 549 | Delisted coins *helped* (+191.4 bps/trade across 55 trades) |
| **Liquid-Only (`$1M+/day` vol)** | **+18.6%** | `[-7.3%, +57.0%]` | +0.97 | -13.8% | 400 | Works on tight-spread liquid alts |
| **Blended Execution (3.0bp + 0.5× spr)** | **+34.6%** | **`[+0.5%, +85.9%]`** | +1.45 | -13.0% | 602 | Strictly positive 95% CI |
| **Maker Execution (1.5bp + 0 spr)** | **+38.9%** | **`[+3.5%, +92.1%]`** | +1.59 | -13.0% | 602 | Strictly positive 95% CI |
| **Stress Test (4.5bp + 2× L2 spr)** | **+26.9%** | `[-5.0%, +74.6%]` | +1.18 | -13.3% | 602 | Survives 2× spread widening |
| **Pilot Tranche (5% leg = $25–$50)** | **+14.9%** | `[-0.8%, +35.0%]` (p=97.3%) | +1.30 | **-6.7%** | 602 | Avg gross **0.17×**; compliant with ≤5% first-tranche rule |

- **Quarterly Stability (6 of 8 quarters positive):** `2025Q1: +13.2%`, `Q2: -6.8%`, `Q3: +1.4%`, `Q4: +25.5%`, `2026Q1: +10.2%`, `Q2: -2.6%`, `Q3: +0.9%`, `Q4: +16.4%`.
- **Concentration Audit:** Dropping the top 2 coins (`INIT`, `VVV`) still leaves **+58.8 bps/trade** across 505 trades; dropping the top 3 trades still leaves **+57.6 bps/trade**.
- **Liquidation & Margin Audit (<$1k):** Worst single-bar 4h adverse move on any long alt leg was **-42.8%** (P99: -26.3%). At 5%–10% leg sizing ($25–$100 notional on $500–$1,000 account, cross margin, avg gross 0.17×–0.33×, max gross 1.0×–2.0×), a -42.8% alt crash is a **-2.1% to -4.3% account drawdown** — zero liquidation risk.

---

## 3. Pillar 2: Cross-Sectional Funding Long-Short Dollar-Neutral Basket (KILL)

Tested 54 configurations across 6 signals (`f4h, f24h, f72h, f7d, p24h, f24h_z30d`), both directions (Carry = Long lowest / Short highest funding; Momentum = reverse), 3 rebalance cadences (24h, 72h, 168h), and hysteresis buffer bands (`K=5/8, Buffer=5/10/14`) at 1.0× gross leverage (0.5× long + 0.5× short).

| Direction (Median across 54 configs) | IS CAGR (2025) | IS SR | OOS CAGR (2026) | OOS SR | OOS Price | OOS Funding | OOS Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Carry (Long low / Short high funding)** | -38.8% | -1.19 | **-9.8%** | -0.12 | **-22.3%/yr** | **+22.3%/yr** | **-4.4%/yr** |
| **Momentum (Long high / Short low funding)** | +27.1% | +0.93 | **-11.5%** | -0.27 | **+22.3%/yr** | **-22.3%/yr** | **-4.4%/yr** |

**Exact mathematical failure reason:** Cross-sectional funding on Hyperliquid alt-perps is nearly 100% informationally efficient in expectation. In 2026 OOS, Carry's **+22.3%/yr** funding transfer was offset 1-for-1 by **-22.3%/yr** adverse price drift (and in 2025 IS, adverse drift was ~-60%/yr), leaving **-4.4%/yr** in taker + L2 spread drag (plus volatility drag). Even under optimistic 1.5 bps zero-spread maker execution, median OOS returns remain negative/flat. Confirmed on the 86-coin Jul–Dec 2026 panel (Carry median -15% to -30%, funding +25–33%/yr offset by -25–65%/yr price drift). **KILL.**

---

## 4. Pillar 3: Delta-Neutral HL Spot + HL Perp Funding Carry (KILL)

Audited all 19 Hyperliquid Spot–Perp overlap pairs (8 direct + 11 U-wrapped) using live Spot & Perp L2 orderbooks and Tier 0 fees (Spot 7.0/4.0 bp, Perp 4.5/1.5 bp):

| Spot Token | Perp | Spot 24h Vol | Spot Spr (bp) | Perp Spr (bp) | RT Taker Cost (bp) | 2025 Raw APR | 2026 Raw APR | Max 7d Rally |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `PURR/USDC` | PURR | $702.8k | 6.6 | 15.8 | 45.4 | +27.9% | +24.9% | **+130.9%** |
| `UZEC/USDC` | ZEC | $390.4k | 6.6 | 0.2 | 29.8 | -0.6% | +6.6% | **+211.1%** |
| `PUMP/USDC` | PUMP | $7.7k | 30.2 | 3.8 | 57.0 | +22.1% | +9.6% | +95.9% |
| `HYPE/USDE` | HYPE | $1.0k | 0.6 | 0.2 | 23.8 | +22.0% | +9.4% | +63.8% |
| `UBTC/UETH/USOL` | BTC/ETH/SOL | <$1k | 0.2–0.7 | 0.2–0.7 | 23.3–24.3 | +5.3%–10.6% | +1.0%–5.8% | +25%–53% |

**Exact mathematical failure reason:**
1. **Severe spot illiquidity:** Only **2 of 19** overlap pairs (`PURR`, `UZEC`) trade >$10k/day on HL Spot.
2. **Capital inefficiency & squeeze liquidation:** Shorting an alt perp against spot requires **$1.50–$2.00 of total capital per $1 notional** ($1 spot + $0.50–$1.00 perp margin) to survive +63% to +211% 7-day alt squeezes without liquidation. That cuts ROE to 50%–67% of raw funding APR.
3. **Portfolio net yield:** Dynamic 3-slot rotation across liquid overlap pairs at 1.5× capital buffer yields **+6.43% CAGR** (taker) / **+6.79% CAGR** (maker) in 2026 OOS — only **~2% over risk-free cash** (~$15–$25/yr on a $500–$1,000 bankroll), dominated by a single meme coin (`PURR`) with +131% weekly squeeze risk. **KILL.**

---

## 5. Pre-Registered Paper-Test Specification (Pillar 1B)

If Philipp approves a zero-risk **30–60 day paper-test** of Pillar 1B (`DynLong <= -75%_ex0%_BTC`):
- **Universe:** All active Hyperliquid alt-perps (excluding BTC, ETH, SOL) with trailing 7d volume `>= $200k/day` and live L2 spread `<= 15 bps`.
- **Cadence:** Evaluate every 4h bar close (`00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC`).
- **Entry:** Trailing 4h annualized funding `-200% <= ann_f4h <= -75%/yr` (or uncapped `<= -75%/yr` tracked in parallel). Enter **Long Alt + Short BTC** equal notional at **5% of account per leg** ($25 on $500 / $50 on $1,000; Hyperliquid min order = $10), max 10 concurrent slots (max gross 1.0×).
- **Exit:** First 4h close where `ann_f4h > 0%/yr`, or max hold **168h (42 bars)**, or delisting notice.
- **Paper-test graduation criteria (before live $25–$50 pilot):** Over ≥30 days and ≥30 paper trades logged with live L2 bid/ask fills and actual hourly funding prints, realized net return per trade `> +20 bps` (after 4.5 bps taker + live L2 half-spread) and realized funding + price attribution matching backtest sign.
