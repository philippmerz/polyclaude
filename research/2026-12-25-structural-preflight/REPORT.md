# Polyclaude Quant Research — Structural Pre-Flight & Paper-Logger Delay Audit

**Date:** Friday 25 December 2026 (~09:00 CET / 08:00 UTC)  
**Working folder:** `research/2026-12-25-structural-preflight/`  
**Operator constraints:** Philipp Merz (NL retail, <$1k capital); **hard pivot** (no discretionary/LLM trades, no new Polymarket BUYs, zero trades executed, zero edits to frozen paper-trader specs or scripts).  
**Live benchmark hurdle (25 Dec 2026, 08:58 CET / 07:58 UTC):** Hyperliquid HLP `apr = 7.83%` (exact API field `0.0782785923513`, TVL `$137.06M`; 30.3d realized `6.93%` from vault history / `8.13%` DeFiLlama 30d mean; 7.1d `16.46%`, 1.0d `5.47%`; standing reference was `8.20%`); Base Aave v3 USDC `3.50%` (`3.62%` 30d mean, TVL `$24.0M`).

---

## Executive Summary

| Track / Candidate | Verdict | Decisive Number |
|---|---|---|
| **A1. `hl_negfund_paper` on sleeping box** | **STRUCTURALLY UNTESTABLE ON THIS BOX** (needs ~$8/mo always-on NL VPS or retire) | Only **1 / 17** logged bars (**1 / 10** tagged = **10.0%**) is `mode=live`. Box slept **86.9%** of the 70.21h since start (overnight gaps **13.1–13.6h**). `P(entry=live & exit=live) ≈ 1.0%–1.2%` -> **~711–877 calendar days (23–29 months)** to reach the 30-trade pass bar on `pure_live` trades (vs 30d spec). Intraday 15m/1h candle decay shows **+36.1 bps (1h, N=91)** / **+60.9 bps (1h, N=56)** mean bounce missed by waiting 1h, and **-27.8 bps (-31.6%)** edge loss at +12h shifted entry/exit. |
| **A2. `hl_unlock_paper` on sleeping box** | **TESTABLE ON THIS BOX** (keep running) | Daily `00:00Z` entries woke **+7.30h to +7.95h** late on 23–25 Dec (overnight sleep ends 07:17–07:57Z). Exact HL 1h delay curve (Jun–Dec 2026): **`>=3%` (n=64)** `+2.47%` (0h) vs `+2.35%` (+8h, Δ `-0.12%`); **`>=5%` (n=10)** `+9.17%` (0h) vs `+8.21%` (+8h, Δ `-0.96%`). Full sample `T-7d..T0` vs `T-6d..T+1d`: `+2.88% -> +3.20%` (`>=3%`), `+4.19% -> +5.29%` (`>=5%`). 7-day cliff-short edge survives typical 7–8h wake delays intact. |
| **B1. Pendle v2 Fixed-Yield Stablecoin PTs (L2s / HyperEVM)** | **KILL (pre-flight)** as low-risk non-price structural payment | **HyperEVM (999):** 0 USD markets (4 HYPE LST pools only). **Base (8453):** every >7.83% USD pool has **$20k–$70k dust liquidity**. **Arbitrum (42161):** only 1 liquid >7.83% pool: `PT-sUSDai` (61.7d, `impAPY 10.91%`, `undAPY 8.41%`, liq `$2.88M`). After Pendle swap fee (~0.33%/yr), DEX routing (~0.30–1.18%/yr), and gas (~0.15–0.30%/yr), net APY is **~9.25%–10.14%** at $1k (**~9.10%–9.99%** at $500) — only **+1.4% to +2.3%/yr (+$14–$23/yr on $1k)** over HLP, and **77% of yield is illiquid GPU-backed private credit** (`sUSDai` docs: *"not a stablecoin... not instantly redeemable at par"*), NOT points farmers (points spread is only `+2.50%/yr`). Historical PT credit/depeg losses (`USD0++` -13% floor Jan 2025; Stream `xUSD` -74% / `$93M` loss & Elixir `deUSD` sunset Nov 2025) overwhelm +$14–$23/yr. |
| **B2. On-Chain DeFi Liquidations (Aave v3, Morpho Blue, Euler v2, HyperLend)** | **KILL (pre-flight)** | **Base Morpho Blue (live 30d to 2026-12-25 06:23Z, Underkeel):** **99.5%** of the `$16.8M` bonus occurred on **3 single crash days (3–5 Dec)**; 23/27 other days <`$250` total. **63%** went via **Chainlink SVR (Atlas) auctions**, where winners bid away **60%** of the bonus; remaining `$6.3M` contested under **200ms Base Flashblocks**. **Ethereum (Bitquery, 11 Nov–10 Dec 2026):** bots paid builders **30,390 ETH**; **Titan Builder kept 93%** of builder profit. **HyperLend** pooled USDC TVL is only `$4.9M`. Hopeless at <$1k and zero latency edge. |
| **B3. NL/EU Retail Corporate Actions (scrip dividends, rights, EU tenders)** | **KILL (pre-flight)** | Minimum trade commissions crush ≤€1,000 sizing: **DEGIRO NL** Euronext AMS `€3.00/leg = €6.00 RT (0.60% on €1k / 1.20% on €500)`, Xetra/EU `€4.90/leg = €9.80 RT (0.98%)` + `€2.50/yr` connectivity + `0.25%/leg` AutoFX; **IBKR Ireland** `€3.00 min/leg`; **Saxo NL** `€2.00 min/leg + 0.25% FX`; **Trading212** `€0` but `0.15% FX` and limited complex voluntary corporate-action elections. Dutch dividend WHT is **15%**, Box 3 (2026) is 36% of 6.00% notional above `€59,357`. Too few uncrowded EU retail-accessible events/yr to clear **~€78–€82/yr** HLP hurdle. |
| **B4. Passive DeFi Structural Yield Ceiling (25 Dec 2026)** | **Benchmark verified** | **HLP `7.83%` APR** remains the top liquid non-credit passive hurdle at <$1k. Next clean alternatives: `sUSDe` **4.78%** (30d **5.21%**), Maple USDC **4.88%** (30d **5.10%**), Morpho Base `SIRLOINUSDC` **5.30%** (3.06% base + 2.24% rew) / `STEAKUSDC` **4.29%**, Fluid Arb USDC **4.16%** (30d **4.83%**), HyperLend USDC **4.02%**, Sky `sUSDS` **3.80%**, Base Aave v3 USDC **3.50%**, HL Earn **3.10%**. |

**Bottom line:** **0 of 3 new Part B candidates passed pre-flight** as low-risk non-price structural payments beating live HL HLP (`7.83%`). On Part A, **`hl_negfund_paper` cannot generate valid `pure_live` OOS evidence on this sleeping box** — Philipp needs to decide whether to **retire it** or move it to an **~$8/mo always-on NL VPS** (note: at <$1k capital, `$96/yr` VPS = **9.6%/yr fixed drag**, which eats a huge chunk of the expected excess return over HLP!). **`hl_unlock_paper` stays live here.**

---

## PART A — Paper-Logger Viability & Execution-Delay Audit

*Source scripts & logs (read-only, untouched):* `scripts/hl_negfund_paper.py`, `scripts/hl_unlock_paper.py`, `notes/hl_paper_spec.json`, `research/2026-12-22-sub1k-crypto/paper_logs/{negfund_bars,negfund_trades,unlock_trades}.jsonl`, `{negfund,unlock}_state.json`, `logs/box_supervisor.log`, `logs/hl_{negfund,unlock}_paper.log`. Repro scripts in this folder: `part_a_logs.py`, `part_a_decay.py`.

### A.1 `hl_negfund_paper` Bar-Mode Breakdown, Delay Distribution & Box Suspend Telemetry

Logged span: **`2026-12-22T08:00:00Z` → `2026-12-25T04:00:00Z`** (18 expected 4h UTC bars; **17 logged**, **1 completely missed:** `2026-12-23T00:00:00Z`).

| `bar_mode` | Count | Share of logged (n=17) | Share of tagged (n=10) | Delay min / med / p75 / p90 / max (sec) |
|---|---:|---:|---:|---|
| `live` (≤600s) | **1** | 5.9% | **10.0%** | 82.4s (single bar: `2026-12-24T08:00Z`) |
| `delayed` (>600s, current bar) | **5** | 29.4% | **50.0%** | 3,564 / **7,204** / 11,966 / 13,385 / 14,332s (1.0–4.0h) |
| `backfill` (≥1 full bar missed) | **4** | 23.5% | **40.0%** | 26,318 / **34,694** / 41,293 / 42,349 / 43,052s (7.3–12.0h) |
| `legacy_untagged` (pre-23 Dec 13:04Z) | **7** | 41.2% | — | 75 / **3,441** / 6,666 / 10,052 / 14,072s (1 of 7 ≤600s: `2026-12-23T08:00Z`, 75s) |
| **All logged (n=17)** | **17** | 100.0% | — | 75 / **7,204 (2.0h)** / **14,332 (4.0h)** / **33,491 (9.3h)** / 43,052 (12.0h) |
| **Tagged only (n=10)** | **10** | — | 100.0% | 82.4 / **13,149 (3.7h)** / **28,090 (7.8h)** / **40,941 (11.4h)** / 43,052 (12.0h) |

**Box suspend telemetry (`logs/box_supervisor.log`):**
- **Full Dec 22 00:00Z → Dec 25 07:58Z (79.98h):** 25 suspends, **74.24h asleep (92.8%)**, 5.74h awake (7.2%). Median gap **1.61h** (5,790s), p75 **2.95h**, p90 **8.44h**, max **13.62h** (49,030s).
- **Since `hl_negfund_paper` start (Dec 22 09:45Z → Dec 25 07:58Z, 70.21h):** 19 suspends, **61.01h asleep (86.9%)**, 9.20h awake (13.1%). Median **1.67h** (6,004s), p75 **3.00h** (10,794s), p90 **10.03h** (36,099s), max **13.62h** (49,030s). 12 gaps ≥1h, 9 ≥2h, 4 ≥4h, 3 ≥8h.
- **Structural wake pattern:** The box wakes reliably only around **07:17–07:57Z** (just before the 09:00 CET morning run), so **`08:00Z` is the only 4h boundary consistently reachable live** (3/18 boundaries awake ≤10m in supervisor logs; 2/18 actually logged ≤600s). Overnight boundaries (`20:00Z, 00:00Z, 04:00Z`) sleep **13.1–13.6h** straight through every night.

**Current `primary_capped_filtered` closed trades (10 closed, 4W, equity `$995.52`, net `-$4.48`):**

| Mode pair (`entry -> exit`) | N | Sum PnL (USD) | Mean net bps |
|---|---:|---:|---:|
| `legacy_untagged -> legacy_untagged` | 4 | `-$4.4571` | `-222.9` |
| `legacy_untagged -> delayed` | 4 | `+$1.3606` | `+67.9` |
| `delayed -> backfill` | 1 | `-$0.1091` | `-21.9` |
| `delayed -> delayed` | 1 | `-$1.2725` | `-255.5` |

Open positions (2): `TRUMP` (`legacy_untagged`, `2026-12-22T08:00Z`), `kLUNC` (`live`, `2026-12-24T08:00Z`, delay `82.4s`). **0 of 10 closed trades are `pure_live` (`live -> live`).**

### A.2 Calendar Time to Reach Pre-Registered Pass Bar on `pure_live` Trades

Pre-registered bar (`notes/hl_paper_spec.json`): **≥30 days, ≥30 closed trades, mean net taker ≥ +20 bps/trade**, matching funding/price attribution signs.

Observed closed-trade rate: 10 closed trades in 2.93 days ≈ **3.42 closed trades/day** (~103/month).

| Live-bar definition | Per-bar live prob `p` | Joint trade prob | Expected `pure_live` trades/month | **Calendar time for 30 trades** |
|---|---:|---:|---:|---:|
| **Strict `live -> live`** (tagged bars only) | 1/10 = **10.0%** | `p² = 1.00%` | **1.03 / mo** | **~877 days (28.8 months)** |
| **Strict `live -> live`** (all 18 bars ≤600s) | 2/18 = **11.1%** | `p² = 1.23%` | **1.27 / mo** | **~711 days (23.4 months)** |
| Relaxed `entry=live` only (exits delayed/backfill) | 10.0%–11.1% | `p = 10%–11.1%` | 10.3–11.4 / mo | **79–88 days (2.6–2.9 months)** — *still exit-biased* |

*(Even if the box woke for `08:00Z` 100% of mornings, `1/6 = 16.7%` gives `p² = 2.78%` → **~316 days / 10.4 months** for 30 `live -> live` trades, AND samples only the 08:00Z UTC session = EU open/Asia close, not all sessions.)*

### A.3 Empirical Signal Decay vs Entry Delay (`hl_negfund_paper`)

Two complementary empirical measurements (reproducible via `part_a_decay.py`):

1. **Full 2-year cached 4h panel (`hl_alt_perps/data/panel_4h.pkl`, 51 coins, `2024-09-09` → `2026-12-22`, N=588 Pillar 1B signals, est. `28 bps` RT taker+spread):**

| Delay | Entry-only delay (exit on time at `j`) | Both entry & exit shifted (`i+d -> j+d`) |
|---|---|---|
| **+0h (0 bars)** | n=588 | price `+60.4` + fund `+55.5` = gross `+115.9` | net **`+87.9 bps`** (win 51.7%) | n=588 | price `+60.4` + fund `+55.5` | net **`+87.9 bps`** (win 51.7%) |
| **+4h (1 bar)** | n=539* | price `+66.8` + fund `+56.1` = gross `+122.9` | net `+94.9 bps` (win 50.1%) | n=587 | price `+62.2` + fund `+52.5` | net **`+86.7 bps`** (win 49.2%) |
| **+8h (2 bars)** | n=472* | price `+47.5` + fund `+59.5` = gross `+107.0` | net `+79.0 bps` (win 49.4%) | n=587 | price `+55.8` + fund `+50.3` | net **`+78.1 bps`** (win 49.4%) |
| **+12h (3 bars)** | n=414* | price `+51.0` + fund `+63.2` = gross `+114.2` | net `+86.2 bps` (win 50.5%) | n=587 | price `+39.4` + fund `+48.7` | net **`+60.1 bps`** (**−27.8 bps / −31.6%**) |

**49 trades already exited within 1 bar (+4h), 116 by +8h, and 174 (30%!) by +12h — delaying entry causes severe **sample-selection / survivorship distortion**.*

2. **Exact intraday Hyperliquid `candleSnapshot` (paired move from `0m` to `+Xm`, BTC-hedged — positive = short-covering bounce *missed* by waiting):**
   - **15m candles (last ~50d, N=56 signals, 13 coins):**
     - `0m → +15m`: **`+11.5 bps`** (±11.5 SE, med `+2.8 bps`)
     - `0m → +30m`: **`+55.9 bps`** (±23.8 SE, med `+15.3 bps`)
     - `0m → +60m`: **`+60.9 bps`** (±39.0 SE, med `+38.2 bps`)
     - `0m → +120m`: **`+28.8 bps`** (±50.6 SE, med `+13.6 bps`)
     - `0m → +240m`: **`+15.8 bps`** (±69.4 SE, med `+4.4 bps`)
   - **1h candles (last ~195d, N=91 signals, 17 coins):**
     - `0h → +1h`: **`+36.1 bps`** (±26.1 SE, med `+31.2 bps`)
     - `0h → +2h`: **`+19.3 bps`** (±34.1 SE, med `+10.1 bps`)
     - `0h → +4h`: **`-20.8 bps`** (±52.6 SE, med `-28.5 bps`, n=78 matched)

**Interpretation:** Even though the multi-day edge is noisy enough that +4h alone does not wipe it to zero, **the initial short-covering reversion spike concentrates in the first 30–60 minutes** (`+36.1 to +60.9 bps` mean missed bounce — nearly equal to the entire `+20 bps` pass bar and ~half of the gross price leg!), **30% of trades already hit their funding-positive exit within 12h**, and shifting execution by **+12h** (typical overnight backfill!) destroys **31.6% of net edge (`+87.9 → +60.1 bps`)** while flooding logs with look-ahead-free noise. That makes `delayed/backfill` entries invalid for forward OOS pass/fail decisions.

### A.4 Contrast with `hl_unlock_paper` (Daily 00:00Z, 7-Day Hold)

Wake delays at daily `00:00Z` boundary (from `box_supervisor.log`):
- `2026-12-23 00:00Z`: **+7.91h** (28,465s)
- `2026-12-24 00:00Z`: **+7.95h** (28,633s) — `EIGEN:2026-12-31` entered `same_day_delayed` (+28,618.5s)
- `2026-12-25 00:00Z`: **+7.30h** (26,267s)

**Empirical delay curve — Full sample (`cliff_net_decomposed.csv`, net taker):**
- `>=3%` (n=428): `T-7d..T0` **+2.88%** | `T-6d..T+1d` **+3.20%** | `T-8d..T-1d` **+2.77%**
- `>=5%` (n=212): `T-7d..T0` **+4.19%** | `T-6d..T+1d` **+5.29%** | `T-8d..T-1d` **+3.70%**

**Exact HL 1h intraday entry-delay curve (Jun–Dec 2026, gross BTC-hedged short alt + long BTC):**

| Entry delay after T-7d 00:00Z | `>=3%` (n=64): mean / med / win / Δ vs 0h | `>=5%` (n=10): mean / med / win / Δ vs 0h |
|---|---|---|
| **+0h** | **+2.47%** / +3.81% / 60.9% / baseline | **+9.17%** / +8.35% / 70.0% / baseline |
| **+2h** | +2.37% / +4.65% / 60.9% / `-0.09%` (med `-0.04%`) | +8.98% / +8.29% / 70.0% / `-0.19%` (med `+0.18%`) |
| **+4h** | +2.27% / +5.07% / 60.9% / `-0.19%` (med `-0.14%`) | +8.43% / +7.94% / 70.0% / `-0.74%` (med `-0.18%`) |
| **+8h** | **+2.35%** / +4.29% / 62.5% / **`-0.12%`** (med `-0.11%`) | **+8.21%** / +7.27% / 70.0% / **`-0.96%`** (med `-0.69%`) |
| **+12h** | +1.65% / +3.97% / 60.9% / `-0.82%` (med `-0.59%`) | +6.49% / +7.84% / 70.0% / `-2.68%` (med `-1.02%`) |
| **+24h** | +2.24% / +3.08% / 64.1% / `-0.22%` (med `-0.42%`) | +7.71% / +7.24% / 70.0% / `-1.46%` (med `+0.68%`) |

### A.5 Part A Verdict

- **`hl_negfund_paper`:** **Structurally untestable on this sleeping box.** At 10%–11% live-bar reachability, strict `live -> live` requires **~23–29 months** for 30 trades (vs 30d spec), and 1–12h delays miss both the initial 30–60m bounce and ~30% of short exits. **Decision needed from Philipp:** (a) **retire `hl_negfund_paper`**, OR (b) deploy an **always-on NL VPS (~$8/mo = $96/yr)** — caution: at <$1k capital, a `$96/yr` VPS costs **9.6%/yr fixed overhead**, turning a marginal real-world net edge into a steep hurdle unless capital scales above ~$3k–$5k (or the VPS is shared with another profitable bot).
- **`hl_unlock_paper`:** **TESTABLE on this box.** Regular 7–8h overnight wake delays preserve **~90%–95%** of the 7-day cliff-short edge (`-0.12%` at `>=3%`, `-0.96%` at `>=5%` on small n=10; full-sample +1d shift is actually *higher*). Currently tracking 24 upcoming events (`6 >=5%`, `24 >=3%`), **0 schedule diffs** across 97 matched coins. Keep running here with zero infra cost.

---

## PART B — Adversarial Pre-Flight Red-Team of Non-Price Structural Payment Mechanisms (<$1k)

*Live API snapshots taken 25 Dec 2026 ~08:58–09:05 CET (07:58–08:05 UTC). Repro script: `part_b_fetch.py`, `part_b_pendle_detail.py`.*

### B.1 Benchmark Check — Live DeFi Stablecoin Structural Yield Ceiling (25 Dec 2026)

Sources: Hyperliquid `POST https://api.hyperliquid.xyz/info` (`vaultDetails` for HLP `0xdfc24b077bc1425ad1dea75bcb6f8158e10df303`) and DeFiLlama Yields API (`GET https://yields.llama.fi/pools`, 18,925 pools).

| Venue / Protocol | Chain | Asset | TVL | Live APY/APR | 30d Mean | Key Risk Type |
|---|---|---|---:|---:|---:|---|
| **Hyperliquid HLP** | Hyperliquid L1 | USDC | `$137.1M` | **7.83% APR** *(vault API)* / 7.80% *(DL)* | 6.93% *(vault)* / 8.13% *(DL)* | Perp MM + liquidation backstop (benchmark) |
| Morpho Blue `SIRLOINUSDC` | Base | USDC | `$403.1M` | 5.30% (3.06% base + 2.24% rew) | 4.95% | Curated vault + token reward |
| Maple `USDC` | Ethereum | USDC | `$640.8M` | 4.88% | 5.10% | Institutional credit |
| Ethena `sUSDe` | Ethereum | sUSDe | `$812.4M` | **4.78%** | **5.21%** | Delta-neutral perp funding + basis |
| Morpho Blue `STEAKUSDC` | Base | USDC | `$297.0M` | 4.29% | 4.54% | Curated lending vault |
| Spark Savings `USDT` | Ethereum | USDT | `$642.9M` | 4.25% | 4.25% | Maker/Sky RWA + DeFi yield |
| Fluid Lending `USDC` | Arbitrum | USDC | `$60.1M` | 4.16% | 4.83% | Lending / DEX-backed liquidity |
| HyperLend Pooled `USDC` | Hyperliquid L1 | USDC | `$4.9M` | 4.02% | 4.84% | Small lending pool |
| Sky `sUSDS` | Eth / Arb | sUSDS | `$3,149.0M` | 3.80% | 3.80% | T-bills + crypto lending |
| Invesco `USTB` | Ethereum | USTB | `$541.2M` | 3.75% | 3.70% | Tokenized T-bills |
| **Aave v3 `USDC` (Base)** | **Base** | USDC | `$24.0M` | **3.50%** | **3.62%** | Blue-chip lending floor |
| Aave v3 `USDC` (Arb) | Arbitrum | USDC | `$19.5M` | 3.31% | 3.69% | Blue-chip lending floor |
| Hyperliquid Earn `USDC` | Hyperliquid L1 | USDC | `$184.2M` | 3.10% | 2.60% | Native borrow-lend floor |

*(Higher-APY HyperEVM entries like `liminal-basis LIMUSD` `10.31%`, `$11.7M` TVL, or `growihf` `127%` carry unverified vault/strategy/basis risks and are not clean risk-free floors.)*

---

### B.2 Candidate #1: Pendle v2 Fixed-Yield Stablecoin PTs (Arbitrum / Base / HyperEVM) — **VERDICT: KILL (pre-flight)**

Queried live: `GET https://api-v2.pendle.finance/core/v1/chains` (returns `[1,56,143,196,999,4663,8453,9745,42161,10,146,5000,80094]`), `/core/v1/{cid}/markets/active`, and `/core/v2/{cid}/markets/{addr}/data`.

**Live market inventory (25 Dec 2026):**

| Chain | Market | Days to Exp | `impliedApy` | `underlyingApy` | Points Spread (`imp - und`) | Pool Liq | Total TVL | Pendle `feeRate`* | Est. Net APY ($1k / $500)** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **HyperEVM (999)** | *4 markets total* | — | — | — | — | — | — | — | **0 USD markets** (all HYPE LSTs: 2.17%–4.02%) |
| **Arbitrum (42161)** | **`sUSDai`** (Feb 2027) | 61.7d | **10.91%** | 8.41% | **+2.50%** | **`$2.88M`** | `$25.32M` | 0.325% | **9.84%–10.14%** (unstake) / **9.25%–9.84%** (DEX exit) at $1k; **−0.15%** lower at $500 |
| Arbitrum (42161) | `sUSDai` (Jun 2027) | 180.7d | 8.82% | 8.41% | +0.41% | `$0.02M` | `$0.12M` | 0.251% | Dust liquidity |
| Arbitrum (42161) | `USDai` (Feb 2027) | 61.7d | 7.23% | 0.00% | n/a | `$0.17M` | `$1.01M` | 0.203% | Below HLP 7.83% |
| Base (8453) | `sUSD.infra` (Feb 2027) | 47.7d | 15.70% | 11.20% | +4.50% | **`$0.03M`** | `$0.04M` | 0.434% | **Dust liquidity** |
| Base (8453) | `USD.infra` (Feb 2027) | 47.7d | 13.20% | 0.00% | n/a | **`$0.02M`** | `$0.03M` | 0.344% | **Dust liquidity** |
| Base (8453) | `USD3` (Mar 2027) | 89.7d | 10.79% | 6.82% | +3.97% | **`$0.05M`** | `$0.15M` | 0.314% | **Dust liquidity** |
| Base (8453) | `reUSD` (Mar 2027) | 75.7d | 9.50% | 7.97% | +1.53% | **`$0.07M`** | `$0.07M` | 0.259% | **Dust liquidity** |
| Base (8453) | `USDe` (4 maturities) | 65–340d | 5.49%–7.05% | 0.00% | n/a | **`$0.01M`** | `$0.01–0.22M` | 0.053–0.060% | Below HLP 7.83% + dust |

**Note on Pendle `feeRate` formula:* Checking `feeRate / impliedApy` across all 8 markets reveals a constant ratio of **2.7%–3.0%** regardless of maturity (12.7d to 180.7d), confirming `extendedInfo.feeRate` is the **annualized implied-rate fee** (e.g. `0.325%/yr` on `sUSDai`, ≈ `5.5 bps` PT notional per 61.7d entry swap).  
***Est. Net APY for Arb `sUSDai` (5.92 rollovers/yr):* `10.91%` minus `0.33%` Pendle AMM fee minus `0.30%–0.59%` entry DEX routing (5–10 bps) minus `0.15%` Arbitrum gas at $1k (`$0.25 × 5.92 = $1.48/yr`; `0.30%` at $500) = **9.84%–10.14%** if redeeming via unstake epoch (ignoring lost yield during epoch queue!), or **9.25%–9.84%** with instant DEX exit (extra 5–10 bps/cycle). Note Ethereum mainnet PTs (`siUSD` 8.77%, `sUSDfr` 27.58%, `apyUSD` 16.20%, `strUSD` 11.00%, `sUSDx` 13.75%) suffer **~$5/cycle L1 gas** (2.5%–14% drag at $1k on 13–62d maturities) AND carry the exact same private-credit/exotic-yield risks.

**Adversarial reality check — why `>7.83%` PT yield is NOT a free points-farmer payment:**
1. **Only 23% of `PT-sUSDai`'s yield comes from YT buyers/points farmers (`+2.50%`).** The remaining **77% (`8.41%`, 30d mean `7.13%`)** is a **+4.91% credit spread over Aave USDC (3.50%)**. Verbatim from `docs.usd.ai/depositor/susdai`:
   > *"sUSDai is not a stablecoin. It is not instantly redeemable at par value. It represents a claim on underlying assets that include illiquid GPU-collateralized loans, and redemptions are subject to epoch-based timing constraints."*
2. **Realized tail risk on "stablecoin" Pendle PTs (2025 historical record):**
   - **Usual `USD0++` (Jan 2025):** Protocol lowered early redemption floor from `$1.00` to **`$0.87`** (secondary price dropped to ~`$0.92`, up to **-13%** instant floor haircut), stranding PT/YT markets (source: Blockworks Jan 10, 2025).
   - **Stream Finance `xUSD` & Elixir `deUSD` (Nov 2025):** A **`$93M`** off-chain manager trading loss detonated a **`$285M`** cross-protocol cascade across Morpho/Euler/Silo where hardcoded `$1` oracles froze liquidations; `xUSD` crashed **-74% to `$0.260`**, and Elixir sunset `deUSD` (source: Pharos case study, Jun 15, 2026).
3. **Asymmetry math at $1,000:** Net excess over live HLP (`7.83%`) is only **+$14 to +$23/yr** (and **less** if accounting for unstake-epoch idle days). A single **10% credit haircut / depeg** erases **4.3 to 7.1 YEARS** of excess return over HLP. Plus, holding `PT-sUSDai` earns only **~+1.0% to +1.8%/yr** net over native `sUSDai` staking — so Pendle's wrapper adds rollover effort + smart-contract surface for ~$10–$18/yr!
- **Verdict:** **KILL (pre-flight).** Does not clear the risk-adjusted hurdle over HLP as a non-price structural payment mechanism. (Note: if Philipp ever explicitly wanted a small private-credit sleeve, native `sUSDai` / `PT-sUSDai` Arb Feb 2027 is the only liquid L2 venue — but that is credit risk-taking, not free structural alpha.)

---

### B.3 Candidate #2: On-Chain DeFi Liquidations (Aave v3, Morpho Blue, Euler v2, HyperLend) — **VERDICT: KILL (pre-flight)**

Even with flash loans eliminating the `<$1k` capital floor, live 2025–2026 empirical data kills retail participation immediately:
1. **Morpho Blue on Base — live 30-day data (`underkeel.xyz/liquidations`, snapshot `2026-12-25 06:23 UTC`):**
   - Total 30d window (`2026-11-25` to `2026-12-25`): **25,580 liquidations**, `$358M` debt repaid, **`$16.8M`** bonus seized (`$6.1k` bad debt).
   - **Extreme burstiness:** **99.5% of the entire month's bonus (`$16.7M` of `$16.8M`) occurred on 3 crash days (3–5 Dec 2026)**. 23 of the remaining 27 days had **<`$250`** total protocol-wide bonus (9 days had `$0–$10`).
   - **Auction extraction:** **63%** of bonus passed through **Chainlink SVR (Atlas) auctions**, where winning searchers paid **60% of the auctioned bonus** as bids just for liquidation rights.
   - **Latency wall:** The remaining `$6.3M` outside SVR is contested on **Base Flashblocks (200ms preconfirmations)** — completely inaccessible to a sleeping box or retail VPS without co-located sequencer/RPC infrastructure.
2. **Ethereum Mainnet — live 30-day builder investigation (Bitquery, `11 Nov – 10 Dec 2026`, verified 12 Dec 2026):**
   - Searchers/users paid block builders **30,390 ETH** in 30 days; builders retained **7,568 ETH** after validator payments; **Titan Builder alone kept 93%** of builder profit — peaking during the **3–5 Dec** liquidation cascade.
3. **HyperEVM / HyperLend & Long-tail:**
   - **HyperLend** pooled USDC TVL is only **`$4.9M`** (DeFiLlama 25 Dec) — negligible steady-state liquidation volume vs infra/dev maintenance.
   - **Euler v2** reverse Dutch auctions eliminate gas-war priority spikes, which paradoxically pushes margins even tighter (every flash-loan searcher monitors the exact breakeven discount tick programmatically and settles instantly once bonus > gas + swap slippage).
- **Verdict:** **KILL (pre-flight).** Zero latency edge, SVR/builder auction extraction of 60%–93% of gross profit, and 99.5% crash-day concentration. Fixed RPC + always-on infra costs exceed realistic EV at <$1k.

---

### B.4 Candidate #3: NL/EU Retail Corporate-Action / Calendar Flows (<€1,000) — **VERDICT: KILL (pre-flight)**

Checked published Dutch-entity broker fee schedules (sources: `euinvestinghub.com` updated 14 Dec 2026, `quantroutine.com`, DEGIRO helpdesk):

| Broker (Entity serving NL) | Euronext AMS share trade | Xetra / other EU share | FX fee | Notable corporate-action constraint |
|---|---|---|---|---|
| **DEGIRO** (flatexDEGIRO NL branch) | **€2.00 + €1.00 = €3.00/leg (€6.00 RT)** | **€3.90 + €1.00 = €4.90/leg (€9.80 RT)** + €2.50/yr connectivity | 0.25%/leg AutoFX | Standard dividends/mandatory CAs €0; voluntary elections (tenders/rights) handled *best-effort* via `ca@degiro.ie` (non-standard handling restrictions). |
| **IBKR Ireland** (CBI) | **€3.00 min/leg (€6.00 RT)** (+€0.75 Euronext ETF) | €3.00 min/leg | 3 bps auto (or 0.2 bps, $2 min) | Programmatic API, best election workflow, but €6 RT kills ≤€1k trades. |
| **Saxo NL** (Saxo Bank A/S NL) | **0.08%, min €2.00/leg (€4.00 RT)** | min €2.00–€10/leg | 0.25%/leg | Banking licence; min €4 RT + 0.50% RT FX on non-EUR. |
| **Trading 212** (EU GmbH, BaFin) | €0 commission | €0 commission | 0.15%/leg | No API; restrictive/unsupported complex voluntary elections (scrip/rights/tenders). |

**Economics at ≤€1,000 against live HLP (~€78/yr at 7.83%):**
- Round-trip commission floor on **DEGIRO/IBKR** is **0.60% (Euronext AMS) to 0.98% (Xetra/EU)** on €1,000 (**1.20%–1.96% on €500**), plus **0.50% RT FX** on LSE/non-EUR names.
- Dutch **dividend withholding tax is 15%** (creditable in IB, friction/cash-drag in foreign jurisdictions like DE/FR/CH where excess WHT recovery fees exceed the dividend on ≤€1k!). **Box 3 (2026):** 36% on 6.00% notional investment return above `€59,357` tax-free threshold per person (not binding below €59k, noted for completeness).
- Qualifying EU retail-accessible, non-crowded scrip-dividend / odd-lot-like events number only a handful per year (unlike US SEC odd-lot self-tenders, which *already* capped at ~$1–$5/yr at $129 in `2026-12-17-niche`). With €4–€10 RT fees per event and ~1–3% gross discount on typical EU optional dividends/rights issues, **net EUR/yr at ≤€1,000 is ~€0–€25/yr** — far below passive HLP (**~€78/yr**).
- **Verdict:** **KILL (pre-flight).** Broker minimums + foreign WHT friction + lack of US-style odd-lot preference eliminate sub-€1k EV.

---

## Decisions / Next Actions Requiring Philipp

1. **`hl_negfund_paper` disposition:** Retire it (recommended at <$1k capital), **OR** move it to an always-on ~$8/mo NL VPS (warning: `$96/yr = 9.6%/yr` fixed drag at $1k). It cannot reach its 30-trade `pure_live` pass bar on this sleeping box (~23–29 months).
2. **Keep `hl_unlock_paper` running here:** Zero infra cost; executes `EIGEN:2026-12-31` exit and `STABLE:2027-01-07` `primary_5pct` entry (7.95%) cleanly despite 7–8h overnight wakes.
3. **Capital benchmark:** Passive **Hyperliquid HLP (7.83% APR today)** continues to beat every clean risk-adjusted sub-$1k non-price structural payment mechanism tested to date.
