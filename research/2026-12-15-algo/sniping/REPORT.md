# Event-driven sniping study (news + resolution-source), 2026-12-15

Scope: can a non-LLM, event-driven pipeline (source parser → deterministic rule → order) make money on Polymarket
at polyclaude's size (~$128 account, ~$21 idle pUSD, first tranche ≤5% ≈ $6.4, cap 15% ≈ $19 per trade)?
No live orders were placed. All numbers below come from scripts in this folder; raw API caches are in "cache/" (gitignored).

## Verdicts and headline numbers

| Sub-strategy | Verdict | Key number |
|---|---|---|
| Macro release sniping (CPI, jobs, PCE/GDP; BLS/BEA 08:30 ET) | **Marginal** (real but a winner-take-most latency race; capped by our capital) | Median stale profit per release: CPI $1,118, jobs $473, PCE/GDP $311. Almost all of it is matched within ~2–7 s real time. At real latency ≥5 s, about $14–25 per release is left |
| FOMC decision / dissent count (14:00 ET statement) | **Marginal-to-dead** | Median $292/release ($7.9k mean, driven by one July surprise). The decision is usually fully priced. The dissent count is the informative leg |
| ECB / BoE decisions | **Dead** | 0 informative markets in 7 meetings (fully priced beforehand) |
| SCOTUS rulings (opinion posted 10:00 ET) | **Marginal, worth a live test** | First informed fills came 70–110 s after 10:00 ET, with $4.4k stale profit per ruling, 13 wallets and no dominant bot. Rare (a handful per year, clustered in June) |
| Quake brackets (weekly "how many M6.5+"; USGS resolves) | **Marginal, the best fit for a cheap pipeline** | A killed bracket is repriced within 0–10 min of origin, i.e. before USGS usually publishes (~8–20 min). About $130 of stale profit per quake, mostly in the first 10 min; ~$20 per quake after ~15 min |
| Speech "mention" markets (Warsh pressers) | **Dead** | 96% of stale profit goes in the same ~2 s as the first informed trade, from one wallet. 19 words, $671 in total |
| Crypto "above X at time T" (Binance candle) | **Dead for sniping** | $0 of stale profit after the candle close in 36 events (priced continuously before close; that is a pricing problem for the quant study) |
| Netflix Top-10 (Tuesday 15:00 ET) | **Dead** | Only 3 of 119 weekly events still had information at release; daily third-party rankings leak it earlier |
| Weather daily highs (METAR) | **Dead** | $1 of stale profit at day end across 280 city-days. The intraday "dead bucket" scan in Nov (research/2026-11-13-weather-lock) was bot-saturated too |
| Near-certain harvesting (buy 0.90–0.995 after the deadline) | **Dead as a naive rule** | 3,543 trades, sampled from 155,719 closed markets (≥$5k volume, 15 Sep–13 Dec). Hit rate 92.6% vs 93.6% implied by price, mean −1.3% per trade. With a 6 h delay: 288 trades, hit 94.8% vs 94.8% implied, −0.1%. The high end of the price range is calibrated; there is no free lunch without a real settled-source check |

**$ per month at our size (honest upper bounds).**
- Macro sniping: about 3 releases a month. With $6–19 per trade at ~20–40% edge on the stale ask, that is **≤$5–20/month if we win fills**. Expect much less, because one or two wallets take 78–99% of each event. A London/Amsterdam VPS costs ~€5–10/month, so this is roughly break-even at $128.
- Quakes: ~4–5 M6.5+ quakes a month. With $6–19 into the killed bracket's NO at ~0.45–0.7, that is ~$3–10 per quake if we're first: **≲$10–40/month**. Magnitude-revision risk is real (a preliminary 6.5 can become 6.4).
- SCOTUS: a few dollars per ruling at our size. Only meaningful if capital grows.
- Everything here scales roughly linearly with capital up to the stale-liquidity cap: about $1k per CPI release at ≤2 s, and ~$100 per quake.

## Evidence

### Latency (out/latency.json, measured 15 Dec 20:20 CET)
| Path | Median (warm) |
|---|---|
| box → clob.polymarket.com (direct, US egress) | 56–105 ms |
| box → clob via the NL [redacted] SOCKS proxy | 120–206 ms (+90–150 ms) |
| box → polymarket.com geoblock [redacted] | 245 ms |
| box → bls.gov / federalreserve.gov / USGS feed | 17 / 25 / 7 ms |
| box → Binance / Hyperliquid | 158 / 180 ms |

The CLOB appears to be close to Amsterdam/London. The proxy cost is the box→[redacted], so a server in NL would see ~5–15 ms to the CLOB with no proxy at all. From the box, a realistic end-to-end time (poll → parse → sign → post [redacted]) is ~0.5–1.5 s *after the source is visible to us*. Whether bls.gov serves the release to us at exactly 08:30:00 is unknown and needs a live test.

### Block-timestamp calibration (blockts_calib.py)
The data-api trade timestamp is the Polygon block time, not the match time. Across 170 of our own fills, block_ts − CLOB match_time was 1–5 s, median 3 s. All "real latency" figures subtract 3 s.

### Macro reaction (react.py, race.py, release_econ.py; events_macro.json)
A one-second-resolution profile of profitable correct-direction taker fills after T0, in block seconds:
- CPI (17 event pages, 7 releases): first fill at block 3–12 s. 42% of the stale profit is matched by block 8 (≈5 s real), 81% by block 10, 99% by block 20. 71 wallets in total, but the top wallet takes a median 78% per event. One wallet (0x2f633efb…) won in 9 of 17 CPI pages.
- Jobs: 73% by block 7. Wallet 0x8cb3ed8b… was the top taker in 8 jobs pages and 7 PCE pages: a dedicated macro bot.
- FOMC: 58% by block 5 (≈2 s real). The July decision surprise alone was $32k.
- Median $ left per release by real latency L:

| kind | releases | median $/release | L=0 | L=2 s | L=3 s | L=5 s | L=10 s | L=30 s |
|---|---|---|---|---|---|---|---|---|
| CPI | 7 | 1,118 | 1,118 | 1,118 | 1,118 | 14 | 14 | 0 |
| jobs | 6 | 473 | 473 | 473 | 473 | 25 | 6 | 0 |
| PCE/GDP | 5 | 311 | 311 | 311 | 311 | 307 | 0 | 0 |
| FOMC | 5 | 292 | 292 | 206 | 89 | 89 | 89 | 0 |

So the window is about 0–5 s. Profit at L≤3 s is an upper bound, because the incumbents are still sweeping those same levels.
- Assumed T0 corrections: July CPI was 12 Aug and August CPI was 11 Sep (the gamma endDate was misleading). The May 2026 jobs move came at 12:49 UTC, not 12:30 (possibly a delayed release), and it is kept but flagged.

### SCOTUS (events_headline.json)
- Tariff ruling, 20 Feb 2026: the first correct fill was at +82 s and the t50 was ~100 s after 10:00 ET.
- Mail-ballots ruling, 29 Jun: first fill +70 s, t50 82 s.
- Together $8.8k of stale profit, all of it in the 60–300 s bucket. Spill-over markets did not move.
- Caveat: the exact posting second of each opinion is unknown. Later opinions on the same day post minutes after 10:00.

### Quakes (quake_kill.py → out/quake_kill.json)
Sample: 15 bracket kills, Sep–Nov 2026, where the k-th M6.5+ quake of the week kills bracket k−1 for sure.
- Stale profit by minutes after origin: 0–2 min $1,040, 2–5 $856, 5–10 $870, 10–15 $268, 15–30 $284, 30+ $13.
- So traders use faster seismic feeds than USGS. USGS first-publication times from ComCat products were unreliable (some negative), so the published-lag figure is only indicative.
- An earlier, flawed version (quake_lag.py) is kept only for transparency.

### Near-certain harvesting (harvest_backtest.py, harvest_summary.py → out/harvest_summary.json)
The rule: the first taker BUY printing at 0.90–0.995 at least 30 min (or 6 h) after endDate. We buy the same price. Net of fees.

| delay 30 min | n | hit | implied | mean ret/trade | median lock |
|---|---|---|---|---|---|
| all | 3,543 | 0.926 | 0.936 | −1.32% | 2.2 h |
| sports | 2,982 | 0.924 | 0.935 | −1.41% | 2.1 h |
| weather | 338 | 0.935 | 0.941 | −0.67% | 11 h |
| politics | 74 | 0.946 | 0.958 | −1.21% | 213 h |
| 0.98–0.995 band | 540 | 0.970 | 0.988 | −1.79% | 2.1 h |

- With a 6 h delay: 288 trades, mean −0.1%.
- Losses are mostly in-play sports (endDate = kickoff) and intraday weather, so "past endDate" ≠ "settled".
- The worst case is −100%. 16 of 540 trades in the 0.98–0.995 band lost.
- Only harvests verified against the actual source could beat this, and the day-end weather, post-release macro and post-close crypto tests all found that verified-settled prices are already ≥0.99.

### Other dead ends
- Crypto candle markets: events_crypto.json.
- Netflix: events_netflix.json, 119 events.
- Weather day-end: events_weather.json, 280 city-days.
- Mentions: mentions.py.
- ECB/BoE: in events_macro.json.

## Design (for the two marginal candidates worth paper-trading: quakes and macro; SCOTUS as a manual-trigger variant)

**Hosting:**
- The box suspends for 4–13 h, which rules it out for random-time events like quakes.
- Use a small always-on VPS in the Netherlands (Amsterdam; ~€5/month, ~5–15 ms to the CLOB). It needs the [redacted] without the [redacted] hop, which keeps the "NL only" rule literally true. Philipp must approve this (new infrastructure, the key placed on a remote host). Meanwhile [redacted] expires on 27 Dec.
- Alternative: keep the box with a wake hook, but then quakes are missed ~50% of the time.

**Process layout (one asyncio service, no LLM):**
1. Sources:
   - Quakes: EMSC websocket (seismicportal.eu) + GFZ FDSN + USGS realtime feed, polled every 5–20 s.
   - Macro: bls.gov news-release HTML and the BLS API, polled at 250 ms from T0−3 s to T0+30 s on scheduled days only, from a pre-loaded calendar. BEA works the same way for PCE/GDP. Fed: the federalreserve.gov press RSS plus the statement HTML at 14:00:00 ET.
2. Parsers:
   - Quakes: strict, per-source. They emit {mag, time, agency}.
   - Macro: regex on the release table for headline/core MoM/YoY, rounded exactly as the market rules say.
   - Each market carries a pre-registered mapping (number → winning bracket), written and unit-tested before the release.
3. Decision rules (deterministic):
   - Quakes: act only if ≥2 agencies report M ≥ threshold+0.3 (e.g. ≥6.8 for 6.5 markets) and the origin is inside the market window by ET date. Then buy NO on the killed bracket if ask ≤ 0.90 (edge ≥10c, which clears the 4c bar with margin).
   - Macro: on a parsed value, buy the winner YES or killed-bracket NO if ask ≤ 0.97 − fee. Never act on a partial parse.
4. Orders: FAK limit orders at the rule price through the existing "clob_v2.post_order" (keeps "require_nl()"). Pre-signed order templates and a warm HTTP/2 connection. Never cancel a FAK after submission.
5. Risk limits:
   - Per event ≤5% of the account at first (sizing rule), ≤15% hard cap. Daily loss cap of 10% of the sleeve.
   - At most one live position per event family. A pUSD buffer is reserved, so there is no cash-starved miss.
6. Kill switch: a file flag plus a Telegram "/halt" command. Auto-halt on any parse ambiguity, a geoblock fail, a 5xx storm, or a clock drift >200 ms (chrony).
7. Health checks: a heartbeat to a dead-man (healthchecks.io-style ping), a source-freshness monitor, daily dry-run replays of the last release HTML, and an alert if the service is down at T0−10 min on a scheduled day.
8. Logging: every source sighting, decision and order goes to JSONL. A weekly P&L and calibration report is generated without an LLM.

**Already running on the box (log-only):**
- "quake_paper.py" (pid at start: 294475; writes out/quake_paper.jsonl) logs EMSC/USGS sighting delays and bracket books at +0/1/3/10/30 min.
- "paper_scanner.py --loop 900" (pid 294446) logs post-deadline 0.90–0.995 asks with a Binance verifier.
- Both die on box suspend. Stop them with "pkill -f quake_paper.py; pkill -f paper_scanner.py".

## Open questions
1. Does bls.gov (or the BLS API) show the release to an outside poller at 08:30:00.0, or seconds later? Test this live at the next releases (Dec CPI / jobs, early Jan 2027) with a log-only poller. Without it, macro is likely unwinnable.
2. Quakes need live confirmation of EMSC/GFZ sighting delay versus the PM reprice. quake_paper.py does this, but only while the box is awake.
3. VPS approval and key custody (the key on a remote host is a new exposure). This is Philipp's call.
4. For SCOTUS: is the posting time of the first opinion machine-detectable on supremecourt.gov at 10:00:0x? Test on the next opinion day.
5. The repo's scripts/_data_api.py "get_trades(market=…)" sends "market=", which data-api v2 rejects with a 400. It should be "condition=". This was not fixed here (shared code).
