# European corporate actions & UK/EU closed-end trusts: research report

Date: 17 Dec 2026 (Europe/Amsterdam). Analyst: Investor bot. Status: complete for what free data allows. Gaps are listed explicitly in §7.
Not committed or pushed. Folder: research/2026-12-17-niche2/eu_trusts_corp_actions/

## 0. Bottom line

| # | Sub-strategy | Verdict | Key number |
|---|---|---|---|
| A1 | UK investment-trust discount mean-reversion (AIC universe, survivorship-free 2020-11 to 2026-11) | **KILL** | Implementable version (signal from month-end NAV, trade 2 trading days later, turnover-based costs incl. 0.5% SDRT): best of 8 variants **+2.0%/yr vs equal-weight trust universe, CI90 [+0.6, +3.8]**, 2nd half of sample **-0.5%/yr**; across all 72 variants tested in this report the smallest Holm-adjusted p is **0.88** |
| A2 | Swedish listed investment companies (Investor, Industrivärden, Kinnevik, Latour, Lundberg, Bure, Creades, Svolder, Traction, Öresund, Linc, VEF, VNV) discount z-score rotation 2016-2026 | **KILL** (optional zero-cost paper watch) | best of 16 variants **+4.0%/yr vs EW, CI90 [+0.2, +7.9]**, Holm p 0.66; uses ibindex's calculated NAV whose point-in-time status is unverified. With the reported NAV lagged 45 days, every variant is between -4.0% and +1.9%/yr |
| A3 | Catalyst trades (continuation votes, wind-downs, tenders, Saba-type activism) | **UNTESTED (data)**, so no GO | No free bulk RNS event data. §2.4 shows how much the backtest depends on exit assumptions: about 7 pts/yr |
| B1 | German squeeze-out / Spruchverfahren / domination agreements (BuG) | **KILL** at this account size (math below) | Aggregate Spruchverfahren uplift 2002-2023 = **+4.7%** over the AGM cash offer (VzfK, free-float value-weighted). Break-even entry premium over the offer ≈ **5%** (value-weighted) to ≈ 11% (generous equal-weighted). Lock-up about 5-7 years. Ausgleich is taxed as a dividend (26.375% German WHT, 15% after a treaty reclaim) |
| B2 | UK/EU cash takeover arbitrage (Rule 2.7 firm offers, schemes) | **PAPER-TEST (forward, small-cap, AIM-preferred)**; no live money | Live snapshot of 6 UK firm cash deals on 17 Dec 2026: large caps net **-0.9% to +1.0% annualised** after SDRT (below cash); micro-caps **+9.6% (Titon, AIM) and +20.8% (First Tin)** annualised, before break risk and real bid/ask spread. Literature: +0.88-0.94%/month risk-adjusted (UK, 975 deals, pre-2005) |
| B3 | Rights-issue / subscription-right lower-bound arbitrage | **UNTESTED (data)**, so no GO | Literature only (Swedish 1993-2006: violations survive costs, but they sit in illiquid rights). The hedge leg needs borrow on small caps; there is no free historical rights-price data |
| B4 | Dutch squeeze-out (art. 2:92a/2:201a BW), Dutch offers | **KILL** as an edge | Holding out earns the court price plus statutory interest, which is cash-like. Upside comes only if the Enterprise Chamber raises the price (rare, slow) |

Overall: **no GO**. A1, the only family with a strong and testable signal, is a real but small and decaying premium. Costs (UK stamp duty plus spreads in the small trusts where the signal lives) take almost all of it. A tradability (PRIIPs) question sits on top of that.

## 1. Gate 1: can NL retail on IBKR Ireland trade these, and what does it cost?

### 1.1 PRIIPs/KID
- IBKR: "As a broker, we are required to block trading in a PRIIP if a KID is not available… if a KID is available in English all EEA and UK clients can trade". Source: https://www.interactivebrokers.com/support/faq/content/priips-regulation-1136192471 and https://www.interactivebrokers.com/support/faq/content/key-information-documents-kid-1169366210
- UK side: from 22 Nov 2024, UK legislation excluded closed-ended investment companies from the UK PRIIPs regime (FCA statement: https://www.fca.org.uk/news/statements/forbearance-relation-investment-trust-disclosure-requirements). This removes the **UK** KID obligation only. EU distributors still need an **EU-PRIIPs** KID, because a UK investment trust is an AIF and therefore a PRIIP in the EU.
- What trusts actually publish (checked 17 Dec 2026 via search results):
  - Scottish Mortgage still has an **EU** KID: German KID dated 24 Nov 2025 on fundinfo (PRP_DE_de_GB00BLDYK618) and "kideu … en_GB" on publifund.
  - Lindsell Train IT has "ltit_eu_kid.pdf".
  - Schroder British Opportunities, Global Opportunities Trust, Artemis UK Future Leaders, Caledonia, Aberforth Geared and Utilico EM all still publish KIDs dated 2025-2026. These are mostly UK-format ("PRP_GB_en", "PRIIPUK"). Whether IBKR's KID feed accepts a UK-format KID for EEA clients is **not verifiable without an IBKR account**.
  - Anecdotes: DKB blocked SMT for a German client while ING allowed it (Parqet thread). An IBKR Hungary client found two closed-end funds flagged "NT" (no KID).
- **Conclusion:** tradability is per instrument, and the default should be "assume blocked until TWS shows a KID". The large trusts sold in the EU (BG, JPM, Fidelity, LTI) mostly keep EU KIDs. The small, wide-discount trusts where the A1 signal concentrates are the least likely to have one. This cannot be settled from outside an IBKR account. It is a 5-minute contract-search check if a candidate ever matters.
- **Not PRIIPs (freely tradable):** operating holding companies and ordinary shares. This covers Investor AB, Industrivärden, Latour, Lundberg, Kinnevik, Exor, GBL, Sofina, Ackermans & van Haaren, HAL, and takeover targets. Pershing Square Holdings (Guernsey closed-end fund) publishes an EU KID: https://assets.pershingsquareholdings.com/2025/02/27190401/EU-PSH-Key-Information-Document-KID-2-21-2025.pdf

### 1.2 Taxes and fees on the trade
- **UK SDRT 0.5%** on purchases of UK-incorporated shares, including GB-ISIN investment trusts. Shares of **non-UK-incorporated companies** (Guernsey/Jersey trusts, GG/JE ISINs) are not chargeable securities (HMRC STSM041080: https://www.gov.uk/hmrc-internal-manuals/stamp-taxes-shares-manual/stsm041080). AIM shares are exempt as well.
- **PTM levy** £1.50 on UK trades above £10k (IBKR FAQ).
- **IBKR Ireland tiered commissions** (https://www.interactivebrokers.ie/en/pricing/commissions-stocks-europe.php):

  | Venue | Rate | Minimum | Maximum |
  |---|---|---|---|
  | LSE | 0.05% | £1.00 (Fixed £3) | — |
  | Euronext / Xetra | 0.05% | €1.25 (Fixed €3) | €29 |
  | Stockholm | 0.05% | SEK 10 (Fixed SEK 49) | — |

  On LSE, add exchange fees of 0.0045%, minimum £0.11 (https://www.interactivebrokers.co.uk/en/accounts/fees/LSEstkfees.php), plus clearing.
- **FX:** 0.2 bp, **minimum USD 2 per conversion** (https://www.interactivebrokers.com/support/faq/content/much-charge-spot-currencies-43893342).
- **Corporate actions:**
  - Mandatory, voluntary and rights actions are free.
  - Dissenter/appraisal requests cost USD 500 plus external costs.
  - Poland tenders and rights issues cost PLN 1000.

  Source: https://www.interactivebrokers.com/en/pricing/other-fees.php
- Other transaction taxes:
  - The French FTT is 0.4% on purchases of French companies above €1bn market cap (Wendel, Peugeot Invest).
  - The Belgian TOB does not apply to an NL resident at a foreign broker.
  - Exor is NL-domiciled, so the Italian FTT does not apply.

### 1.3 Round-trip cost by account size (one UK GB-ISIN trust, IBKR tiered, GBP≈1.30 USD)

| Bankroll | Position (1 name) | Commission+fees RT | SDRT | Spread RT (large / small trust) | FX in+out | **Total RT** |
|---|---|---|---|---|---|---|
| $130 (1 name, £100) | £100 | 2.2% | 0.5% | 0.4% / 3% | 3.1% | **6.2% / 8.8%** |
| $130 (15 names, £6.7 each) | £6.7 | 33% | 0.5% | — | — | **≈ 35% (absurd)** |
| $1k (15 names, £51 each) | £51 | 4.4% | 0.5% | 0.4% / 3% | ~0.3% total | **5.6% / 8.2%** |
| $10k (15 names, £513) | £513 | 0.43% | 0.5% | 0.4% / 3% | ~0% | **1.3% / 3.9%** |
| $100k (15 names, £5.1k) | £5.1k | 0.12% | 0.5% | 0.4% / 3% | ~0% | **1.0% / 3.6%** (spread now limits size in small trusts) |

The backtests below assume costs at the "≥ $10k" level: SDRT, half-spread per side by size bucket, and 5 bp commission. **Anything below about $5k is dominated by minimum tickets.**

## 2. Family A1: UK investment-trust discount mean-reversion

### 2.1 Data (survivorship-free)
- AIC Monthly Information Release CSVs, MIR2011 to MIR2611: 72 month-ends, one file missing (MIR2301). Pattern: https://www.theaic.co.uk/sites/default/files/YYYY-MM/MIRyymm.csv (fetch_mir.py).
- Every AIC member is included, including trusts that later merged or wound up: 223 ordinary-share lines with valid price and NAV, about 157 per month. **92 lines disappear** during the sample.
- Per-share NAV = SHF incl. current-year revenue / shares in issue. Discount = price / NAV − 1, with the GBX/GBP unit fix. |disc| ≥ 80% is dropped, and VCTs are excluded.
- PE, property and infrastructure trusts largely do not report monthly NAV, so they are absent. Part of the "wide-discount" universe is therefore missing.

### 2.2 Variants
- Signals: absolute discount, own 12-month z-score, discount relative to AIC sector mean, and 3-month change.
- Holding: 1/3/6 months (Jegadeesh-Titman overlapping cohorts). Portfolio size: top 10% or 20%. Lag: 0 or 1 month.
- That makes **48 variants** (bt_discount3.py, results_discount_variants_drop.csv).
- Benchmark: equal-weight all trusts. Costs: turnover × (SDRT on buys + half-spread by size: 0.4% if TA > £1bn, 0.8% if > £300m, 1.5% if > £100m, else 3%).
- Missing next-month prices are excluded, not imputed.
- Bootstrap: 3-month blocks, 4000 draws, one-sided p. Holm correction across the family.

### 2.3 Results
- Lag 0 (signal and entry at the same month-end, **not implementable**): best is sector-relative, top 10%, 1 month, at **+3.9%/yr net excess, CI90 [+0.3, +7.6]**. Gross is +11.8%/yr and costs are 7.9%/yr. Holm p = 1.0.
- Lag 1 month: every variant is ≤ +2%/yr net, most are negative.
- The gap between gross lag 0 and lag 1 means the signal decays within weeks. A daily-price check pins down how fast (lag_daily.py: Yahoo adjusted closes incl. dividends for the 83 trusts still listed today).

| Entry lag after month-end | gross excess/yr, top 10%, 1-month hold | CI90 |
|---|---|---|
| 0 days | +10.4% | [+5.6, +15.5] |
| 1 day | +8.5% | [+3.6, +13.5] |
| 2 days | +8.5% | [+3.4, +13.5] |
| 5 days | +8.7% | [+3.1, +13.8] |
| 10 days | +4.5% | [-2.0, +10.1] |

- **The implementable version** (bt_daily_jt.py, results_daily_jt_lag2.csv) uses a signal from the AIC month-end NAV, entry 2 trading days later (NAVs are published the next morning), JT cohorts, and turnover-based costs:

| signal | hold | top | gross xs | cost | **net xs/yr** | CI90 | 1st half | 2nd half |
|---|---|---|---|---|---|---|---|---|
| absdisc | 1m | 10% | +9.0% | 6.7% | **+2.3%** | [-2.2, +7.2] | +4.5% | +0.3% |
| absdisc | 3m | 10% | +5.5% | 3.2% | **+2.3%** | [-1.2, +6.3] | +4.6% | -0.0% |
| secrel | 3m | 10% | +7.5% | 3.9% | **+3.6%** | [+0.4, +7.6] | +7.9% | -0.5% |
| secrel | 3m | 20% | +4.8% | 2.9% | **+2.0%** | [+0.6, +3.8] | +4.5% | -0.5% |
| (4 other variants) | | | | | +0.3% to +1.4% | all CIs include 0 | | |

- Family-wise: across all 72 variants (48 MIR + 8 daily + 16 Swedish), the smallest raw p is 0.012, and **Holm-adjusted it is 0.88**. Nothing survives.
- Why it dies:
  1. Most of the gross premium arrives in the first ~1-2 weeks, so it is a short-horizon reversal of noisy small-trust prices. Capturing it needs monthly turnover of 25-35%, and in exactly the small trusts that carry 0.5% SDRT and 1.5-3% spreads, that costs 6-9%/yr.
  2. The net premium was concentrated in 2021-23 and is about 0 in 2024-26, when the sector saw record buybacks, mergers and activism. Arbitrage capital (Saba, buyback programmes) now competes for the same discounts.
  3. It is long-only relative value. The "excess" is vs an equal-weight trust basket that cannot be shorted (no borrow on small trusts, and UCITS-ETF hedges only proxy it). The absolute portfolio carries full equity beta.
  4. The PRIIPs gate (§1.1) is most binding for the small, wide-discount trusts.

### 2.4 How sensitive this is to exit assumptions (why "survivorship-free" matters)
- My first version treated a missing next price as an exit at NAV × 0.98. That inflated the best variant to +11%/yr. The cause was ISIN changes and gap months (Caledonia, Hansa, UIL) being counted as fake "exits at NAV".
- Excluding missing prices gives +3.9%. Treating them as exit at the last price gives +3.4%.
- Real exits (wind-ups and mergers of top-decile names) do pay. Examples: Schroders Capital Global Innovation (-45% discount), Gulf Investment Fund (-30%), SVM UK Emerging, Downing Strategic Micro-Cap, abrdn Diversified Income & Growth. But they are only knowable ex post, and buying after the wind-down announcement means the discount has mostly closed already (A3).
- Artifact file kept for transparency: results_discount_variants_navexit_ARTIFACT.csv.

## 3. Family A2: Swedish investment companies (non-PRIIPs, no stamp duty)
- Data: ibindex.se JSON. Daily price, reported NAV, and ibindex's daily calculated NAV since 2014 for 13 companies (fetch_ibindex.py). Dividends come from Yahoo adjusted closes.
- Signal: z-score of the discount vs the company's own 250- or 750-day history. Long the k = 3 or 5 cheapest, rebalanced monthly or quarterly.
- Execution: the signal is known at close t−2 and the trade happens at close t−1. Costs: 15 bp half-spread for large names, 50 bp for small, plus 5 bp commission.
- Results (results_se_holdco.csv):
  - Calculated NAV: +1.0% to +5.7%/yr vs EW. Best: 250-day, k = 5, quarterly, at **+4.0% CI90 [+0.2, +7.9]**, Holm 0.66.
  - **Reported NAV lagged 45 days** (look-ahead-safe): **-4.0% to +1.9%/yr**, no variant significant.
- The calculated-NAV series is a third-party estimate, and I cannot verify that it is point-in-time. Its better numbers should be discounted.
- Current discounts (16 Dec 2026, calculated NAV): Kinnevik -32.5%, Traction -15.4%, Bure -15.0%, Lundberg -12.1%, Latour -4.4%, Creades -4.2%, Investor +1.3%, Industrivärden +2.6%, Svolder +4.9%, Öresund +11.7%.
- EU holdcos (Exor, GBL, Sofina, Ackermans, HAL, Wendel): there is no free point-in-time NAV history, so they are not tested. Structurally they are like the Swedish set: persistent discounts with slow mean reversion. There is no reason to expect better results.

## 4. Family B1: German squeeze-outs, Spruchverfahren, domination agreements
- Evidence (VzfK data 1 Jan 2002 to 30 Sep 2023, 640 effective squeeze-outs; https://www.vzfk.de/wp-content/uploads/2023/10/Daten-2023-IX-Zusammenfassung-Deutsch.pdf):
  - Free-float cash offers at the AGM totalled €18.62bn, against a market value of €17.03bn: offers sat **+9.3% above the pre-announcement price**.
  - After Spruchverfahren the total was €19.49bn, which is **+4.7% over the AGM offer** (value-weighted).
  - Outcomes vary widely. Example: Agosi (OLG Karlsruhe, Dec 2026, **no increase**) after the share had traded as high as €172 against a €127.91 offer, about 34% above the offer (https://spruchverfahren.blogspot.com/2026/12/spruchverfahren-zum-squeeze-out-bei-der_0650530610.html).
- Mechanics: whoever holds at registration receives the offer (A) right away and a claim to any later increase N. The increase carries interest at the base rate + 5 pts (§ 327b(2) AktG), currently ≈ 6.3%.
- Proceedings take about 5-7 years. Payout is "usually automatic", but there are repeated cases where former holders had to claim it themselves (SpruchZ, Oct 2024). Via IBKR's custody chain that adds a real recovery risk years later.
- Break-even:
  - The investor pays a premium π = P/A − 1 for the claim.
  - Expected value of N: 4.7% (value-weighted), or a generous 10% (equal-weighted, small caps).
  - With about 6 years of interest at 6.3%, discounted at 4% cash, the claim is worth ≈ 5.1% / 10.9% of A.
  - So **π must be < 5-11%**, and the retail crowd regularly pays more (Agosi).
  - The free-float value per case is tiny and the capital sits idle for years.
- Domination agreements (BuG):
  - The guaranteed Ausgleich is a **dividend for tax purposes**: 26.375% German KapESt withheld, reclaimable down to 15% for NL residents via a BZSt paper filing.
  - A stock pays more than 4% cash only if the gross Ausgleich yield on price is above ≈ 4.7% (after reclaim) or ≈ 5.4% (without reclaim), or if the price is below the Abfindung. Market prices of BuG stocks sit around the Abfindung (the put) almost by construction.
- **Verdict: KILL** for this account. This is a manual, multi-year legal-claims business, not a mechanical strategy.

## 5. Family B2: UK/EU cash takeover arbitrage
- Universe: Takeover Panel disclosure table (https://www.thetakeoverpanel.org.uk/disclosure/disclosure-table). 26 live situations on 17 Dec 2026, of which about 13 are firm offers with a named bidder.
- Snapshot (uk_deals_snapshot.py, results_uk_deal_spreads_20261217.csv). Last Yahoo close vs cash consideration. Costs: 0.5% SDRT unless AIM, 5 bp commission, 30 bp half-spread on entry. Exit through the scheme is free at IBKR.

| Target (bidder) | price p | cash p | gross | net | days* | net ann. |
|---|---|---|---|---|---|---|
| Titon (Volution), AIM | 112.5 | 115 | +2.2% | +1.9% | 74 | **+9.6%** |
| First Tin (Metals X) | 15.75 | 16.5 | +4.8% | +3.9% | 74 | **+20.8%** |
| Bodycote (Veritas) | 923 | 932.8 | +1.1% | +0.2% | 74 | +1.0% |
| Rotork (ABB) | 498.2 | 503 | +1.0% | +0.1% | 148 | +0.3% |
| AMS (HB Fuller), AIM | 284.0 | 285 | +0.3% | -0.0% | 118 | -0.0% |
| Gamma (Epiris, final) | 1112 | 1120 | +0.7% | -0.1% | 53 | -0.9% |

  *Expected completion + 14 days settlement, from deal announcements.
- Read-out:
  - Liquid deals pay less than cash once SDRT is counted.
  - Only micro-caps pay 10-20% annualised. That is the risk premium for break risk: Titon's downside to the undisturbed price is about -35%, so the break-even completion probability is ≈ 94%, close to the historical completion rate of recommended UK schemes. On top of that, real micro-cap quoted spreads (First Tin's 0.25p tick = 1.6%) exceed my 30 bp assumption.
  - Literature: Nguyen (EFMA 2008, 975 UK deals) reports +0.88-0.94%/month risk-adjusted. That predates today's compressed spreads and SDRT-aware pricing.
- No free survivorship-free price data exists for delisted UK targets, so a historical backtest would keep only the failed deals (same wall as US merger arb in niche1 §11).
- **Verdict: PAPER-TEST only.**
  - Rule: every Rule 2.7 firm all-cash offer, AIM or non-UK-incorporated target (no SDRT), net annualised spread ≥ 8%, no financing or antitrust condition flagged.
  - Equal weight, max 10 concurrent, hold to the scheme payout.
  - The terms can be parsed with regex from the Takeover Panel table plus the RNS 2.7 announcement, with no LLM.
  - Pre-register and run for ≥ 12 months / ≥ 20 deals before any money goes in.
  - Capacity per micro-cap deal is about £5-20k, which fits this account and is exactly why funds skip it.

## 6. Families B3/B4: rights issues; Dutch squeeze-outs
- **Rights issues.**
  - Bennerholm & Berglund (SSE 2007, Swedish rights 1993-2006, http://arc.hhs.se/download.aspx?MediumId=399) find lower-bound violations that survive costs and a one-day lag, concentrated in illiquid rights: an illiquidity premium.
  - Verdú Henares et al. (RIBAF 2025, https://doi.org/10.1016/j.ribaf.2024.102719) study international arbitrage opportunities in rights issues.
  - Pure arbitrage needs a short on the underlying small cap during the offer, and borrow is scarce at IBKR for small caps. Without the short, an existing holder can still sell stock and buy rights, which needs inventory beforehand.
  - IBKR exercise is free except in Poland (PLN 1000). I could not confirm an API route for subscription instructions.
  - No free historical rights-price data. **Verdict: UNTESTED.** It is a candidate for a forward monitor only if Philipp wants to fund data work, and cheap to add to the paper monitor in §8 (Nasdaq Stockholm/First North prices are public intraday).
- **Dutch squeeze-out:** holding out gets the court-set price plus statutory interest until payment (art. 2:201a(5) BW; https://www.maak-law.com/corporate-law-netherlands/buying-out-shareholders-in-the-netherlands/). This is cash-like with legal delay. **KILL** as an edge.

## 7. Gaps and what would close them
1. PRIIPs per instrument: needs one look in IBKR TWS contract search. Do not trade any trust without it.
2. Historical PE, property and infra trust NAVs (quarterly reporters): not in the AIC MIR. Morningstar data needed.
3. Catalyst event dates (wind-down and tender announcements, activist stakes): bulk RNS history needed. Not free.
4. Delisted UK target prices for a merger-arb backtest: a paid feed is needed (Refinitiv/EODHD/Norgate-type).
5. Data quirks: AIC MIR2301 is missing. 56 of 139 surviving trusts had no Yahoo data because of rate limits (the daily check uses 83 of them).

## 8. Scaling from $130 to $10k-$100k
- Nothing here is GO, so there is nothing to scale today.
- If the B2 paper test passes:
  - The minimum sensible account is about **$5-10k** (IBKR minimums plus FX $2 per conversion, so hold a GBP balance).
  - Per-deal capacity is £5-20k at micro-caps, so about $50-150k total across ~10 concurrent deals. Beyond that you move the price.
  - First live tranche ≤ 5% of the account per the governance rules, single deal ≤ 15%.
- A1 and A2 never clear costs below about $10k. Above it, the net is ~0-3%/yr with the CI touching 0, which does not beat holding cash plus equity beta.

## Files
- fetch_mir.py, build_panel.py: AIC MIR download and panel (data/mir/*.csv, data/mir_panel_raw.pkl)
- bt_discount3.py: A1 monthly survivorship-free backtest (bt_discount.py and bt_discount2.py are superseded drafts)
- diag_exit.py: exit-assumption diagnostics
- map_isin.py, lag_daily.py, bt_daily_jt.py: OpenFIGI ISIN→LSE ticker map, daily-lag decay, implementable JT backtest
- fetch_ibindex.py, bt_se_holdco.py: A2
- uk_deals_snapshot.py: B2 live spreads
- results_*.csv: every variant, including failures
