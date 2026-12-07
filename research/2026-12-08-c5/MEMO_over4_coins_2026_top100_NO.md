# Decision memo: PM "Over 4 coins launched in 2026 end the year in the top 100?" NO (C1i)
Executor overnight hunt, written ~00:30 CET 8 Dec 2026. **Status: BORDERLINE. Clears the raw 4c bar, FAILS the tail-robust bar. No entry at .94** unless the trigger below fires. Nothing bought.

## Market
- Event 139659 `how-many-coins-launched-in-2026-end-the-year-in-the-top-100`, market id 1091092, slug `over-4-coins-launched-in-2026-end-the-year-in-the-top-100`. Ends 2027-01-01 05:00 UTC (06:00 CET); observation is 31 Dec 23:59 ET.
- Rule: count coins launched in 2026 in CoinGecko's top 100 by mcap. "Stablecoins, LSTs, LP tokens, and synthetic representations of other assets will not qualify." It does NOT define "launched" or say whether tokenized funds count.
- The whole ladder is stale: >4 / >6 / >8 / >10 / >12 YES mids are .07 / .045 / .045 / .04 / .06. That's non-monotone at >12, there are no comments, volume is $27.7k, and liquidity is $776. It looks like an abandoned market-maker ladder, not informed pricing. That's the structural reason for the mispricing.

## Blind fair (written before the book; method in ../2026-12-08-c1/blind_log.md C1i)
- Evidence: cg_top129_first_dates.json is the CG top 130 on 7 Dec, with each coin's first price date in the 365d window used as a launch proxy (cg_launch_scan.py). scan_130_200.log covers ranks 131–200.
- 2026 launches currently in the top 100:
  - Non-stable: **Bitway BTW (#47, $1.58B, 3 Mar)** and **Pearl (#85, $586M, 22 Jun)**. **Strict count = 2.**
  - Also 2026, but excluded under a strict reading:
    - EURSAFO (#36, Spiko/Amundi tokenized MMF, a fund)
    - USDGO and OUSD (stablecoins)
  - LIT (30 Dec 2025), U (18 Dec 2025) and YLDS (10 Dec 2025) are 2025 launches.
- Near the line (#100 is ~$477M):
  - SAFO, a fund: #121, $267M
  - AERO (Oct 2026 token migration, not a launch): #125, $248M
  - MGLO, a fund: #128, $242M
  - SENT: #165, $162M
  - BP: #169, $151M
- YES needs ≥ 5:
  - Strict reading: 3 more qualifying entrants in 23 days. None is within 1.8×, and you'd need ~3 December TGEs at ≥ $480M mcap. P ≈ 0.2%.
  - Lenient reading (tokenized funds/migrations count; I put P(lenient) ≈ 15%): the count is 3 and needs 2 more of SAFO/MGLO/AERO/new TGEs to roughly double. P ≈ 8% given lenient.
  - **P(YES) ≈ 0.2% + 0.15×8% ≈ 1.4%, so fair NO ≈ .986.** The first blind number (.995) ignored the lenient-reading path; I revised it down when I re-read the rules at ~00:25 CET, before any re-pricing.

## Price / liquidity (CLOB, ~00:13 CET)
- NO asks: .94 × 100, .96 × 200, .98 × 510. YES bids: .06 × 100, .04 × 200.
- Fee ~0.06c/share, so the effective cost is ~.9406 for the first 100 shares.
- Raw edge = .986 − .9406 = **4.5c** (clears the raw 4c bar). With tail-mult 3 (the house gate): p_yes 4.2%, robust fair .958, so the **robust edge is 1.7c (FAILS)**. At the original .995 fair the gate said 4.4c robust; that's no longer my number.

## Size
- If taken: ≤5% of the ~$128 account is ≤ $6.4, which is ≤ 6 NO shares at .94 (~$5.64). Max loss is $5.64; EV ≈ +$0.27 at fair .986.
- PM free pUSD is only ~$9.7 (access map). The 100-share ask covers this many times over. The gate (`polyclaude_enter.py`, dry run) returned NEED_REVIEW because there's no correlation cluster. Cluster suggestion: `crypto-yearend-carry`.

## Entry trigger (re-open)
- A PM clarification or comment says tokenized funds/RWA don't count, OR EURSAFO is reclassified out of CG's coin rankings. Then fair is ~.997, robust ~.991, and the edge at .94 is ≥ 5c: GO with ≤ 6 shares.
- OR the NO ask drops to ≤ .915 with the facts unchanged.

## Invalidation / exit triggers
- Under a lenient count, 2026 launches in the CG top 100 reach 4: SAFO, MGLO or AERO crosses ~$480M, or a December TGE (MetaMask, Base, Polymarket token, Variational) lists at ≥ $500M mcap. Re-price.
- The resolver signals that it counts by date-added-to-CoinGecko (re-run the scan on that definition).
- The YES bid rises above .10 on volume (informed flow).

## Venue / legality
- Polymarket CLOB via the [redacted] [redacted] only (`scripts/pm_net.py` must exit 0 with country NL). NL resident, non-restricted market, own account, no KYC evasion, no sanctioned counterparty. Resolution via UMA.
