# Small-cap cash merger arbitrage and cash tender offers (US + UK spot check): research report

Date: 17 Dec 2026. Status: complete for the US. The EU/UK part is a live spot check only. No git commit or push was made, as instructed.
Everything is under research/2026-12-17-niche2/merger_arb/ (code/, data/, results/).
EDGAR user agent: env SEC_USER_AGENT, falling back to "QuantResearch research-bot@example.com". EDGAR accepted the fallback, so no personal email is in any script.

## 0. Verdict: PAPER-TEST, not GO. A plain "small-cap is overlooked" strategy is KILLED.

- **Hypothesis "small deals carry a systematically wider, profitable spread": rejected.** Size alone gives no significant net edge in either independent sample, after Holm correction.
- **What survives is a spread-threshold rule.** Buy a negotiated, cash-only (no-CVR) US deal when its spread to the cash price is at least 2%, and hold to the cash-out. It is significant in tenders (Holm p = 0.013) and replicates out-of-sample in long-form mergers for small deals.
- **The economics fail at the current bankroll.** Only about 4 qualifying small deals a year exist (about 8 a year at any size). At $130 the expected excess is about $2 to $7 a year. The rule only matters from roughly $10k, where it is worth about +2% (15% per deal) to +6.6% (50% per deal) a year over cash, with about an 8–9% chance of a losing year.
- **Live trading needs one paid or keyed data step first:** daily survivorship-free prices (section 2) to test every-day entry rather than one snapshot per deal, and to measure real bid-ask on microcaps.

## 1. Survivorship-free universe (the core methodological fix)
The universe comes from EDGAR quarterly full-index form.gz files (2010Q1–2026Q4), not from a price feed. That list holds every SC TO-T (1,241 original filings), every DEFM14A that contains "in cash, without interest" (1,983 documents, from EDGAR full-text search), and every 25-NSE, 15-12B, 15-12G and 15-15D filing. Acquired firms stay in the sample because they are found through their own filings.

Prices come from the SEC filings themselves:
- **Entry price:** the closing price that the Offer to Purchase quotes for "the last trading day before commencement", or that the proxy quotes for the "latest practicable date". A quote is only used if it is dated after the deal announcement. The announcement date is taken from the target's first SC TO-C, SC14D9C, DEFA14A, 425 or 8-K filing.
- **Exit if completed:** the cash price (the final price, if the deal was bumped), paid at the 25 or 15 delisting filing date + 2–3 days.
- **Exit if failed:** the Yahoo close 3 days after termination when the ticker still trades. Failed targets are exactly the ones that survive, so Yahoo has them. Otherwise the unaffected pre-announcement price, otherwise −25%.
- **Size:** XBRL dei:EntityCommonStockSharesOutstanding × offer price.

Data audit:
- A random 15-deal hand check of offer and entry price was 15/15 correct after the fixes below.
- Bugs found and fixed:
  - pre-announcement quotes being used as entries (they inflated returns by 20–80% on about 20 deals);
  - wrong offer-price parses (Blyth, Kronos), now taken from the cover page;
  - duplicate filings (Clearwire).
- Selection check among dropped negotiated deals: 4–7% are "still filing", that is, broken. The kept sample has 1–2%. The drops therefore lean slightly toward breaks, and the kept results may be slightly optimistic.
- CVR deals are excluded from the headline, because the CVR's value cannot be priced from the data.

**What free and paid data can do** (daily prices for delisted targets):
| source | delisted US daily history | cost |
|---|---|---|
| yfinance / Yahoo chart | no (0 rows for ATVI/SPLK/HZNP) | free |
| Stooq CSV | 404 for every ticker today (endpoint now gated) | – |
| SEC EDGAR filings | prices at 2–3 dates per deal (used here) | free |
| Tiingo EOD | yes, delisted "from ~2015" if the ticker is not recycled (Tiingo staff, forum.amibroker.com/t/26140) | free tier with sign-up key |
| Massive (ex-Polygon) | yes, kept as inactive (massive.com KB "What does Massive do with delisted tickers"); history window follows the plan tier | free tier with key; paid for longer history |
| EODHD | delisted endpoint; the free tier has 1 year of history | $19.99/mo (EOD All-World, 30+ yrs) |
| Norgate | delisted back to 1990 | paid subscription |

The cheapest survivorship-free daily feed is Tiingo's free key (2015+). Getting the key needs a sign-up with an email, which I did not do.

## 2. Results: negotiated cash-only SC TO-T (third-party tender offers), 2010–Jun 2026
Entry is at the pre-commencement close, about 14 days after announcement. The hurdle is 4% cash. CI90 is a cluster bootstrap by quarter. Costs are 0.5% unless noted.

| set | n | break% | mean r | median days | annualized excess over 4% | CI90 |
|---|---|---|---|---|---|---|
| all (no CVR) | 479 | 0.8 | +0.37% | 35 | −1.24% | [−3.87, +1.38] |
| all, cost 0 | 479 | 0.8 | +0.87% | 35 | +2.51% | [−0.06, +5.06] |
| size <300M | 188 | 1.1 | +0.71% | 36 | +1.74% | [−3.91, +7.85] |
| size ≥1B | 169 | 0.6 | +0.43% | 35 | −1.04% | [−2.81, +0.83] |
| small − large difference | | | | | +2.8pp | [−2.9, +9.0] |
| **spread ≥2%** | 54 | 3.7 | +4.82% | 44 | **+21.3%** | [+10.1, +32.4]; Holm p = 0.013 |
| spread ≥2%, cost 1% | 54 | 3.7 | +4.30% | 44 | +18.6% | [+7.3, +29.7] |
| spread ≥2%, 2018–2026 | 30 | 3.3 | +2.61% | 40 | +11.6% | [+7.3, +15.4] |
| spread ≥2%, excluding top-3 winners | 51 | 3.9 | +2.90% | 43 | +11.1% | [+4.3, +18.0] |
| 2% ≤ spread <5% | 42 | 0 | +2.75% | 40 | +11.2% | [+8.3, +14.5] |
| spread <2% | 425 | 0.5 | −0.20% | 35 | −5.6% | [−7.6, −3.8] |
| small (<300M) and spread ≥2% | 29 | 3.4 | +5.13% | 37 | +28.2% | [+5.6, +52.0]; Holm p = 0.23 |

Holm correction ran over all 13 filters tested: size<300M, size<500M, size≥1B, no CVR, CVR only, no financing condition, bio SIC, non-bio SIC, spread≥2%, spread≥5%, spread<2%, no CFIUS, and small & spread≥2% & no CVR. Only spread≥2% (Holm 0.013) and spread≥5% (raw 0.033) are notable. Size, biotech, financing condition and CFIUS filters are all insignificant.

Interpretation: the typical deal trades within 0.2–0.5% of the offer at commencement, and after costs that is below cash. Money is made only where the market leaves a ≥2% spread. The ≥2% subset includes many large deals (Cerner, H&E, Pharmasset), so the "funds skip small deals" story does not explain it. The three largest winners are Perseon (BSD Medical), Clearwire (a bidding war) and Veramark. The median-based figure (+11% a year excess) is the honest one.

Breaks among negotiated deals: Emmis 2010 (−25%, assumed), H2O America/SJW 2018 (−9%), CIRCOR 2019 (−32%), TherapeuticsMD 2022 (−35%). Base break rate is 0.8%; mean loss on a break is 25%.

### Exact break-even formula
For completion probability p, loss on a break L, hold time t, cost c and risk-free rate 4%:

s* = (0.04·t/365 + (1−p)·L)/p + c

With p = 0.992 and L = 25.3%:
| hold | s* (before cost) | annualized |
|---|---|---|
| 30 days | 0.54% | 6.6% |
| 60 days | 0.88% | 5.3% |
| 90 days | 1.21% | 4.9% |
| 180 days | 2.20% | 4.5% |

Add c (0.5–1%) to each. The median spread at commencement is 0.24–0.45% for $100M–5B deals, which is below s* after costs. That is the mathematical reason the "buy every deal" version fails.

## 3. Out-of-sample replication: long-form cash mergers (DEFM14A, 2010–2025)
Entry is the proxy's latest-practicable-date close. The sample is 440 deals, 10 breaks (results/proxy_stats.txt). Annualized excess over 4%, cost 0.5%:

| set | result |
|---|---|
| all | −1.66% [−3.26, −0.08] |
| ≥1B | −2.19% |
| <300M | +2.95% [−1.37, +7.37] |
| spread ≥2% (n=124, 5.6% breaks, median 104 days) | +2.83% [−0.23, +5.92] |
| **<300M and spread ≥2% (n=40)** | **+11.2% [+2.6, +20.0]**; at 1% cost +9.5% [+1.1, +18.4] |
| 13e-3 going-private (n=18) | −9.8% |

Caveats:
- Exits on failed deals are approximate (unaffected price, otherwise −25%, at 150 days).
- Amedisys is counted as a break even though it closed after the 720-day window, which makes the long-form results conservative.
- This is the second independent sample in which "small and spread ≥2%" is positive.

Deal flow: about 27 cash mergers a year with a parseable entry, 7.8 a year with spread ≥2%, and about 2.5 a year that are both small and ≥2%. Adding tenders (1.8 a year) gives **about 4 qualifying small deals a year**.

## 4. Tax and broker reality for an NL retail holder
- **US tax:** a third-party cash tender or cash merger is a sale or exchange, so it is a capital gain. For a nonresident alien it is not US-taxed (IRC 871(a)(2) applies only to someone present in the US 183+ days; US–NL treaty Art. 14).
  - In the 485 negotiated cash-only tenders, 224 Offers to Purchase state this explicitly ("will not be subject to U.S. federal income tax…").
  - **None** applies a 30% dividend-type withholding to non-US individuals. The 4 "30% of gross proceeds" hits are all FATCA language, which applies to foreign entities, not individuals with a W-8BEN, and was proposed to be eliminated in 2018.
  - This is the opposite of SC TO-I issuer tenders, where 22 of 33 withheld 30% on gross proceeds.
  - FIRPTA is mentioned in 79 deals but does not reach holders of ≤5% of a regularly traded class.
  - Section 304 needs the seller to control both companies, so it is irrelevant for retail.
  - Without a W-8BEN, 24% backup withholding applies.
- **Dutch tax:** box 3 on 1 January wealth. For 2026 the tax-free allowance is €59,357 per person (box3heffing.nl/2026). Below that there is no tax; above it, tax is on the deemed return, not on the actual gain.
- **IBKR (Ireland):**
  - US stocks: Tiered $0.0035/share, minimum $0.35; Fixed $0.005/share, minimum $1. Both are capped at 1% of trade value.
  - Corporate actions, "All Other (Mandatory, Voluntary…)": **Free**.
  - Fractional shares from $1 on eligible US stocks.
  - Exit at the merger close is a cash-out with no commission; tendering is also free.
  - EU stocks: minimum €1.25 (tiered) or €3 (fixed) per order.
- **Alpaca:** $0 for mergers ("doesn't charge any fees for handling stock splits or mergers", Alpaca forum), but **$100 per voluntary corporate action**. On Alpaca, do not tender: hold to the back-end merger, which costs about 0–2 weeks.
- **UK:** 0.5% stamp duty on main-market shares (AIM is exempt). A £1–3 minimum commission kills positions under about £300.

## 5. Sizing, Kelly and ruin (results/sizing.txt)
Spread≥2% tender rule: 2 breaks in 54. Break probability (Jeffreys) is 4.5%, CI90 [1.1, 9.9]%. The typical win is 3.1%.
- **Break-even break probability is 10.6%.** The edge disappears inside the upper end of the CI.
- Kelly f* is 3.7 at p = 3.7% but only 0.30 at p = 10%. Full Kelly is therefore unjustified. Use 15–50% per deal, which stays within the user's 15% (pilot) and 50% (scaled) caps.

Monte Carlo of yearly excess dollars over cash (Poisson 3.3 deals a year, IBKR costs, 0.5% slippage):
| bankroll | 15% per deal | 50% per deal | P(losing year) |
|---|---|---|---|
| $130 | +$2.0 | +$7.5 | 9–12% |
| $1.3k | +$25 | +$85 | ~9% |
| $13k | +$260 | +$870 | ~8% |
| $100k | +$2.0k | +$6.6k | ~8% |

The 5th percentile of yearly outcomes is about −1.3% (15%) or −4% (50%) of the bankroll. At $130 you cannot diversify: one −25% break on a 50% position costs about 12% of the account.

Capacity: small qualifying names trade $0.1–5M a day. $5–50k per deal is feasible; above about $50k you become a large share of daily volume.

## 6. Live deals as of 16 Dec 2026 close
Tenders were checked by hand against the Offer to Purchase. Mergers are auto-parsed from the proxy and **not hand-verified**. Bid/ask was pre-market, so it is unusable.

| ticker | deal | cash | last | spread | ADV | note |
|---|---|---|---|---|---|---|
| ULBI | EnerSys tender, ~$267M | 16.00 | 15.57 | 2.76% | $2.0M | **matches the rule** (small, ≥2%, cash, merger agreement) |
| YTRA | Magna partial tender (max 20M shares) | 1.10 | 1.06 | 3.8% | $0.1M | excluded (partial, controlling holder) |
| DDI | DoubleU Games buyout of minority | 16.25/ADS | 16.17 | 0.5% | | |
| AYTU | Rosemont tender | 2.70 | 2.70 | 0% | | |
| VREX | merger | 18.90 | 18.35 | 3.0% | $22.6M | |
| PAYO | merger, mid-2027 | 7.40 | 7.22 | 2.5% | | |
| BRZE | merger | 47.50 | 46.56 | 2.0% | | |
| SAFT | merger | 105 | 103.99 | 1.0% | | |
| PRTH | merger | 8.05 | 7.95 | 1.3% | | |
| MG | merger | 20.35 | 20.29 | 0.3% | | |

Large deals with ≥4% spreads (PEN 14.8%, CZR 5.6%, SYNA 5.1%, PTC 4.3%) carry regulatory or stock-mix risk and need verification. The PEN figure may be a parse issue.

UK sample, Takeover Panel disclosure table:
| offeree | offer | price | spread | expected close | note |
|---|---|---|---|---|---|
| Titon (AIM, £14M) | 115p | 112.5p | 2.2% | Q1 2027 | ADV about £27k |
| First Tin (AIM, £89M) | 16.5p | 15.75p | 4.8% | Q1 2027 | |
| Gamma (main market) | 1,120p | 1,111p | 0.8% | | stamp duty makes it negative |
| Ramsdens | 675p | 631.5p | 6.9% | | unexplained; check |

UK history could not be priced for free, so there is no UK backtest.

## 7. Next step (exact)
1. Paper-log the rule from today (no capital): a negotiated cash-only US tender or merger with no CVR, no 13e-3 or partial, equity value <$300M (and a separate ≥$300M log), and spread to cash ≥2% at the close. Hold to cash-out. Log entry close, bid/ask and close date. The scan reuses s4_live.py and s9_live_quotes.py (EDGAR index plus Nasdaq/Yahoo quotes) and can run on the box daily. No server is needed.
2. Get a free Tiingo key (needs Philipp's OK to sign up with an email) and test daily entry (first day spread ≥2%) on 2015–2026 delisted targets to raise n beyond one snapshot per deal.
3. A live first tranche only once the account is ≥ about $10k on IBKR. At $130 the expected gain is a few dollars a year and below noise.
