# Polyclaude Quant Research — Structural Pre-Flight Red-Team Round 2

**Date:** Friday 25 December 2026 (~14:00 CET / 13:00 UTC)  
**Working folder:** `research/2026-12-25-structural-preflight-2/` (raw API dumps kept in `/tmp/preflight2/`, not in repo)  
**Operator constraints:** Philipp Merz (NL retail, <$1,000 capital; current bankroll `$120`); **hard pivot** — zero crypto public-price backtests, zero trades/orders placed, zero edits to frozen specs (`SPEC.md` / `SPEC.sha256`) or running paper loggers.  
**Live benchmark hurdle (25 Dec 2026, 13:58 CET / 12:58 UTC):** Hyperliquid HLP `apr = 7.91%` (exact API field `0.079058`, TVL `$139.65M` HL API / `$137.06M` DeFiLlama; 1d `5.99%`, 7d `16.71%`, 30.6d `6.92%`, DeFiLlama 30d `8.07%`; **2026 YTD 351.6d: `+10.31%` cum / `10.72%` ann, MaxDD `-0.51%`**; all-time since May 2023: `18.10%` simple ann, approx MaxDD `-5.77%`; 4-day lockup, 0% perf fee). Prior 07:58Z reading was `7.83%`.

---

## Executive Summary

| Candidate | Verdict | Decisive Number |
|---|---|---|
| **1. Delta-Neutral Jupiter Perps LP** (Long JLP + Short SOL/ETH/BTC perps on HL) | **KILL (at <$1k; hard-dead at $120)** | Raw unsplit 1.0x JLP worked surprisingly well in 2026 (**`+14.23%` gross**, `+12.28%` ex-fund alpha + `+1.71%` HL fund, `vol 3.00%`, `SR 4.45`, `MaxDD -0.54%`; `R²=0.9958`). **Killed at <$1k by split-capital drag + HL $10 min order:** safe `60/40` split (`$600 JLP / $400 HL`, `1.02x` lev, liq `+95.8%`) nets **`8.03%` (12m) / `7.56%` (6m)** on 2026 realized, and only **`5.98%` (12m) / `5.50%` (6m)** at live JLP fee APR `9.08%` + 2026 funding (`-193..-240 bps` vs HLP `7.91%`). Aggressive `75/25` (`2.04x` HL lev) gets **liquidated at `+46.8%`** (Q3 2026 rallied `+62.0%`). At `$120`, BTC (`$9.4`) and ETH (`$5.8`) legs are **below HL's `$10` minimum order**. |
| **2. Competing Perp-DEX Counterparty / MM Vaults vs HLP** | **PASS (CONDITIONAL) — `Lighter LLP (LIT-hedged)` only**; **WATCH** `GMX GLV [USDG-USDG]`; **KILL** `Ostium OLP` & `Drift/Velocity/Neutral` | **Lighter LLP:** `$120.04M` TVL, DeFiLlama `17.63%` (30d `18.08%`; LighterPulse 30d `+23.4%`, 90d `+19.1%`), `0%` fee, `5m` cooldown, **NL unrestricted** (ToS Dec 21). Mandatory staking gate: **`1 LIT` per `10 USDC`** (`$0.2479/$1` at HL LIT `$2.4788`, `6%` LIT APR, `3d` unstake). Unhedged is **KILL** (LIT vol `124.5%`, MaxDD `-74.4%`). **Mandatory `1.0x` HL short-LIT hedge** (survives `+90%` vs 2026 worst 3d squeeze `+59.9%`): **net `14.25%` APR** (`+634 bps` vs HLP; `~13.02%` at 30d LIT funding `+1.83%`). **Conditional caveats:** 16 Nov 2026 `$10.4–15.5M` API-key drain, `CORE3 = C` (loss prob `57.5%`), opaque live book (`$578k` 5x short OPENAI `-17.9%`), worst day `-7.44%`. **GMX `GLV [USDG-USDG]`:** `9.1%` 1M net (`~2.1%` org + `7.0%` temporary DRIP USDG boost), `+119 bps` vs HLP, trails HLP YTD `10.72%`. **Ostium OLP:** **KILL** — **EU/NL banned**, **`$23.75M` drained July 15, 2026**, 30d fees `$44.8k`. **Drift/Velocity:** **KILL** — **`$285M+` exploit Apr 1, 2026**, Velocity **closing (reduce-only) Dec 14**, `$540k` v1 drain Dec 17; Solana Neutral vaults avg `-5.65%` 30d. |
| **3. Looped / Merkl Stablecoin Carry (Arb, Base, HyperEVM)** | **KILL (pre-flight)** | Over `$1.50B` of Morpho stablecoin markets sit frozen at **`100%` U / `297,996%` bad-debt APR** (`eUSD $591M`, `xUSD $582M`, `USR $206M`, `sUSDX $76M`, `AVLT $48M`). Among clean liquid (`>=$500k`) markets, **zero pure lending spreads clear `HLP + 300 bps = 10.91%`**: Base `USDe/USDC` 5x net **`7.26%`** (`5.27%` w/ 30d kink); Arb `syrupUSDG/USDG` 5x net **`9.04%`** (`7.16%` w/ kink; `9.1d` at 100% U erases edge); Arb `GLV [USDG-USDG]/USDG` capped at `~2.3x` by `62.5%` LLTV; Base `savUSD/USDC` 5x net **`8.90%`** (`5.49%` w/ kink). Only two clear `10.91%` on paper, both carrying unpriced strategy/issuer tail risk: HyperEVM `limUSD/USDC` (`$4.68M`, 4x `19.83%` — actually a **double-fee HL basis vault**, `4.96%` depeg wipes 1y profit) and Base `syzUSD/USDC` (`$640k`, **`U=91.1%` already above kink**, unproven synthetic USD). |

**Net outcome:** **1 conditional PASS** (`Lighter LLP` hedged at `1.0x` HL short-LIT — requires Philipp's explicit risk sign-off on `CORE3=C` / Nov 16 incident / opaque pre-IPO book before any paper-track or live capital), **1 WATCH** (`GMX GLV [USDG-USDG]`), **2 hard KILLs** (JLP hedged at <$1k; looped stablecoin carry on L2s/HyperEVM).

---

## Candidate 1: Delta-Neutral Jupiter Perps LP (Long JLP + Short SOL/ETH/BTC on HL)

### 1.1 Live Snapshot & Official Pool Composition (25 Dec 2026, ~13:00Z)
Source: `https://perps-api.jup.ag/v1/jlp-info` & `https://openjup.com/api/apr`.

| Asset | Current Weight | Target Weight | Custody AUM | Utilization | Notes |
|---|---|---|---|---|---|
| **SOL** | 47.80% | 47.00% | $299.49M | 7.59% | **$219.11M (73.2%) natively staked** |
| **ETH** | 8.32% | 8.00% | $52.16M | 7.00% | Portal WETH |
| **WBTC** | 12.43% | 13.00% | $77.88M | 15.79% | Portal WBTC |
| **USDC** | 29.43% | 30.00% | $184.40M | 46.57% | Stablecoin leg |
| **USDT** | 0.00% | 0.00% | $0.00M | 0.00% | Retired |
| **JUPUSD** | 1.97% | 2.00% | $12.39M | 0.00% | Stablecoin leg |
| **Total** | **99.95%** | **100.00%** | **$626.48M** | — | **JLP px `$3.3919`, APR `9.08%` (APY `9.50%`)** |

- **Total volatile crypto weight:** `68.00%` target (`68.55%` current); stablecoins `32.00%` target (`31.40%` current).
- **OpenJup 24h fee breakdown** (24 Dec 12:57Z → 25 Dec 12:57Z): Gross fees `$210,928` (**`12.25%` gross APR / `9.19%` JLP 75% share**), led by USDC `3.85%`, SOL `3.66%`, WBTC `2.09%`, STAKE `1.77%`, DEBT `0.48%`, ETH `0.40%`.
- **DeFiLlama fees** (`jupiter-perpetual-exchange`): 24h `$165.8k`, 7d `$1.53M`, 30d `$9.66M`, cumulative `$852.4M`.
- **Fee schedule** (`docs.jup.ag`): `0.06%` open/close base + linear/additive price impact + borrow fee; JLP mint/burn base **`0.20%`** (`0.40%` RT before weightage adjustments); swap base `0.10%`.

### 1.2 Full 2026 Realized Hyperliquid Funding Rates (8,605 hourly observations each)
Bear market spot moves (DeFiLlama, 2025-12-31 → 2026-12-24): **SOL `-50.83%`**, **ETH `-47.41%`**, **BTC `-43.78%`**, **JLP `-25.40%`**.

| Coin | Mean APR | Median APR | % Hrs Positive | 2026 Q1 | 2026 Q2 | 2026 Q3 | 2026 Q4 | Cum Short Carry |
|---|---|---|---|---|---|---|---|---|
| **BTC** | **+5.72%** | +10.27% | 80.1% | +3.54% | +2.71% | +8.86% | +7.82% | +5.62% |
| **ETH** | **+5.86%** | +10.95% | 81.8% | +4.21% | +3.55% | +9.48% | +6.15% | +5.75% |
| **SOL** | **+1.09%** | +5.60% | 65.2% | **-7.76%** | +0.20% | +7.23% | +4.73% | +1.07% |
| **LIT** *(for §2)* | **+9.23%** | +10.95% | 88.4% | +9.48% | +11.92% | +12.08% | **+3.02%** | +9.06% |

**Takeaway:** Even in a `-44%` to `-51%` bear year, HL funding was a **modest net tailwind** for JLP short hedges: `0.47*(+1.09%) + 0.08*(+5.86%) + 0.13*(+5.72%) = +1.72%/yr` weighted on JLP notional (negative only in Q1 2026 when SOL funding averaged `-7.76%`).

### 1.3 Exact 2026 Hedged JLP Replication (359 aligned days)
*Data-hygiene self-check:* DeFiLlama's JLP daily price samples at ~`23:52 UTC` while CoinGecko SOL/ETH/BTC sample at `00:00 UTC` (7-min gap crossing midnight). Naive date-joining dropped 111 days and misaligned every return by 1 day (`R²=0.289`). Switching to `merge_asof` (nearest timestamp, max 6h tolerance) aligned **all 359 points** (`2025-12-31 23:59Z → 2026-12-24 23:52Z`) and raised regression fit to **`R² = 0.9958` (1d), `0.9980` (7d), `0.9989` (30d)** — empirical betas `bSOL=0.454`, `bETH=0.077–0.096`, `bBTC=0.103–0.121` (`sum = 0.652–0.664` vs `0.680` target).

| Hedge Weights (1.0x JLP notional, GROSS) | Ex-Funding Alpha | HL Funding | Total Gross APR | Ann. Vol | Sharpe | MaxDD |
|---|---|---|---|---|---|---|
| **Target `47/8/13`** (daily reb) | +12.28% | +1.71% | **+14.23%** | 3.00% | 4.45 | -0.54% |
| Actual `47.8/8.3/12.4` (daily reb) | +12.61% | +1.71% | **+14.55%** | 3.25% | 4.20 | -0.62% |
| OLS 1d `45.4/7.7/12.1` (daily reb) | +10.77% | +1.63% | **+12.58%** | 2.56% | 4.63 | -0.47% |
| **Target `47/8/13` buy-and-hold (NO reb)** | — | — | **+9.85%** | — | — | **-3.78%** |

**Quarterly breakdown (`target 47/8/13`, 1.0x JLP, gross):**
- **2026 Q1** (89d, SOL `-33.8%`): cum `+2.74%` (`+11.22%` ann) | alpha `+3.45%` | fund `-0.70%` | MaxDD `-0.52%`
- **2026 Q2** (92d, SOL `-10.8%`): cum `+2.47%` (`+9.79%` ann) | alpha `+2.29%` | fund `+0.17%` | MaxDD `-0.54%`
- **2026 Q3** (91d, **SOL `+62.0%` rally**): cum `+2.48%` (`+9.93%` ann) | alpha compressed to **`+1.12%`** | fund `+1.33%` | MaxDD `-0.42%`
- **2026 Q4** (86d, **SOL `-48.6%` crash**): cum `+5.62%` (**`+23.83%` ann**) | alpha `+4.70%` | fund `+0.87%` | MaxDD `-0.32%`

*Key structural insight:* Hedged JLP is genuinely positive-EV at institutional scale (`+14.23%` gross on 1.0x), **but** 2026 Q4's crash massively inflated realized trader-loss alpha (`+23.83%` ann vs `+9.79–9.93%` in Q2–Q3). Live fee APR today is **`9.08%`**. In a bull squeeze (Q3), ex-funding alpha dropped to `~4.5%` ann before funding rescue.

### 1.4 Adversarial Red-Team at <$1,000 (and $120 Current Bankroll)
Assumed RT costs: JLP mint/burn `0.20%/leg` (`0.40%` RT), HL taker `4.5 bps/leg` (`9 bps` RT on `0.68x`), Arb↔Solana bridge `$2.00` RT (`0.20%` on `$1k`), rebalance turnover ~`4 bps/yr`.

| Hold | Split (JLP / HL Margin) | HL Lev | Uniform Rally to Liq | Drag/yr | Net APR (2026 `14.23%` base) | vs Live HLP `7.91%` | Net APR (Live `9.08%` + 26 Fund `1.72%`) | vs Live HLP `7.91%` |
|---|---|---|---|---|---|---|---|---|
| 12m | 1.00x / 0.00x *(theoretical)* | — | — | 0.70% | 13.52% | +5.62% | 10.10% | +2.20% |
| 12m | 0.75x / 0.25x *(aggressive)* | 2.04x | **+46.8%** *(fatal!)* | 0.58% | 10.09% | +2.19% | **7.53%** | **-0.38%** |
| 12m | 0.65x / 0.35x | 1.26x | +75% | 0.53% | 8.72% | +0.82% | **6.50%** | **-1.41%** |
| 12m | **0.60x / 0.40x** *(safe)* | 1.02x | **+95.8%** | 0.50% | **8.03%** | **+0.13%** | **5.98%** | **-1.93%** |
| 6m | 0.60x / 0.40x *(safe)* | 1.02x | +95.8% | 0.98% | **7.56%** | **-0.35%** | **5.50%** | **-2.40%** |

**HL `$10` minimum order-size trap (at `60/40` split):**

| Total Bankroll | JLP Leg | HL Margin | SOL Leg (47%) / Min Rebal Drift | BTC Leg (13%) / Min Rebal Drift | ETH Leg (8%) / Min Rebal Drift |
|---|---|---|---|---|---|
| **$1,000** | $600.0 | $400.0 | $282.0 / 3.5% | $78.0 / **12.8%** | $48.0 / **20.8%** |
| **$500** | $300.0 | $200.0 | $141.0 / 7.1% | $39.0 / **25.6%** | $24.0 / **41.7%** |
| **$120** *(current)* | $72.0 | $48.0 | $33.8 / **29.6%** | **$9.4 (< $10 min!)** | **$5.8 (< $10 min!)** |

**Verdict — Candidate 1: KILL at <$1,000 (and structurally impossible at $120).** Split-margin capital efficiency cuts a `14.23%` institutional-scale strategy down to `5.50–8.03%` net — **at or below passive single-click HLP (`7.91%` live, `10.72%` 2026 YTD, zero cross-venue liquidation risk)** — while breaking BTC/ETH rebalancing at `$1k` and failing to even open BTC/ETH legs at `$120`. (Note: `Jupiter Perps` itself had no verified exploits in Dexwatch's 2024–Dec 2026 incident log; this kill is purely capital-efficiency + min-order math.)

---

## Candidate 2: Competing Perp-DEX Counterparty / MM Vaults vs HLP

### 2.1 Direct Side-by-Side Comparison (25 Dec 2026)

| Vault / Protocol | TVL | Live / 30d / 90d APR | MaxDD / Worst Day | Lockup / Exit | Fees (Mgmt / Perf) | Deposit Gate / Min | NL Retail? | 2026 Security & Structural Risks | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **Hyperliquid HLP** *(benchmark)* | **$139.65M** *(HL)* / $137.06M *(DL)* | Live **`7.91%`** / 30d `6.92–8.07%` / **YTD `10.72%`** | YTD **`-0.51%`** / All-time `-5.77%` | **4 days** | **0% / 0%** | None | Unrestricted *(non-KYC)* | Benchmark passive floor; `$141.9M` all-time PnL; Jul 2026 trade.xyz oracle event was HIP-3, not HLP | **BENCHMARK** |
| **Lighter LLP** *(zkLighter, ETH L2)* | **$120.04M** | DL **`17.63%`** (30d `18.08%`); LighterPulse 30d **`+23.4%`**, 90d **`+19.1%`** | 90d `-0.84%` / Worst day **`-7.44%`** | **5 min** *(LLP)*; **3d** *(LIT unstake)* | **0% / 0%** | **`1 LIT` staked per `10 USDC`** (`$0.2479/$1`) | **Unrestricted** *(ToS Dec 21, 2026)* | **Nov 16, 2026:** `$10.4–15.5M` drained via leaked MM API key (withdrawals paused, `~$5M` returned). **`CORE3=C`** (loss prob `57.54%`). Opaque 206-pos book incl. `$578k` 5x short **OPENAI** (`-17.9%`). | **PASS (CONDITIONAL, LIT-hedged)** |
| **GMX v2 `GLV [USDG-USDG]`** *(Arbitrum)* | **$30.5M** *(peak $31.2M)* | 1M net **`9.1%`** / Lifetime `10.3%` *(incl. `7.0%` DRIP USDG boost!)* | **`-0.2%`** *(age 0.2y)* | Instant sell *(dynamic w/d fee)* | **0% / 0%** *(step-down w/d fee)* | None | Open *(no EU ban)* | Only **`~2.1%` organic base** + **`7.0%` temp Arbitrum DRIP launch boost**. Legacy GMX pools avg **`-25.78%` 30d** (166 pools). **Dec 5–6, 2026:** GMX Solana lost `$833k` gross / `$420k` net (order-cancel arb). | **WATCH / BORDERLINE** *(+`119 bps` only)* |
| **Ostium OLP** *(Arbitrum)* | Drained / recovery | Collapsed; **30d fees `$44,760`** (`7d -$5,374`) | Catastrophic loss *(July 15)* | Daily settlement | 30% of opening fees *(no PnL/rollover)* | Recovery portal | **EU/NL BANNED** *(ToS)* | **July 15, 2026:** **`$23,752,746 USDC` drained** in 5.5 min via unauthorized off-chain BTC-USD price reports. Now in Stage 1/2 Recovery Plan (50% fees go to victims). | **KILL (hard)** |
| **Drift / Velocity / Neutral Trade** *(Solana)* | Drift `$80.45M`; Neutral `$14.1M` (11 vaults) | Neutral avg 30d **`-5.65%`** (Drift 30d fees `$540k`) | **Total signer loss** (`$285M+`) | Instant–queued | **1% mgmt / 20–30% perf** | Vault-specific | Varies | **Apr 1, 2026:** **Drift `$285M+` exploit** (multisig signer compromise). Relaunched **Velocity** paused Nov 25 & **closing (reduce-only) Dec 14, 2026**. **Dec 17, 2026:** dormant v1 refund vault drained `$540k`. | **KILL (hard)** |

*(Context note: `growihf` on Hyperliquid L1 shows `$7.75M TVL / 83.74% APY` in DeFiLlama — discretionary/directional trader vault, excluded from structural MM comparison. `liminal-basis LIMUSD` `$11.74M / 10.31%` is a double-fee HL delta-neutral basis vault — analyzed in Candidate 3.)*

### 2.2 Lighter LLP Red-Team: Exact LIT Staking & Hedge Math
Lighter's official docs (`docs.lighter.xyz/about-lighter/lit-utility.md`) confirm **LLP is exclusively accessible to LIT stakers at `1 LIT` per `10 USDC`**, with a **3-day unstake lockup** and a **fixed `6.0%` LIT staking APR**. Live HL `LIT` perp mark: **`$2.4788`** (`maxLev=5`, `OI=$66.5M`).

- **LIT 2026 spot behavior (359d HL candles):** `$2.6855 → $2.4788` (`-7.70%`), range `$0.7800–$5.5858`, **`124.5%` ann vol**, **`-74.4%` MaxDD**, worst 7d drop `-38.4%`, **worst intraday 3d rally (unstake lockup window!) = `+59.9%`** (`1d +51.1%`).
- **LIT HL short funding:** full-2026 avg **`+9.23%`** (88.4% hrs positive), 90d **`+3.64%`**, **30d `+1.83%`**.
- **At `LIT = $2.4788`, staking ratio = `$0.2479 LIT` per `$1.00 LLP`:**

| Configuration ($1,000 total) | LLP | Staked LIT | HL Short Margin | Gross APR *(LLP 30d `18.08%` + 6% LIT + `9.23%` fund)* | Est. Cost/yr | **Net APR (2026 LIT fund)** | **Net APR (30d LIT fund `1.83%`)** | vs Live HLP `7.91%` |
|---|---|---|---|---|---|---|---|---|
| Unhedged LIT *(full crash risk)* | $801.4 | $198.6 | $0.0 | 15.68% | 0.40% | 15.28% *(vol ~25%+)* | — | **KILL (LIT DD -74%)** |
| **1.0x HL short-LIT** *(liq ~+90%)* | **$668.6** | **$165.7** | **$165.7** | **14.61%** | **0.36%** | **14.25%** | **13.02%** | **+511 to +634 bps** |
| 2.0x HL short-LIT *(liq ~+45%)* | $729.0 | $180.7 | $90.3 | 15.93% | 0.37% | 15.56% *(liq risk!)* | 14.22% | **UNSAFE** *(3d +59.9%)* |
| 3.0x HL short-LIT *(liq ~+28%)* | $751.6 | $186.3 | $62.1 | 16.43% | 0.37% | 16.05% *(liq risk!)* | 14.67% | **UNSAFE** |

*Critical catch:* **2.0x HL short-LIT (`liq ~+45%`) would have been liquidated during LIT's worst 2026 3-day intraday rally (`+59.9%`) while staked LIT was locked for 3 days!** Therefore **`1.0x` HL margin is mandatory** (`13.02–14.25%` net). Works even at `$120` (`$80.2 LLP + $19.9 LIT + $19.9 HL short`, clearing HL `$10` min!).

- **LLP yield sensitivity (at 2x / note 1x is ~1.3% lower):** If LLP APR compresses from `18.08%` to `12.0%` (`10.0%`), hedged 1x net falls to **`~9.8%` (`~8.5%`)** — still above HLP `7.91%`, but margin of safety shrinks rapidly against **`CORE3=C`** operational/counterparty risk.

**Verdict — Candidate 2: `PASS (CONDITIONAL)` for `Lighter LLP (1.0x LIT-hedged)` only.** It is the sole non-price structural vault clearing live HLP by `+500+ bps` net of fees, lockup, and mandatory token hedging. **Do NOT deploy without Philipp's explicit sign-off** on: (a) Nov 16 `$10.4–15.5M` API-key incident & withdrawal pause, (b) `CORE3=C` (`57.5%` loss prob), (c) LLP's opaque leveraged pre-IPO/TradFi book (currently short `$578k` OPENAI at `-17.9%`), and (d) `6%` LIT emission dilution / 3-day unstake lag. Exact entry mechanics if approved: split capital `66.9%` USDC→LLP (Lighter, 5m exit) / `16.6%` spot LIT staked (3d unstake) / `16.6%` USDC→HL `1.0x` short LIT perp; rebalance only on `>25%` LIT drift.

---

## Candidate 3: Looped / Merkl-Incentivized Stablecoin Carry (Arbitrum, Base, HyperEVM)

### 3.1 Live Market Hygiene & Bad-Debt Graveyard
Scanned 18,993 DeFiLlama yield pools, 2,072 borrow pools, 200 top Morpho Blue markets (chains `42161, 8453, 999`), and all live Merkl v4 opportunities (`19` Arb, `100` Base, `4` HyperEVM).

**Forensic warning — live insolvent Morpho Blue markets (100.0% utilization, `297,996%` bad-debt APR):**
- Base `eUSD/USDC` (`$591.15M` supply), Arb `xUSD/USDC` (`$582.02M`), Base `USR/USDC` (`$206.18M`), Base `sUSDX/USDC` (`$47.84M + $28.59M`), HyperEVM `AVLT/USD₮0` (`$48.06M`), Base `FUSD/USDC` (`$4.80M`), `sUSDX/EURC` (`$0.88M`), `yUSD/USDC` (`$0.65M`). **Over `$1.50B` of nominal stablecoin TVL is frozen/impaired.**

### 3.2 Net Looped APR Across Surviving Clean Markets (`>=$500k`, excl. killed `sUSDai`)
Hurdle: **Live HLP `7.91%` + `300 bps` = `10.91%` (`>=$30/yr` edge at `$1,000`).**  
Formula: `net_1y = L * S - (L - 1) * B - swap_RT(bps)*L - (gas_RT + claim_gas)/$1k`. Kink stress assumes **30d/yr at `2.5x` borrow rate** (Morpho AdaptiveCurveIRM `u=96%`).

| Market (Chain, TVL, LLTV, Util) | Lev | Supply / Borrow (Spread) | Net 1y APR | Net 3m Ann | w/ 30d Kink | vs HLP `7.91%` | BE Depeg (1y) | Days @ 100% U to Erase Edge | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **Base `USDe/USDC`** ($254M, 91.5%, U `89.1%`) | 5.0x | 4.75% *(Merkl only)* / 4.04% (+0.71%) | **7.26%** | 6.33% | **5.27%** | **-0.65%** | 1.45% | 0.0d | **KILL** |
| **Arb `syrupUSDG/USDG`** ($111M, 91.5%, U `89.7%`) | 5.0x | 4.92% *(Maple)* / 3.81% (+1.11%) | **9.04%** | 8.08% | **7.16%** | **+1.14%** | 1.81% | **9.1d** | **KILL** |
| **Arb `GLV[USDG-USDG]/USDG`** ($6.0M, **62.5%**, U `87.7%`) | 1.0x *(max ~2.3x)* | 9.10% *(7% DRIP)* / 6.29% (+2.81%) | **8.92%** | 8.38% | 8.92% | +1.01% | 8.92% | — | **KILL** *(LLTV cap + temp boost)* |
| **Base `savUSD/USDC`** ($3.87M, 91.5%, U `87.8%`) | 5.0x | 7.41% *(Avant)* / 6.91% (+0.50%) | **8.90%** | 7.36% | **5.49%** | +0.99% | 1.78% | **4.4d** | **KILL** |
| **HyperEVM `limUSD/USDC`** ($4.68M, 86%, U `77.2%`) | 4.0x | 10.31% *(basis)* / 6.96% (+3.35%) | **19.83%** | 18.24% | 17.26% | +11.92% | **4.96%** | 69.5d | **KILL** *(not lending spread!)* |
| **Base `syzUSD/USDC`** ($0.64M, 91.5%, **U `91.1%`**) | 4.0x | 8.90% *(Yuzu)* / 6.27% (+2.63%) | **16.18%** | 14.34% | 13.86% | +8.27% | **4.04%** | 53.5d | **KILL** *(dust + above kink)* |
| *Ref: Arb `sUSDai/USDC`* ($40M Fluid, killed AM) | 4.0x | 8.42% / 5.73% (+2.69%) | 16.07% | 14.82% | 13.95% | +8.17% | 4.02% | 57.8d | *GPU credit — killed 25 Dec AM* |

**Unlevered (1x) Merkl-boosted stablecoin vaults (reference):** Arb `GMX GLV [USDG-USDG]` `9.10%` (`+1.19%`), Base `Noon Eco USDC` `8.19%` (`+0.28%`), Base `Bitso MXNB Prime` `9.04%` *(Mexican Peso FX risk!)*, Arb `Gauntlet USDG Premium` `7.75%` (`-0.16%`), Base `Re7 Venice USDC` `7.65%` (`-0.26%`), Arb `Steakhouse USDG Pro` `7.06%` (`-0.85%`). **Zero Euler v2 or Fluid stablecoin loops on Arb/Base beat HLP.**

**Why `limUSD/USDC` and `syzUSD/USDC` are NOT clean passes:**
1. **`limUSD` (Liminal, HyperEVM, `$11.74M` total TVL)** is **not** a stablecoin lending spread — it is a **tokenized Hyperliquid delta-neutral basis vault** charging **double-layered fees** (`10%` perf at `limUSD` level **PLUS** `10%` perf + `1%` mgmt at underlying `xTokens`). With BTC/ETH/SOL 2026 HL funding averaging only `5.7% / 5.9% / 1.1%`, a `10.31%` net yield implies alt-perp/HYPE funding, leverage, or short-window compression risk. Looping it `4x` means a **`4.96%` depeg wipes out a full year of net profit**, and cross-chain withdrawal friction applies.
2. **`syzUSD` (Yuzu Money, Base)** has only **`$640k` TVL** (barely above the `$500k` floor) and is **already at `91.1%` utilization (above the 90% AdaptiveCurveIRM kink)** — a single `$60k` withdrawal triggers a borrow-rate spike and locks exits.

**Verdict — Candidate 3: KILL.** No clean, liquid, non-basis, non-credit stablecoin loop on Arbitrum, Base, or HyperEVM reliably clears `HLP 7.91% + 300 bps = 10.91%` without severe unpriced depeg/kink/double-fee tail risk (and the `$1.50B+` live bad-debt graveyard on Morpho Blue proves how unforgiving `4–5x` stablecoin looping is when a peg breaks).

---

## Reproducible Scripts & Raw Data
- `research/2026-12-25-structural-preflight-2/fetch_all.py` — HL live meta/HLP/funding/candles + DeFiLlama yields/coins/fees
- `research/2026-12-25-structural-preflight-2/scan_pools.py`, `deep_fetch.py`, `deep_fetch2.py`, `deep_fetch3.py`, `fetch_morpho_borrow.py` — Jupiter, Lighter, GMX v2, Morpho GraphQL, Merkl v4, DeFiLlama `poolsBorrow`
- `research/2026-12-25-structural-preflight-2/analyze_all.py` — fixed `merge_asof` 2026 JLP replication, HL funding stats, LIT 1x/2x/3x hedge model, and Morpho looping/kink stress math
- Scratch dumps stored in `/tmp/preflight2/` (outside git repo).
