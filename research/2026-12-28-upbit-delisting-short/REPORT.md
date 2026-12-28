# Upbit / DAXA Delisting & Investment-Warning Short on Hyperliquid Perps — KILL

**Date:** 2026-12-28 (~14:20 CET)  
**Verdict:** **KILL** (0/50 variants pass `p_Holm < 0.05` or `DSR >= 0.95`; all `p_Holm = 1.000`, max `DSR = 0.27`; `$120` BTC-hedged 50%-stop sim returns `-4.91%`, `MaxDD -18.22%` vs HLP `7.70%` APR).

---

## 1. Pre-Flight Adversarial Red-Team & Reality Check

- **Motivation:** Natural sibling to the Upbit KRW spot listing pump-fade (which passed and is paper-trading on `polyclaude-paper-nl`). On 24 Dec 2026, `INIT` received an Upbit DAXA delisting notice (`거래지원 종료 안내`) and its HL funding dropped to `-1,911%` to `-4,380%` APR. Hypothesis: Korean retail forced liquidation before Upbit delisting or during DAXA Investment Warning (`거래 유의 종목 지정`) creates post-announcement downward drift on HL perps.
- **Venue / Feasibility:** Hyperliquid perps (NL-open via `polyclaude-paper-nl`, `$10` min/leg, `4.5 bps` taker fee/leg = `9 bps` unhedged / `18 bps` BTC-hedged). Upbit public announcements API (`api-manager.upbit.com/api/v1/announcements?category=trade`) is zero-auth and exposes exact `first_listed_at` timestamps (zero edit-timestamp drift on all matched notices).
- **Pre-Flight Traps Identified:**
  1. **Negative funding drag:** Crowded shorts push HL funding deeply negative, directly taxing short holders every hour.
  2. **Korean "상폐빔" (delisting-beam) short squeezes:** Thin delisting-bound alts routinely squeeze `+40%..+100%`, threatening liquidation on a `$120` account.
  3. **Sample size & HL delisting data loss:** HL `candleSnapshot` retains only 5,000 bars per interval (~208d for `1h`, ~833d for `4h`), and wipes candle history for `isDelisted: True` coins (`BLAST`, `CYBER`, `LOOM`, `STG`), even though `fundingHistory` remains.

---

## 2. Dataset & Causal Universe (2024-01-01 to 2026-12-28)

Fetched all 440 unique Upbit `category=trade` notices back to `2023-09-26` (`01_build_delisting_universe.py`, `01b_fetch_more_pages.py`), matched tickers against all 235 HL perps (177 active + 58 `isDelisted`), and pulled HL `4h` candles (833d retention) + full hourly `fundingHistory` (`03_full_4h1d_audit.py`):

| Event Type | Korean Keyword | Total Upbit Tickers | HL-Matched | Causal `4h` Valid | Dropped (reason) |
|---|---|---:|---:|---:|---|
| `DELISTING` | 거래지원 종료 | 52 | 8 | **6** (5 completed 7d) | 2 HL-delisted (`BLAST`, `LOOM`, candles wiped) |
| `WARNING_DESIGNATE` | 유의 종목 지정 | 66 | 16 | **13** | 3 HL-delisted (`CYBER`, `BLAST`, `LOOM`) |
| `CAUTION_URGED` | 유의 촉구 | 33 | 13 | **9** | 2 HL-delisted (`CYBER`, `STG`), 2 pre-833d (`STX`, `XRP`) |
| `WARNING_LIFT` | 유의 종목 지정 해제 | 12 | 6 | **5** | 1 HL-delisted (`CYBER`) |

*Note:* Almost all HL-matched events occurred in 2026 (`7/8` delistings, `14/16` warnings) as DAXA tightened enforcement on mid-cap alts that also trade on HL.

---

## 3. Event Study Results (Exact HL Funding + Taker Fees, Holm & DSR across M=50 Variants)

| Group (Direction) | Config | n | Win% | Price% | Funding% | NET% | 90% Boot CI | `p_raw` | `p_Holm` | DSR | Worst MAE |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| `DELISTING` (SHORT) | `RAW_d0_h24` | 6 | 66.7 | -2.12 | -2.31 | **-4.52** | [-15.66, +3.59] | 1.000 | 1.000 | 0.00 | -26.7% |
| `DELISTING` (SHORT) | `BTC_d4_h168` | 5 | 80.0 | +11.37 | -0.70 | **+9.77** | [+2.15, +22.50] | 0.060 | 1.000 | 0.07 | -14.4% |
| `DELISTING` (SHORT) | `BTC_d12_h168` | 5 | 100.0 | +11.98 | -0.60 | **+10.74** | [+2.13, +20.58] | 0.036 | 1.000 | 0.16 | -9.1% |
| `DELISTING` (SHORT) | `BTC_d4_h720` | 5 | 20.0 | +2.01 | -3.90 | **-5.12** | [-10.37, +0.35] | 1.000 | 1.000 | 0.00 | -46.5% |
| `WARNING_DESIGNATE` (SHORT) | `BTC_d0_h24` | 13 | 69.2 | +3.40 | -0.44 | **+2.68** | [-0.21, +5.41] | 0.053 | 1.000 | 0.23 | -12.1% |
| `WARNING_DESIGNATE` (SHORT) | `BTC_d4_h168` | 13 | 46.2 | +1.54 | -1.46 | **-1.60** | [-8.48, +4.62] | 1.000 | 1.000 | 0.00 | -62.6% |
| `WARNING_DESIGNATE` (SHORT) | `BTC_d4_h720` | 12 | 66.7 | +13.13 | -6.16 | **+5.40** | [-8.78, +19.27] | 0.266 | 1.000 | 0.05 | -77.9% |
| `COMBINED_DELIST+WARN` (SHORT) | `BTC_d0_h24` | 19 | 68.4 | +1.66 | -1.03 | **+0.49** | [-3.46, +3.70] | 0.437 | 1.000 | 0.02 | -26.7% |
| `COMBINED_DELIST+WARN` (SHORT) | `BTC_d4_h168` | 18 | 55.6 | +4.27 | -1.25 | **+1.56** | [-4.29, +7.28] | 0.331 | 1.000 | 0.03 | -62.6% |
| `COMBINED_DELIST+WARN` (SHORT) | `BTC_d4_h336` | 18 | 72.2 | +8.68 | -1.85 | **+4.85** | [-2.24, +11.77] | 0.128 | 1.000 | 0.13 | -62.6% |
| `COMBINED_DELIST+WARN` (SHORT) | `BTC_d4_h720` | 17 | 52.9 | +9.86 | -5.50 | **+2.31** | [-7.68, +12.72] | 0.360 | 1.000 | 0.03 | -77.9% |
| `CAUTION_URGED` (SHORT) | `BTC_d4_h168` | 8 | 50.0 | +4.38 | -1.04 | **+0.57** | [-8.88, +9.39] | 0.479 | 1.000 | 0.02 | -72.6% |
| `WARNING_LIFT` (LONG) | `BTC_d0_h24` | 5 | 80.0 | +8.50 | +0.79 | **+8.28** | [+0.13, +22.83] | 0.062 | 1.000 | 0.04 | -3.2% |

---

## 4. Adversarial Audit & Why It Dies

1. **Multiple testing:** **0 / 50 variants** pass `p_Holm < 0.05` or `DSR >= 0.95` (every `p_Holm = 1.000`, max `DSR = 0.27`).
2. **Leave-one-out & live `INIT` collapse on `DELISTING`:** The apparent `+9.77%` on `DELISTING BTC_d4_h168` (`n=5`, all 2026, zero OOS) is driven by one outlier (`SOPH +36.50%`); ex-`SOPH` drops to `+3.09%` (`n=4`). Including ongoing `INIT` (24 Dec 2026, 96h MTM: `px -8.32%`, **`fund -37.24%`**, `NET -45.81%`) collapses the 6-event mean to **`+0.51%`**!
3. **Negative funding drag:** `14/19` (`74%`) of DAXA Warning/Delisting events hit `<= -75%` APR funding within 7d and `10/19` (`53%`) hit `<= -200%` APR (`INIT -4,380%`, `BLUR -855%`, `APE -455%`). On 30d holds (`h720`), negative funding alone drains `-5.5%` to `-6.2%` on average (and `-37.2%` in 4 days on `INIT`).
4. **Short-squeeze tail risk & `$120` simulation:** `WARNING_DESIGNATE` shorts face `-62.6%` to `-77.9%` MAE (`INIT -82.4%` on 1h bars, `INJ -39.4%`, `SKY -38.4%`). On a `$120` account (`$30/leg`, 50% stop-loss, `COMBINED BTC_d4_h168`, 18 trades), ending equity is **`$114.11` (`-4.91%` total return, `MaxDD -18.22%`, 1 stop-out)** — far below HLP (`7.70%` APR).

---

## 5. Cross-Audit for `hl_negfund_paper`

We also tested the reverse question raised in the morning session: are Upbit DAXA notices pure adverse selection for `hl_negfund_paper` **LONGS**?
- Across all **14/19** DAXA events that hit `<= -75%` APR within 7d, a 72h LONG from first trigger returned `px -1.59%`, `fund +3.56%`, **`NET +1.88%`** (`8/14` wins; ex-`INIT` `+49.52%` outlier: `-1.79%` avg, `7/13` wins).
- Notably, **4/4 `DELISTING` triggers were profitable for LONG** (`INIT +49.52%`, `SOPH +6.63%`, `BLUR +4.48%`, `kBONK +0.02%`) because crowded shorts paid massive funding and got squeezed, whereas `WARNING_DESIGNATE` triggers were negative-skewed (`4/10` wins: `APE -28.97%`, `RESOLV -24.64%`).
- **Takeaway:** Do **not** ad-hoc patch `hl_negfund_paper`'s frozen spec; keep collecting the clean `live->live` sample as designed.
