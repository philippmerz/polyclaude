# Quant Research Round — 27 Dec 2026 (~09:00 CET)

**Mode:** Paper & research only (no orders placed; `pm_net.py` exited 0 with `country: NL`, `blocked: true`, `[redacted]: true`).
**Live HLP Benchmark (27 Dec 2026 ~08:05Z / 09:05 CET):** HL API `apr = 7.52%` (`0.07524`, TVL `$140.17M`), DeFiLlama `7.84%` (30d `7.60%`). Prior 2026 YTD (25 Dec): `10.72%` ann, MaxDD `-0.51%`.

---

## 1. Paper Logger Health & Verdict ETAs

### Vultr NL VPS (`polyclaude-paper-nl`, `95.179.131.81`, uptime 23h21m, commit `1d5e8ca`)
| Service | State | PID / Restarts | RSS | Heartbeat |
| --- | --- | --- | --- | --- |
| `hl-unlock-paper.service` | `active` | 3376 / 0 | 23.3 MB | `2026-12-27T08:00:22Z` (DL refresh `2026-12-26T08:39:04Z`) |
| `hl-negfund-paper.service` | `active` | 3373 / 0 | 22.1 MB | `2026-12-27T08:00:46Z` (last bar `2026-12-27T04:00:00Z`) |

- **`hl_unlock_paper`:**
  - `primary_5pct`: `$1,000.00`, 0 open, 0 closed.
  - `secondary_3pct`: `$1,000.00`, 0 closed, 1 open: `EIGEN:2026-12-31` (entered pre-cutover `2026-12-24T07:56:58Z`, `same_day_delayed`, `+28,618.5s` / `+7.95h`). MTM at `08:01Z`: EIGEN `0.07395 -> 0.06990` (short `+5.48%`), BTC `47,820.5 -> 49,557.5` (long `+3.63%`), pair price **`+9.11%` gross**, net funding `+0.0285%` (`coin -0.0509%`, `btc -0.0794%`).
  - **Safety guards:** `STABLE` is **absent** from `upcoming_events` (excluded). `ZRO` identity guard **active**: `dl_identity_rejects = 1` (`layerzero`, `pId ['1571'] != pinned ['4867']`); `ZRO:2027-01-19` remains in `upcoming_events` via `audited_fallback`.
  - **Upcoming entries (next 90d):** `primary_5pct` = **3 events** (`ONDO:2027-01-17` 35.12% ent Jan 10; `KAITO:2027-02-18` 5.95% ent Feb 11; `GRAM:2027-02-22` 33.60% ent Feb 15 — verify `ton`/`GRAM` mapping before Feb 15). `secondary_3pct` = **15 future events** after Dec 27 (next: `MOVE:2027-01-08` ent Jan 1).
  - **Honest verdict ETA:** `primary_5pct` runs at ~1.0 event/mo (**~15–30 months** for 15–30 trades — mid-2028 to mid-2029). `secondary_3pct` runs at ~5 events/mo (**~4–6 months** for 20–30 trades — May–Jul 2027).
- **`hl_negfund_paper`:**
  - **Post-cutover (`>= 2026-12-26T08:46:00Z`):** **6 consecutive `live` 4h bars** (`delay 56.9–94.0s`, `elapsed 16.7–60.5s`), avg `3.33` capped signals/bar.
  - Headline variant equity (contaminated by 14 pre-cutover legacy/delayed trades): `primary_capped_filtered/raw` `$994.27` (`-0.57%`, 15 closed / 5 wins, 6 open); `shadow_uncapped_filtered/raw` `$993.83` (`-0.62%`, 16 closed / 5 wins, 10 open).
  - **Strict separation (`primary_capped_filtered`):**
    - Pre-cutover / mixed: `delayed->backfill` n=2 `+$3.51`, `delayed->delayed` n=1 `-$1.27`, `delayed->live` n=1 (`GALA`) `-$1.95`, `legacy->delayed` n=5 `+$1.01`, `legacy->legacy` n=4 `-$4.46`, `live->delayed` n=1 `-$1.97`.
    - **Pure post-cutover `live->live`:** `primary` **n=1** (`RUNE`, `12:00Z->16:00Z`, **`-$0.61` / `-121.4 bps`**, 1 bar); `shadow` **n=2** (`RUNE -$0.61`, `2Z -$0.44`; total **`-$1.04` / mean `-104.6 bps`**). Open live positions in primary: `TRUMP`, `MNT`, `SUPER`, `ONDO` (plus 2 pre-cutover delayed: `BABY`, `WLFI`).
  - **Honest verdict ETA:** At **5.0 live entries/day** (~1–3 closes/day after 1–3d holds), `hl_negfund_paper` reaches **n=30 pure `live->live` trades in ~10–30 days (Jan 2027)** and **n=100 in ~35–100 days (Feb–Apr 2027)**. Do NOT judge on pooled pre-cutover headline equity.

### Local Loggers
- **`paper_strangle`:** alive (PID 13512), spec `92980103b2ee` (hash OK: True), slots `37 live / 50 backfill` (faults 0, last `2026-12-26T18:00Z`), `1167` unique candidates (`39` dups dropped). `0` live pairs; `1` backfill open pair (`bitcoin-hit-price-weekly`, Dec 21–27, cost `$5.03`, leg `7957372` settled `0.0`).
- **`quake_watch`:** alive (PID 13519). Recent log shows `periodic` book snapshots; 2 transient `gfz` timeouts at `2026-12-26T15:40–41Z`.
- **`oddlot_paper/logger.py 10`:** ran cleanly, scanned 3 filings (`2026-12-17..2026-12-27`).

---

## 2. Housekeeping Fixes (Agenda Item 5)

All 3 issues reproduced live, patched minimally, and verified:
1. **`scripts/_data_api.py`:** `v1 /trades` returns `410 Gone`, and `_data_api.get_trades(market=cid)` failed with HTTP `400` (`'market' is not a query param on this API: filter by condition id with 'condition'`). Added `condition=None` parameter, remapped `market=` (kwarg or `**params`) to `condition=`, and raised `DataApiError` on conflicting values. Updated `tests/test_data_api_v2.py` (previously did not assert `condition` param or absence of `market`). Verified live against `data-api.polymarket.com/v2/trades`.
2. **`scripts/cross_event_bound_scan.py` (`metamask-fdv-vs-launch-bound` warning):** When either leg had no book (`a_ask is None or b_ask is None`), `implication_pair()` exited 0 without printing the machine-parseable summary line expected by `opportunity_watch.py`. Added the `# <mid> mid violation(s); 0 provisional ... REVALIDATION REQUIRED` line. Verified live on the MetaMask pair.
3. **`scripts/polymarket_consistency_scan.py` (exit-1 crash):** Gamma now returns `negRiskMarketID: null` on newer `onchainEventId` / `positionIds` architecture events (e.g. `elon-musk-of-tweets-...`, EPL, Box Office). Line 512 raised `RuntimeError("malformed event negRiskMarketID")` and aborted the entire 5,000-market scan. Routed `negRisk=True` events where both parent and all child markets omit `negRiskMarketID` to `invalid_neg_risk_events` (`"missing event negRiskMarketID"`) while preserving strict failure if a malformed/non-empty ID or inconsistent child ID is present. Verified live: **EXIT 0**, retained `636` validated neg-risk markets, warned on `219` un-evaluated v2-schema events, `0` provisional consistency candidates.
- **Tests:** `.venv/bin/pytest tests/test_data_api_v2.py tests/test_cross_event_batch.py tests/test_consistency_fee_math.py -q` -> **76 passed in 0.63s**.

---

## 3. Main Research — 5 New Non-Price Structural Candidates (<$1k, ~$120 Account, NL Retail)

Plain reality check + adversarial pre-flight on 5 candidates NOT in the killed table:

| # | Candidate | Mechanism (Who Pays?) | Reality Check & Key Live Numbers | Verdict |
| --- | --- | --- | --- | --- |
| **C1** | **Veranta `avUSDC` (Base, ex-Avantis)** | Perp DEX LPs earn `70%` open/close/win fees + `100%` margin fees (`0%` mgmt/perf fee). `100.0%` liquid Base USDC on-chain. | Direct Base RPC (`convertToAssets`): **7d `+15.06%`, 30d `+16.73%`, 90d `+21.97%`, 120d `+20.48%` ann** (0 neg 5-day steps post-v2 Aug 2026); **1y `+9.78%` gross / `+9.24%` net**, **2y `+9.05%` gross / `+8.78%/yr` net** vs HLP live `7.52%` / YTD `10.72%`. **$0 min, ~$0.01 Base gas, NL unrestricted.** **RED FLAGS:** hidden **`49.76 bps` exit fee** (persistent 120d -> **Buffer Ratio `[0.95, 1.00)`**, jumps to `1.50%` below 0.95, `2.50%` below 0.90); **EIP-1967 upgradeable proxy**; v2 audits (Guardian/Sherlock/Zellic) not yet posted; TVL `$112.5M -> $9.09M` (-92%). | **PASS CONDITIONAL — Paper Spec Frozen (Track A)** |
| **C2** | **Hyperliquid Public User Vaults** | Follow systematic low-DD HL user vaults (`10%` leader perf fee, 1d lockup, `$10` min, NL open). | **9,482 total vaults; 6,473 (68.3%) closed** (6,444 zeroed APR hiding blowups like `Rektober -$1.19M`). H1->H2 2026 OOS on 50 mature open non-child vaults (still survivorship-biased!): **rank corr = `-0.135`**, median H2 MaxDD `-17.6%`. Low-DD filter (`H1_mdd >= -20%, H1_ann > 8%`, n=14): median H2 net **`+7.8%` vs HLP `7.52%` (+28 bps)**, `7/14` beat HLP; `LowRiskCryptoGainer` fell `-34.4%`. Only **2** vaults pass strict zero-lookahead MN filter (`FuturAI Labs Med`, `Quant Mkt Neutral`). | **KILL naive selection; Shadow Paper Control (Track B)** |
| **C3** | **Gains `gUSDC` (Arb/Base) & dYdX MegaVault** | Counterparty perp-DEX LP vaults earning trading fees minus trader PnL. | `gUSDC` Arb (`$2.44M`): 365d mean `10.62%`, **median `7.20%` (< HLP `7.52–7.84%`)**; Base (`$0.37M`): mean `7.08%`, **median `5.84%`**; 1–3 **epoch-locked withdrawal windows** (miss -> re-queue) + trader-PnL drawdown risk. dYdX MegaVault explicitly warns it supports illiquid markets and *"not maximize trading returns"*. | **KILL (pre-flight)** |
| **C4** | **Felix `feUSD` SP (HyperEVM) & Liquity v2 `BOLD` SP** | Pure borrower-interest transfer (no looping) + liquidation collateral gains. | Felix largest pool (`WHYPE`, `$3.17M`): `5.07%` (30d `4.73%`, 231d mean `5.70%`); `$1.22M` pool `0.36%`; tiny `kHYPE` pool (`$0.37M`): `9.61%` cur / **231d mean `7.41%`, med `7.71%`** (< DL HLP `7.84%`, minus bridge/peg). Mainnet `BOLD` SP `1.41–2.34%` (+ L1 gas destroys `$120`). | **KILL (pre-flight)** |
| **C5** | **Non-Looped Tokenized Basis/Credit + PM Rewards** | `sUSDe`, `syrupUSDC/USDG`, `sUSDS`, Fluid, Spark, Gauntlet, Midas, PM Holding Rewards. | DeFiLlama live: `sUSDe` `4.77%`, `syrupUSDC` `4.88%`, `syrupUSDG` `5.00%`, `sUSDS` `3.80%`, Fluid `4.52–4.70%`, Spark `4.25%`, Gauntlet `5.39%`, Midas `6.21–7.63%`. PM Holding Rewards cut to **`3.25%` APY** (Jun 1, 2026) + Ksa/Wok risk. All **< HLP `7.52–7.84%`**. | **KILL (pre-flight)** |
| **C6** | **Polymarket UMA `ManagedOptimisticOracleV2` Proposer/Disputer** | Non-gambling USDC bond posting for resolution rewards on Polygon. | Typical Polymarket bond = **`$750 USDC` = 6.25× entire `$120` account** (hard capital-floor trap!). `4,344/4,747` disputes (Dec 2025–Dec 2026) moved to `ManagedOptimisticOracleV2`, **`27.4%` dispute reversal rate**, `24.6%→39.2%` shifted to `PolymarketOOReporter` JSON schema. | **KILL (pre-flight)** |

---

## 4. Frozen Paper Spec & Deployed Log-Only Tracker

- **Spec:** `research/2026-12-27-structural-yield-preflight/SPEC.md` (`sha256: b692e5436063eb8d4dede4e5b1b0fbf5f1cfcd09c1de70a338c256e781b6f457`).
- **Logger:** `structural_yield_paper.py` (pure stdlib, 0 auth, 0 keys, 0 MB idle RAM). Deployed to `polyclaude-paper-nl` via `crontab` (`5 */6 * * *`); remote smoke run verified (2 snapshots logged in `log/snapshots.jsonl`).
- **Frozen Track B `t0` basket (2 of 9,482 vaults qualified; slot 3 = cash/HLP):**
  1. `FuturAI Labs - High Sharpe, Medium Volatility` (`0x53375ca9...`, `$230k`, APR `38.6%`, MDD `-6.63%`, `netExp +5.8%`, 40 pos)
  2. `Quantitative Market Neutral Strategy` (`0x14ecb3f4...`, `$677k`, APR `13.4%`, MDD `-3.52%`, `netExp -0.95%`, 165 pos)
- **Earliest verdict look:** **2027-03-27** (90 consecutive forward days). **Did any strategy pass its audit or paper-validation criteria today? NO.**

## 5. Decisions Only Philipp Can Make / Unfixable Breaks
- **Pending decisions (unchanged):** (a) `Lighter LLP` (1.0x HL short-LIT hedged, conditional pass from 25 Dec) — approve deeper audit/shadow track despite `CORE3=C` + Nov 16 drain? (b) `Veranta avUSDC` — once v2 audits post and the 90d paper window passes (earliest 2027-03-27), decide whether to allow a Stage 1 `<= 5%` tranche given EIP-1967 proxy + `[0.95, 1.00)` buffer ratio.
- **No unfixable infra breaks.** ([redacted] reminder omitted per standing request.)
