# C9b WLFI / USD1 major-exchange delisting: blind (~00:22 CET 8 Dec, before prices)
Facts:
- WLFI crashed −52% on 28 Nov (to ~$0.017), and Korean quotes now put it near 9.8 KRW.
- Justin Sun called for delistings; no major exchange has acted. CoinEx (Dec 2025) and HTX (Jun 2026) are minor/hostile venues, not on the list.
- Upbit has NOT designated WLFI an investment-warning (유의) token. Only automatic "caution" market alerts have fired. The Korean process (warning, review of ~2–4 weeks, then delisting) makes a Korean announcement before 31 Dec unlikely.
- Binance has political alignment and huge USD1 pairs; Coinbase/Kraken/OKX/Bybit rarely delist a top-200 token within weeks without a regulatory trigger.
BLIND:
- WLFI any-major delist by 31 Dec: P(YES) .04. By 31 Mar: .13.
- USD1 any-major delist by 31 Dec: .025. By 31 Mar: .08.
- Per exchange by 31 Mar: Upbit .07, Bithumb .07, Binance .02, Coinbase .03, OKX .03, Kraken .03, Bybit .03.
Books (~00:24 CET), with edge vs blind fair:
| Market | NO ask | Fair NO | Edge |
|---|---|---|---|
| any-major WLFI by 31 Dec | .95 | .96 | 1c |
| any-major WLFI by 31 Mar | .84 ×14 | .87 | 3c |
| USD1 by 31 Dec | .982 | .975 | none |
| USD1 by 31 Mar | .89 | .92 | 3c |
| Kraken by Mar | .90 | .97 | 7c, but tail×3 robust .91, so ~1c |
| **Upbit by Mar** | **.72 ×20** | .89 (p .11) | **17c raw** |
- Upbit by Mar: tail×3 gives p .33, so robust NO .67, below the ask. The dry-run gate (`polyclaude_enter.py --my-p .11 --side NO --tail-mult 3`) returned **SKIP**, Kelly $0.
- The books are 30c wide and incoherent: Upbit YES bid .28 vs any-major YES bid .16. That's thin noise, not information.
- Verdict: **KILL at house robustness.** The raw gap is real but rests on a single judgment (P(Upbit warning designation, then delisting within 16 weeks)) where my edge over Korean traders is unproven.
- WATCH triggers:
  - Upbit/Bithumb designates WLFI 유의종목 (investment warning): YES fair jumps to ~.6, so don't be short NO.
  - Upbit NO ask ≤ .65 with no designation: re-run the gate with p .10.

**CORRECTION 00:40 CET:** the gate run above passed P(YES) as `--my-p` with `--side NO`. The correct run (`--my-p .89`) passes the flat 10c haircut (robust 6.8c) and returns NEED_REVIEW (cluster). Upgraded to a lower-confidence CANDIDATE. Memo: MEMO_upbit_wlfi_delist_NO.md.
