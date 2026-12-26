# Polyclaude Quant Research Iteration — 26 Dec 2026

**Timestamp:** Saturday, 26 Dec 2026, ~09:15 CET (08:15 UTC)
**Repo:** `philippmerz/polyclaude`
**Constraints honored:** Zero discretionary trades; zero LLM in trading loop; zero edits to frozen paper-logger spec files (SHA256s verified intact); zero secrets, [redacted] account numbers, or [redacted] configs printed or committed.

---

## Executive Summary & Philipp's 25 Dec Decisions Recorded

1. **`hl_negfund_paper` — KEEP + Plan Always-On ~$8/mo NL VPS.** Concrete plan drafted in [`VPS_PLAN.md`](./VPS_PLAN.md) pending Philipp's spend approval.
2. **`Lighter LLP (1.0x LIT-hedged)` — OFFICIALLY KILLED.** Per Philipp's 25 Dec 23:17 CET decision ("Doesn't look worth the risk, but you know more details so I'll leave it up to you") and the 25 Dec evening critique: only `+230–353 bps` over HLP 2026 YTD `10.72%` (`MaxDD -0.51%`) in exchange for `CORE3=C` risk, a `$10.4–15.5M` API-key drain 5 weeks ago (Nov 16), an opaque 206-position book carrying a `-17.9%` 5x short `OPENAI` pre-IPO bet, and LIT's 3-day unstake lock preventing delta rebalancing at `$120`. No shadow paper-track will be started.
3. **THREE MAJOR AUDIT CATCHES in Workstream 1:**
   - **DeFiLlama `/emissions/layerzero` upstream corruption (`ZRO` diffs):** Both 25 Dec diffs (`ZRO:2027-01-19` and `ZRO:2027-02-18` removed, plus `ZRO:2027-03-21` outside the 60d diff window) are **NOT** genuine unlock cancellations. Between Dec 24 and Dec 25, DeFiLlama's `layerzero` endpoint switched from LayerZero (`pId: 4867`, `coingecko:layerzero`) to **Stargate Finance (`pId: 1571`, `STG` ERC-20 `0xaf5191b0de278c7286d6c7cc6ab6bb8a73ba2cd6`, `nonIncentiveAmount: -91.28M` from STG burns)**. Real `ZRO` monthly unlocks continue (~23.6M–25.7M ZRO on Jan 20, Feb 20, Mar 20, 2027).
   - **`STABLE:2027-01-07` (`primary_5pct`, 7.95%, scheduled enter `2026-12-31`) is a STALE schedule + severely illiquid perp:** Per Stable Whitepaper v2.0 (published Aug 14, 2026; effective **Oct 5, 2026**), a **Universal Lock** placed **82B / 100B STABLE** under a unified release starting **Dec 8, 2027** (4.1B linear over 180d, NOT a cliff — and deferred if 30d VWAP < `$0.025`; live mark is `$0.01272`). DeFiLlama (`/emissions/stable`) and Tokenomics.com still serve the stale pre-v2.0 schedule. Moreover, Hyperliquid `STABLE` has only **`$20,994` 24h volume**, **`20.45 bps` spread**, **`$0` depth within 10 bps**, and **`3x` max leverage**.
   - **`hl_unlock_paper.py` RAM leak / RSS bloat (`665 MB` current, `1.83 GB` peak `VmHWM`):** `refresh_defillama_schedules()` loads all 370 full DeFiLlama JSON files (`837 MB` on disk) into one simultaneous in-memory Python dict (`all_dl`) with 10 worker threads. Streaming one slug at a time would drop peak RSS from `~1.83 GB` to `<80 MB`. **Not modified** here — flagged as a non-spec implementation bug for approval and factored into VPS sizing.
4. **URGENT — [redacted] expires TOMORROW:** Live [redacted] API check confirms expiry **`2026-12-27T09:22:27+00:00` (Sunday, 27 Dec 2026, 10:22:27 CET)** — ~25 hours from now, NOT yet topped up.

---

## Workstream 1 — Adversarial Audit of `hl_unlock_paper`

### 1.1 The 2 DeFiLlama Schedule Diffs (25 Dec Refresh, `2026-12-25T16:34:11Z`)

Refresh took `11,903.18s` (~3.3h) due to an intervening box suspend (normal refresh is ~40s). Diffs logged in `research/2026-12-22-sub1k-crypto/paper_logs/unlock_snapshots.jsonl` (snapshot 3 vs snapshot 2; `audit_start..audit_end` = 60d window):

| Event Key | Kind | Old Slug / Tokens | Old `pct_unlocked` | Root Cause |
| --- | --- | --- | --- | --- |
| `ZRO:2027-01-19` | `removed` | `layerzero` / `23,625,000 ZRO` | `3.2575%` | **Upstream DeFiLlama protocol-ID collision** |
| `ZRO:2027-02-18` | `removed` | `layerzero` / `23,625,000 ZRO` | `3.1547%` | **Upstream DeFiLlama protocol-ID collision** |
| *(`ZRO:2027-03-21`, outside 60d diff count)* | *removed* | `layerzero` / `23,625,000 ZRO` | `3.0583%` | *Same upstream collision* |

**Side-by-side proof (`dl_raw/layerzero.json` Dec 22 vs `dl_cache/layerzero.json` Dec 25):**

| Field | Dec 22 (`dl_raw/layerzero.json`) | Dec 25 (`dl_cache/layerzero.json`) |
| --- | --- | --- |
| `pId` / `defillamaIds` | `4867` (LayerZero) | `1571` (**Stargate Finance**) |
| `metadata.token` | `coingecko:layerzero` | `ethereum:0xaf5191b0de278c7286d6c7cc6ab6bb8a73ba2cd6` (**STG token**) |
| `metadata.notes` | 13.3% Community TBD; 50M buyback; FTX clawback | *"Burns are STG sent to the burn address on Ethereum, mostly STG swapped for ZRO..."* |
| `supplyMetrics.maxSupply` | `1,000,000,000` (`adjustedSupply: 867M`) | `39,672,062` (`nonIncentiveAmount: -91,275,136`!) |
| `documentedData.data` sections | Community, Foundation, Core Contributors, Strategic Partners | STG/USDC Curve Pool, Bonding Curve, STG DEX Liquidity, Burns, LP Rewards |
| `meta.events` count / future >=2027-01-01 | `50` total / `12` future monthly cliffs (`10.625M + 13.0M = 23.625M ZRO`) | `1,748` total / `0` future events |

- **Cross-check across all cached files:** Comparing Dec 22 `dl_raw/` against Dec 25 `dl_cache/`, `layerzero.json` is the **ONLY** slug whose `pId` or `metadata.token` changed. DeFiLlama's `emissionsProtocolsList` (370 slugs) still lists only `layerzero` (no separate `stargate`/`zro`/`stg` slug).
- **Public tokenomics cross-check:** Blockworks Intel (`app.blockworks.com/projects/layerzero-labs/token-unlocks`) and TradingView/CoinMarketCal confirm LayerZero's monthly cliff unlocks continue unchanged (**Jan 20, Feb 20, Mar 20, 2027** — Blockworks lists `25.71M ZRO` incl. 1.67M Tokens Repurchased; CoinMarketCal cites `>=23.28M ZRO`).
- **Downstream side effect:** Because `hl_unlock_paper.py` exports `unlock_active_windows.json` to `hl_negfund_paper.py`, `ZRO` will **NOT** be flagged as an unlock-conflict coin during its Jan 2027 window while DeFiLlama remains corrupted.

*(Note: `EIGEN:2026-12-31`, `2027-01-30`, `2027-03-02` also showed tiny daily drift in `pre_unlocked` — e.g. `977,891,861 → 977,904,859`, `pct_unlocked` `3.7653% → 3.7652%` — from ongoing incentive emissions. This is below the `0.10 pp` diff threshold and is NOT counted in `n_diffs`.)*

### 1.2 Dec 31 Transition & Upcoming Primary-Tier Audit

#### (a) `EIGEN:2026-12-31` (`secondary_3pct`, OPEN — exit scheduled `2026-12-31T23:50:00Z`)

| Field | Value |
| --- | --- |
| Entry timestamp / mode | `2026-12-24T07:56:58Z` (`same_day_delayed`, `+28,618.5s` / 7.95h late from box sleep) |
| Entry fills (`$100/leg`) | Short `EIGEN` at `0.0739` (mid `0.07395`, spr `13.52 bps`); Long `BTC` at `47,821.0` (mid `47,820.5`, spr `0.21 bps`) |
| Live HL marks (~08:15Z) | `EIGEN` bid `0.0697` / ask `0.0698` (mid `0.06975`, spr `14.34 bps`); `BTC` bid `49,190` / ask `49,191` (mid `49,190.5`) |
| Gross hedged MTM | **`+8.54%` mid** / **`+8.41%` taker** (Short EIGEN `+5.55%` + Long BTC `+2.86%` = `+$8.41` on `$100/leg`) |
| Cumulative funding (49h, 16 ticks) | **`-0.0579%`** (`-$0.0579` on `$100/leg`: `coin_fund_rate -0.00595%`, `btc_fund_rate -0.05195%`) |
| Est. round-trip taker fees (4 × 4.5 bps) | `-$0.1800` on `$100/leg` |
| **Net MTM (taker, incl. funding & fees)** | **`+$8.17`** (on `$100/leg`; ~`+$4.09` on `$50/leg` pilot) |
| **Current live funding risk** | `EIGEN` 1h funding = **`-0.007336%` (`-64.26%` annualized!)** — shorts currently PAY ~`0.18%/day` if this persists into Dec 31 |
| Exact exit logic (`hl_unlock_paper.py:666-735`) | Shadow T-1d exit snapshot logged at **`2026-12-30T23:50:00Z`**; actual `scheduled_t0_exit` closes at **`2026-12-31T23:50:00Z`**, force-accruing remaining funding and closing at L2 VWAP (buy `EIGEN` / sell `BTC`) |

#### (b) `STABLE:2027-01-07` (`primary_5pct`, `7.95%`, enter `2026-12-31`) — **RED FLAG (Stale Schedule + Illiquid Perp)**

- **Fundamental tokenomics check:** Stable (`coingecko:stable-2`, max supply `100B`) published **Whitepaper v2.0 on Aug 14, 2026**, introducing a **Universal Lock effective Oct 5, 2026** that places **82B STABLE** into one unified pool (18B circulation baseline: 10B Genesis + 8B Foundation day-one; excess Foundation tokens relocked).
  - **First release moved to Dec 8, 2027** (`4.1B STABLE`, **linear over 180 days**, NOT a cliff).
  - **Price deferral rule:** If 30d VWAP < `$0.025` before a floor begins, it defers by 3 months (up to 9 months max). Current mark is **`$0.01272`** (~49% below threshold).
  - **Conclusion:** DeFiLlama (`/emissions/stable`) and Tokenomics.com are still serving the **stale pre-v2.0 schedule** (`2,277,777,778` monthly cliff = `888.9M` Ecosystem + `694.4M` Team + `694.4M` Investors & Advisors). **There is NO real cliff unlock on Jan 7, 2027.**
  - *(Note: Entering `STABLE:2027-01-07` on Dec 31 would log a phantom short against a non-existent unlock — and `hl_unlock_paper.py` has NO exclusion for stale schedules except `BAD_SLUGS`. Not altered silently; flagged to Philipp!)*
- **Live Hyperliquid liquidity & market specs (26 Dec ~08:15Z):** See table below — severely illiquid (`$20.99k` 24h vol, `20.45 bps` spread, `$0` depth within 10 bps, `3x` max lev).

#### (c) `ONDO:2027-01-17` (`primary_5pct`, `35.12%`, enter `2027-01-10`) — **REAL CLIFF, Liquid Perp, Funding Watch**

- **Fundamental tokenomics check:** Genuine third annual cliff unlock. **Minor source discrepancy:** DeFiLlama / Tokenomics.com / VYLOS report **Jan 17, 2027: `1.71B ONDO`** (`17.1%` of 10B max, `35.12%` of 4.87B unlocked — `792.1M` Ecosystem Growth + `660.0M` Protocol Development + `258.0M` Private Sales), whereas Ondo DAO Jan 2024 governance docs (per Coindaro) list **Jan 18, 2027: `~1.94B ONDO`** (`19.4%` max). Either way, it is a genuine massive insider/ecosystem cliff.
- **Funding risk:** Live `ONDO` 1h funding is **`-0.007205%` (`-63.12%` annualized — shorts PAY longs!)**. At that rate, a 7-day short pays `~1.21%` in funding before price movement. Monitor approaching `2027-01-10`.

#### Live Hyperliquid Liquidity & Specs Comparison (26 Dec 2026 ~08:15Z)

| Metric | `EIGEN` | `STABLE` | `ONDO` | `ZRO` | `BTC` |
| --- | --- | --- | --- | --- | --- |
| `szDecimals` / `maxLev` | `2` / `5x` | `0` / `3x` | `0` / `10x` | `1` / `5x` | `5` / `40x` |
| Mark Price | `$0.0698` | `$0.01272` | `$0.15518` | `$0.62102` | `$49,195.4` |
| 24h Volume | `$392,813` | **`$20,994`** | `$2,675,159` | `$1,241,780` | `$2.90B` |
| Open Interest | `$2.05M` | `$447,688` | `$10.47M` | `$16.01M` | `$2.42B` |
| Bid–Ask Spread | `14.34 bps` | **`20.45 bps`** | `0.64 bps` | `3.22 bps` | `0.20 bps` |
| Bid Depth (10 / 25 bps) | `$6.2k / $15.8k` | **`$0 / $1.2k`** | `$10.6k / $51.0k` | `$12.0k / $17.1k` | `$3.40M / $3.40M` |
| Ask Depth (10 / 25 bps) | `$2.1k / $18.0k` | **`$0 / $1.6k`** | `$32.5k / $51.3k` | `$6.1k / $20.9k` | `$4.38M / $4.38M` |
| Fill Slip `$100` (sell / buy) | `7.17 / 7.17 bps` | **`13.01 / 10.22 bps`** | `1.97 / 0.32 bps` | `3.06 / 1.61 bps` | `0.10 / 0.10 bps` |
| Fill Slip `$500` (sell / buy) | `7.17 / 7.17 bps` | **`18.12 / 11.62 bps`** | `2.40 / 0.33 bps` | `4.24 / 1.64 bps` | `0.10 / 0.10 bps` |
| 1h Funding (Ann.) | **`-0.007336% (-64.3%)`** | `+0.001250% (+11.0%)` | **`-0.007205% (-63.1%)`** | `+0.001250% (+11.0%)` | `+0.001250% (+11.0%)` |
| Premium | `-14.31 bps` | `+0.00 bps` | `-12.10 bps` | `+0.00 bps` | `-3.47 bps` |

*(Note: `STABLE` has no `onlyIsolated` restriction; `$100` round-trip taker cost = `~23.2 bps` slip + `9.0 bps` fee = `~32.2 bps` vs `~10.9 bps` for `ONDO`.)*

### 1.3 Why `hl_unlock_paper.py` Uses ~665 MB RSS (Non-Spec Bug)

`/proc/143723/status`: **`VmRSS: 665,704 kB` (~650 MiB), `VmHWM` (peak): `1,834,588 kB` (~1.75 GiB)**, 1 thread.

**Exact cause** (`scripts/hl_unlock_paper.py:290-330`):
```python
all_dl: Dict[str, Dict[str, Any]] = {}
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(_fetch_dl_slug_cached, s, REFRESH_TTL_SEC) for s in slugs]
    for fut in as_completed(futs):
        slug, data = fut.result()
        if data is not None:
            all_dl[slug] = data
```
`dl_cache/` holds **370 raw JSON files totaling `837 MB`** (largest: `core-bridge.json` 29 MB, `filecoin.json` 20 MB, `helium-network.json` 13 MB, `salty.io.json` 11 MB, `celo.json` 11 MB). Keeping every unpacked JSON dict simultaneously in `all_dl` blows Python memory to **`1.83 GB` peak**, and CPython pymalloc arena fragmentation leaves **`665 MB` resident** indefinitely.

- **Clean fix (NOT applied yet — awaits approval to touch logger code):** Process each slug inside the worker/loop, match against `hl_univ`, extract only the compact `List[Dict]` of upcoming cliff events + metadata needed for diffing, and drop the raw dict immediately (plus call `gc.collect()` after refresh). Expected peak RSS: **`<80 MB`** (95%+ reduction).

---

## Workstream 2 — Always-On ~$8/mo NL VPS Deployment Plan

Full plan written to [`VPS_PLAN.md`](./VPS_PLAN.md). Summary:

- **Top NL-IP Pick:** **Vultr `vc2-1c-1gb` (Amsterdam `ams`)** — 1 vCPU, 1 GB RAM (+ 2 GB swapfile), 25 GB SSD, 1 TB transfer. **`$5.00/mo` excl. VAT (`€4.68`) → `€5.66/mo` / `$6.05/mo` incl. 21% NL VAT** (ECB Dec 26: `1 EUR = 1.0691 USD`). Hourly billing, cancel anytime. *(Requires fixing `hl_unlock_paper.py` RSS leak before putting it on 1 GB RAM; `hl_negfund_paper` alone peaks at only `40 MB`!)*
- **NL-IP Runner-Up:** **DigitalOcean `s-1vcpu-1gb` (`AMS3`)** — 1 vCPU, 1 GB RAM, 25 GB SSD, 1 TB. **`$6.00/mo` excl. VAT (`€5.61`) → `€6.79/mo` / `$7.26/mo` incl. 21% NL VAT**.
- **EU Non-NL Runner-Up (4 GB RAM safety margin):** **Hetzner `CX23` (Finland `hel1` recommended over Germany `DE`)** — 2 vCPU, 4 GB RAM, 40 GB NVMe, 20 TB, IPv4 incl. **`€5.99/mo` excl. VAT → `€7.25/mo` / `$7.75/mo` incl. 21% NL VAT**. *(Note: Polymarket geoblock docs list `DE` as Close-Only on Frontend **and API**, `NL` as Close-Only on Frontend only, and `FI` as unrestricted. Hyperliquid blocks neither DE, NL, nor FI.)*
- **Ruled out:** Scaleway `DEV1-S` (`€6.55/mo` excl. VAT **plus** separately billed Flexible IPv4!), TransIP `BladeVPS XS` (hiked Nov 12, 2026 to `€9.99/mo` excl. VAT = `€12.09` incl. VAT), OVHcloud `VPS-1 2027` (out of stock Dec 26 on `ovhwatch.eu`, non-NL).
- **Budget & Stop-Rule:** **`$12–$24` total** for a **60–90 day validation run** (at observed `3.30` closed trades/day on `primary_capped_filtered`, **30+ strict `live->live` trades expected in ~10–30 days**; 60–90 days covers multiple regimes). Hard stop if net expectancy <= 0 or < HLP + 300 bps after 30+ `live->live` closed trades; hard Day-90 sunset (**26 Mar 2027**) so it never becomes a zombie bill.

---

## Workstream 3 — Live Stats & [redacted] Expiry (26 Dec ~08:15Z / 09:15 CET)

### [redacted] Expiry Check
- **LIVE API RESULT:** **`2026-12-27T09:22:27+00:00` (Sunday, 27 Dec 2026, 10:22:27 CET)**.
- **Status:** **NOT topped up yet — expires in ~25 hours!** Without renewal, Polymarket access via [redacted] [redacted] (`[redacted]` / `[redacted].py`) breaks tomorrow morning at 10:22 CET.

### Frozen Spec Integrity Check
- `notes/hl_paper_spec.json`: `3772fe8a0759c695fc8a715642cfc47ff1aaa9aecb5b5b7b38ac056144cbbf7c` (**INTACT**)
- `paper_strangle` `SPEC.md` & `SPEC_v2_pathmodel.md`: **OK** (spec `92980103b2ee`)
- `oddlot_paper` `SPEC.md`: **OK**

### Paper-Logger Stats

| Logger | PID / RSS (Peak) | Status / Key Metrics |
| --- | --- | --- |
| **`hl_unlock_paper`** | 143723 / `665.7 MB` (`1.83 GB`) | `primary_5pct`: `$1,000.00` (0 open, 0 closed); `secondary_3pct`: `$1,000.00` (1 open `EIGEN:2026-12-31`, net MTM `+$8.17`, 16 funding ticks, cum net fund `-0.0579%`, 0 closed); 97 matched coins, 21 upcoming `>=3%` (6 `>=5%`), **2 diffs** (`ZRO` DL corruption); last DL refresh `2026-12-25T16:34:11Z`, hb `08:05:52Z`. |
| **`hl_negfund_paper`** | 143673 / `35.3 MB` (`40.2 MB`) | **All 4 variants `$996.83`** (13 closed, 5W); `primary` 3 open (`BABY, GALA, WLFI`); `shadow_uncapped` 5 open (+`INIT, SUPER`). **24 bars** (`2026-12-22T09:39Z..2026-12-26T08:03Z`, 3.93d): `live=3, delayed=8, backfill=6, legacy_untagged=7`. **Still 0 `live->live` closed trades!** Last bar `2026-12-26T08:00Z` (`live`, delay `222.5s`, 101 univ, 6 sigs, 3 capped). |
| **`paper_strangle`** | 13512 / `153.4 MB` (`154.7 MB`) | **83 slots** (`live=33, backfill=50`), 0 faults, last `2026-12-26T06:00Z`; 1,129 unique candidates (39 dupes dropped); 1 pair (backfill/primary, 1 open leg + 1 settled leg `BTC` payout `$0.00` on `$2.51` cost). |
| **`quake_watch`** | 13519 / `40.5 MB` (`40.6 MB`) | **Active log is `research/2026-12-16-quant/quake/log/quake_watch.jsonl`** (**778 rows, 1.5 MB**, updated `08:06Z`). *(Legacy `sniping/out/quake_paper.jsonl` still has 9 rows; earlier notes cited the legacy file.)* |
| **`oddlot_paper`** | cron/manual | Ran `logger.py 10` (`2026-12-16..26`, 3 filings scanned, 0 new). **11 filings total** (last filing `2026-12-23` `VISTA CREDIT STRATEGIC LENDING CORP.`), 1 qualifier (`SEER`, 30 Nov). |

---

## Items Requiring Philipp's Decision Right Now

1. **URGENT — [redacted] renewal before `2026-12-27 10:22 CET` (~25h left).** Live API verified it has NOT been topped up.
2. **Approve NL VPS spend (`~$6.05/mo` Vultr AMS `vc2-1c-1gb` or `~$7.75/mo` Hetzner FI `CX23` incl. 21% NL VAT; `$12–$24` 60–90d cap).**
3. **Approve non-spec fixes for `hl_unlock_paper.py`** (without altering strategy/spec rules):
   - Stream DeFiLlama JSONs one-by-one (cuts peak RSS `1.83 GB → <80 MB`, enabling a 1 GB NL VPS for all loggers).
   - Guard against upstream DeFiLlama protocol-ID collisions (e.g. reject refresh when `pId` / `metadata.token` changes unexpectedly or `nonIncentiveAmount < 0`, fixing `ZRO`).
   - Decide whether to exclude `stable` (`STABLE:2027-01-07`) in `BAD_SLUGS` before **Dec 31** given the Oct 5 Universal Lock (moving first release to Dec 8, 2027) and `$21k` 24h volume.
