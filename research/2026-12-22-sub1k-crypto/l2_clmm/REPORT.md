# L2 Concentrated-Liquidity (CLMM) Fee Harvesting — Sub-$1k Quant Study

**Date:** 2026-12-22  
**Verdict:** **KILL**  
**Scope:** 28 live on-chain CLMM pools across **Arbitrum** (12 pools, daily 24h archive snapshots) and **Base** (16 pools, 12h archive snapshots), spanning **Uniswap v3** (18 pools), **Aerodrome Slipstream** (8 pools), and **Camelot v3 / Algebra** (2 pools).  
**Sample Window:** 360 days (`2025-12-27` to `2026-12-22`), split chronologically into **In-Sample (IS: 180d, `2025-12-27`–`2026-06-25`)** and **Out-of-Sample (OOS: 180d, `2026-06-25`–`2026-12-22`)**.  
**Bankroll Tested:** $500 baseline ($500–$1,000 sensitivity), with real L2 gas ($0.02/rebalance baseline; $0.10 stress), exact pool swap fees + 2 bps slippage, and exact hourly Hyperliquid perp funding + 4.5 bps taker fees for delta-hedged benchmarks.

---

## 1. Executive Summary & Mathematical Reason for KILL

Active L2 CLMM fee harvesting is **KILLED** for a sub-$1k bankroll. Crucially, **L2 gas is not what kills it** — at $0.02 per rebalance on Arbitrum/Base, gas drag at $500 is only **−0.08% to −0.18%/yr** (and −0.39% to −0.88%/yr even at 5× stressed gas). What kills CLMM is the **scale-invariant structural math of AMMs**, confirmed across all three pool regimes with zero-hindsight ex-ante selection:

1. **Volatile Majors & Mid-Caps — Loss-Versus-Rebalancing (LVR) Strictly Exceeds Swap Fees:**
   - Across all **20 delta-hedged volatile/mid-cap pools** (hedged on Hyperliquid at 2× leverage: 66.7% LP + 33.3% HL margin, re-hedged on LP rebalance or 5% delta drift):
     - **Tight `±10%`:** IS **−8.5% `[−12.6%, −4.7%]`**, OOS **−7.9% `[−16.2%, −1.8%]`** (Sharpe **−3.03**, MaxDD −4.4%) = `Fee +51.4%` `LVR −59.8%` `HL Funding +3.8%` `HL Fee −1.9%` `Swap+Gas −1.5%`.
     - **Medium `±25%`:** IS **−5.4% `[−8.6%, −2.8%]`**, OOS **−2.9% `[−8.6%, +1.4%]`** (Sharpe **−1.60**, MaxDD −2.2%) = `Fee +29.1%` `LVR −34.7%` `HL Funding +4.0%` `HL Fee −1.0%` `Swap+Gas −0.4%`.
   - Even **Ex-Ante Top-3 Delta-Hedged** (ranked strictly on IS, evaluated on OOS: `arb_cam_gmx_weth`, `base_uni_cbbtc_weth_5bp`, `base_uni_weth_usdc_30bp`):
     - `±10%`: IS **+3.9% `[−0.1%, +9.3%]`** → OOS **+3.5% `[−4.1%, +9.4%]`** (Sharpe +1.08).
     - `±25%`: IS **+3.4% `[+1.6%, +5.4%]`** → OOS **+4.5% `[−0.9%, +8.6%]`** (Sharpe +2.10) = `Fee +22.9%` `LVR −22.8%` + `HL Funding +5.7%` `HL Fee −0.9%` `Swap+Gas −0.4%`.
     - **The mic-drop decomposition:** Even on the ex-ante top-3 pools in the entire 28-pool universe, **pure LP `Fee − LVR` is literally +0.1%/yr (`+22.9% − 22.8%`)**. 100% of the +4.5% OOS return comes from **+5.7%/yr of Hyperliquid short funding**, which fails to beat passive risk-free lending (~4–5%/yr on Aave/T-bills) while adding AMM smart-contract risk, rebalance execution risk, and micro-pool illiquidity (`arb_cam_gmx_weth` trades only ~$8.4k/day).
2. **Correlated / Pegged Pools — Real Carry Is Only +1.7% to +2.5%/yr Once Empty-Tick Phantom Fees Are Removed:**
   - Raw `ΔfeeGrowthGlobal` hallucinates **+9.0% to +34.3% APR** on 1bp pegged pairs (`wstETH/WETH`, `USDT/USDC`, `cbETH/WETH`) because intra-period wicks visit empty out-of-range ticks where `L_active ≈ 0`, inflating `feeGrowthGlobal` without paying in-range LPs.
   - After causal empty-tick filtering, the **6 pure-peg pools** (`USDC/USDT`, `cbBTC/WBTC`, `wstETH/WETH`, `cbETH/WETH`) earn **IS +0.74% `[−0.03%, +1.47%]`**, **OOS +1.66% `[+0.65%, +2.95%]`** vs HODL.
   - **Ex-Ante Top-3 Correlated** (`arb_uni_cbbtc_wbtc_1bp`, `arb_uni_usdc_usdt_1bp`, `base_slip_usdt_usdc_1bp`): **IS +1.73% `[+0.99%, +2.68%]`** → **OOS +2.52% `[+1.50%, +3.68%]`** (`Fee +3.04%`, `IL −0.39%`, `Swap+Gas −0.12%`). Strictly dominated by passive Aave/Morpho USDC lending (~4–5%) and Pendle stablecoin PTs (+5.3% over cash), while carrying custodian/depeg tail risk.
   - Including the two EUR/USD FX pools (`arb_uni_eure_usdc_5bp`, `base_slip_eurc_usdc_1bp`) raises OOS to +5.4% `[+0.9%, +10.4%]` (IS −0.7%), driven purely by noisy FX gamma (101 rebalances and −23.4% IL on `EURC/USDC`; `EURe/USDC` had 0.0% activity in H1).
3. **Aerodrome Slipstream Emissions (Staked) vs Swap Fees (Unstaked):**
   - Staking Slipstream LP NFTs forfeits 100% of swap fees to veAERO voters in exchange for AERO emissions (`rewardGrowthGlobalX128`). In **7 of 8 Slipstream pools in OOS**, staking **underperformed** staying unstaked by **−1.9% to −36.1%/yr** due to crowded gauge TVL and AERO price decay. Only `base_slip_virtual_weth` beat unstaked (+9.1% vs HODL), and remained flat delta-hedged (+0.8% OOS).

---

## 2. Critical Methodology Audit: The Empty-Tick Phantom-Fee Artifact

In Uniswap v3 / Slipstream / Algebra, `feeGrowthGlobal0X128` and `feeGrowthGlobal1X128` accumulate `Δfee × 2^128 / L_active` across **every tick visited** between two snapshots. A real LP positioned in `[pa, pb]` only earns `feeGrowthInside = feeGrowthGlobal − feeGrowthOutside(ta) − feeGrowthOutside(tb)`. On tightly concentrated 1bp correlated pools, a brief intra-period flash wick or JIT probe into an out-of-range tick where `L_active` drops by 100×–10,000× causes `ΔfeeGrowthGlobal` to jump by **70–4,873 bps in a single bar** — fees that an in-range LP never receives.

We apply a strictly **causal** filter: (1) exact marginal self-dilution `L_active / (L_active + L_us)`, and (2) capping any bar where active liquidity collapses (`<20%` of trailing 30d median) or where the single-bar fee rate spikes `> max(8 × trailing_p90, regime_floor)` (`5 bps` for correlated pools, `150 bps` for volatile/mid-cap pools).

| Correlated Pool | Chain / DEX | Raw Fee APR | Raw Excess vs HODL | Phantom Removed | **Clean Fee APR** | **Clean Excess vs HODL** |
|---|---|---:|---:|---:|---:|---:|
| `arb_uni_wsteth_weth_1bp` | Arb / Uni v3 | 34.3% | +33.4% | 28.1% | **0.8%** | **−0.2%** |
| `base_slip_usdt_usdc_1bp` | Base / Slipstream | 17.6% | +17.2% | 15.4% | **1.5%** | **+1.2%** |
| `base_slip_cbeth_weth_5bp` | Base / Slipstream | 13.8% | +13.2% | 11.2% | **1.4%** | **+0.7%** |
| `base_uni_wsteth_weth_1bp` | Base / Uni v3 | 9.0% | +7.8% | 6.9% | **1.0%** | **−0.2%** |
| `base_slip_eurc_usdc_1bp` | Base / Slipstream | 35.7% | +8.4% | 7.6% | **26.9%** | **−0.4%** |
| `arb_uni_cbbtc_wbtc_1bp` | Arb / Uni v3 | 5.1% | +4.6% | 1.2% | **3.9%** | **+3.5%** |
| `arb_uni_usdc_usdt_1bp` | Arb / Uni v3 | 1.4% | +1.4% | 0.4% | **1.0%** | **+1.0%** |
| `arb_uni_eure_usdc_5bp` | Arb / Uni v3 | 22.3% | +14.1% | 0.7% | **20.4%** | **+12.2%** |

*Without this audit, naive backtests on `feeGrowthGlobal` would falsely declare 1bp LST and stablecoin pools a +13% to +33% risk-free yield machine.*

---

## 3. Headline Results: Equal-Weight Regimes & Ex-Ante Portfolios

All confidence intervals are **14-day circular block-bootstrap 95% CIs** (2,000 resamples) on daily-aligned portfolio returns (preserving both autocorrelation and cross-pool correlation). Accounting identities (`Excess = Fee + IL − Swap − Gas` and `Hedged = Fee + LVR + HL_Funding − HL_Fee − Swap − Gas`) are asserted to `<1e-6` on every simulation. Initial-deposit HODL and exact 50/50 USD HODL agree within `0.01%` (correlated) and `0.77%` (majors).

### A. vs HODL Benchmark ($500 Bankroll, Baseline `±0.2%` Correlated / `±10%` Volatile)

| Portfolio / Regime | Pools | IS Net Excess `[95% CI]` | OOS Net Excess `[95% CI]` | OOS Fee APR | OOS IL APR | OOS Swap+Gas |
|---|---:|---:|---:|---:|---:|---:|
| **Pure-Peg Correlated (ex-FX)** | 6 | +0.74% `[−0.03%, +1.47%]` | **+1.66% `[+0.65%, +2.95%]`** | +2.7% | −0.8% | −0.2% |
| **All Correlated (incl. EUR FX)** | 8 | −0.7% `[−2.0%, +0.6%]` | **+5.4% `[+0.9%, +10.4%]`** | +11.6% | −5.3% | −1.0% |
| **Volatile Majors (`±10%`)** | 11 | −18.3% `[−45.3%, −0.1%]` | **−10.7% `[−56.0%, +19.7%]`** | +44.0% | −53.7% | −1.0% |
| **Mid-Cap / Alt (`±10%`)** | 9 | −99.1% `[−237.6%, +26.8%]` | **+20.0% `[−51.6%, +89.8%]`** | +117.4% | −93.6% | −3.6% |
| **Ex-Ante Top-3 Correlated** | 3 | +1.73% `[+0.99%, +2.68%]` | **+2.52% `[+1.50%, +3.68%]`** | +3.04% | −0.39% | −0.12% |
| **Ex-Ante Top-3 All (vs HODL)** | 3 | — (ranked on IS) | **+30.0% `[−82.1%, +134.3%]`** | — | — | MaxDD −32.5% |

### B. Delta-Hedged LP on Hyperliquid ($500 Total = $333 LP + $167 HL Margin @ 2×)

| Portfolio / Regime | Pools | IS Net APR `[95% CI]` | OOS Net APR `[95% CI]` | OOS Fee | OOS LVR | HL Funding | HL Fee | Swap+Gas | OOS Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Majors (`±10%`)** | 11 | −5.7% `[−11.1%, −1.2%]` | **−5.5% `[−13.0%, +0.2%]`** | +29.3% | −36.0% | +2.9% | −1.2% | −0.7% | −1.72 |
| **Mid-Caps (`±10%`)** | 9 | −12.0% `[−19.6%, −5.5%]` | **−10.9% `[−26.9%, +0.7%]`** | +78.5% | −88.9% | +4.8% | −2.8% | −2.5% | −2.80 |
| **All Delta-Hedged (`±10%`)** | 20 | −8.5% `[−12.6%, −4.7%]` | **−7.9% `[−16.2%, −1.8%]`** | +51.4% | −59.8% | +3.8% | −1.9% | −1.5% | −3.03 |
| **Majors (`±25%`)** | 11 | −2.7% `[−6.6%, +0.3%]` | **−2.3% `[−8.4%, +1.8%]`** | +15.0% | −19.3% | +2.6% | −0.5% | −0.2% | −1.05 |
| **Mid-Caps (`±25%`)** | 9 | −8.8% `[−14.1%, −4.1%]` | **−3.7% `[−14.0%, +3.5%]`** | +46.4% | −53.6% | +5.7% | −1.6% | −0.7% | −1.43 |
| **All Delta-Hedged (`±25%`)** | 20 | −5.4% `[−8.6%, −2.8%]` | **−2.9% `[−8.6%, +1.4%]`** | +29.1% | −34.7% | +4.0% | −1.0% | −0.4% | −1.60 |
| **Ex-Ante Top-3 DH (`±10%`)** | 3 | +3.9% `[−0.1%, +9.3%]` | **+3.5% `[−4.1%, +9.4%]`** | +44.0% | −41.4% | +5.3% | −2.0% | −2.4% | +1.08 |
| **Ex-Ante Top-3 DH (`±25%`)** | 3 | +3.4% `[+1.6%, +5.4%]` | **+4.5% `[−0.9%, +8.6%]`** | +22.9% | −22.8% | +5.7% | −0.9% | −0.4% | +2.10 |

---

## 4. Range Width & Rebalance Policy Comparison (OOS Equal-Weight)

Tighter ranges multiply fee APR but multiply LVR/IL and rebalance swap costs **even faster** — confirming the theoretical prediction that concentration cannot manufacture positive `Fee − LVR` out of a negative-edge pool.

| Regime | Policy | IS vs HODL | OOS vs HODL `[95% CI]` | OOS Fee | OOS IL | OOS Sw+Gas | Mean Rebal | OOS Delta-Hedged `[95% CI]` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Correlated (8)** | Passive wide `±1.0%` | +0.0% | −0.8% `[−1.9%, +0.2%]` | +0.7% | −1.6% | −0.0% | 0.0 | — |
| | Tight fixed `±0.2%` | −0.7% | +5.4% `[+0.9%, +10.4%]` | +11.6% | −5.3% | −1.0% | 20.8 | — |
| | Ultra-tight `±0.05%`* | −0.2% | +12.7% `[+2.6%, +25.0%]` | +23.1% | −7.8% | −2.5% | 57.6 | — |
| | Vol-scaled `1.5× σ_14d` | −0.0% | +1.9% `[+0.4%, +3.5%]` | +4.0% | −1.8% | −0.3% | 5.6 | — |
| **Majors (11)** | Passive wide `±50%` | −11.1% | +8.5% `[−44.8%, +57.6%]` | +13.0% | −4.5% | −0.0% | 0.0 | **−0.5% `[−5.9%, +3.0%]`** |
| | Medium fixed `±25%` | −8.3% | −12.5% `[−58.2%, +24.2%]` | +22.5% | −34.9% | −0.3% | 2.5 | **−2.3% `[−8.4%, +1.8%]`** |
| | Tight fixed `±10%` | −18.3% | −10.7% `[−56.0%, +19.7%]` | +44.0% | −53.7% | −1.0% | 8.7 | **−5.5% `[−13.0%, +0.2%]`** |
| | Vol-scaled `1.5× σ_14d` | −17.6% | −6.9% `[−46.3%, +25.4%]` | +30.2% | −36.6% | −0.4% | 4.4 | **−6.1% `[−18.2%, +1.0%]`** |
| **Mid-Caps (9)** | Passive wide `±50%` | −82.1% | +6.7% `[−42.9%, +53.5%]` | +31.8% | −25.0% | −0.0% | 0.0 | **+0.6% `[−5.8%, +4.9%]`** |
| | Medium fixed `±25%` | −83.3% | +12.0% `[−35.8%, +56.5%]` | +69.5% | −56.4% | −1.0% | 4.0 | **−3.7% `[−14.0%, +3.5%]`** |
| | Tight fixed `±10%` | −99.1% | +20.0% `[−51.6%, +89.8%]` | +117.4% | −93.6% | −3.6% | 16.6 | **−10.9% `[−26.9%, +0.7%]`** |
| | Vol-scaled `1.5× σ_14d` | −73.4% | +14.1% `[−31.2%, +54.8%]` | +66.7% | −51.4% | −1.2% | 4.1 | **−2.7% `[−10.3%, +3.1%]`** |

**Ultra-tight `±0.05%` on correlated pools is driven by the two EUR/USD FX pools and overstates realized returns because 12h/24h discrete snapshots miss intra-bar range exits and rebalance slippage at 5 bps width.*

---

## 5. Aerodrome Slipstream: Staked (AERO Emissions) vs Unstaked (Swap Fees)

| Slipstream Pool (Base) | Regime | Unstaked Fee APR | Unstaked Excess (OOS) | Staked AERO APR | Staked Excess (OOS) | Staked − Unstaked |
|---|---|---:|---:|---:|---:|---:|
| `base_slip_aero_usdc` | midcap | 77.4% | +36.8% | 46.3% | +5.7% | **−31.1%** |
| `base_slip_brett_weth` | midcap | 129.0% | +62.5% | 103.8% | +37.2% | **−25.3%** |
| `base_slip_virtual_weth` | midcap | 71.7% | +15.2% | 80.9% | +24.3% | **+9.1%** |
| `base_slip_weth_usdc` | major | 59.9% | −0.0% | 26.3% | −33.6% | **−33.6%** |
| `base_slip_cbbtc_usdc` | major | 39.3% | −13.6% | 18.3% | −34.6% | **−21.0%** |
| `base_slip_eurc_usdc_1bp` | correlated | 36.1% | +9.0% | 0.0% | −27.1% | **−36.1%** |
| `base_slip_cbeth_weth_5bp` | correlated | 3.4% | +2.2% | 0.8% | −0.5% | **−2.7%** |
| `base_slip_usdt_usdc_1bp` | correlated | 2.6% | +1.9% | 0.7% | −0.0% | **−1.9%** |

*Note on `base_slip_brett_weth` (+23.6% `[+9.1%, +38.9%]` OOS delta-hedged unstaked):* It was **+0.1% `[−15.6%, +11.5%]` in IS** (flat zero), so no ex-ante rule selects it. Singling out 1 of 28 pools in hindsight is classic multiple-testing error.

---

## 6. Sub-$1k Bankroll & Gas Sensitivity (OOS)

| Regime | $500 / $0.02 Gas | $500 / $0.10 Gas (5×) | $1,000 / $0.02 Gas | $1,000 / $0.10 Gas (5×) |
|---|---:|---:|---:|---:|
| **Correlated** (mean gas drag / net) | −0.18% / +5.40% | −0.88% / +4.70% | −0.09% / +5.30% | −0.44% / +4.95% |
| **Majors** (mean gas drag / net) | −0.08% / −10.74% | −0.39% / −11.06% | −0.04% / −10.75% | −0.20% / −10.91% |
| **Mid-Caps** (mean gas drag / net) | −0.14% / +20.10% | −0.71% / +19.53% | −0.07% / +19.66% | −0.36% / +19.38% |

L2 gas is negligible even at $500. The barrier is **not** bankroll size — it is that AMM fees do not clear LVR on volatile pairs, and clean pegged-pair fees do not clear passive stablecoin lending yields.

---

## 7. Full 28-Pool Per-Pool Decomposition (OOS, $500 Bankroll, Baseline `±0.2%` / `±10%`)

| Pool ID | Chain / DEX | Regime | IS vs HODL | OOS vs HODL `[95% CI]` | OOS Fee | OOS IL | OOS Sw+Gas | DH OOS `[95% CI]` |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `arb_uni_usdc_usdt_1bp` | Arb / Uni v3 | corr | +0.8% | +1.1% `[+0.7%, +1.6%]` | 1.1% | −0.0% | −0.0% | — |
| `base_slip_usdt_usdc_1bp` | Base / Slip | corr | +0.5% | +1.9% `[+0.5%, +3.4%]` | 2.6% | −0.5% | −0.1% | — |
| `arb_uni_cbbtc_wbtc_1bp` | Arb / Uni v3 | corr | +4.0% | +4.6% `[+2.6%, +7.0%]` | 5.4% | −0.6% | −0.2% | — |
| `arb_uni_wsteth_weth_1bp` | Arb / Uni v3 | corr | −0.4% | +0.2% `[−0.4%, +0.8%]` | 1.4% | −0.9% | −0.3% | — |
| `base_uni_wsteth_weth_1bp` | Base / Uni v3 | corr | −0.5% | +0.0% `[−1.7%, +1.5%]` | 2.2% | −1.9% | −0.4% | — |
| `base_slip_cbeth_weth_5bp` | Base / Slip | corr | +0.1% | +2.2% `[−0.4%, +5.6%]` | 3.4% | −0.9% | −0.4% | — |
| `base_slip_eurc_usdc_1bp` | Base / Slip | corr | −9.7% | +9.0% `[−2.3%, +22.3%]` | 36.1% | −23.4% | −3.7% | — |
| `arb_uni_eure_usdc_5bp` | Arb / Uni v3 | corr | −0.0% | +24.3% `[+4.1%, +47.3%]` | 40.8% | −13.8% | −2.7% | — |
| `arb_uni_weth_usdc_5bp` | Arb / Uni v3 | major | −25.1% | −4.3% `[−72.5%, +45.0%]` | 60.5% | −64.1% | −0.7% | −5.8% `[−18.3%, +4.6%]` |
| `arb_uni_weth_usdc_30bp` | Arb / Uni v3 | major | −23.8% | +0.8% `[−69.8%, +52.6%]` | 67.3% | −63.9% | −2.6% | −2.0% `[−16.6%, +10.3%]` |
| `arb_uni_wbtc_usdc_5bp` | Arb / Uni v3 | major | −23.2% | −35.1% `[−79.7%, +1.5%]` | 32.1% | −66.5% | −0.7% | −9.8% `[−22.3%, +0.1%]` |
| `arb_uni_wbtc_weth_5bp` | Arb / Uni v3 | major | +1.6% | −5.4% `[−29.2%, +18.0%]` | 13.2% | −18.3% | −0.3% | −0.8% `[−8.4%, +5.4%]` |
| `arb_cam_weth_usdc` | Arb / Camelot | major | −49.5% | −37.7% `[−109.2%, +16.3%]` | 26.7% | −64.0% | −0.3% | −27.5% `[−44.4%, −12.8%]` |
| `base_uni_weth_usdc_5bp` | Base / Uni v3 | major | −11.4% | −4.9% `[−75.3%, +41.2%]` | 63.1% | −67.2% | −0.8% | −1.7% `[−10.3%, +5.5%]` |
| `base_uni_weth_usdc_30bp` | Base / Uni v3 | major | −8.5% | −5.0% `[−75.4%, +41.6%]` | 62.1% | −63.8% | −3.3% | −4.5% `[−14.4%, +3.7%]` |
| `base_uni_cbbtc_usdc_5bp` | Base / Uni v3 | major | −20.5% | −11.0% `[−43.4%, +14.1%]` | 41.9% | −52.2% | −0.7% | −2.3% `[−7.8%, +2.7%]` |
| `base_uni_cbbtc_weth_5bp` | Base / Uni v3 | major | +6.6% | −2.0% `[−27.4%, +23.4%]` | 17.4% | −19.0% | −0.3% | +0.1% `[−8.5%, +5.4%]` |
| `base_slip_weth_usdc` | Base / Slip | major | −23.3% | −0.0% `[−66.5%, +46.8%]` | 59.9% | −59.5% | −0.4% | −5.0% `[−15.7%, +4.3%]` |
| `base_slip_cbbtc_usdc` | Base / Slip | major | −25.4% | −13.6% `[−44.6%, +10.7%]` | 39.3% | −52.3% | −0.7% | −2.1% `[−8.3%, +3.7%]` |
| `arb_uni_arb_weth_5bp` | Arb / Uni v3 | midcap | +20.6% | −21.9% `[−271.3%, +191.2%]` | 112.1% | −132.5% | −1.5% | −63.3% `[−140.2%, −15.0%]` |
| `arb_uni_pendle_weth_5bp` | Arb / Uni v3 | midcap | +17.2% | +49.8% `[−40.3%, +127.8%]` | 103.0% | −52.3% | −0.9% | +7.7% `[−21.0%, +38.0%]` |
| `arb_cam_gmx_weth` | Arb / Camelot | midcap | +12.5% | +34.4% `[−36.3%, +103.6%]` | 117.5% | −76.0% | −7.1% | +14.7% `[−0.4%, +28.3%]` |
| `base_uni_aero_usdc_5bp` | Base / Uni v3 | midcap | −80.5% | −43.5% `[−156.5%, +73.2%]` | 85.4% | −127.2% | −1.8% | −32.9% `[−50.4%, −17.4%]` |
| `base_uni_morpho_weth_30bp` | Base / Uni v3 | midcap | −43.9% | +53.4% `[−36.3%, +125.5%]` | 124.6% | −67.3% | −4.0% | −16.3% `[−38.5%, +0.2%]` |
| `base_uni_vvv_usdc_30bp` | Base / Uni v3 | midcap | −861.9% | −5.7% `[−164.4%, +139.8%]` | 235.6% | −233.7% | −7.6% | −25.5% `[−75.6%, +12.8%]` |
| `base_slip_aero_usdc` | Base / Slip | midcap | +10.5% | +36.8% `[−20.4%, +90.9%]` | 77.4% | −37.0% | −3.5% | −1.5% `[−14.1%, +9.0%]` |
| `base_slip_brett_weth` | Base / Slip | midcap | +23.1% | +62.5% `[−4.9%, +130.8%]` | 129.0% | −61.2% | −5.3% | +23.6% `[+9.1%, +38.9%]` |
| `base_slip_virtual_weth` | Base / Slip | midcap | +5.1% | +15.2% `[−53.1%, +81.3%]` | 71.7% | −55.5% | −1.1% | −5.3% `[−19.8%, +7.3%]` |

---

## 8. Reproducibility & Artifacts

- **Backtest engine:** `code/backtest_clmm.py`
- **Full cross-chain study runner:** `code/run_full_study.py`
- **Data pipelines:** `code/fetch_onchain_clmm.py` (Base 12h), `code/fetch_arb_multicall.py` (Arbitrum 24h Multicall3), `code/fetch_hl_funding.py` (Hyperliquid hourly funding)
- **Raw data (gitignored):** `data/pools/*.csv`, `data/hl_funding.json`, `data/study_summary.json`
