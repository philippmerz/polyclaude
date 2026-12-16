# Overlooked niches an NL retail bot can reach: map, tests, verdicts (17 Dec 2026)

Written 16 Dec 2026, 21:20 to 23:00 CET, in response to Philipp's brief from 16 Dec. This was research and paper work only: no orders, no accounts opened, and the Polymarket buy halt was left alone. I sent no Polymarket traffic in this round.
Code is in `code/` and results in `results/`. Raw data in `data/` is gitignored and can be rebuilt with the scripts in `code/`.

## 0. Verdict in one paragraph

I tested seven niche families on real data. **Two survive, but both are capacity-bound or carry-bound, not edge-bound.** None of them is worth money at a $129 account.
1. **Odd-lot tender offers (US, through IBKR).** The edge is real and robust: ex-ANEB **+5.0% per event, CI90 [+2.9, +7.4]**, median hold 36 days, positive in both halves of 2008–2026. But the 99-share odd-lot limit caps each beneficial owner at about **$30–70 per event**, and only **about 1.5 qualifying events a year** appear in the 2019–26 sample. That makes the ceiling a few hundred dollars a year per owner, however large the account gets. A US withholding problem for non-US holders is unresolved.
2. **HIP-3 equity-perp cash-and-carry.** Short the trade[XYZ] perp and hold the same US stock at IBKR. It earns **+3.9%/yr over 4% cash, CI90 [+1.6, +6.4]%/yr** (11 months, top-5 names by trailing funding). That is a leverage-demand carry premium from a single bull regime, not a niche edge.

Everything else died on a number (§2). The decisive point for scale: at $129, the odd-lot trade's 15%-per-bet limit buys about 1 share, worth about $1 per event, and the carry earns about $2–3 a year at a 50% allocation. Neither justifies a broker account today. **No server is needed for either survivor.**

## 1. Venue eligibility for an NL retail resident (primary sources, checked 16 Dec 2026)

| Venue | NL retail? | What matters | Source |
|---|---|---|---|
| **Polymarket** | **Operator under a Ksa penalty order; using it knowingly is itself an offence** | Ksa order of 17 Feb 2026 against Adventure One QSS Inc. (brand Polymarket): illegal gambling offer, penalty of €420,000 per week up to €840,000, and a turnover fine "may follow later". The order binds **the operator**. But Wet op de kansspelen art. 1(1)(c) separately prohibits "gebruik te maken van" an unlicensed game "wetende dat" no licence exists, and art. 36a makes that an *overtreding* with a fine up to the **third category** (€10,300 at the 2024 indexation). Since the Ksa's public order, a user can hardly claim not to know. Enforcement against players is rare in practice, but the exposure is not zero. Not legal advice. | https://kansspelautoriteit.nl/last-onder-dwangsom-voor-illegaal-kansspelaanbod-polymarket ; Wok art. 1 and 36a (text read via the mirror https://wetten-overheid.nl/wet/BWBR0002469/artikel/36a ; official source https://wetten.overheid.nl/BWBR0002469 did not render in my fetch) |
| Kalshi | NL is **not** on the Member Agreement restricted list (version of 1 Oct 2026), and KYC is required. The Ksa says prediction markets "zoals Polymarket en Kalshi" are gambling, so the same art. 1(1)(c) exposure applies | | https://kalshi.com/docs/kalshi-member-agreement.pdf ; casinonieuws.nl quoting the Ksa |
| Betfair Exchange | **No.** Betfair left NL on 30 Sep 2021 | | https://www.gamblingnews.com/news/betfair-leaves-the-netherlands-prior-to-official-market-launch/ |
| Interactive Brokers (IBKR Ireland) | **Yes**, with an API (TWS/IB API) | US stocks and ADRs are fine. **US ETFs and other funds without a KID are blocked for EEA retail (PRIIPs)**; they are open only after professional reclassification, which counts as special status and so is excluded. US voluntary corporate actions (tenders) cost **nothing**. IBKR **does not support** the round-up privilege on reverse splits. | https://www.interactivebrokers.com/support/faq/content/priips-regulation-1136192471 ; https://www.interactivebrokers.com/en/pricing/other-fees.php ; https://www.interactivebrokers.com/support/faq/content/will-receive-fractional-share-position-84639080 |
| Alpaca (Trading API, Alpaca Securities LLC) | **Probably yes, not confirmed for NL by name.** The non-US guide says "195+ countries"; the countries page says to ask support | **$100 per client per voluntary corporate action**, which kills odd-lot tenders there. It deposits fractional shares on reverse splits, which kills round-ups. US options are offered to "global" clients, but NL individual eligibility was not confirmed. Alpaca Europe (EEA passport) is a B2B Broker API, not an individual account. | https://alpaca.markets/learn/live-trading-account-non-us ; https://alpaca.markets/support/countries-alpaca-is-available ; https://docs.alpaca.markets/us/docs/voluntary-corporate-actions ; https://www.revrss.com/2023/10/09/which_brokers.html ; https://docs.alpaca.markets/eu/docs/about-broker-api |
| Hyperliquid perps incl. HIP-3 (trade[XYZ] equities) | Yes (terms exclude the US, Ontario and sanctioned jurisdictions) | HIP-4 outcome markets carry an extra "Excluded Persons" clause, and their gambling-like contracts raise the same Ksa question | https://app.hyperliquid.xyz/terms |
| Deribit | Yes, NL is not restricted (KYC) | | https://support.deribit.com/hc/en-us/articles/25944487427741-Restricted-Jurisdictions |
| Webull NL | Exists (MiFID entity) | Round-up and tender handling not checked | https://www.webull.eu/nl/ |

## 2. Ranked table of every niche considered

Edge, cost and capacity are measured where a test was run; otherwise the reason is given.

| # | Niche | Verdict | Decisive number | Source |
|---|---|---|---|---|
| 1 | **Odd-lot tender offers (US self-tenders, 99 shares)** | **Survives on edge, capacity-capped; paper logger running** | 30 qualifying events 2008–26 (fill at T0 close +0.5% ≤ guaranteed price). Per event net **+12.2% [+3.6, +26.4]** including ANEB (+194%), **ex-ANEB +5.0% [+2.9, +7.4]**, median +4.0%, 10% of events lose (worst −5.4%). <2018 +3.4% [+1.4, +5.4]; ≥2018 +21.1% [+4.4, +48.8]. Robust to 1–2% slippage. **~1.5 qualifying/yr** (8 odd-lot offers/yr in total). $/event at 99 sh: mean $67, median $29 (ex-ANEB) | §3, results/oddlot_final.txt |
| 2 | **HIP-3 equity perp short + long stock at IBKR (cash-and-carry)** | **Survives weakly (carry premium, single regime)** | Top-5 by prior-month funding, monthly: gross funding 13.8%/yr on notional; on capital (stock + 50% perp margin) minus 4% cash **+3.9%/yr CI90 [+1.6, +6.4]**; all 72 names +1.2% [0.0, +2.4]; 11 months; 4 variants (k = 3/5/10/all) | §4, results/carry_us.txt |
| 3 | HIP-3 cross-deployer funding spread (same stock on xyz/io/para) | Dead | 12 variants, 10 negative net; best +0.75%/wk CI90 [−0.04, +1.53], mostly one pre-IPO pair (UNITREE); costs (para spreads 20–35 bp, taker 0.09%) ≥ funding captured | results (xdf_bt / xdf_decomp output in REPORT §5) |
| 4 | SK hynix KRX perp vs ADR perp (SKHX vs SKHY) funding carry | Dead (noise ≫ carry) | funding spread +20% APR = +0.35%/wk vs relative-price noise sd 3.9%/wk; weekly pair +1.1% sd 4.1% n = 23, the mean being mostly ADR-premium drift | code/skh_pair.py |
| 5 | Asian-stock HIP-3 perps (SKHX/SMSN/KIOXIA/SOFTBANK…) carry vs the real stock | Dead for us | snapshot 240–840% APR are spikes; history SKHX +38% full / +6% last 90 d, SMSN +21%/+1%; hedge leg needs KRX/TSE/HK access and the excess over cash has decayed | results fund_an1 |
| 6 | HIP-3 weekend gap (perp trades, stock closed) | Dead | β(Mon 08Z return on weekend move) +0.02 (t 0.2), 638 asset-weekends / 25 weekends; best of 16 fade variants CI90 includes 0 | results/weekend_rows.csv |
| 7 | Short new Hyperliquid listings | Dead | 172 listings: 30-day short mean −8.9% CI90 [−25, +7] despite median +16% (fat right tail, PANDORA +1,856%); sign flips pre/post Jun 2025 | results/hl_listing_rows.csv |
| 8 | HIP-4 outcome binaries (thin, new) | Untestable historically | settled outcomes return null from the API (no history); live: median spread 6.8c, median top-5 ask depth ~$1k, 13% of books >3c from a naive RV model; same Ksa question as #12 | results/hip4_snapshot.json |
| 9 | Reverse-split round-up | Dead for NL | IBKR: round-up "will not be supported"; Alpaca deposits fractions; supply collapsed: Round-Up Report 16 Dec lists 4 upcoming splits, all cash-in-lieu, and 2 of 9 recent ones rounding up | IBKR FAQ, revrss, theroundupreport.com |
| 10 | US CEF discounts, tiny-ETF NAV premia | Blocked | PRIIPs: no KID means EEA retail cannot buy | IBKR PRIIPs FAQ |
| 11 | Small-deal merger arb / cash tender (SC TO-T) | Untested (data) | no free daily prices for delisted targets (yfinance returns 0 rows for ATVI/SPLK/HZNP), and successful deals delist, so a free-data backtest would keep only the failures. Needs paid data or an Alpaca/Polygon data key | cell log |
| 12 | Kalshi / Betfair / bookmaker gaps | Not legal or not available | Betfair left NL in 2021; Ksa calls prediction markets illegal gambling | §1 |
| 13 | Options spread capture on small underlyings | Dead at our size | one contract = 100 shares > the whole account; not tested | — |
| 14 | SPAC trust arbitrage | Not tested | expected return ≈ T-bill plus a small discount, i.e. cash-like, not a niche edge | prior, not measured |
| — | Earlier dead families (PM price-only, copy trading, MM rewards, candle lag, weather, touch strangle…) | see notes/quant_research.md | | |

## 3. Odd-lot tenders: method and audit

**Mechanism.** In a self-tender with odd-lot priority, holders of fewer than 100 shares who tender everything are bought first, with no proration. Funds cannot scale it, because the 99-share cap applies per beneficial owner. Sellers who cannot or will not tender sell below the guaranteed price. That is the dumb flow: index funds, holders who don't read the documents, and arbitrage capital barred by size.

**Data.** EDGAR full-text search returned 758 SC TO-I filings with "odd lot(s)" (2008–2026). 387 have a current ticker. I fetched each offer document and its amendments (`code/ol_fetch2.py`) and parsed the guaranteed price, the expiry, the final price and termination (`code/ol_parse2.py`). Prices are yfinance daily closes converted back to nominal by undoing later splits.

**Filters (`code/ol_bt2.py`).** I excluded funds and BDCs (83), issuers unlisted at the time (9), non-common classes (5), non-USD offers (4), and feed mismatches (7), meaning cases where yfinance's close on the filing's stated "last reported sale price" date differed by more than 5% from that stated price. 133 of the usable events passed this cross-check against the filing. That left 156 usable events. In-flight offers were dropped (SEER, which qualifies right now). Outcomes were checked by hand for every qualifying event where the parser was unsure: ANEB completed at $3.50 (13E3 amendment, 29 Jan 2026), JOE completed at $18, and FIS and UTMD were scored at market.

**Rule (pre-registered as oddlot_paper/SPEC.md).** Buy at the first close after the filing ×1.005 plus $1, only if that is ≤ the guaranteed price, tender 99 shares, receive the final price, or the market price if terminated.

**Audit.**
- *Look-ahead:* the decision uses the filing (public) and the T0 close. Completion is unknown at entry and is scored from the outcome. Unverified outcomes are scored at market in the main line.
- *Survivorship:* 52 filings without a current ticker and 22 issuers now on OTC are missing. I can't price them for free, and the direction of the bias is unknown. It is unlikely to drive the result, because the payoff is set within about 5 weeks of announcement.
- *Fill realism:* T0 closes of small caps. Slippage at 1% and 2% leaves +4.9% and +5.4% ex-ANEB.
- *Concentration:* ANEB is a going-private tender where non-tendering holders are stranded. It alone moves the mean from +5% to +12%, so I quote ex-ANEB as the headline.
- *Multiple testing:* 24 cells (slippage × margin × unverified rule × subset), all positive with CI lower bounds > 0. The spec fixes the 0.5%/market cell.
- *Regime:* positive in both halves.
- *Capacity:* the median position is $1.8k at 99 shares. At $129 with the 15%-per-bet cap that is $19, about 1 share, about $1 per event, about $1–5/yr. At 10× about $10–30/yr; at 100× about $100–300/yr (99 shares fit only below about $20/share). Hard ceiling roughly $300–500/yr per owner.
- *Operational killers to resolve before any money:*
  - (a) **US withholding:** 22 of 33 qualifying offers state 30% withholding on **gross** tender proceeds for non-US holders unless sale treatment is established. Recovering it would mean a US 1040-NR filing.
  - (b) The election is made through IBKR's corporate-action tool. I did not confirm an API route.
  - (c) Odd-lot certification through a street-name broker.

## 4. HIP-3 equity cash-and-carry: method and audit

- **Mechanism.** trade[XYZ] longs pay funding (oracle = the external stock price during market hours, an internal EMA otherwise). Crypto-native arbitrageurs cannot hold the stock and TradFi desks avoid Hyperliquid, so a premium persists.
- **Test (`code/carry_us.py`).** 72 xyz names that are US common stocks or ADRs (commodity ticker collisions removed by hand: GOLD, CL, SPCX…). Monthly, rank by the prior month's mean funding and hold the top k short perp + long stock. Cost per turnover is perp taker fee (fee model from on-chain deployerFeeScale/growthMode) + 5 bp stock + 4 bp spread/basis. Capital is 1.5× notional (stock plus a 2× perp margin). The benchmark is 4% cash.
- **Result.** k = 5: net funding 0.98%/month on notional; excess over cash 0.32%/month CI90 [0.13, 0.53], both halves positive (0.24 / 0.39).
- **Audit:**
  - Only 11 months, all in an AI-equity bull regime where leveraged long demand is high. The sign could fade in a bear market.
  - Funding is pay-as-you-go and could compress as arbitrageurs enter.
  - Tail risk: a squeeze on the HL short leg while the hedge sits at another venue. Cross-venue margin transfers take a day, so leverage must stay low. Deployer risk (xyz can settle or halt) and auto-deleveraging also apply.
  - At a 50% allocation of $129 the excess is about $2.5/yr; at 100× about $250/yr.
- **Not pre-registered as a live candidate:** the excess is below what would justify opening IBKR at this size. If Philipp opens IBKR for another reason, a forward paper check is cheap: hourly funding history is public, so paper results can be rebuilt after the fact without a logger.

## 5. Other test details
- **Cross-deployer funding (#3):** daily 00Z decision, trailing 24/72/168 h spread, thresholds 10/20/30/50% APR, hysteresis exit, hourly funding plus hourly price divergence plus costs (book snapshot spreads 16 Dec 21:37 CET). Decomposition at θ = 0.2, 168 h: funding +25.9, price −5.8, costs −27.7 (percent of leg notional, summed over pairs).
- **Weekend (#6):** entry Sun 23:00 UTC, exits Mon 08:00 UTC or 30 min after the US open, DST- and holiday-aware; commodities, Asia names and pre-IPO names excluded; indices separate (β +0.36, t 2.9 to Mon 08Z, but the predictable move of ~0.2% ≈ round-trip cost).
- **Listings (#7):** entry at the day-1 close, 2×(0.045% + 0.10%) cost, funding received by shorts included; first 60 days of Hyperliquid's history excluded.

## 6. Decisions for Philipp
1. **Polymarket legal exposure (most important).** The Ksa's 17 Feb 2026 order targets the operator. Dutch law (Wok 1(1)(c), 36a) also makes knowingly *using* an unlicensed game a finable offence. polyclaude is already exit-only. Should remaining positions be held to resolution (no new action) or exited sooner? The legal exposure doesn't change with that choice, since it attaches to using the platform.
2. **IBKR account:** not recommended at $129 (both survivors pay ≈ $1–5/yr). Worth revisiting if the account grows to ≥ about $10k, together with a written IBKR answer on tender withholding for NL residents.
3. **No server is needed.** The odd-lot paper logger runs daily from the box (EDGAR filings persist, so suspends lose nothing).

## 7. Files
- `code/` all scripts. `oddlot_paper/` holds SPEC.md (sha256 in SPEC.sha256), `logger.py` (log-only, idempotent, refuses to run if the spec changes) and `log/` (gitignored).
- `results/oddlot_final.txt`, `oddlot_final_rows.csv`, `carry_us.txt`, `weekend_rows.csv`, `hl_listing_rows.csv`, `hip4_snapshot.json`, `books_multi_snapshot.json`.
