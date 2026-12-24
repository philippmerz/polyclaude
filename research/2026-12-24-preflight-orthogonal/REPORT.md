# Adversarial Pre-Flight Red-Team & Lighter Empirical Audit — 3 Orthogonal <$1k Candidates

**Date:** Thursday, 24 December 2026 (~14:05–14:30 CET / 13:05–13:30 UTC; note Christmas Eve — US cash equities pre-market / early close at 19:00 CET)
**Capital regime:** <$1,000 discrete accounts ($50–$100 legs, ≤15% max single bet)
**Residency / compliance:** Netherlands (EU / MiCA / Ksa awareness; no US-only venues, no KYC-blocked EU venues)
**Live Benchmarks (fetched 2026-12-24 14:05 CET / 13:05 UTC):**
- **Hyperliquid HLP Vault (passive, zero-code, diversified):** **`8.20% APR`** (live HL API `vaultDetails`, `apr = 0.081967`, TVL `$136.59M`, 7d PnL `+$431.8k`, 30d PnL `+$815.5k`, all-time PnL `+$141.93M`)
- **Base Aave v3 USDC (passive reference):** `~3.51% APR` (per task hurdle)

---

## Executive Verdict Table

| # | Candidate | Pre-Flight Gate | Post-Audit Verdict | Decisive Live Number |
|---|---|---|---|---|
| **1** | **Hyperliquid HIP-3 Equity/RWA Perps (`xyz`)** | **KILL (PRE-FLIGHT)** | **KILL** | Growth-mode RT taker is genuinely cheap (`~1.8 bps` fee + `0.14–1.43 bps` spread), **but** 29-wk weekend→Monday reopening fade is dead (**`-5.7 bps/wk, t=-0.17`** pooled 7-major US eq/idx; `|wknd|>50b`: `-39.2 bps, t=-0.76`), and extreme funding reversion (`|APR|>40%`, 120d) yields only `0.0–3.2 bps/day` funding drowned by `108–788 bps` equity SD (worst `-1,500` to `-2,342 bps`; `104/141` active assets `noCross`). |
| **2a** | **Paradex (Zero-Fee Retail Tier)** | **KILL (PRE-FLIGHT)** | **KILL** | Exchange volume collapsed to **`~$6M/day`** (`$441.13` 24h fees on DefiLlama Dec 24; `BTC $3.39M`, `ETH $2.14M`, `SOL $19.9k`, alts `$0–$274/day`). Split-book trap: Pro API book is `20–1,288 bps` wide (+ `2 bps` one-way API fee); Retail `/interactive` book has `300ms` submit/cancel bumps and `6.3–23.0 bps` spreads on SOL/alts (5–15× wider than Lighter). |
| **2b** | **Lighter (zk-rollup, 0% / 0% Standard Tier)** | **PASS PRE-FLIGHT** | **KILL (EMPIRICAL AUDIT — NO SURVIVING EDGE)** | Live economics genuinely beat HL: **0%/0% fee**, `$1.93B/day` vol across 215 perps, `$10` min notional, NL/EU unrestricted per ToS, `0.02–3.4 bps` L2 RT spread at `$100`. **However**, full causal backtest + **5-year Binance Futures OOS audit (2022–2026, 15,031 trades)** kills every fee-killed candidate: `S1 TS-Rev 4h o2o` drops from `+14.59 bps (t=+1.75)` on Jun–Dec 2026 to **`+1.41 bps` gross / `-0.60 bps` net (`t=-0.01`)** over 2022–2026 (long/short flipped with bear/bull regimes). `S4 LT-vs-BN/HL` basis (`t=+19.09` on `c2c`!) was an **asynchronous stale-print artifact** — on executable `o2o`, single-leg collapses to `-1.36 bps (t=-0.89)`, and 2-leg hedged loses `-7.79 bps (t=-19.77)` to the `9.6 bps` hedge fee. |
| **3a** | **Pendle Boros (Funding-Rate Swaps)** | **KILL (PRE-FLIGHT)** | **KILL** | 40 active markets (Arbitrum). Non-USD₮0 markets use `WBTC/WETH/HYPE/BNB` collateral (100% unhedged crypto delta unless hedged elsewhere). Main USD₮0 market (`HL-BTC-29JAN2027`, 35.5d) prices fixed **`7.20%–7.40%`** vs actual HL **90d realized `7.79%` / 30d `6.67%`** (efficiently priced within `±0.6% APR`), while `$1` entrance fee (`10–20 bps` on `$500–$1k`) + `0.20%/yr` settlement fee (× leverage) + taker fee (`0.49 bps` notional) + Arbitrum gas eat any small edge. Alt/HIP-3 markets (`HYPE`, `xyzBRENTOIL`) have `$0` 24h volume and up to `4.91% APR` spreads. |
| **3b** | **On-Chain L2/Solana LST & Stablecoin Depegs** | **KILL (PRE-FLIGHT)** | **KILL** | Across 2 years (2024-12-25 to 2026-12-24), clean majors almost never depeg >50 bps: `USDC`, `USDT`, `DAI`, `sUSDe/USDe` = **0 days** >30 bps on DefiLlama daily; Binance 1h `USDCUSDT` = **0 hrs** >30 bps; `WBETHETH` = **1 episode (2 hrs/yr)**; `BNSOLSOL` = **1 episode (1 hr/yr)**; `USDe/USD` = 8 hourly wicks >50 bps, **all closing back within ±14 bps inside the same hour**. Higher-frequency discounts (`FDUSD`, `-26 bps` persistent Dec 2026) carry real fundamental/deprecation risk (Venus deprecation). Idle capital in Aave (`3.51%`) cannot beat HLP (`8.20%`) on 1–2 events/yr. |

**Bottom line: 0 of 3 candidates survive to paper trading.** One sub-venue (**Lighter**) cleared all paper pre-flight hurdles and triggered the full empirical backtest + 5-year OOS audit, which cleanly refuted the "zero-fee revives short-horizon alpha" thesis.

---

## Candidate 1: Hyperliquid HIP-3 Equity/RWA Perps — **KILL (PRE-FLIGHT)**

### Live Dec 2026 Market & Fee Verification
- **Live DEX inventory (`perpDexs` at 2026-12-24 13:06 UTC):** 10 HIP-3 builder DEXs exist; only 4 show non-zero 24h volume:
  - `xyz` (XYZ): **160 assets, `$2.29B` 24h vol, `$4.55B` OI** (`134` growth mode, `118` isolated-only/`noCross`)
  - `io` (EntropyIO): 34 assets, `$45.2M` 24h vol, `$75.6M` OI (`28` growth mode, `18` iso-only)
  - `para` (Paragon): 41 assets, `$8.5M` 24h vol, `$9.7M` OI (`27` growth mode, `30` iso-only)
  - `mkts` (Markets By Kinetiq): 24 assets, `$115k` 24h vol; `flx`, `vntl`, `hyna`, `km`, `abcd`, `cash` all showed `$0` vol/OI.
- **Exact HIP-3 fee formula (official Hyperliquid Docs, Tier 0 base = `4.5 bps` taker / `1.5 bps` maker):**
  - Non-growth mode (`deployerFeeScale = 1.0`): `2×` base = **`9.0 bps` one-way taker (`18.0 bps` RT)**, `3.0 bps` one-way maker (`6.0 bps` RT).
  - **Growth mode enabled** (131/141 active HIP-3 assets with vol >`$100k/day`; protocol fee cut by **90%**, deployer fee share capped 0–100%): at `deployerFeeScale = 1.0` (`xyz` live setting), effective taker ≈ `0.45 + 0.45 = 0.90 bps` one-way (**`~1.80 bps` RT taker**), maker ≈ `0.15 + 0.15 = 0.30 bps` one-way (**`~0.60 bps` RT maker**).
- **Live L2 spreads at `$100` size (`xyz`, 2026-12-24 13:06 UTC — US equity pre-market on Christmas Eve):**
  - `xyz:SP500` `0.14 bps` (`$264M` vol, `$485M` OI, 50× lev), `xyz:XYZ100` `0.36 bps` (`$290M` vol, `$708M` OI), `xyz:SOXL` `0.25 bps` (`$91M` vol, `noCross`), `xyz:CL` `0.25 bps` (`$45M` vol), `xyz:GOLD` `0.27 bps` (`$50M` vol, **growth mode off**), `xyz:SILVER` `0.24 bps` (`$48M` vol), `xyz:AAPL` `0.29 bps` (`$16.5M` vol), `xyz:NVDA` `1.43 bps` (`$146M` vol), `xyz:USAR` `8.19 bps` (`$13.9M` vol, `noCross`).
- **Margin constraint:** **104 of 141** active HIP-3 markets (vol >`$100k`) are `noCross` + 3 `strictIsolated` (**76% isolated-only**), blocking cross-margin portfolio netting on <$1k accounts.
- **Weekend activity:** Over the last 90d, weekend hourly volume on `xyz` majors is **`0.10–0.24×`** weekday volume, and median hourly `|return|` drops 3–5× (e.g., `XYZ100`: `4.2 bps` wknd vs `15.9 bps` wkdy; `NVDA`: `9.2 bps` vs `30.2 bps`; `GOLD`: `2.6 bps` vs `14.4 bps`). HIP-3 deployers control the oracle/mark with a **1% max mark move per update** cap (per Castle Labs / HL HIP-3 docs).

### Mechanical Edge Reality Checks
1. **Weekend → Monday reopening-gap fade (~205 days, 29 weeks, strictly causal `Fri 21:00 UTC → Sun 23:00 UTC → Mon 15:00 UTC`):**
   - **Pooled 7-major US eq/idx** (`XYZ100, SP500, NVDA, TSLA, AAPL, GOOGL, META`): **`-5.7 bps/wk`** (`sd = 179.1 bps, t = -0.17`).
   - Filtered `|wknd| > 50 bps` (25 wks): **`-39.2 bps/wk`** (`sd = 256.8 bps, t = -0.76`).
   - Single-name extremes: `XYZ100` `-2.8b (t=-0.10)`, `SP500` `-4.9b (t=-0.29)`, `NVDA` `-15.4b (t=-0.16)`, `GOOGL` `-80.9b (t=-2.28)` (momentum, not reversion). **Dead.**
   *(Audit note: an initial script using `to_period("W-FRI")` reversed Fri/Mon chronology and falsely showed `corr = -0.68`; caught immediately and re-run with exact `+50h / +66h` timestamp offsets.)*
2. **Extreme-funding reversion/carry (`|APR| > 40%`, 120d, non-overlapping 24h hold, causal `i+1..i+24` funding, `2.5 bps` RT cost on growth mode / `10 bps` on `GOLD`):**
   - Live snapshots showed wild prints (`xyz:KORU -340.2% APR`, `xyz:KIOXIA +149.9%`, `xyz:ZHIPU +126.3%`, `xyz:SMSN -39.0%`), **but** 90d averages collapse to near the base interest rate (`KORU +1.8%`, `SMSN +0.2%`, `SOXS +0.7%`, `XYZ100 +3.9%`).
   - 24h realized funding collected is tiny (**`-0.3` to `+3.2 bps`/trade**), while 24h directional equity volatility is **`108–788 bps` SD** (worst trades: `NVDA -2,342 bps`, `SOXL -1,598 bps`, `USAR -1,586 bps`, `KORU -1,518 bps`, `SOXS -1,509 bps`, `SMSN -1,493 bps`).
   - Net t-stats are pure noise: `XYZ100 +1.09`, `NVDA -1.58`, `TSLA +1.35`, `SMSN -0.29`, `KORU +0.36`, `SOXL +1.45`, `SOXS +1.71` (n=23), `USAR +0.12`, `ZHIPU +0.84`.
   - Notice `xyz` equity perp **cross-venue basis vs Lighter** showed a uniform `+1.0 to +5.5 bps` (`LT - xyz`) offset across 12/13 US stocks (likely pre-market/quote skew), far too small to carry a two-leg hedged position with overnight equity gaps.

**Verdict: KILL (PRE-FLIGHT).** Growth-mode HIP-3 is genuinely cheap and liquid, but neither weekend reopening reversion nor extreme-funding reversion clears noise at <$1k without unhedged IBKR/equity-short hedging.

---

## Candidate 2: Zero-Fee Retail Perp DEXs (Lighter & Paradex)

### 2a. Paradex — **KILL (PRE-FLIGHT)**
- **Live fees & order-classification trap** (verified via `docs.paradex.trade/trading/trader-profiles` + live `/v1/markets` `fee_config` across all 76 perps):
  - **Retail (`token_usage=interactive` JWT):** `0% / 0%`, **300ms order-submission speed bump + 300ms cancel speed bump**, capped at `3/s, 30/min, 500/hr, 2,000/24h`. Exceeding rate limits auto-downgrades to Pro.
  - **Pro (default API):** docs list `4.5 bps` base taker / `0.5 bps` maker (note live API `fee_config` currently returns `2.0 bps` taker / `0 bps` maker); **blocked from RPI liquidity**.
- **Collapsed live liquidity (2026-12-24 13:06 UTC, corroborated by DefiLlama):**
  - DefiLlama reports Paradex **24h fees = `$441.13`**, 30d = `$10,465`.
  - Live API 24h perp volume is **`~$6.0M` total**: `BTC $3.39M`, `ETH $2.14M`, `STRK $330k`, `ANT $42k`, `NVDA $26k`, `SOL $19.9k`, `HYPE $9.2k`, `DOGE $142`, `AAVE $274`, `UNI $45`, `LTC $4`, `ADA $0`.
- **Live L2 spreads (RT at `$100`):**
  - Pro API book: `BTC 19.7–20.6 bps`, `ETH 44.5–116.9 bps`, `SOL 79.3–134.1 bps`, alts `59.5–1,288 bps`.
  - Retail `/interactive` book: `BTC 0.62 bps`, `ETH 7.40 bps`, `SOL 6.29 bps`, `HYPE 13.02 bps`, `ZEC 7.08 bps`, `XRP 10.40 bps`, `BNB 13.59 bps`, `DOGE 15.93 bps`, `AAVE 14.81 bps`, `LINK 15.22 bps`, `ENA 22.51 bps`, `ADA 23.00 bps`.
- **NL/EU access:** Restricted-persons page lists US, Canada, and sanctioned jurisdictions (does not list NL/EU), though non-MiCA offshore DEX.

**Verdict: KILL (PRE-FLIGHT).** Completely uncompetitive vs Lighter and dead on liquidity.

### 2b. Lighter — **PASS PRE-FLIGHT → FULL EMPIRICAL BACKTEST & 5-YR AUDIT → KILL**

#### Pre-Flight Verification (PASSED)
- **Live fees (`docs.lighter.xyz/trading/trading-fees` + live `orderBookDetails`):** Standard Account (default) = **`0.00% maker / 0.00% taker`** across all **215 active perps** (1 bp on TWAP/RFQ). **`9.0 bps` RT fee savings vs Hyperliquid Tier 0 (`4.5 bps × 2`).**
- **Latency speed bumps:** Standard = **`300ms` taker latency, `300ms` cancel/modify latency, `0ms` maker latency**. (Opt-in Advanced tier cuts taker latency to `140ms` but adds `0.4 bps` maker / `2.8 bps` taker fee.)
- **Live volume & minimums:** **`$1.93B` 24h perp volume** (`BTC $1.17B`, `ETH $294M`, `ANT $66M`, `HYPE $47M`, `ZEC $43M`, `NVDA $29M`, `SOL $26M`, `XAU $24M`, `SPY $19M`, `QQQ $16M`). **`min_quote_amount = $10.00`** across all 215 perps. Withdrawal delay API returned `1,672 s` (~28 min).
- **NL/EU access (`lighter.xyz/terms`):** Restricts `US, Canada, UK, China, North Korea, Russia, Ukraine, Cuba, Iran, Venezuela, Syria, Turkey` + sanctioned territories. **Netherlands/EU is NOT restricted** (no KYC; IP/wallet screened via TDFC Sunbreak + TRM Labs; standard offshore non-MiCA DEX status, identical to HL).
- **Live simultaneous L2 RT slippage at `$100` (bps, no fees; 2026-12-24 13:06 UTC):**

| Symbol | HL Spread | HL All-In (w/ 9b fee) | Lighter Spread (0b fee) | Lighter Saving vs HL | Lighter 24h Vol |
|---|---:|---:|---:|---:|---:|
| BTC | 0.21 | 9.21 | **0.02** (0.21*) | **~9.0 bps** | $1,173.1M |
| ETH | 0.64 | 9.64 | **0.13** (0.25*) | **~9.4 bps** | $293.6M |
| SOL | 0.30 | 9.30 | **0.50** | **8.8 bps** | $26.3M |
| HYPE | 0.14 | 9.14 | **1.40** | **7.7 bps** | $46.8M |
| ZEC | 1.20 | 10.20 | **1.09** | **9.1 bps** | $43.2M |
| XRP | 0.13 | 9.13 | **1.49** | **7.6 bps** | $4.6M |
| DOGE | 0.20 | 9.20 | **1.99** | **7.2 bps** | $1.0M |
| BNB | 0.65 | 9.65 | **1.92** | **7.7 bps** | $2.1M |
| NEAR | 0.44 | 9.44 | **1.46** (1.64*) | **~7.8 bps** | $2.9M |
| ENA | 0.75 | 9.75 | **2.25** | **7.5 bps** | $2.9M |
| LINK | 0.51 | 9.51 | **2.21** (2.99*) | **~6.5 bps** | $0.3M |
| AVAX | 1.01 | 10.01 | **2.68** | **7.3 bps** | $0.2M |
| AAVE | 0.32 | 9.32 | **3.38** | **5.9 bps** | $1.0M |
| UNI | 0.22 | 9.22 | **2.90** (4.91*) | **~4.3 bps** | $0.6M |
| SUI | 0.69 | 9.69 | **4.82** | **4.9 bps** | $0.6M |
| NVDA | 0.71 | 2.51† | **0.86** | **1.6 bps** | $29.4M |
| TSLA | 0.76 | 2.56† | **0.76** | **1.8 bps** | $3.5M |

*(* Conservative max of two live snapshots used in backtest. † HIP-3 `xyz` growth-mode fee = `1.8 bps` RT.)*

- **Live unconditional ~555ms mid-price drift (15 ticks each):** `BTC 0.172 bps`, `ETH 0.221 bps`, `SOL 0.490 bps`, `NVDA 0.201 bps` (far below the 9 bps fee savings, though conditional adverse selection on triggered taker orders can be 2–5× larger).

#### Full Empirical Backtest on Lighter (`code/backtest_lighter.py`, 2026-05-29 to 2026-12-24, 5,000h × 15 coins)
*Survivorship caveat: Lighter API serves currently-active markets only; top 15 liquid crypto perps selected across L1/DeFi/meme/privacy.*
*Execution discipline: tested BOTH `close(t)→close(t+H)` (`c2c`) AND strictly causal next-bar `open(t+1)→open(t+1+H)` (`o2o`), clustered t-stats by UTC hour, 50/50 IS/OOS split.*

| Strategy (Fixed Ex-Ante Rules, advSel=0 bps) | Mode | Trades (hrs) | Gross (bps) | Net LT (bps) | Clustered t | IS Net | OOS Net (t) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| S1 TS-Rev `H=1h, |z|>2.0` | `o2o` | 4,185 (1,282h) | -1.27 | -3.33 | +0.52 | +1.23 | -7.02 (+0.39) | Dead |
| **S1 TS-Rev `H=4h, |z|>2.0`** | **`o2o`** | **2,638 (1,062h)** | **+16.68** | **+14.59** | **+1.75** | **+14.84** | **+14.29 (+1.48)** | **Audit below → KILLED on 5-yr OOS** |
| S1 TS-Rev `H=8h, |z|>2.0` | `o2o` | 2,074 (955h) | +13.80 | +11.74 | -0.93 | +16.64 | +7.77 (-1.26) | Unstable |
| S1 TS-Rev `H=24h, |z|>2.0` | `o2o` | 1,520 (855h) | -15.48 | -17.58 | -1.75 | -28.50 | -8.17 (-0.77) | Dead |
| S2 XS-Rev `H=1h` L3/S3 | `o2o` | 29,826 (4,971h) | +0.28 | -1.93 | -4.13 | -1.71 | -2.15 (-3.27) | Dead |
| S2 XS-Rev `H=4h` L3/S3 | `o2o` | 7,452 (1,242h) | +0.13 | -2.04 | -1.10 | -2.19 | -1.89 (-0.68) | Dead |
| S2 XS-Rev `H=8h` L3/S3 | `o2o` | 3,726 (621h) | -5.39 | -7.55 | -1.97 | -9.66 | -5.45 (-0.94) | Dead |
| S2 XS-Rev `H=24h` L3/S3 | `o2o` | 1,242 (207h) | -0.75 | -2.92 | -0.25 | -16.58 | +10.62 (+0.73) | Dead |
| S3 TSMOM `L=4h, H=4h` | `o2o` | 18,696 (1,247h) | -5.11 | -7.21 | -2.37 | -6.90 | -7.51 (-1.54) | Dead |
| S3 TSMOM `L=12h, H=12h` | `o2o` | 6,223 (415h) | +20.44 | +18.33 | +2.17 | +23.54 | +13.16 (+1.02) | Isolated horizon (4h=-7b, 48h=-2b) |
| S3 TSMOM `L=24h/48h, H=24h` | `o2o` | 3,089–3,104 | -0.04 to +14.06 | -2.14 to +11.96 | -0.12 to +0.66 | — | — | Dead |
| S4 LT-vs-BN 1-leg `H=1h` | `c2c` | 4,046 (2,556h) | +12.59 | +10.43 | **+5.72** | +8.44 | +12.46 (+4.55) | **PHANTOM (stale close)** |
| **S4 LT-vs-BN 1-leg `H=1h`** | **`o2o`** | **4,046 (2,556h)** | **+0.80** | **-1.36** | **-0.89** | **-3.60** | **+0.91 (+0.30)** | **DEAD** |
| S4 LT-vs-HL 1-leg `H=1h` | `c2c` | 4,394 (2,671h) | +13.02 | +10.93 | **+7.11** | +11.94 | +9.92 (+4.91) | **PHANTOM (stale close)** |
| **S4 LT-vs-HL 1-leg `H=1h`** | **`o2o`** | **4,394 (2,671h)** | **+2.64** | **+0.55** | **+0.59** | **+1.33** | **-0.23 (+0.86)** | **DEAD** |
| S4b Hedged LT-BN `|z|>2.5, 2h` | `c2c` | 1,738 | +20.66 | +8.70 | **+19.09** | +10.31 | +7.04 (+11.95) | **PHANTOM (stale close)** |
| **S4b Hedged LT-BN `|z|>2.5, 2h`** | **`o2o`** | **1,738** | **+4.17** | **-7.79** | **-19.77** | — | — | **DEAD (hedge fee)** |
| **S4b Hedged LT-HL `|z|>2.5, 2h`** | **`o2o`** | **1,834** | **+3.37** | **-8.56** | **-23.21** | — | — | **DEAD (hedge fee)** |

#### Adversarial Audit 1: Why `S4` Cross-Venue Basis Mirage Vanished (`code/audit_lighter.py`)
Lighter altcoin `1h` candle `close(t)` prints lag Binance and bounce sharply back to `open(t+1)`:
- `DOGE`: `sd(LT c→o+1) = 12.57 bps` vs `BN = 0.98 bps`; **`corr(basis_t, LT_jump) = -0.562`**.
- `LINK`: `sd(LT c→o+1) = 16.28 bps` vs `BN = 0.76 bps`; **`corr(basis_t, LT_jump) = -0.599`**.
- True executable `o2o` convergence is only `+4.17 bps` gross (`+1.81 bps` net *if* Binance were 0% fee), completely crushed by the `9.6 bps` taker hedge leg (`-7.79 bps, t=-19.77`). Single-leg `LT-vs-BN o2o` is `-1.36 bps (t=-0.89)`.

#### Adversarial Audit 2: 5-Year Out-of-Sample Kill of `S1 TS-Rev H=4h` (`code/redteam_s1.py`)
On Jun–Dec 2026 alone, `S1 H=4h o2o` looked remarkably clean — replicating identically on Lighter (`gr +16.63b, net +14.54b, t=+1.74`), HL (`gr +15.31b, net +4.23b`), and Binance (`gr +12.95b, net +0.82b`), with **15/15 coins positive median**, winsorized mean `+15.91 bps`, and `+16.97 bps (t=+2.93)` ex-10 biggest hours. **We then stress-tested the EXACT same fixed rule (`H=4h, L=48h, |z|>2.0, o2o`) across 5 FULL YEARS of Binance Futures (2022-01-01 to 2026-12-24, 43,646h × 10 coins = 15,031 trades):**

| Sample / Cost Scenario | Trades (hrs) | Gross (bps) | Net (bps) | Median Net | Clustered t | LONG Net | SHORT Net |
|---|---:|---:|---:|---:|---:|---:|---:|
| **ALL 2022–2026 (LT 0b fee + LT spr)** | 15,031 (6,924h) | **+1.41** | **-0.60** | +8.12 | **-0.01** | +5.0 | -6.2 |
| ALL 2022–2026 (LT `+2b` advSel) | 15,031 (6,924h) | +1.41 | **-2.60** | +6.12 | **-0.84** | +3.0 | -8.2 |
| ALL 2022–2026 (LT `+5b` advSel) | 15,031 (6,924h) | +1.41 | **-5.60** | +3.12 | **-2.08** | +0.0 | -11.2 |
| ALL 2022–2026 (HL 9b fee + spr) | 15,031 (6,924h) | +1.41 | **-9.60** | -0.88 | **-3.73** | -4.0 | -15.2 |
| Year 2022 (bear) | 2,943 (1,347h) | +2.91 | +0.90 | +2.84 | +0.06 | **-10.1** | **+13.1** |
| Year 2023 (bull) | 2,981 (1,469h) | +5.85 | +3.85 | +13.45 | +1.50 | **+26.9** | **-18.0** |
| Year 2024 (bull) | 3,093 (1,586h) | +3.00 | +1.02 | +11.20 | +0.31 | **+14.0** | **-11.3** |
| Year 2025 (chop/bear, ac=`+0.012`) | 3,029 (1,314h) | -7.77 | **-9.77** | -1.11 | -1.16 | **-10.3** | **-9.2** |
| Year 2026 (full year) | 2,985 (1,208h) | +3.14 | +1.13 | +10.60 | -0.88 | +6.4 | -4.0 |
| BTC+ETH+SOL only (2022–2026, LT 0b) | 4,643 (3,248h) | +1.22 | **+0.91** | +5.78 | **+0.32** | +5.6 | -3.9 |

**Takeaway:** The zero-fee venue **genuinely removes 9 bps of drag** (improving `-9.60 bps, t=-3.73` → `-0.60 bps, t=-0.01`). It just reveals that the underlying 1h–24h public-price signal itself has **~0–1.4 bps gross expectation** (consistent with 4h lag-4 autocorrelation of `-0.011` to `-0.022`, flipping to `+0.012` in 2025) — **NOT** the 5–15 bps gross edge required to overcome even `2 bps` spread + `1–3 bps` 300ms adverse selection. Furthermore, `delay=2h` on Jun–Dec 2026 already cut `S1` in half (`+14.59b → +6.88b, t=-0.02`).

---

## Candidate 3: Pendle Boros & On-Chain LST/Stablecoin Depegs — **KILL (PRE-FLIGHT)**

### 3a. Pendle Boros (Funding-Rate Swaps, Arbitrum) — **KILL (PRE-FLIGHT)**
- **Live API check (`api-boros.pendle.finance/apis/v1/markets`, paginated all 268 markets):** **40 active unmatured markets** on Dec 24, 2026.
- **Fee & margin schedule (official Boros docs updated Dec 23, 2026 + live API config):**
  - Taker fee: `0.05% × (TTM / 365)` (maker = 0%). On 35.5d maturity (`29JAN2027`) = **`0.49 bps` of notional** (`~5 bps` on 10%-margin notional, `~10 bps` RT taker).
  - Settlement (OI) fee: **`0.20%` annualized** on BOTH long & short sides (`~2.0%/yr` drag on collateral at 10× effective leverage!).
  - Market entrance fee: **`~$1.00` one-time per market** (**`10–20 bps`** on a `$500–$1,000` account) + Arbitrum gas.
  - Collateral assets: `WBTC`, `WETH`, `USD₮0`, `HYPE`, `BNB`. Any non-`USD₮0` market forces **100% unhedged crypto spot delta** unless hedged elsewhere (breaking <$1k capital efficiency).
- **Live implied APR vs actual realized HL funding (ground truth from HL API):**

| Active Market | Collateral | TTM | Bid / Ask Imp APR | HL 30d Realized | HL 90d Realized | 24h Vol | Structural Issue |
|---|---|---:|---|---:|---:|---:|---|
| `HL-BTC-29JAN2027` | `USD₮0` | 35.5d | **7.20% / 7.40%** | **6.67%** | **7.79%** | 48.0 BTC | Efficiently priced within ±0.6% APR; settlement+entrance fees kill it |
| `HL-ETH-29JAN2027` | `WETH` | 35.5d | 6.85% / 6.88% | 7.22% | 6.44% | 36.0 ETH | Unhedged ETH delta + efficiently priced |
| `HL-HYPE-29JAN2027` | `USD₮0` | 35.5d | 8.53% / 8.72% | 9.01% | 9.86% | **$0** | Zero 24h volume; 12% margin floor |
| `BN-BTC-29JAN2027` | `WBTC` | 35.5d | 6.35% / 6.77% | — | — | 0.54 BTC | Dead volume + WBTC delta |
| `LT-ETH-29JAN2027` | `WETH` | 35.5d | 7.44% / 7.80% | — | — | 96.7 ETH | Unhedged ETH delta |
| `HL-xyzBRENTOIL-18JAN2027` | `USD₮0` | 24.5d | -25.4% / -20.5% | — | — | **$0** | `4.91% APR` spread, `100%` margin floor, `$0` vol |

*(Note: raw `notionalOI` field scaling varies across quote units on BTC markets; we report exact raw `vol24_raw` asset units above rather than quoting unverified inflated USD OI.)*

### 3b. On-Chain L2/Solana Multi-Hour LST & Stablecoin Depegs — **KILL (PRE-FLIGHT)**
- **Binance spot 1h klines (365d, 2025-12-24 to 2026-12-24):**
  - `USDCUSDT`: **0 hrs** >30 bps close, **0 wicks** >50 bps (max discount `8.9 bps`).
  - `USDEUSDT`: **0 hrs** >30 bps close! 8 hourly wicks >50 bps (max `798 bps` on 2026-09-22 05:00 UTC), **all closing back at `0.9990–1.0005` inside the same hour** (flash liquidity wicks, not multi-hour catchable dislocations).
  - `WBETHETH`: **1 episode** >50 bps close (**2 hours total/yr**, 2026-02-05 20:00 UTC, max close disc `112 bps`).
  - `BNSOLSOL`: **1 episode** >50 bps close (**1 hour total/yr**, 2026-02-06 20:00 UTC, max close disc `52.6 bps`).
  - `FDUSDUSDT`: 10 episodes >50 bps in Nov–Dec 2026 (max `110 bps`), **still trading at `0.99736` (-26 bps) on Dec 24** alongside **Venus governance deprecation proposals** — real fundamental risk, not riskless reversion.
- **DefiLlama 2-year daily check (730d, 2024-12-25 to 2026-12-24):**
  - `USDC/USD`, `USDT/USD`, `DAI/USD`, `sUSDe/USDe`: **0 days** >30 bps (max `10.4–26.5 bps`).
  - `USDe/USD`: **1 day** >50 bps (`74.4 bps`, 2026-02-01).
  - `crvUSD/USD`: 10 days >50 bps (clustered in Feb 2026 crash, max `125.5 bps`).
  - *Critical data-quality audit:* DefiLlama showed `rETH/ETH` `-675.5 bps` and `wstETH/ETH` `-292.9 bps` on **2026-12-05**; raw timestamp verification proved this occurred during a **-17% ETH crash** (`ETH 12-05 00:00 = $1,413.73` vs `rETH 12-05 00:05 = $1,609.24`, 5-min/24h stale-source lag). Cross-check against Binance `WBETHETH` on 2026-12-04..06 showed a max daily low discount of only **`11 bps`**. Even taking raw counts generously, clean LSTs see **1–2 true catchable events/year** — far below the **~8–10 clean +60 bps net events/year** needed on top of Aave USDC (`3.51%`) just to beat passive HLP (`8.20% APR`), before DEX swap fees + gas + existential depeg/slashing tail risk.

---

## 5-Line Structural Synthesis (Why <$1k Keeps Binding)

1. **Fee compression alone didn't rescue public-price alpha:** Lighter genuinely cut RT taker cost from `~9.5 bps` (HL) to `~0.2–3.4 bps`, yet 5 years of data show 1h–24h mean reversion/momentum only holds `0–1.4 bps` gross — zero-fee venues reveal the absence of public-price alpha rather than unlocking it.
2. **Every genuinely wide spread carries unhedgeable risk or a capital floor:** HIP-3 extreme funding carries `108–788 bps/day` equity vol (`noCross`), Boros non-USD₮0 markets carry 100% spot delta, and `FDUSD` discounts carry real solvency/deprecation risk.
3. **Passive HLP (`8.20% APR`) is a brutal hurdle for idle-capital event strategies:** Rare-event setups (LST/stablecoin depegs) must deliver `+4.7%/yr` *above* `3.51%` Aave USDC, requiring ~8–10 risk-free `+60 bps` events/yr when clean markets deliver only ~1–2.
4. **Data-sanity traps are everywhere:** Stale-close prints created fake `t=+19.09` basis snapback on Lighter (`o2o` killed it), `W-FRI` bucket ordering created fake `corr=-0.68` on HIP-3, and 5-minute DefiLlama timestamp skew created fake `675 bps` `rETH` depegs during a -17% ETH crash.
5. **What orthogonal class remains worth checking later (if any):** Only mechanisms with **genuine non-price structural payment** that don't require >$10k PM/IBKR or cross-margin hedging — e.g., monitoring our live forward paper loggers (`hl_negfund_paper`, `hl_unlock_paper`, `paper_strangle`) to measure real fill-to-signal Sharpe, OR testing **protocol-level fee/incentive rebate programs** (e.g., Lighter/HIP-3/Maker-rebate LP incentives *only if* net of adverse selection and without token-price beta), plus **non-crypto physical/calendar structural flows** accessible at <$1k in EU/NL.

---

## Files Created
- `research/2026-12-24-preflight-orthogonal/REPORT.md` (this report)
- `research/2026-12-24-preflight-orthogonal/code/probe_apis.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_hip3.py` + `hip3_snapshot.json`
- `research/2026-12-24-preflight-orthogonal/code/analyze_hip3_fixed.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_hip3_fund.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_zero_fee_dexs.py` + `zero_fee_snapshot.json`
- `research/2026-12-24-preflight-orthogonal/code/analyze_extra_dex.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_boros_all.py` + `boros_active.json`
- `research/2026-12-24-preflight-orthogonal/code/analyze_boros_deep.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_depegs.py`
- `research/2026-12-24-preflight-orthogonal/code/analyze_depegs_2yr.py`
- `research/2026-12-24-preflight-orthogonal/code/quick_verify.py`
- `research/2026-12-24-preflight-orthogonal/code/check_lighter_hist.py`
- `research/2026-12-24-preflight-orthogonal/code/check_lighter_deep.py`
- `research/2026-12-24-preflight-orthogonal/code/backtest_lighter.py`
- `research/2026-12-24-preflight-orthogonal/code/audit_lighter.py`
- `research/2026-12-24-preflight-orthogonal/code/redteam_s1.py`
- `research/2026-12-24-preflight-orthogonal/code/cache/` (cached 1h panels — safe to gitignore or delete after coordinator audit)

*(No orders placed. Frozen paper-logger specs, `notes/quant_research.md`, and git history untouched.)*
