# Decision memo: PM "Will Upbit delist WLFI by March 31, 2027?" NO (C9b, corrected)
Written 00:40 CET 8 Dec 2026. **Status: CLEARS the house flat-haircut gate, but the probability judgment is lower-confidence. NEED_REVIEW (no cluster). Nothing bought.**
- **Correction:** my 00:24 C9b log said "gate SKIP". That run passed `--my-p .11` (P(YES)) with `--side NO`, but the gate expects P(my side). Re-run with `--my-p .89`: the edge passes and the decision is NEED_REVIEW (cluster). The tail-mult variant isn't applicable, because the gate only allows it at p ≥ .90.

## Market
- slug `upbit-delists-wlfi-by-march-31-2027` (market 7491663), part of event `which-exchanges-will-delist-wlfi-by-march-31`. Volume $1.05k, liquidity $215.
- YES if Upbit (Korean platform) officially announces the end of WLFI spot trading, or removes all pairs (a suspension counts after 7 days), between creation and 31 Mar 2027.

## Blind fair (blind_wlfi.md, before books)
- WLFI fell 95% from its high (−52% on 28 Nov; now ~9.8 KRW). Justin Sun's delisting call; lawsuits; USD1 wick to .96.
- **Upbit has NOT designated WLFI 유의종목 (investment warning)**; only automatic market-alert flags have fired. No DAXA joint review has been reported.
- The Korean path is warning, then a 2–4 week review (often extended), then a delisting notice. Precedents: WEMIX (Oct–Nov 2022, ~4 weeks), LUNA (May 2022, days). A 16-week window allows the full path, but it needs a trigger: disclosure failure, a legal finding, or a supply/freeze issue.
- P(designation by ~Mar 1) ~.15 × P(delist | designated) ~.6, plus a small direct path, gives **P(YES) .11, so NO .89.**

## Price / liquidity (00:39 CET)
- NO asks: **.72 × 20**, .73 × 22, .76 × 20. YES bids .28 × 20. Fee 0.20c, so the effective cost is .722.
- Raw edge 16.8c. Flat-haircut robust (p .79): **6.8c** at .72–.73.
- The book is 30c wide. The any-major-exchange market has YES bid .16, below Upbit's .28, which is incoherent and suggests thin noise rather than an informed seller.

## Size
- **8 NO shares at ≤ .73 (~$5.8).** Max loss $5.8; EV ≈ +$1.3. Capital is locked until April, so the annualised return is modest.
- Cluster: `wlfi-trump-crypto`. Mildly correlated with crypto-crash exposure (the 1.5T NO memo).

## Invalidation / exit
- Upbit or Bithumb designates WLFI 유의종목, or DAXA announces a review: P(YES) jumps to ~.6; exit.
- A US enforcement action or indictment touching WLFI: re-price up.
- WLFI token freeze or blacklist events, or reserve/USD1 redemption failure: re-price.

## Venue / legality
- Polymarket via NL [redacted] only (pm_net exit 0, NL). Legal for an NL resident; no KYC evasion; counterparties are anonymous CLOB.
- **Judgment risk:** my edge over Korean-market traders is unproven. Recommend at most half size (4 shares) if the parent wants exposure.
