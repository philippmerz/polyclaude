# High-effort decisions — 2026-12-08 decide run
(01:00–01:10 CET research/blind fairs; box suspended ~01:00–13:50; resumed 22:28 CET. Confirmed no orders placed before resume: only open order = old Kimi HLE SELL 20@.25.)
pm_net: exit 0, NL ([redacted]) at 22:30 and immediately before each order.

## 4. NITROUS 160k+ YES — PLACED
- Fair (not blind; contamination disclosed in blind_nitrous.md): 01:05 = .72 on HDD 7 Dec projection 160–170k.
- 22:45 re-check: no first-week figure yet (HDD chart/midweek still week ending 3 Dec). New primary facts: HDD Activity ran ~3% below Luminate for OCTANE (HDD 156,899 vs Billboard 162k); HDD under-projected OCTANE at midweek (135k → 157k). Kalshi (Luminate, live API) >160K .84/.92, >165K .55/.60 ⇒ maps to HDD ≥160k ≈ .57. Revised fair YES **.60** (robust .50). Memo fair .80 (Kalshi-contaminated, ignores HDD/Luminate basis).
- Book 22:45: YES .38/.39 (64.5 @.39, next .67); ladder 140k+ .71/.97 (PM crowd leans low).
- Edge: eff. cost .3924 → +20.8c central, +10.8c robust → gate WOULD_BUY.
- **BUY YES 7 sh @ 0.39, $2.73, taker FAK, MATCHED. order 0xbbf0b3fcfd74af46161b6a81f756ff35f97a5c625058a3f321e61fc1b6141b58, tx 0x060fdc4e56c296e8377e7bae6bcf371a7b626b0cabee7146bc0c8b4850933b08.**
- Invalidation: HDD midweek/Top-20 NITROUS figure <155k → exit; resolves on HDD final (~11–12 Dec).

## 1. Warsh 9 Dec presser "AI" YES — SKIP
- Blind fair .83 (robust .78), blind_warsh_AI.md; memo fair .85. Warsh is chair (4 pressers Jun–Oct 2026, all with AI mentions: 5/4/1/2; Sep/Oct only via reporter questions).
- Book 22:35: YES .79/.80 (10 @.80, 35 @.83). Edge at .80 ≈ 3c minus fee → < 4c bar; maker .78 → central 5c but robust −0c → gate fails. Market moved from .73 (00:07) to .80 toward fair. No order.

## 2. Obama 11 Dec keynote — RESTING maker bids
- Blind fairs: Billionaire YES .42 (memo .55); "Let Me Be Clear" YES .09 → NO .91 (memo .92).
- Book 22:35: Billionaire YES .03/.64 (empty book; NO costs .97) — no taker edge either side. LMBC NO .45/.85 (144 @.85) → 6c gross, robust 1c → gate fails as taker.
- Placed GTC post-only: **NO LMBC 5 @ .80 ($4.00) order 0xbeaa9068…47bc (live)**; **YES Billionaire 5 @ .30 ($1.50) order 0xf08c1151…aa16 (live)**. Gate WOULD_REST on both (edge +11c/+12c at the rest price). Not filled at placement.

## 3. Lutnick 17 Dec "Trump 10+" NO — SKIP
- Fair NO .85 (YES .15) from my own Rev recount: Lutnick said Trump 5/5/1/4 times in four Senate hearings (decide/lut_count.py). Memo revised fair NO .75.
- Book 22:35: NO ask .87 (7.4), .89 (72) → negative edge. Market already moved from .35 to .87. YES side .80 ask → no. No order. Re-open: NO ask ≤ .78.

## 5. Crypto candidates (c-memos) — all SKIP
- **Total crypto mcap dip to 1.5T in 2026, NO** — blind fair NO .71 (blind_crypto_mcap_1p5T.md; CG total $1.751T, CMC intraday low $1.566T on 5 Dec ≈ CG 1.59T, DVOL 75). Book: NO ask .63 (51), next .898. Edge 7.8c after fee, robust (.61) negative → gate SKIP. Maker NO bids on a price-path market fill on dips (adverse) → not used. Re-open: NO ask ≤ .58 with CG total ≥ $1.75T.
- **Upbit delists WLFI by 31 Mar 2027, NO** — blind fair NO .86 (blind_wlfi_upbit.md). Book: NO ask .79 (6.1 sh) then .90. Edge 7c, robust −3c → SKIP. Kill/re-price on an Upbit 유의종목 designation or Dolomite liquidation (~$0.0063 vs spot $0.0073).
- **BTC 40k PM YES + HL HIP-4 NO pair** — pair cost now ≈ .9725 (lock 2.7c) vs 8.2c at memo time; HIP-4 order path unpatched; HL collateral ~$10 → SKIP (blind_btc40k_pair.md).
