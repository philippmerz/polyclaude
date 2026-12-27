# CEX Spot Listing Pump-Fade on Hyperliquid Perps (Upbit KRW & Binance Spot)

**Date:** 2026-12-27 (afternoon CET)  
**Account context:** ~$120 trading capital (<$1k account), NL retail, Hyperliquid perps ($10 min notional, NL open, $0 extra server cost on existing `polyclaude-paper-nl` VPS).  
**Benchmark hurdle:** HLP passive vault (`7.55%` live APR, `10.72%` 2026 YTD).  
**Verdict:**
- **Upbit KRW Listing Fade (`all_d12_h168`, BTC-hedged, +12h entry, 7d hold): PASS PRE-FLIGHT & HISTORICAL AUDIT -> PAPER-TEST CANDIDATE.** (Not yet live-validated; 0 paper trades.)
- **Binance Spot Listing Fade: KILL** (fails multiple-testing: `p_Holm = 1.000`, `DSR = 0.34`, `CI90 [-0.3%, +12.5%]`, only 5 events in 2026).

---

## 1. Plain Big-Picture Reality Check & Adversarial Pre-Flight

- **Economic mechanism:** South Korea's Upbit KRW fiat on-ramp is structurally segmented by Korean capital controls and domestic retail FOMO ("Kimchi listing pump"). When Upbit lists a KRW spot pair for a token that **already trades as a perpetual on Hyperliquid**, retail buying and short-covering spike the HL perp (24h pre-listing mean `+17.9%`, median `+8.7%`). Over the subsequent 7 days, existing holders and spot arbitrageurs sell into the new liquidity and the pump mean-reverts.
- **Why it is not trivially arbed away:** Holding a multi-day short against a violent retail pump carries asymmetric squeeze risk (MAE up to `-115.8%` at `+4h` entry) and extreme negative funding (shorts paid `-26.6%` in 48h on `HYPER`). Fast latency bots will not hold 7-day inventory with squeeze tail risk.
- **Why it fits our constraints (<$1k, NL retail, no LLM):**
  - **Venue & minimums:** Hyperliquid perps are NL-open, `$10` min notional/leg, `4.5 bps` taker fee/leg (`18 bps` RT for 2-leg BTC-hedged trade). Median live L2 spread on 2026 Upbit-listed coins is `3.19 bps` (`21.2 bps` total RT vs our conservative `40 bps` baseline and `60 bps` stress test).
  - **Zero latency sensitivity:** Primary rule enters `+12h` after Upbit KRW first trade open — easily detected mechanically by polling `https://api.upbit.com/v1/market/all?isDetails=false` (verified `HTTP 200`, `302 ms` from `polyclaude-paper-nl`). No scraping, no LLM.
  - **Margin math at $120:** `25%` equity per leg (`$30/leg`, always `>= $10` min), max 3 concurrent trades (`0` skipped in 2024–2026).

---

## 2. Complete Universe & Zero-Look-Ahead Hygiene

1. **All 235 Hyperliquid perps** (177 active + **58 delisted**, zero HL survivorship bias) intersected with all Upbit `KRW-*` spot pairs (`121` matches) and Binance Spot `*USDT` pairs (`183` matches), normalizing `k`-prefixed HL tickers (`kPEPE`, `kBONK`, etc.).
2. **Exact first-trade timestamp** `T_list` pulled via Upbit `candles/months -> days -> 60m` and Binance `klines 1M -> 1h`.
3. **Strict pre-event existence filter (zero look-ahead):** Required HL perp `first_candle <= T_list - 7d` AND `>= 24` hourly `fundingHistory` records strictly before `T_list` (eliminates 6 pre-launch backfilled-candle artefacts).
4. **Final valid universe (97 events):**
   - **Upbit KRW:** `n = 68` (`2024: 14`, `2025: 26`, `2026: 28`; `66` with valid entry candles: `39` IS 2024–2025, `27` OOS 2026).
   - **Binance Spot:** `n = 29` (`2023: 3`, `2024: 10`, `2025: 11`, `2026: 5`).
5. **Causal execution & exact funding:** Entry at next bar open `o(T_list + delay)` using HL `4h` candles (Sep 2024–Dec 2026, `n = 58`) with `1d` fallback (Feb–Aug 2024, `n = 8`). Exit at `o(T_entry + hold)` or last available bar close if delisted. Exact hourly HL `fundingHistory` summed over `[T_entry, T_exit)` for both legs (`net_fund = sum(alt_f) - sum(btc_f)`).

---

## 3. Main Results (BTC-Hedged, 40 bps RT Cost, 24-Variant Grid)

### Upbit KRW (Complete 2024–2026 Universe, `n = 66`)

| Variant | n (IS/OOS) | Gross% | Fund% | Net% | Med% | IS 24–25 | OOS 2026 | All CI90% (wk-boot) | OOS CI90% | p_Holm | DSR | Min MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`all_d12_h168` (Primary)** | **66 (39/27)** | **+8.33%** | **-1.37%** | **+6.56%** | **+6.42%** | **+6.17%** | **+7.13%** | **[+4.1, +9.1]** | **[+3.9, +10.6]** | **0.000** | **0.95** | **-56.3%** |
| `all_d24_h168` | 66 (39/27) | +7.33% | -1.03% | +5.91% | +5.11% | +6.02% | +5.74% | [+3.5, +8.4] | [+2.1, +9.3] | 0.000 | 0.94 | -55.7% |
| `all_d4_h168` | 66 (39/27) | +9.36% | -1.86% | +7.11% | +7.91% | +6.00% | +8.70% | [+3.8, +10.4] | [+5.7, +11.7] | 0.024 | 0.88 | -115.8% |
| `pump10_d24_h168` | 32 (23/9) | +9.94% | -1.39% | +8.15% | +9.89% | +8.64% | +6.91% | [+5.1, +11.5] | [+1.6, +12.5] | 0.000 | 0.92 | -46.3% |
| `pump10_d4_h168` | 35 (24/11) | +11.78% | -3.13% | +8.25% | +11.60% | +8.74% | +7.19% | [+3.1, +13.3] | [+3.7, +10.7] | 0.133 | 0.70 | -115.8% |

- **Why `all_d12_h168` is superior to `all_d4_h168`:** Waiting 12h instead of 4h avoids the worst initial KRW short-squeeze blowoffs (cutting worst MAE in half from `-115.8%` to `-56.3%` and cutting funding drag from `-1.86%` to `-1.37%`), raising `DSR` to **`0.95`** and `p_Holm` to **`0.000`** with zero filters.
- **Year-by-year consistency (`all_d4_h168`):** 2024 bull `+4.22%` (n=14, 57% win), 2025 `+6.99%` (n=25, 68% win), 2026 OOS `+8.70%` (n=27, 78% win). Strict 4h-only (`n=58`): `+7.90%` (IS `+7.20%`, OOS `+8.70%`).

### Binance Spot (Complete 2023–2026 Universe, `n = 29`) — KILLED

- Best unfiltered variant `all_d12_h168`: `+5.86%` net (IS `+4.51%`, OOS `+12.33%` on `n=5`), `CI90 [-0.3%, +12.5%]`, **`p_Holm = 1.000`**, **`DSR = 0.34`**, `MinMAE -103.9%`. Fails multiple testing and has shrunk to 5 events/yr in 2026.

---

## 4. Six-Part Adversarial Audit (`upbit_krw`, `all_d12_h168`)

1. **Alt-Beta Placebo Control — PASSED:** On the exact same 66 7-day windows, a 7-alt equal-weight basket (`ETH, SOL, ARB, OP, LINK, SUI, AVAX`) minus BTC drifted only `-0.97%`. Hedging our short alt against **ETH** yields **`+6.56%`** (IS `+6.09%`, OOS `+7.25%`); hedging against the **7-Alt Index** yields **`+6.09%`** (IS `+5.74%`, OOS `+6.58%`). The edge is genuine Upbit listing-pump reversion, NOT alt-vs-BTC bear drift.
2. **Causal Pre-Event Liquidity Filter & Live L2 Spreads — PASSED:** Filtering strictly on pre-event 7d ADV (`[T_list-8d, T_list-1d)`) preserves the edge across every tier: `>=$0.25M` (`n=56`, `+6.37%`), `>=$0.50M` (`n=53`, `+6.34%`), `>=$1.00M` (`n=46`, `+6.63%`, OOS `+6.28%`, vs AltIdx `+6.16%`), `>=$2.00M` (`n=36`, `+5.96%`). Live HL L2 median spread across 10 2026 Upbit-listed coins is `3.19 bps` (`21.2 bps` total RT vs our `40 bps` baseline).
3. **Funding Sign Verification — VERIFIED:** Inspected raw hourly HL funding on `HYPER` (2025-07-10: min `-2.49%/hr`, 48h sum `-26.56%`) and `NOT` (2026-12-17: 48h sum `-4.45%`). Shorts correctly paid these funding costs in the backtest.
4. **Ticker-Collision Audit — PASSED (GUARD REQUIRED IN LIVE/PAPER):** Compared Upbit KRW prices (÷ implied USD/KRW `1348.5`) against HL mids across all 68 pairs. Zero collisions among the 66 evaluated trades, **but** `AI` (delisted on HL) collided between Upbit's `Gensyn` (`$0.0122`) and HL's `Sleepless AI` (`$0.1256`). Any paper/live logger MUST enforce a hard price-parity guard (`0.80 <= upbit_usd / hl_mid <= 1.25`).
5. **Interaction with `hl_negfund_paper` — IMPORTANT FINDING:** On the `22/66` Upbit events where HL 4h funding at `T_list + 12h` was `<= -75%` APR (the exact `hl_negfund` long-entry zone), shorting the Upbit pump STILL netted **`+9.21%`** (after paying `-4.18%` funding). Outside that zone (`44/66`), `d12_h168` netted `+5.23%` (`+0.03%` funding). Do NOT touch the frozen `hl_negfund` spec, but note that fresh Upbit KRW listings are an adverse selection trap for `hl_negfund`.
6. **Discrete Portfolio Simulation ($120 & $1,000, 2024–2026, 40 bps RT, Exact Overlap):**
   - **`d12_h168` (no stop, 25% equity/leg, max 3 conc):** `$120 -> $338.06`, **`+44.3%` CAGR**, **2026 OOS `+59.0%`**, **`MaxDD -9.6%`**, 0 skipped for min notional or cap.
   - **`d12_h168` (50% stop-loss, 25% equity/leg, max 3 conc):** `$120 -> $242.26`, **`+28.3%` CAGR**, **2026 OOS `+59.0%`**, **`MaxDD -12.8%`**.
   - **Residual risks / caveats:** (a) Upbit delisting survivorship — coins listed on Upbit KRW in 2024–2026 and subsequently delisted by DAXA are absent from `market/all`, though delisted/dying coins would conservatively *help* a short-fade strategy; (b) 2024–2026 includes no prolonged alt-season mania like 2021 where KRW listing pumps ran +200% for weeks (mitigated by `+12h` delay + `50%` stop-loss + `25%` leg sizing); (c) requires forward live paper logging before any live capital.

---

## 5. Proposed Frozen Paper Spec (Ready for Deployment on `polyclaude-paper-nl`)

- **Signal:** Poll `https://api.upbit.com/v1/market/all?isDetails=false` every 15 min on `polyclaude-paper-nl`. Detect any new `KRW-*` symbol matching an active HL perp (with `0.80 <= upbit_usd / hl_mid <= 1.25` price-parity guard and `pre_7d_adv >= $250k`).
- **Execution (paper, log-only):** Enter at `T_detect + 12h` (shadow track at `+4h`), short alt + long BTC equal notional (`25%` equity/leg, max 3 concurrent, `50%` hard stop-loss, live L2 book walk + exact hourly HL funding + `4.5 bps/leg` taker fee). Exit at `+168h` (7d).
- **Pass criteria before any live money:** `n >= 20` clean live paper trades (~8–9 months), net mean `>= +3.0%/trade` with CI90 lower bound `> 0`, annualized paper CAGR `> HLP + 500 bps`, `MaxDD > -15%`, and Philipp's explicit go.
