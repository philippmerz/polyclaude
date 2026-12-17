# Micro-cap equity event signals (Form 4 insider buying, index changes, PEAD, 13D): report

*Run date: 17 Dec 2026 (Europe/Amsterdam). Research only: nothing committed, pushed or traded. No LLM anywhere in the signal or execution path.*

## Bottom line

| Sub-strategy | Verdict | Why (one line) |
|---|---|---|
| 1. Form 4 open-market purchases by CEO/CFO/President, micro-caps ($20–300M), hold 5 trading days | **PAPER-TEST (forward only)** | Gross calendar-time alpha vs IWM is **+71%/yr** and survives Holm. Net of 1% round-trip it is **+34%/yr, CI90 [+13, +55]** (Holm p 0.089, so it fails family-wise significance). It turns **negative at 2% round-trip**, and the measured micro-cap spread is already about 1.3%. Half of the events have no free price history. |
| 1b. Form 4 clusters (≥2 or ≥3 insiders in 30d) | **KILL** | Gross is significant (micro, 5d: +41–44%/yr), but net of 1% it is −2% to +9%/yr with every CI90 crossing 0. Holm p = 1.00. |
| 2. Russell 2000 / S&P 600 adds and deletes | **KILL (cannot be tested with free data, and crowded)** | Free LSEG lists exist only for 2025–2026, so n ≈ 2–3 reconstitution dates, which supports no inference. There is no free S&P 600 change archive. Dimensional puts total reconstitution price pressure at 5–30 bp/yr at index level. |
| 3. PEAD in micro/small caps (as-filed SUE, top decile) | **KILL** | No cell is significant even before costs (best: small, 5d, gross +15%/yr, Holm p 0.36). Net of 1% every cell is ≤ +1%/yr. This matches Martineau (2022, CFR), "Rest in peace PEAD". |
| 4. Schedule 13D first filings | **KILL** | Micro, 60d gross +19%/yr, CI90 lower bound +4%, Holm p 0.50. Small-caps are negative. 56% of events have no price data. |
| 4b. Spin-offs and buyback announcements | **Not tested** | Ran out of time. 10-12B filings number only about 360 in 15 years (EDGAR index), which is too thin for a micro-cap event study anyway. |

## 1. Hard gate: broker and data reality for an NL retail account

| | Alpaca (Alpaca Securities LLC, US) | IBKR Ireland |
|---|---|---|
| Accepts NL residents? | **Not confirmed.** The non-US guide says "195+ countries", but the countries page only says to email support [1][2]. Alpaca Europe (CNMV licence passported into NL, July 2026) is **B2B infrastructure for fintech partners, not a retail account** [3]. | Yes |
| Minimum deposit | $1 [2] | none |
| Commission | $0 (only the Elite router charges) [4] | Tiered $0.0035/sh, **min $0.35**/order; Fixed $0.005/sh, **min $1.00** [5] |
| Regulatory fees | SEC fee (sells, ≈ $20.6 per $1M) + FINRA TAF + CAT, passed through [6] | same + clearing $0.0002/sh |
| Funding | **1.5% FX conversion** on local-currency in/out (max $40); $35 outbound international wire [4] | EUR→USD FX ≈ 0.002% (min $2) |
| PDT rule | **Applies to non-US accounts too** [2]. A cash account avoids PDT but needs T+1 settled cash. A 5-day hold is fine. | Applies to margin < $25k; use a cash account |
| Fractional shares | Yes for exchange-listed stocks (>5,000 names) [7] | Yes |
| US ETF hedge (IWM/IWC) | No PRIIPs at a US broker, so allowed if the account exists | **Blocked (PRIIPs)** [8]. Hedge with UCITS ZPRR (SPDR Russell 2000 UCITS, TER 0.30%) [9] |
| Market data | Free = IEX-only live. SIP historical is free if older than 15 min [10]. **No historical delisted assets** (Alpaca staff, Dec 2025 [11]; a third party measured 1/66 dead small caps covered [12]) | Snapshot bundle $10/mo, waived at ≥ $30/mo commissions. Market-on-open orders don't need live data. |

**Commission drag at IBKR**, round trip (two orders) per position, with about 3 concurrent positions (the calendar-time average is 2.9):

| Account | $/position | Tiered (2×$0.35 min) | Fixed (2×$1.00 min) |
|---|---|---|---|
| $130 | ~$43 | **1.6%** | **4.6%** |
| $1.3k | ~$430 | 0.16% | 0.47% |
| $13k | ~$4.3k | ≈0.07–0.15% (per-share rate) | 0.12–0.25% |

At $130 the IBKR minimum alone takes about the whole net edge. Alpaca would be $0 commission, but the 1.5% FX fee each way is a one-off 3% hit on the bankroll, and NL acceptance is unconfirmed.

**Data reality:** no free source (Yahoo, Alpaca, Stooq) carries delisted US micro-caps. Stooq now serves a JavaScript bot wall. Survivorship therefore has to be **bounded, not removed** (section 3).

## 2. Data and method (survivorship-aware, point-in-time)

- **Event universe straight from SEC**, which includes companies that later died:
  - SEC insider-transaction data sets 2012Q1–2026Q3: 445,826 P-code purchase lines, 10,071 issuers.
  - EDGAR full-index 2012–2026: 34,368 SC 13D + 4,582 SCHEDULE 13D filings, plus 25/15 deregistration and M&A forms.
  - SEC Financial Statement Data Sets (EPS **as originally filed**, with the exact acceptance timestamp): 179,892 10-Q events.
  - Sample window 2013-01 → 2026-09.
- **Signals.** All fixed before looking at returns: 3 insider definitions, PEAD top decile, 13D first filing.
  - Cluster2/3: ≥2 or ≥3 distinct directors/officers (excluding pure 10% holders) with P purchases ≥ $1k filed within 30 days.
  - CEO/CFO: a CEO/CFO/President purchase ≥ $10k.
  - 90-day cooldown per issuer.
  - PEAD: SUE = seasonal EPS change ÷ sd of the last 8 changes. Both EPS values come from the **same original filing**, so restatements create no look-ahead. Top decile uses the **trailing 4-quarter** 90th percentile.
- **Entry timing.** Form 4 and 13D enter at the next trading day's open after the filing date. This is conservative: data-set acceptance times aren't available, so pre-open filings are also delayed. PEAD enters at the same-day open only if accepted before 09:25 ET, otherwise the next open. Day-0 return is open→close; then adjusted close-to-close.
- **Size.** Market cap = split-corrected raw price × as-of dei shares outstanding (XBRL frames, lagged 45 days). Buckets: micro $20–300M, small $300M–2B. Price ≥ $1, 20-day median $ volume ≥ $25k.
- **Prices.** yfinance raw OHLC plus split and dividend adjustments. Symbols are resolved point-in-time from ISSUERTRADINGSYMBOL in Form 3/4/5 filings, with the ±400 day nearest match.
- **Partial universe (disclosed).** The price download is alphabetical and was about 56% complete (~6.8k of ~12k primary symbols) when results were requested. Every number here uses only symbols whose download was attempted. That is an alphabetical subsample, which is unrelated to returns, so it is unbiased but noisier. The download keeps running in the background; re-run code/bt_paths.py then code/bt_analyze.py for the full universe.
- **Statistics.**
  - Calendar-time equal-weight portfolio of open positions; days with no position earn the T-bill rate (^IRX).
  - Alpha from an OLS of excess returns on IWM excess returns (this is the IWM-hedged return), with Newey-West t (10 lags).
  - **Month-block bootstrap CI90**: 1,000 reps at 0% and 1% cost, 400 at other costs.
  - **Holm and Bonferroni over 30 tests** (5 signals × 3 holds × 2 sizes) at 0% and at 1% round-trip.
  - Cost sensitivity at 0 / 50 / 100 / 200 bp round trip.
  - Empirical spread per event from Corwin-Schultz (2012) high-low estimates over the prior 20 days.

## 3. Coverage and delisting (measured)

| Family | Events (attempted subsample) | Priced on Yahoo | Missing that deregistered within 90d | …of which not an acquisition |
|---|---|---|---|---|
| Form 4 CEO/CFO | 9,739 | 58.9% | 2.2% | 1.5% |
| Form 4 cluster2 | 11,358 | 60.5% | 2.3% | 1.5% |
| Form 4 cluster3 | 6,007 | 59.6% | 2.0% | 1.3% |
| PEAD (all 10-Q) | 83,469 | 62.7% | 4.3% | 1.6% |
| 13D | 4,430 | 44.2% | 8.1% | 2.1% |

- **About 40% of events (about 50% in the micro bucket) have no free price history.** Almost none of these firms died *inside* the holding window, but they did die or delist later. These are exactly the names the backtest cannot see.
- Priced series that end inside the 60-day window: ≈0%. Yahoo keeps essentially only survivors.

**Delisting and missing-data bounds** for the best cell (CEO/CFO, micro, 5d, 1% cost):
- (a) Observed: +33.7%/yr [+12.9, +56.3].
- (b) Plus Shumway −30% on in-window non-acquisition delistings: unchanged (none occur among priced events).
- (c) The 1,484 missing micro events injected at the priced 25th-percentile CAR, and −30% if deregistered (non-acq) within the window: **−83%/yr**.
- (d) All missing at −30%: −756%/yr. This is a deliberately absurd floor.
- Exact break-even condition: priced events net about +0.9% per event at 1% cost, and missing events are about 50% of the bucket, so **the strategy is real only if the unseen half averaged better than about −0.9% abnormal over 5 days**. Free data cannot settle this, which is why the verdict is a forward paper test: a live forward log has no survivorship bias.

## 4. Calendar-time results (annualized alpha vs IWM, CI90 by month-block bootstrap)

**Micro-caps, alpha by round-trip cost:**

| Signal | Hold | n | 0 bp | 50 bp | 100 bp | 200 bp | CI90 @100bp | Holm p @0 / @100 |
|---|---|---|---|---|---|---|---|---|
| CEO/CFO buy | 5d | 1,497 | **+71.1%** | +52.4% | **+33.7%** | −3.7% | [+13.0, +55.4] | 0.000 / 0.089 |
| CEO/CFO buy | 20d | 1,497 | +25.7% | +18.8% | +12.0% | −1.6% | [+0.8, +24.1] | 0.004 / 1.00 |
| CEO/CFO buy | 60d | 1,497 | +9.0% | +6.8% | +4.6% | +0.2% | [−2.0, +11.4] | 0.38 / 1.00 |
| Cluster ≥2 | 5d | 1,996 | +40.8% | +19.5% | −1.8% | −44.3% | [−18.0, +13.7] | 0.000 / 1.00 |
| Cluster ≥2 | 60d | 1,996 | +12.1% | +9.9% | +7.7% | +3.3% | [+2.0, +13.5] | 0.013 / 0.53 |
| Cluster ≥3 | 5d | 1,131 | +44.1% | +26.4% | +8.7% | −26.6% | [−11.4, +28.3] | 0.002 / 1.00 |
| Cluster ≥3 | 60d | 1,131 | +12.0% | +9.8% | +7.6% | +3.2% | [+0.2, +14.3] | 0.061 / 1.00 |
| PEAD top10 | 5/20/60d | 885 | +8.6 / +1.2 / +5.7% | | −6.6 / −9.9 / +0.6% | | all cross 0 | ≥0.36 / 1.00 |
| 13D | 60d | 416 | +19.2% | +17.1% | +14.9% | +10.6% | [+0.1, +31.5] | 0.50 / 1.00 |

- **Small-caps ($300M–2B):** every 5-day cell is negative net of 1% (−22% to −28%/yr). The best is CEO/CFO 60d at +3.9%/yr, CI90 [−0.2, +8.5]. Nothing survives.
- Holm rejections: 6 of 30 at zero cost, all Form 4 micro-caps. **0 of 30 at 1% round-trip.**
- Long-only excess over cash, CEO/CFO micro 5d at 1%: +38.9%/yr. The fund is invested 74% of days with an average of 2.9 positions, so this is a concentrated, high-volatility book.

**Diagnostics for CEO/CFO micro 5d** (code/diag_ceocfo.py):
- Abnormal return by day: +85 / +56 / +41 / +13 / 0 bp. The effect is 2–3 sessions long, exactly as in arXiv 2602.06198 [13]. That paper also finds no significant calendar-time alpha once the first day is skipped.
- 43% of the 5-day CAR comes on the entry day (open→close).
- **Already missed before we can enter:** filing-day return +1.28% and overnight gap into our open +1.47%. The market prices most of the news before a next-open entry.
- Mean CAR +1.89%, median +0.80%, 5%-trimmed +1.46%, mean without the top 1% +1.27%.
- By period: 2013–19 +1.21%, 2020–22 +2.85%, 2023–26 +1.90%. Stable, not a single-regime artefact.
- **Costs:** Corwin-Schultz spread median 1.31%, p75 1.95%. Realistic round trip with open-auction slippage ≈ 1.3–2.0%, against a break-even of ≈ 1.9%. So the realistic net is about **0 to +0.6% per event**, before the survivorship haircut.

## 5. Capacity and scaling ($130 → $100k)

- Frequency: about 150–250 qualifying CEO/CFO micro-cap events per year at full universe, about 3 concurrent positions, about 50 round trips per position slot per year.
- Liquidity: 20-day median $ volume is $364k (p25 $129k). Keeping each trade at or below 5% of ADV gives about $18k per position (p25 names about $6k), so **about $30–50k of capital** before impact eats the edge. At $100k the per-trade participation in p25 names would be about 25% of ADV. Not viable.
- **$130:** not viable. IBKR minimums cost 1.6–4.6% per round trip; Alpaca acceptance is unknown and its FX fee is 3%. Fractional shares don't fix spread cost.
- **$1.3k–$30k:** mechanically feasible at IBKR tiered. Commission ≤ 0.16%, so the spread is the binding cost.

## 6. What would change the verdict

1. **Forward paper log (recommended, free).**
   - Pull new Form 4s from the EDGAR feed (acceptance timestamp included).
   - Apply the exact rule: CEO/CFO/President, P code, ≥ $10k, issuer cap $20–300M from dei shares × last close, price ≥ $1, ADV ≥ $25k, 90-day cooldown.
   - Record the next open and the exit at the 5th close; log quoted spreads.
   - Pre-register a pass criterion: ≥ 60 events, mean 5d abnormal net of the *recorded* spread > 0 with a one-sided bootstrap p < 0.05. That is roughly 3–5 months.
2. **Faster entry:** a real-time EDGAR feed allows entry within minutes of acceptance for intraday filings. That could recapture part of the +1.3% filing-day move, but it needs intraday data and monitoring.
3. A paid survivorship-free daily file (CRSP-like) would settle the missing-50% question historically.

## Sources
[1] https://alpaca.markets/support/countries-alpaca-is-available
[2] https://alpaca.markets/learn/live-trading-account-non-us
[3] https://alpaca.markets/blog/alpaca-completes-eea-passporting-to-29-countries-expanding-access-to-regulated-investment-services-across-europe/
[4] https://files.alpaca.markets/disclosures/library/BrokFeeSched.pdf
[5] https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php
[6] https://alpaca.markets/support/regulatory-fees
[7] https://alpaca.markets/support/fractional-shares
[8] https://www.interactivebrokers.com/support/faq/content/short-etfs-50656175
[9] https://www.justetf.com/en/etf-profile.html?isin=IE00BJ38QD84
[10] https://docs.alpaca.markets/us/docs/market-data-faq
[11] https://forum.alpaca.markets/t/delisted-tickers/18227
[12] https://alphadashpro.com/research/alpaca-survivorship-limitation/
[13] https://arxiv.org/abs/2602.06198
[14] https://www.dimensional.com/chmedia/490356/source/index-reconstitution-effect-within-small-caps.pdf ; https://www.lseg.com/en/ftse-russell/russell-reconstitution
[15] Martineau, "Rest in Peace Post-Earnings Announcement Drift", CFR, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3111607
SEC data: https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets ; https://www.sec.gov/files/dera/data/financial-statement-data-sets/ ; https://www.sec.gov/Archives/edgar/full-index/ ; https://data.sec.gov/api/xbrl/frames/

## Files
- code/: dl_sec.py, parse_f345.py, build_events_f4.py, parse_idx.py, build_events_pead2.py, build_events_13d_delist.py, symmap_all.py, events_all.py, dl_prices.py, bt_paths.py, bt_analyze.py, diag_ceocfo.py. The SEC User-Agent comes from env SEC_USER_AGENT, with a neutral fallback.
- results/calendar_time_results.csv (all 30 cells × 4 costs plus bound scenarios) and results/coverage.csv.
- data/: raw SEC downloads and parquet files, several GB. Do not commit.
