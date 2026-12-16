# Touch-ladder NO, path-model selector: forward paper spec v2 (pre-registered 16 Dec 2026, 01:15 CET)

Status: registered **before** any v2 forward result exists. Not tuned after registration; any change is a new version with a new hash.
This is an *offline selector* evaluated on the candidate log of the v1 paper trader (`touch_strangle/log/candidates.jsonl`, live rows only: real YES/NO books recorded at decision time). It places nothing and needs no extra daemon.

## Hypothesis
On crypto "what price will X hit" weekly/monthly ladders, the NO side of an untouched strike is underpriced when an empirical path model (Binance 1m history, sigma-normalised running extremes) gives a touch probability well below the market mid.

## Model (frozen)
- `research/2026-12-16-quant/empirical_fair.py` at sha256 prefix `d40e74c3a83903b1`, function `pemp` (U/V normalised running-extreme table, sigma = trailing 7d per-minute RV, horizon = time to event end).
- Table source: `data/kllong_*.npz` (Binance 1m, through Nov 2026). Spot, RV and tau are taken at the slot time T from Binance 1m (same as v1 logging).

## Universe and decisions
- Coins: BTC, ETH, SOL, XRP; weekly and calendar-monthly touch ladders logged by v1 (primary arm).
- Decision rows: every live v1 candidate row with 0.40 <= mid p < 0.90, untouched at T, >= 6h to end.
- Gate: g = p - P_emp - (c - (1 - p)) >= **0.10**, where c = NO VWAP for a $10 stake walked on the recorded NO asks plus the 2026 fee per share. Both directions.
- One entry per market: the first qualifying slot. $10 notional per leg.

## Scoring
- Outcome: NO pays 1 if the strike is not touched (Binance 1m high/low) before event end; settled against Polymarket resolution where available (Polymarket wins on conflict; conflicts are logged).
- Return per $: (payout - c) / c per leg. Cluster = calendar week of entry (all coins pooled). Statistic = mean of week-cluster mean returns, week bootstrap CI90 (10k).

## Pass bar (all)
- >= 12 week-clusters with at least one leg; mean >= +8%/$; CI90 lower bound > 0; no single week < -60% of that week's stake; realised touch rate <= P_mid mean - 0.05.
- Then the common route in notes/quant_research.md (stage 1 <= 5% of account, Philipp's explicit go, scale-up rule).

## Kill (paper)
- After >= 8 week-clusters: mean < 0 or CI90 upper bound < +8% -> dead.

## Known in-sample evidence and red flags (written before forward data)
- In-sample (complete universe 2025-06 -> 2026-11, decision at the trade print, 1c slippage, fee): gate 0.10 all 379 legs / 63 weeks, week-mean +21.3%/$ CI90 [+7.9, +35.4]; per-leg by year 2025 +20%, 2026 +22%.
- Red flag 1: model log-loss is worse than the market (0.6661 vs 0.6583); the selector earns because in this sample touch was overpriced on average (touch 0.42 vs mid 0.51), not because the model is better calibrated.
- Red flag 2: fresh prints only (age <= 15 min) at gates 0.03/0.06 per-leg are ~0 (-3%/-2%); only gate 0.10 holds (+27% week-mean, CI90 [+9, +46], 132 legs).
- Red flag 3: ~15 variants looked at in-sample (3 gates x 5 splits); 71 weeks of one regime; legs within a week share one price path.
