# Pre-Flight Adversarial Red-Team — Orthogonal <$1k Mechanical Candidates

**Date:** 2026-12-24 (09:00 CET / 08:00 UTC)
**Capital regime:** <$1,000 discrete (no unified/institutional margin tiers)
**Hurdles (live 2026-12-24):**
- **Hyperliquid HLP Vault (passive, zero-code, diversified):** **`8.15% APR`** (live HL API `vaultDetails`, TVL `$136.58M`, 7d PnL `+$427.4k`, 30d PnL `+$812.5k`).
- **Aave v3 USDC (passive reference):** `~3.5% APR` Base reference; repo `notes/aave_hurdle.json` records `2.15% APY` Polygon USDC (fetched 2026-12-16).

---

## Summary Verdict

**0 of 3 candidates cleared pre-flight. No backtest executed** (per Philipp's pre-flight kill rule: kill obvious traps on paper before burning compute).

| # | Candidate | Mechanism | Key Live Blocker | Verdict |
|---|---|---|---|---|
| 1 | Deribit options / VRP / calendar flows | Implied vs realized vol risk premium & term structure | No MiCA license (ESMA dec-10 check), PoR discontinued Sep 1 2026; inverse minimums `$4,788` BTC / `$1,555` ETH exceed `$1k`; USDC linear minimums `$479` BTC / `$599` SOL prevent diversification/hedging | **KILL** |
| 2 | Hyperliquid Spot-vs-Perp cash-and-carry | Long spot + short perp capturing positive funding | **HL Portfolio Margin requires `>$10k` equity or `>$5M` 14d weighted vol** — hard capital-floor trap at `<$1k`. Without PM (`~1.5×` capital), **7/8** liquid pairs earn `3.30%–7.13%` gross APR on capital (**below `8.15%` HLP**) before `23 bps` RT taker / `11 bps` RT maker fees + spreads. Sole outlier `PURR` is n=1 meme (`43.6 bps` spot spread, median `10.95%`) | **KILL** |
| 3 | CME BTC/ETH weekend gap & session-window flows on HL perps | Weekend mispricing reversal & US vs Asia flow seasonality | **CME moved crypto futures & options to 24/7 Globex on May 29, 2026**, permanently eliminating the Fri–Sun weekend gap mechanism. In the 200d post-24/7 HL sample (2026-06-07 to 2026-12-24), all 4 weekday sessions & Mon US weekend-fade have `|t| <= 1.39` (noise vs `9 bps` RT taker / `3 bps` RT maker) | **KILL** |

---

## Detailed Quantitative Red-Team

### 1. Deribit Options / VRP / Calendar Flows at <$1k — **KILL**
- **Regulatory / NL retail status:** Per ESMA register check (Dec 10, 2026, via eumica.com & crypto-economy.com verified Dec 24, 2026), Deribit (`DRB Panama Inc.`, post-Coinbase integration) holds **no MiCA licence** and **discontinued its proof-of-reserves page on Sep 1, 2026**. Although Netherlands is not explicitly named on Deribit's Oct 6, 2026 restricted-jurisdictions page, operating an unlicensed non-MiCA derivatives venue carries real NL/EU regulatory risk.
- **Live contract minimums** (Deribit public API, 2026-12-24: BTC=`$47,874.87`, ETH=`$1,554.69`, SOL=`$59.86`):
  - **Coin-settled inverse options (deepest books):**
    - BTC: `min_trade_amount = 0.1 BTC` = **`$4,787.50` notional** (4.8× a `$1k` account).
    - ETH: `min_trade_amount = 1.0 ETH` = **`$1,554.70` notional** (1.6× a `$1k` account).
  - **USDC linear options:**
    - BTC: `0.01 BTC` = `$478.75` notional (1 leg = ~48% of `$1k`; zero delta-hedge granularity).
    - ETH: `0.1 ETH` = `$155.47` notional (1 leg = ~16% of `$1k`).
    - SOL: `10 SOL` = `$598.60` notional (1 leg = ~60% of `$1k`).
- **Fees:** `0.0003` (`3 bps` of underlying) maker **and** taker per leg (capped at 12.5% of option price). Multi-leg calendars/strangles pay `6–12 bps` of underlying plus wide linear spreads, dominating short-dated VRP on a `$1k` account that cannot diversify or dynamically delta-hedge.

### 2. Hyperliquid Spot-vs-Perp Cash-and-Carry at <$1k — **KILL**
- **Capital-floor trap (Portfolio Margin gate):** Hyperliquid's official Portfolio Margin docs (`hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin`) allow spot collateral to offset short perp PnL, **but explicitly require `account value > $10,000` OR `14d weighted volume > $5,000,000`.** A `<$1k` account is locked into **separate** Spot and Perp balances, needing **`~1.33×–2.0×` capital** (central assumption **`1.5×`**: `$667` spot + `$333` perp margin at 2× short leverage to survive a +33–45% squeeze without liquidation).
- **Exact live HL fee schedule** (`userFees` API, base tier):
  - Perp taker: `4.5 bps` (`9.0 bps` RT) | Perp maker: `1.5 bps` (`3.0 bps` RT)
  - Spot taker: `7.0 bps` (`14.0 bps` RT) | Spot maker: `4.0 bps` (`8.0 bps` RT)
  - Combined cash-and-carry round-trip: **`23.0 bps` taker+taker** / **`11.0 bps` maker+maker**, **plus L2 spreads**.
- **Exact valid overlap universe** (correct join by `ctx["coin"]`, `0.8 < perp_mark/spot_mid < 1.25`, 2026-12-24):
  - Out of 177 active perps and 346 Spot/USDC pairs, **only 13 valid matched pairs exist**, and **only 8** have spot 24h volume `>= $100k`:

| Coin | Spot Pair | Spot 24h Vol | Spot Spr | Live Ann Funding | 90d Mean Ann F | 90d Med Ann F | Gross APR @ 1.5× Cap | vs HLP `8.15%` |
|---|---|---:|---:|---:|---:|---:|---:|---|
| HYPE | `@107` | `$38.42M` | `1.01 bps` | `+6.47%` | `+9.86%` | `+10.95%` | **`+6.57%`** | **-1.58 pp** |
| BTC | `@142` | `$29.59M` | `0.21 bps` | `+10.95%` | `+7.79%` | `+10.95%` | **`+5.19%`** | **-2.96 pp** |
| ZEC | `@272` | `$12.39M` | `3.03 bps` | `+10.95%` | `+10.70%` | `+10.95%` | **`+7.13%`** | **-1.02 pp** |
| ETH | `@151` | `$7.23M` | `0.64 bps` | `+9.01%` | `+6.44%` | `+10.95%` | **`+4.29%`** | **-3.86 pp** |
| SOL | `@156` | `$2.62M` | `1.00 bps` | `-1.54%` | `+4.95%` | `+8.59%` | **`+3.30%`** | **-4.85 pp** |
| PUMP | `@188` | `$0.94M` | `4.47 bps` | `+10.95%` | `+9.78%` | `+10.95%` | **`+6.52%`** | **-1.63 pp** |
| PURR | `PURR/USDC` | `$0.51M` | **`43.56 bps`** | `+10.95%` | `+19.92%` | `+10.95%` | `+13.28%` (med `+7.30%`) | Outlier n=1 |
| ENA | `@206` | `$0.24M` | — | `+10.95%` | `+9.01%` | `+10.95%` | **`+6.01%`** | **-2.14 pp** |

- **Why even `PURR` fails:** Median funding is identical to HL's `+10.95%` base rate (`+7.30%` at 1.5× capital — below HLP). The `+19.92%` mean comes from episodic meme spikes (30d chunks: `+13.10%`, `+17.50%`, `+29.14%`; range `-145.9%` to `+640.2%`). With `43.56 bps` spot spread and `$510k/d` volume, rebalancing/exits erase months of carry and concentrate 100% of capital in one microcap meme.
- *Note:* Revisit **only** if account capital crosses `$10k` (unlocking Portfolio Margin) AND HL bull-market funding regime persists well above `12–15%` APR on liquid majors.

### 3. CME BTC/ETH Weekend / Session-Window Flows on HL Perps — **KILL**
- **Structural thesis dead since May 2026:** Per Charles Schwab (May 28, 2026) and kumocast.io (Nov 5, 2026), **CME Group launched 24/7 crypto futures & options trading on Globex on May 29, 2026** (only a 2h weekend maintenance window). The classic Friday-close → Sunday-open CME gap ceased to exist seven months ago.
- **200-day post-CME-24/7 empirical check** (HL 1h candles, `2026-06-07` to `2026-12-24`, `n=4,801` hours each, **zero optimization**):
  - **BTC** (`n=143–144` weekdays, `28` weekends):
    - Asia `00–08Z`: `-10.73 bps` (`sd=128.8`, `t=-1.00`)
    - EU `08–13Z`: `+1.22 bps` (`sd=130.5`, `t=+0.11`)
    - US `13–21Z`: `-7.34 bps` (`sd=162.0`, `t=-0.54`)
    - Late `21–00Z`: `-10.07 bps` (`sd=86.3`, `t=-1.39`)
    - Fade weekend on Mon US (`13–21Z`): `+7.09 bps` (`sd=125.4`, `t=+0.30`, hit `64.3%`)
  - **ETH** (`n=143–144` weekdays, `28` weekends):
    - Asia `00–08Z`: `-7.54 bps` (`sd=134.1`, `t=-0.68`)
    - EU `08–13Z`: `+5.79 bps` (`sd=132.2`, `t=+0.53`)
    - US `13–21Z`: `+4.69 bps` (`sd=231.9`, `t=+0.24`)
    - Late `21–00Z`: `-12.49 bps` (`sd=109.9`, `t=-1.36`)
    - Fade weekend on Mon US (`13–21Z`): `+20.94 bps` (`sd=142.4`, `t=+0.78`, hit `57.1%`)
- **Verdict:** Pure noise against HL `9.0 bps` RT taker / `3.0 bps` RT maker fees and massive daily variance (`sd 86–232 bps`). Any post-hoc hour-picking would be pure data-mining.
