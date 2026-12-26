# Adversarial Pre-Flight & Empirical Feasibility Audit: SCOTUS & US Macro Sniping on `polyclaude-paper-nl`

**Date:** 2026-12-26 ~14:00 CET (13:00 UTC)
**Host probed:** `polyclaude-paper-nl` (Vultr AMS, `95.179.131.81`, $0 marginal cost — already deployed for `hl_negfund_paper` & `hl_unlock_paper`)
**Mode:** Read-only GETs only. **NO orders placed. NO LLM in trading loop. NO final-volume filter.**
**Scripts:** `audit_universe.py`, `audit_repricing_and_parsing.py` (compact outputs in `universe_summary.json`, `repricing_and_parsing.json`). Raw API caches kept in `/tmp/scotus_macro_preflight_cache` (not committed).

---

## Executive Verdicts

| Strategy | Verdict | Decisive Quantitative Kill Factor | Expected $/yr ($118 / $1,000, 15% cap) |
|---|---|---|---|
| **US Macro release sniping** (CPI / NFP / Unemployment / PCE / FOMC) | **KILL (pre-flight)** | **$0.00 left at +10 s** across **all 11 active H2 2026 releases**; persistent lockup/wire bots (`0x2f633efb`, `0x8cb3ed8b`, `0x731a2417`) take **71%–100%** (median **100%**) in 0–7 s. `bls.gov` returns `403 AkamaiGHost` to browser UAs; `bea.gov` sits behind `max-age=60` Varnish (514 ms). H2 2026 turned on `economics_fees` (`rate=0.01`). | **$0.00–$7.79/yr** (0–6.6%) at $118; **$0.00–$66.00/yr** at $1,000 vs **7.91%–10.72% HLP hurdle** ($9.33–$12.65 / $79.10–$107.20) + NL Ksa/Wok risk |
| **SCOTUS opinion sniping** (OT 2025–2026 merits, vote-split, timing) | **KILL (pre-flight)** | Prior Dec 15 "$4.4k/ruling, no dominant bot" was **`n = 2` look-ahead/blockbuster bias** (*Tariffs timing* + *Mail ballots*). On the **complete 2026 universe (`n = 9` ruling events, NO vol filter)**, median stale net is **$153.9** (**$27.0** across the 7 merits rulings); `top1_share` is **0.775–1.000 on 6/9 events** (including **0.990 in a 2 s window** on *Tariffs merits* $4.76M and `+22 s` on *Trans sports*). **Deterministic regex parsing FAILS without an LLM** (7/10 dispositions missed, 5/10 `in part` splits, *Watson v. RNC* polarity inversion, *Trump v. Slaughter* semantic gap, PDF ligature corruption). H2 2026 added `politics_fees` (1%) and `general_fees`/`tech_fees` (**5%**). | **+$5.31/yr gross (+4.5%), -$12.39/yr (-10.5%)** with just 1 misparse/8 at $118; **+$45.00 / -$105.00** at $1,000 vs **7.91%–10.72% HLP hurdle** + NL Ksa/Wok risk |

---

## 1. Critique of Prior Work (`research/2026-12-15-algo/sniping/REPORT.md`)

The 15 Dec report flagged SCOTUS as *"Marginal, worth a live test (70–110 s, $4.4k stale profit, 13 wallets, no dominant bot)"* and Macro as *"Marginal (0–5 s, CPI $1,118 / jobs $473 / PCE $311)"*. Checking the actual inputs revealed four material gaps:

1. **Tiny sample & selection bias on SCOTUS:** `events_headline.json` contained only **`n = 2`** events — *Trump's tariffs timing* ("rule by Feb 20?") and *Mail ballots* (*Watson v. RNC*). It omitted **7 other 2026 SCOTUS markets**, including *Tariffs merits* ($4.76M), *Tariffs vote split* ($402k), *Birthright EO* ($232k), *Trump v. Slaughter* ($36.6k), *Trans sports bans* ($4.7k), *Monsanto* ($3.0k), and *Drug users guns* ($1.8k).
2. **Pre-fee assumptions:** The Feb 2026 tariffs markets had `feesEnabled: false`. By H2 2026, Polymarket enabled **dynamic taker fees** (`rate * p * (1-p)`, `exponent=1`) across Macro (`economics_fees`, 1%) and SCOTUS (`politics_fees` 1%, `general_fees` 5% on *Monsanto*, `tech_fees` 5% on active *Apple v. Epic*).
3. **API migration:** `data-api.polymarket.com/trades` (v1) now returns **`HTTP 410 Gone`**; all live analysis must use `https://data-api.polymarket.com/v2/trades?condition=...`.
4. **No deterministic-parser audit:** The Dec 15 report assumed a regex parser could replace an LLM on SCOTUS rulings without testing a single real slip-opinion PDF against actual Polymarket resolution rules.

---

## 2. Live Network, Geo & Source-Endpoint Audit from `polyclaude-paper-nl`

Measured 2026-12-26 ~13:04 UTC from Vultr Amsterdam (`95.179.131.81`, warm medians across 3–5 fresh `Connection: close` requests):

| Endpoint | Status | Warm Median | Caching / Bot Behavior / Notes |
|---|---|---:|---|
| `polymarket.com/api/geoblock` | 200 | 151.7 ms | `{"blocked":true,"ip":"95.179.131.81","country":"NL","region":"NH"}` — same known frontend flag seen previously on NL [redacted] |
| `clob.polymarket.com/time` | 200 | **42.2 ms** | Cloudflare AMS (`DYNAMIC`) |
| `clob.polymarket.com/book` | 200 | **43.5 ms** | Cloudflare AMS (`DYNAMIC`, 5.4 KB) |
| `gamma-api.polymarket.com/events` | 200 | **13.2 ms** | CloudFront `AMS58-P1`, `cache-control: public, max-age=300` |
| `data-api.polymarket.com/v2/trades` | 200 | **39.3 ms** | Cloudflare AMS (`v1` returns **HTTP 410 Gone**) |
| `supremecourt.gov/opinions/slipopinion/26` | 200 | **34.4 ms** | Akamai (`x-akamai-transformed`), **`cache-control: private, max-age=5`** (3 s on `/25`) |
| `supremecourt.gov/rss/cases.xml` | **404** | 118.5 ms | **No RSS feed** |
| `supremecourt.gov/.../24-1287_4gcj.pdf` (756 KB) | 200 | **30.1 ms** | Akamai edge, `cache-control: max-age=93` (fast download once cached) |
| `bls.gov/news.release/cpi.nr0.htm` (Chrome UA) | **403** | 17.0 ms | **`AkamaiGHost` Access Denied** — fake browser UA is blocked |
| `bls.gov/news.release/cpi.nr0.htm` (identifying UA) | 200 | **18.8 ms** | Works with `PolyclaudeResearch/1.0` identifying UA (91.6 KB) |
| `bls.gov/feed/cpi.rss` (identifying UA) | 200 | **15.8 ms** | Atom feed; latest entry `updated: 2026-12-10T08:00:44-05:00` (pre-staged metadata!) |
| `api.bls.gov/publicAPI/v1/...` | 200 | 139.2 ms | `cache-control: max-age=0, no-cache, no-store` |
| `bea.gov/news/2026/personal-income-...` | 200 | **514.1 ms** | Varnish 6.0, `cache-control: max-age=60, public`, `x-cache: CONFIG_NOCACHE` |
| `federalreserve.gov/feeds/press_monetary.xml` | 200 | **27.0 ms** | Cloudflare AMS `cf-cache-status: HIT`; Dec 9 statement `Last-Modified: 19:00:03 GMT` |
| `federalreserve.gov/monetarypolicy/fomccalendars.htm` | 200 | 137.1 ms | Cloudflare AMS `HIT` |

**Key infrastructure finding:** Raw network RTT from Vultr AMS to CLOB (~43 ms) and US gov CDN edges (16–34 ms) is fast, **but** Akamai/Varnish/Cloudflare caching (`max-age=3–60 s`) on public HTML/RSS cannot beat accredited media lockup wires (Bloomberg, Reuters, Econoday, Dow Jones) released simultaneously at **08:30:00.000 ET / 14:00:00.000 ET**, nor does it eliminate `bls.gov` Akamai throttling risk during peak release-second polling.

---

## 3. Complete-Universe Market Audit (2025–2026, NO Final-Volume Filter)

### 3A. US Macro Universe (`macro_2526.json`, 125 events)

| Series | Active | Closed 2025–26 | Closed 2026 | 2026 Release Dates | 2026 Median Vol | 2026 Max Vol | H2 2026 Fee Schedule |
|---|---:|---:|---:|---:|---:|---:|---|
| CPI | 4 | 39 | 39 | 13 | $127,500 | $3,344,780 | `economics_fees` (`rate=0.01`, `exp=1`, taker-only) |
| Jobs / Unemp | 2 | 27 | 21 | 15 | $45,809 | $308,214 | `economics_fees` (`rate=0.01`, `exp=1`, taker-only) |
| PCE | 2 | 14 | 14 | 6 | $34,486 | $79,449 | `economics_fees` (`rate=0.01`) + 14 legacy `zero_fees` |
| FOMC | 7 | 30 | 21 | 11 | $1,108,933 | $659,499,549 | `economics_fees` (`rate=0.01`) + 7 legacy `zero_fees` |

Note: Active PCE books are thin (`Core PCE MoM Dec`: $6.6k vol, spread **11c**, `ask3c=$50`; `Core PCE YoY Dec`: $5.5k vol, `ask3c=$32`). Active CPI/Jobs books show `2–3c` spreads and `$109–$2,641` depth within 3c of best ask.

### 3B. H2 2026 Macro Repricing Speed & Bot Concentration (Data API v2, net of actual fees)

| Kind | Event | Vol | Fee | First Fill | Stale Net | Left @ +5 s | Left @ +10 s | Left @ +30 s | Top-1 Share |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CPI | `core-cpi-mom-october-2026` | $68.5k | 0% | +6 s | $1,118.2 | $1,118.2 | **$0.0** | **$0.0** | **100%** |
| CPI | `core-cpi-yoy-november-2026` | $63.5k | 0% | +3 s | $735.6 | $360.1 | **$0.0** | **$0.0** | **100%** |
| CPI | `november-inflation-us-annual` | $205.2k | 0% | +3 s | $64.9 | **$0.0** | **$0.0** | **$0.0** | **100%** |
| CPI | `core-cpi-mom-november-2026`\* | $36.2k | 1% | +3 s | (px 0.979) | — | **$0.0** | **$0.0** | — |
| Jobs | `how-many-jobs-added-in-october-2026` | $43.9k | 1% | +4 s | $112.4 | $84.3 | **$0.0** | **$0.0** | **76%** |
| Jobs | `october-unemployment-rate-2026` | $47.2k | 0% | +7 s | $113.0 | $113.0 | **$0.0** | **$0.0** | **100%** |
| Jobs | `how-many-jobs-added-in-november-2026` | $47.0k | 1% | +3 s | $88.1 | $51.1 | **$0.0** | **$0.0** | **100%** |
| Jobs | `november-unemployment-rate-2026` | $83.4k | 1% | +5 s | $184.1 | $184.1 | **$0.0** | **$0.0** | **87%** |
| PCE | `core-pce-mom-october-2026` | $39.3k | 0% | +7 s | $3.4 | $3.4 | **$0.0** | **$0.0** | — |
| FOMC | `fed-decision-in-september-762` | $208.0M | 1% | **+0 s** | $4,335.2 | $2,706.2 | **$0.0** | **$0.0** | **71%** |
| FOMC | `fed-decision-in-december`\* | $190.9M | 1% | +3 s | (px 0.989) | — | **$0.0** | **$0.0** | — |

*\*Already repriced past 0.979 / 0.989 by the very first post-release print at +3 s (below our <0.97 stale threshold). Remember Polymarket trade timestamps are block-mined ~2–3 s after matching, so `+3 s` print = matched **~0–1 s** post-release.*

**Persistent Macro bots:** The exact same wallets identified on 15 Dec (`0x2f633efb`, `0x8cb3ed8b`, `0x731a2417`) still sweep H2 2026 releases (`0x2f633efb` first print on Nov Core CPI MoM at +3 s, `0x8cb3ed8b` at +5 s, `0x731a2417` buying 5,000 sh on Dec FOMC at +3 s). **100% of stale liquidity is gone by +10 s on every release tested.**

### 3C. SCOTUS Universe (`scotus_2526.json`, 44 events, NO Final-Volume Filter)

- **Active events:** 18 total — **9 `merits_holding`** (median vol **$2.9k–$5.3k**, max $15.6k *home distilleries*), 6 `meta_personnel` (*Alito retirement* $5.2M), 2 `procedural_cert_stay` (*sports event contract cert* $1.16M), 1 `timing_by_date` (*AI copyright cert before 2027*, **$1,940** vol).
- **Live active merits spreads:** *Apple v. Epic* ($5.3k vol, **5% `tech_fees`**): `bb=0.70 / ba=0.89` (**19c spread**, `ask3c=$47.6`); *Home distilleries* ($15.6k vol): `0.33/0.35`, `ask3c=$107`; *WA trans law* ($5.3k vol): `0.59/0.63`, `ask3c=$606`.
- **Market fee schedules (all 105 markets in 44 events):** `politics_fees` (`rate=0.01`) = 71; `tech_fees` (**`rate=0.05`**) = 1; `general_fees` (**`rate=0.05`**) = 1; legacy `feesEnabled: false` = 32.

### 3D. Complete 2026 SCOTUS Repricing Audit (ALL 9 Real Ruling Events, Data API v2)

| Event | Decision Date | Type | Vol | Fee | First Fill | t50 / t90 | Stale Net | Wallets | Top-1 Share |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Tariffs "rule by date" | 2026-02-20 | timing | $831.0k | 0% | +82 s | 82 / 98 s | $4,785.8 | 6 | 0.585 |
| Mail ballots (*Watson v. RNC*) | 2026-06-29 | merits | $385.8k | 1% | +70 s | 82 / 106 s | $4,000.2 | 7 | **0.786** |
| Tariffs vote split | 2026-02-20 | vote_split | $401.8k | 0% | +100 s | 174 / 256 s | $1,309.8 | 21 | 0.495 |
| Tariffs merits (*V.O.S./Learning*) | 2026-02-20 | merits | $4.76M | 0% | +112 s | **112 / 114 s** | $1,010.6 | 5 | **0.990** |
| Birthright EO (*Trump v. Barbara*) | 2026-06-30 | merits | $231.6k | 1% | +86 s | 1159 / 1559 s | $153.9 | 10 | **0.775** |
| Drug users guns (*US v. Hemani*) | 2026-06-18 | merits | $1.8k | 1% | +98 s | 101 / 142 s | **$27.0** | 1 | **1.000** |
| *Trump v. Slaughter* | 2026-06-29 | merits | $36.6k | 1% | +968 s\* | — | **$16.4** | 3 | 0.530 |
| Trans sports (*WV v. B.P.J.*) | 2026-06-30 | merits | $4.7k | 1% | **+22 s** | 22 / 22 s | **$8.4** | 1 | **1.000** |
| *Monsanto v. Durnell* | 2026-06-25 | merits | $3.0k | **5%** | +77 s | 77 / 77 s | **$8.2** | 1 | **1.000** |

*\*Later opinion released in the multi-opinion 29 Jun batch (exact opinion upload second unknown).*
- **All 9 events:** median stale net = **$153.9** (mean $1,257.8).
- **7 merits rulings (excl. timing & vote-split):** median stale net = **$27.0**!
- **Bot presence:** `top1_share >= 0.775` on **6 of 9 events**. Wallet `0x9baebe30` swept *Tariffs*, *Trump v. Slaughter*, AND *WV v. B.P.J.* (+22 s).

---

## 4. SCOTUS Deterministic Parser Audit (NO LLM in Trading Loop)

Tested regex extraction (`pdftotext -f 1 -l 3`) on **10 real OT 2025 slip-opinion PDFs** from `supremecourt.gov/opinions/slipopinion/25`:

| Failure Mode | Empirical Rate / Example | Impact on Auto-Trading |
|---|---|---|
| **Missing disposition token** | **7/10** PDFs had empty regex match for `Affirmed/Reversed/Vacated/Dismissed` in pp. 1–3 (*Barbara*, *Slaughter*, *Monsanto*, *Hemani*, *Callais*, *Chiles*, *Bost*) | Parser fails to fire or requires brittle multi-page heuristics |
| **`in part` / judgment-only splits** | **5/10** PDFs (*WV v. B.P.J.*, *Barbara*, *Watson*, *Slaughter*, *Learning Resources*) include `concurring in part / dissenting in part` or judgment-only joins | Breaks vote-split counting markets (`How many justices...?`) |
| **Consolidated case split** | *Learning Resources* (`No. 24-1287`) was **vacated & dismissed** for lack of jurisdiction while *Trump v. V.O.S. Selections* (`No. 25-250`) was **affirmed** in the same PDF | Naive case-level parser misreads holding or vote count |
| **Polarity inversion (FATAL)** | *Watson v. RNC* contains **`reversed`** while Polymarket resolved **NO** (*"bars counting mail ballots"*) because the lower court had barred them | Naive parser buys **WRONG side** → **-100% stake loss** |
| **Semantic mismatch vs rule text** | *Trump v. Slaughter* asks *"overturn Humphrey's Executor?"*; `Held:` says *"FTC's for-cause removal provision is contrary to the separation of powers"* (neither word appears) | Requires legal comprehension (LLM) — violates 16 Dec hard pivot |
| **PDF ligature corruption** | `pdftotext` drops `fi`/`fl` ligatures: `defned`, `fve`, `justifed`, `offce` | Breaks exact keyword regex matching |

**Only safe regex subclass:** `"rule by <date>"` **timing** markets (detecting PDF title match on upload). Frequency in 2026: **`n = 1`** (*Tariffs by Feb 20*); active OT 2026: **`n = 1`** (*AI copyright cert*, $1,940 vol). Too rare to justify a daemon or legal exposure.

---

## 5. Capital-Floor, Hurdle & Legal-Risk Math (<$1k Bankroll)

Single-bet cap = 15% (**$17.70** at $118 bankroll; **$150.00** at $1,000). Live HLP hurdle = **7.91%–10.72% APR** (**$9.33–$12.65/yr** at $118; **$79.10–$107.20/yr** at $1,000).

| Scenario | $118 Bankroll ($17.70 cap) | $1,000 Bankroll ($150 cap) | vs HLP Hurdle |
|---|---:|---:|---|
| Macro @ +5–10 s (H2 2026 actual: $0 @ +10 s) | **$0.00/yr (0.0%)** | **$0.00/yr (0.0%)** | Fails |
| Macro realistic (5% fill, 20c net edge, 44/yr) | $7.79/yr (6.6%) | $66.00/yr (6.6%) | Fails |
| SCOTUS realistic (25% fill, 15c net edge, 8/yr) | $5.31/yr (4.5%) | $45.00/yr (4.5%) | Fails |
| SCOTUS w/ 1 misparse in 8 (-100% stake loss) | **-$12.39/yr (-10.5%)** | **-$105.00/yr (-10.5%)** | Catastrophic |

**Legal risk overlay:** Dutch **Ksa** order against Polymarket + **Wok art. 1(1)(c) / 36a** (participation risk flagged in `notes/quant_research.md`). Even on a zero-marginal-cost NL VPS, risking regulatory/legal exposure plus negative parser-error tail risk for **$0–$8/yr** gross at $118 (below passive HLP!) is an unequivocal **KILL**.

---

## 6. Adversarial Pre-Flight Verdict Summary

- **US Macro (CPI / NFP / Unemployment / PCE / FOMC): KILL.** Do NOT build a paper logger on `polyclaude-paper-nl`.
- **SCOTUS Opinions (OT 2026–2027 merits / vote-split / timing): KILL.** Do NOT build a paper logger on `polyclaude-paper-nl`.
- **Recommended use of `polyclaude-paper-nl`:** Keep it strictly dedicated to the two clean, non-LLM Hyperliquid paper loggers (`hl_unlock_paper`, `hl_negfund_paper`), which carry no Ksa/Wok Polymarket exposure, no lockup-terminal race, and no PDF-parsing ambiguity.
