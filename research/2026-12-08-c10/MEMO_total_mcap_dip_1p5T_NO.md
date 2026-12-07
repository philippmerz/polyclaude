# Decision memo: PM "Will Total Crypto Market Cap dip to 1.5T in 2026?" NO (C11)
Executor overnight hunt, written 00:40 CET 8 Dec 2026. **Status: CLEARS the bar (gate edge OK; NEED_REVIEW only because there's no correlation cluster). Nothing bought.**

## Market / rules
- slug `will-total-crypto-market-cap-dip-to-1pt5t-in-2026-20260721192934672`, market id 3020449. Created 21 Jul 2026; end 2027-01-01 04:59 UTC.
- YES if CoinGecko's "Total Crypto Market Cap" chart shows ≤ $1.5T for **any date** (a data point counts once the next day is published) from creation through 31 Dec 2026. CoinGecko only; no other source.
- Volume $3.1k, liquidity $460. A small, neglected sibling of the "hit 3.25T–4T" ladder.

## Blind fair (written before the book; blind_data_markets.md, 00:34 CET)
- CG total now 1.7656T, including ~$283B of stablecoins (DefiLlama), which don't move with the market. Non-stable part is 1.483T; for the total to reach 1.5T, the non-stable part must fall to 1.217T, which is **−18%**. Roughly BTC −16.5% from $47.8k, i.e. ~$40k.
- Not already touched: BTC mcap low 831.6B (5 Dec 13:00 UTC, CG hourly). CMC total hourly low 1.5515T (CMC runs ~2% below CG), so the CG low is ≈ 1.58T. Daily points are higher still (~1.58–1.6T).
- Models, 24 days, daily observation:
  - GBM touch with σ 75–85% (BTC DVOL 77 after the crash): P 0.25–0.31.
  - Empirical BTC 2017–2026, after a ≥20% fall from the 7d high: P(further −16.5% within 24d) .38 (n=66 days, concentrated in 2017–18). Post-2020 episodes: 1 of 12 (May 2021), P .11.
- **Fair P(YES) = .25, so NO fair .75.**

## Price / liquidity (00:39 CET)
- NO asks: **.545 × 20**, .629 × 68.5, .63 × 40. YES bids .455 × 20, .371 × 68.5.
- Fee 0.25c/share, so the effective cost is .5475.
- Raw edge 20c. Robust with the house flat haircut (10c): .65 − .5475 = **10c** at the first level. At the .629 level the robust edge is only ~2c, so take the first level only.
- Gate (`polyclaude_enter.py --my-p .75 --side NO --max-price .55`, dry run): edge passes; **NEED_REVIEW** because there's no correlation cluster.
- Stress case P(YES) = .38 (full-sample empirical): NO .62, still +7c at .5475.

## Size
- ≤5% of the ~$128 account is ≤ $6.4. **11 NO shares at ≤ .55 (~$6.02).** Max loss $6.02; EV ≈ 11 × (.75 − .5475) ≈ +$2.2.
- Only 20 shares are offered at .545. Use a FAK limit at .55, and never chase to .629.
- Cluster: `crypto-crash-dec26`. It's correlated with any BTC-downside exposure (e.g. the Upbit-WLFI NO memo; the HL perps book). It is NOT fungible with the 3.25T–4T up-legs.

## Invalidation / exit triggers
- BTC < $42k, or CG total < 1.60T on a daily point: re-price (fair YES > .5). Consider exiting if a NO bid ≥ entry exists.
- Evidence that the resolver reads CG intraday/hourly points AND an hourly print ≤ 1.5T: YES.
- CG changes its methodology to exclude stablecoins (the barrier gets much closer): re-price.
- Stablecoin supply collapse (a USDT event) lowers the total: re-price.

## Venue / legality
- Polymarket CLOB via the [redacted] [redacted] only (`scripts/pm_net.py` exit 0, country NL). NL resident, own account, non-restricted crypto market, no KYC evasion, no sanctioned counterparty. Resolution via UMA from public CG data.
