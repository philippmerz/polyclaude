# Pre-Flight Red-Team & Hyperliquid New-Listing Shorts Study (23 Dec 2026)

## Verdict Summary

| Candidate | Gate | Verdict | Decisive Number |
|---|---|---|---|
| **HL vs Binance/Bybit cross-venue funding-spread convergence** | Pre-flight red-team | **KILL on paper** | NL retail blocked on Binance (HTTP 451 / exited NL) and Bybit EU MiCA ("No futures"); 50–100 bps round-trip fees + split-capital margin trap at $500/venue + collinear with `hl_negfund` (4/7 top spreads: `INIT`, `MEME`, `WLFI`, `AERO`). |
| **L2 DeFi yield (Pendle PT Arbitrum/Base/HyperEVM; Morpho Blue)** | Pre-flight red-team | **KILL as alpha** | Base Aave v3 USDC live hurdle **3.51%**. Arb Pendle only 2 active mkts >=$100k; best `PT-sUSDai-25FEB2027` (12.69% implied) is **CCC-rated GPU private credit** minus 1.4–3.4%/yr roll drag. HyperEVM Pendle PT ~2.3% (in HYPE). Morpho `FEUSDCV2` 6.97% (+3.5% credit spread, not alpha). |
| **Hyperliquid HLP vault (0xdfc2...)** | Pre-flight red-team | **Passive cash option only (no backtest)** | Live APR **8.01%** (30d mean 8.65%, TVL $136.6M, 4d lockup) vs 3.51% Base Aave USDC. Decayed cleanly with TVL: 2023 +66.7%, 2024 +79.1%, 2025 +19.0%, 2026 **+10.3%** (worst step -0.51%; all-time MDD -5.77%, JELLY/ADL tail risk). |
| **HL New-Listing Shorts (BTC-hedged & Alt-Basket-hedged, isolated margin / gap-aware stop)** | Full empirical study | **KILL (unconditional)**; post-hoc `vol >= $2M/d` slice **not significant** vs AltBasket | **12/12 `alt_hedged` configs negative** (best `d24_h30_stop_50`: **-0.06%**/trade, p_holm 1.000, DSR 0.047). **12/12 `btc_hedged` configs fail** (best `d24_h30_stop_50`: +5.14%, CI90 [-6.64%, +17.37%], p_holm 1.000, DSR 0.238; -0.82% ex Jan-2025; discrete $1k MaxDD -33.15%). |

---

## Part 1: Pre-Flight Red-Team (Non-Backtested Kills)

Live checks run 23 Dec 2026 (~13:10 UTC):
- **Live Aave v3 USDC hurdle** (DefiLlama yields): Ethereum 3.59% base (6.03% w/ rewards), **Base 3.51%**, Arbitrum 3.04%, Polygon 2.07% (stale local cache was 2.15% Polygon).
- **Cross-venue HL vs Binance/Bybit funding spreads** (via HL `predictedFundings`, 214 overlapping perps):
  - Largest live spreads: `INIT` -792.0%, `MEME` +331.2%, `ZEREBRO` -163.5%, `WLFI` +127.7%, `ARK` +124.5%, `CC` +108.1%, `AERO` -91.6%.
  - **Kill reasons:** (1) **NL legal access:** Binance exited NL retail (box got HTTP 451); Bybit EU MiCA entity offers *"No futures; margin trading with leverage up to 10x"* (box got HTTP 403). (2) **Cost hurdle:** HL 9bp + CEX 10–11bp taker = 19–20bp fees + 30–80bp mid-cap spreads = **50–100 bps round-trip**. (3) **Split-margin trap at <$1k:** $500/venue cannot absorb a +100% squeeze on one leg without cross-chain rebalance delay/gas or liquidation. (4) **Non-orthogonal:** 4 of top 7 spreads (`INIT`, `MEME`, `WLFI`, `AERO`) are the exact same names in `hl_negfund_paper`.
- **Low-gas L2 Pendle PT & Morpho Blue:**
  - Arbitrum Pendle (liq >=$100k, >7d): only **2 markets** (`PT-sUSDai-25FEB2027` 63d **12.69%**, `PT-USDai-25FEB2027` 7.23%). Base: only **2** (`PT-yGOOGLc-7JAN2027` 13.89%, `PT-NVDAc-7JAN2027` 4.70%). HyperEVM: **3** (`vkHYPE/kHYPE/stHYPE` 2.28–2.32% in HYPE).
  - `sUSDai` is **CCC-rated GPU-backed private credit** (Staking Rewards, 8.14% underlying APY); ~6 rolls/yr × (swap fee + DEX slip + L2 gas) costs ~1.4–3.4%/yr, leaving pure credit/smart-contract risk.
  - Morpho Blue L2/HyperEVM stable vaults: `FEUSDC` 7.04%, `FEUSDCV2` 6.97%, `BBQUSDC` 5.56% — +2.0 to +3.5%/yr credit/curator spread over Base Aave 3.51% (~$20–$35/yr per $1k), not trading alpha.
- **HLP Vault (`0xdfc24b077bc1425ad1dea75bcb6f8158e10df303`):** Live 8.01% APR (30d mean 8.65%), TVL $136.6M, 4-day lockup. Historical annual returns from `vaultDetails`: 2023 +66.7% (TVL $11.4M), 2024 +79.1% ($356.1M), 2025 +19.0% ($354.9M), 2026 **+10.29%** ($136.6M). Worst single step: 2023 -4.42%, 2024 +0.03%, 2025 -0.80%, 2026 -0.51%. Passive idle-cash alternative for Philipp's consideration, not an active quant strategy.

---

## Part 2: Empirical Study — Hyperliquid New-Listing Shorts (Re-test Under Isolated Margin & Beta Control)

### Motivation
The earlier niche check (`2026-12-17-niche` §2 #7) killed **unhedged, uncapped** new-listing shorts because `PANDORA` (+1,856%) produced a -22.1% 30d mean despite a **+16.1% median** (and +33.2% median in >=2025). On Hyperliquid, **1× isolated margin strictly caps loss at -100% of slot** — so we tested whether **BTC-hedged** and **Alt-Basket-hedged** new-listing shorts possess genuine idiosyncratic listing alpha once capped by isolated margin or a gap-aware +50% stop.

### Data & Pre-Declared Design
- **Panel:** Survivorship-free 4h OHLCV cache (`candles_4h.pkl`, 216 HL perps incl. 57 delisted in meta), `2024-09-09 .. 2026-12-22` (2.28 yrs).
- **Universe:** **81 true new listings** strictly after `btc_t0 + 7d` (2024: 20, 2025: 53, 2026: 8).
- **Funding:** Exact hourly Hyperliquid `fundingHistory` fetched for 71/81 new coins (cached in gitignored `data/`) + BTC (4,000 prints).
- **Pre-declared grid (12 configs):** Entry delay `{24h, 72h}` (bar OPEN, strictly causal) × Hold `{7d, 14d, 30d}` × Risk cap `{iso_liq (-95% liq trigger -> -100% margin), stop_50 (4h high >= +50%, gap-aware max(open, 1.5*entry) + 20bp slip)}`.
- **Costs:** 4.5bp taker × 2 sides/leg + conservative new-listing half-spread **25bp/side** (alt) + 1bp/side (BTC) = **70 bps round-trip** (hedged) / 59 bps (unhedged). Stress test: **100 bps round-trip**.
- **Beta decomposition (key control):** Matched 1:1 long equal-weight basket of *existing* liquid HL alts (ex-ante 7d vol >= $200k/d, age >= 30d, excl. trade coin) over exact same `[entry, exit]` timestamps.

### Main Results (Full 81 New Listings, 2024-09 .. 2026-12)

**BTC-Hedged (1:1 Long BTC, 70 bps RT + exact funding):**

| Config | n | Mean | Med | Win% | CI90 (mo-boot) | SR ann | DSR(12) | 2024 | 2025 | 2026 | Stops/Liqs | Alt Fund |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|
| d24_h7_iso_liq | 81 | -3.35% | +8.53% | 63.0% | [-14.4, +7.7] | -0.40 | 0.010 | -7.56% | -2.80% | +3.47% | 0/13 | -0.60% |
| d24_h7_stop_50 | 81 | +2.26% | +8.53% | 60.5% | [-6.8, +11.2] | +0.35 | 0.128 | -7.22% | +4.66% | +10.05% | 21/0 | -0.59% |
| d24_h14_iso_liq | 81 | -5.75% | +9.13% | 56.8% | [-17.8, +7.0] | -0.60 | 0.004 | -24.81% | +0.06% | +3.36% | 0/18 | -0.92% |
| d24_h14_stop_50 | 81 | +1.51% | +3.42% | 53.1% | [-8.5, +11.7] | +0.21 | 0.088 | -13.57% | +6.44% | +6.50% | 26/0 | -0.61% |
| d24_h30_iso_liq | 81 | -3.43% | +16.59% | 60.5% | [-17.0, +11.2] | -0.31 | 0.015 | -25.71% | +3.40% | +7.06% | 0/24 | -0.78% |
| **d24_h30_stop_50** | 81 | **+5.14%** | +7.04% | 54.3% | **[-6.6, +17.4]** | +0.63 | **0.238** | **-12.09%** | +10.87% | +10.30% | 31/0 | -0.58% |
| d72_h7..h30 (all 6) | 81 | -5.83..-0.08% | +0.55..+15.1% | 50.6..64.2% | all span 0 | <0 | <=0.046 | -26.7..-3.9% | -1.1..+7.0% | -5.5..+0.1% | — | -0.11..-0.54% |

**Alt-Basket-Hedged (Pure Idiosyncratic Alpha, 79 matched trades):**
- **ALL 12/12 configs are negative** (range **-9.67% to -0.06%/trade**).
- Best (`d24_h30_stop_50`): **-0.06%/trade**, CI90 [-10.91%, +11.34%], p_raw=0.5044, p_holm=1.0000, DSR=0.047.
- 2024: **-23.41%**, 2025: +6.54%, 2026: +8.79%.

### Adversarial Audit (on Best Config `d24_h30_stop_50`)
- **Multiple testing:** Holm-Bonferroni **p = 1.0000** for best config in both `btc_hedged` and `alt_hedged`. Max DSR(12) = **0.238** (vs 0.95 bar).
- **Drop top-3 winners** (`ZEREBRO` +94.7%, `AI16Z` +85.4%, `BIO` +79.5%): `btc_hedged` drops to +2.01%, `alt_hedged` to **-2.12%**.
- **Drop `2025-01`** (11 Jan-2025 AI-agent meme bubble listings): `btc_hedged` flips to **-0.82%**, `alt_hedged` to **-3.27%**.
- **Discrete $1k portfolio (5 slots × 10% eq isolated):**
  - BTC-hedged: 66 taken / 15 skipped, end **$1,223.85** (+9.26% CAGR, **-33.15% MaxDD**, Calmar 0.28).
  - Alt-hedged: 64 taken / 15 skipped, end **$898.92** (-4.57% CAGR, **-38.12% MaxDD**).
- **Funding drag:** Shorts **pay** negative funding on squeezed listings (mean **-0.58% to -0.92%/trade**; worst squeezes `AZTEC` -11.4%, `KAITO` -7.1%, `IP` -6.6% funding).
- **Post-hoc subgroup audit (`day-1 vol >= $2M/d`, n=53/81):**
  - Looks tempting at first glance (`d24_h30_stop_50`: `btc_hedged` +16.04% CI90 [+1.32%, +29.16%], `alt_hedged` +11.30%; flat across $2M/$5M/$10M/$20M thresholds; `noJan25_alt` +9.23%) because low-vol <$2M listings (n=28) were manipulation traps (-23.2% alt-hedged, 53.6% stop rate).
  - **Still fails audit:** (1) Post-hoc subgroup; (2) **`alt_hedged` CI90 [-1.44%, +24.91%] crosses zero**; (3) **2024 Q4 lost -17.4% alt-hedged** (6/10 hit -50% stop: `GRASS` -58%, `HYPE` -56%, `FARTCOIN` -47%, `CHILLGUY` -47%); (4) edge collapses at 72h entry (`alt_hedged` +1.47%, ex-Jan25 -3.87%); (5) funding drag worsens to -1.05%/trade; (6) **only 8 HL new listings in all of 2026** (2/8 stopped out: `AZTEC` -60.1%, `PONS` -45.6%), making forward validation impractically slow (~3 years for 25 events).

### Conclusion
**Kill** Hyperliquid new-listing shorts cleanly. Even under 1× isolated margin and gap-aware +50% stops, the apparent positive median (+7% to +17%) and 2025–2026 return (+10% to +11%) are an artifact of negative skewness, the Jan-2025 AI meme unwind, and 2025–2026 alt-market weakness — **not** persistent idiosyncratic alpha. Re-run command: `/workspace/quant-venv/bin/python research/2026-12-23-hl-new-listings/code/run_study.py`.
