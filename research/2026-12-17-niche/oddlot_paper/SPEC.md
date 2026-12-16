# Odd-lot tender offer arbitrage — pre-registered paper spec v1 (frozen 17 Dec 2026)

Status: PAPER ONLY. No account exists; no orders. Any change to this file breaks SPEC.sha256 and voids the forward record.

## Universe (decided only from public filings available at decision time)
- New EDGAR form "SC TO-I" (issuer tender offer; also SC 13E3 combined filings), full text contains "odd lot"/"odd-lot".
- Issuer common stock listed on NYSE or Nasdaq on the decision date (not a fund, BDC, non-traded REIT, preferred or note offer; offer currency USD).
- Guaranteed price G = fixed offer price, or the LOW end of a modified Dutch auction range.

## Rule
- Decision time: the first regular-session close after the SC TO-I filing date (T0). Paper fill = T0 close x 1.005 (half-spread + slippage), 99 shares, plus $1 commission.
- Enter only if fill <= G. Tender all 99 shares "at the purchase price determined" (odd-lot priority box ticked).
- Payoff: final purchase price if the offer completes (odd lots are exempt from proration); if terminated or not confirmed, the close on the first trading day >= expiration + 3 business days.
- Holding: until payment. No hedge.

## Forward evidence and pass bar (all required before stage 1)
- >= 6 forward qualifying events (expected 1.5-4/yr from the 2019-26 sample, so this takes 2-4 years; that slowness is itself part of the verdict).
- Mean net return per event >= +2.0%, cluster (month) bootstrap CI90 lower bound > 0, at most 1 event below -10%.
- Operational gates (must be confirmed in writing before stage 1, independent of returns): (a) the broker lets an NL retail client elect a US voluntary tender with odd-lot priority (IBKR: free per its fee page); (b) how US withholding is applied to tender proceeds for a non-US holder (22 of 33 historical qualifying offers state 30% withholding on GROSS proceeds unless sale treatment is certified). If proceeds would be withheld without a practical certification route, the strategy fails regardless of returns.

## Sizing
- Stage 1: <= 5% of the account per the scale-up rule; a single event <= 15% of the account. Capacity is capped by the 99-share odd-lot limit per beneficial owner, so the allocation cannot scale beyond about 99 x price per event.

## In-sample reference (not evidence): research/2026-12-17-niche/REPORT.md section 3
