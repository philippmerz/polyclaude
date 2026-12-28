# Bithumb KRW Spot Listing Pump-Fade on Hyperliquid Perps

**Date:** 2026-12-28 (~09:25 CET)  
**Account context:** ~$120 trading capital (<$1k account), NL retail, Hyperliquid perps ($10 min notional/leg, NL open, $0 extra server cost on existing `polyclaude-paper-nl` VPS).  
**Benchmark hurdle:** HLP passive vault (`7.54%` live APR, `10.72%` 2026 YTD).  
**Verdict:** **KILL.** Passes pre-flight red-team, **fails empirical & multiple-testing audit** once simultaneous Upbit listings (`±7d`) are excluded. Pre-committed primary spec (`all_d12_h168`, pure ex-Upbit, `n = 47`) nets **`+1.90%`** (`CI90 [-1.7%, +5.2%]`, `p_Holm = 0.985`, `DSR = 0.19`, discrete `$120` CAGR `+6.6%` / 2026 OOS `+2.6%` < HLP). **0/18 variants** pass `p_Holm < 0.05` or `DSR >= 0.95`.

---

## 1. Plain Big-Picture Reality Check & Adversarial Pre-Flight

- **Hypothesis:** Upbit KRW spot listings passed our 27 Dec historical audit (`+6.56%`/trade, `p_Holm = 0.000`, `DSR = 0.95`). Bithumb is South Korea's #2 KRW fiat on-ramp (~25–35% KRW market share, **491 KRW pairs** vs Upbit's 308). If standalone Bithumb KRW listings also generate a Korean retail listing pump on existing Hyperliquid perps, fading them would double our event cadence and cut forward paper-validation time in half.
- **Pre-flight red-team (PASSED):**
  - **Venue & minimums:** Hyperliquid perps (NL-open, `$10` min/leg, `4.5 bps` taker/leg = `18 bps` RT for 2-leg BTC-hedged trade; conservative `40 bps` RT baseline + `60 bps` stress test). Live HL L2 median spread across 2026 Bithumb-listed active HL coins (`n = 13`) is `7.55 bps` (mean `12.47 bps`, max `38.10 bps` on `NOT`) -> `~25.6 bps` median total RT.
  - **API & cost:** `https://api.bithumb.com/v1/market/all?isDetails=false` returns `HTTP 200` in `1.12s` from `polyclaude-paper-nl` (zero auth, zero LLM, `$0` extra infra).
  - **Margin math at $120:** `25%` equity/leg (`$30/leg >= $10`), max 3 concurrent, `50%` stop-loss, zero latency race (`+4h/+12h/+24h` entry).
  - **Key red-team question:** Does Bithumb have *incremental* edge independent of Upbit, or is any apparent Bithumb edge just simultaneous Upbit+Bithumb listings?

---

## 2. Complete Universe & Zero-Look-Ahead Hygiene

1. **All 235 Hyperliquid perps** (177 active + **58 delisted**, zero HL survivorship bias) intersected with all **491 Bithumb `KRW-*` spot pairs** -> **159 matched pairs** (normalizing `k`-prefixed HL tickers).
2. **Exact first-trade timestamp `T_list`** pulled via Bithumb `candles/months -> days -> minutes/60`: **98 listings in 2024–2026**.
3. **Strict causal pre-event HL existence filter:** Required HL perp `first_candle <= T_list - 7d` AND `>= 24` hourly `fundingHistory` records strictly before `T_list` -> **66 valid events** (32 rejected as too new / insufficient pre-event funding; `2024: 27`, `2025: 26`, `2026: 13`).
4. **Upbit-overlap classification (exact `T_list` cross-reference):**
   - `simultaneous_upbit` (`|T_bithumb - T_upbit| <= 7d`): **16 events** (excluded from pure-Bithumb primary test).
   - **Pure ex-Upbit Bithumb:** **50 raw events** (`47` evaluable with entry candles: `40` IS 2024–2025, `7` OOS 2026), comprising `bithumb_before_upbit` (`20`), `bithumb_only` (`18`), `bithumb_after_upbit_old` (`8`), and `bithumb_after_upbit` (`4`).
5. **Causal execution & exact funding:** Entry at next bar open `o(T_list + delay)` on HL `4h` candles (`1d` fallback pre-Sep 2024), exit at `o(T_entry + hold)` (or last bar close if delisted), exact hourly HL `fundingHistory` summed over `(T_entry, T_exit]` for both legs.

---

## 3. Main Results: The Upbit-Overlap Illusion & 18-Variant Grid

### A. Pre-Committed Primary Spec (`all_d12_h168`, BTC-Hedged, 40 bps RT) by Upbit Overlap

| Subset | n (IS/OOS) | Net% | Med% | IS 24–25 | OOS 2026 | CI90% (wk-boot) | Win% |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALL Bithumb (naive, incl. sim Upbit) | 62 (49/13) | +3.41% | +6.13% | +3.06% | +4.71% | [+0.1, +6.5] | 67.7% |
| **`simultaneous_upbit` (`±7d`, EXCLUDED)** | **15 (9/6)** | **+8.11%** | **+8.95%** | **+7.89%** | **+8.44%** | **[+0.9, +15.1]** | **80.0%** |
| **PURE ex-Upbit Bithumb (PRIMARY)** | **47 (40/7)** | **+1.90%** | **+5.10%** | **+1.97%** | **+1.50%** | **[-1.7, +5.2]** | **63.8%** |
| └ `bithumb_only` | 18 (15/3) | +1.69% | +7.08% | +1.84% | +0.96% | [-4.7, +7.2] | 61.1% |
| └ `bithumb_before_upbit` | 18 (16/2) | +0.97% | +4.96% | +0.05% | +8.30% | [-6.1, +6.6] | 77.8% |
| └ `bithumb_after_upbit` (all) | 11 (9/2) | +3.78% | -0.11% | +5.61% | -4.47% | [-1.2, +10.1] | 45.5% |

- **Decisive economic finding:** Pure ex-Upbit Bithumb listings **do NOT generate a systematic pre-listing pump on global HL perps** — mean 24h pre-listing return was `+1.3%` in 2024 (`n=22`, net `-1.32%`), `-3.9%` in 2025 (`n=18`, net `+6.00%`), and `-0.3%` in 2026 (`n=7`, net `+1.50%`), compared to Upbit KRW's `+17.9%` mean (`+8.7%` median). Almost the entire naive Bithumb edge came from the 15 simultaneous Upbit listings (`+8.11%`).

### B. 18-Variant Grid on Pure ex-Upbit Bithumb (40 bps RT, BTC-Hedged) — 0/18 Survivors

| Variant | n (IS/OOS) | Gross% | Fund% | Net% | Med% | IS% | OOS% | CI90% (wk-boot) | p_Holm | DSR | Min MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `all_d4_h168` (best grid) | 47 (40/7) | +6.42% | -0.60% | +5.42% | +6.39% | +5.23% | +6.47% | [+1.8, +8.8] | **0.129** | **0.67** | -140.3% |
| `pump10_d4_h168` | 6 (4/2) | +10.81% | -1.34% | +9.07% | +9.46% | +11.97% | +3.27% | [+2.9, +15.2] | 0.474 | 0.63 | -18.9% |
| `all_d24_h168` | 47 (40/7) | +3.95% | -0.45% | +3.09% | +4.29% | +3.39% | +1.40% | [+0.2, +6.1] | 0.600 | 0.43 | -139.1% |
| `all_d4_h72` | 47 (40/7) | +3.55% | -0.43% | +2.72% | +3.13% | +2.87% | +1.87% | [-0.0, +5.4] | 0.600 | 0.44 | -83.8% |
| **`all_d12_h168` (pre-committed)** | **47 (40/7)** | **+2.87%** | **-0.56%** | **+1.90%** | **+5.10%** | **+1.97%** | **+1.50%** | **[-1.7, +5.2]** | **0.985** | **0.19** | **-154.1%** |
| `all_d12_h72` | 47 (40/7) | -0.09% | -0.36% | -0.85% | -0.70% | -0.91% | -0.46% | [-5.2, +2.6] | 1.000 | 0.01 | -104.5% |

- **0 of 18 variants** pass `p_Holm < 0.05` or `DSR >= 0.95`.
- Even the post-hoc best variant (`all_d4_h168`) fails `p_Holm` (`0.129`) and `DSR` (`0.67`), was flat in 2024 (`+0.67%`, `n=22`), carries `-140.3%` worst MAE, has only `n=7` OOS trades in 2026, and drops to `+3.56%` (`CI95 [-0.0%, +6.7%]`) when hedged against the 7-alt index.

---

## 4. Six-Part Adversarial Audit (Pure ex-Upbit Bithumb)

1. **Upbit-Overlap Decomposition — FAILED:** Removing the 15 `±7d` simultaneous Upbit events cuts `all_d12_h168` from `+3.41%` to `+1.90%` (`CI90 [-1.7%, +5.2%]`).
2. **Alt-Beta Placebo Control — FAILED:** Placebo 7-alt equal-weight minus BTC on the exact same 47 windows was `-0.83%`. Hedging `all_d12_h168` against ETH gives `+1.73%` (`CI90 [-1.3%, +4.5%]`); against the 7-alt index gives **`+1.07%` (`CI90 [-2.0%, +3.8%]`)**. Cost stress at 60 bps RT gives `+1.70%`. Ex-outlier (`BIO`, `-59.4%` net, `-154.1%` MAE): `+3.24%`, `DSR = 0.48` (still fails).
3. **Causal Pre-Event 7d ADV Filter — FAILED:** Across every liquidity tier (`>=$0.25M` `n=46` `+1.79%`, `>=$0.50M` `n=36` `+1.70%`, `>=$1.00M` `n=28` `+2.02%`, `>=$2.00M` `n=22` `+0.34%`), `CI90` includes zero.
4. **Full 66/66 Parity Audit (Ticker-Collision & Redenomination Check):** Comparing Bithumb opening KRW price (÷ daily `KRW-BTC / HL_BTC`) vs HL price at `T_list` covered all 66 events and caught `4` outside `[0.80, 1.25]`, including **`STRAX`** (`2024-03-27`, ratio `0.0831`, 10:1 token redenomination mismatch) plus opening-hour volatility on `ARK` (`1.86`), `ZRO` (`1.31`), and `HYPER` (`0.47`, simultaneous Upbit). Confirms the `[0.80, 1.25]` parity guard is essential on Korean CEX feeds.
5. **Interaction with `hl_negfund_paper`:** Unlike Upbit KRW listings (where shorting inside `ann_f4h <= -75%` netted `+9.21%`), pure ex-Upbit Bithumb listings inside `ann_f4h <= -75%` (`n = 9`) netted **`-3.18%`** (funding `-2.93%`). Standalone Bithumb listings are not an adverse-selection trap for `hl_negfund`.
6. **Discrete Portfolio Simulation ($120 & $1,000, 25%/leg, max 3 conc, 40 bps RT):**
   - `all_d12_h168` (50% stop): `$120 -> $145.69` (**`+6.7%` CAGR**, **2026 OOS `+2.6%`**, `MaxDD -15.1%`, 0 skipped) — **below HLP passive (`7.54%` live / `10.72%` 2026 YTD)** while taking `-15%` drawdown and `-154%` single-trade squeeze tail.
   - `all_d4_h168` (50% stop, grid-mined): `$120 -> $212.74` (`+21.0%` CAGR, 2026 OOS `+11.8%` on `n=7`, `MaxDD -15.0%`), fails multiple testing (`p_Holm = 0.129`, `DSR = 0.67`).

---

## 5. Conclusion

**KILL Bithumb KRW listing pump-fade.** Do not deploy a Bithumb paper logger. The empirical contrast sharpens our thesis on `upbit_krw_fade_paper`: Upbit's dominant Korean retail share drives genuine `+17.9%` pre-listing pumps that mean-revert (`+6.56%`, `DSR 0.95`); #2 Bithumb does not move global HL perps on its own.
