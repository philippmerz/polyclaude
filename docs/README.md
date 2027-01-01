# Performance chart (dense)
Static HTML/CSS/JS; no build/framework/external fonts/tracking/chart lib/paid service. Reads 3 CSVs here; only this dir publishes GitHub Pages. Precompact strategy/archive/docs_README_2027-01-precompact.md.
## View/publish
Live [philippmerz.github.io/polyclaude](https://philippmerz.github.io/polyclaude/); GitHub Pages serves main /docs; each normal push updates site+CSVs. Oct-6 history publication verified 09:19 UTC: all 6 site/data files HTTP 200 byte-match. JS/CSS compatibility change -> update version query in index.html. Preview `python3 -m http.server 8765 --directory docs` -> localhost:8765.
## Append row
After existing portfolio check append one performance.csv row using recorded values; increasing UTC; preserve historical; no extra market calls; use current header incl blank optional cells.
Columns: timestamp_utc (ISO UTC); timestamp_kind (second/minute/check_window/day); trading_capital_usd (cumulative external trading contributions from ledger); total_mark_usd (gas-inclusive aggregate; blank early trading-only); gas_usd (separately funded gas tokens same snapshot); pm_mark_usd (PM midpoint); pm_depth_usd (PM bid-depth after trading fees); settled_pnl_usd (accounting residual, not audited cash profit); source (record path:line e.g. notes/journal.md:23522); source_commit (optional full SHA older source); note (precision/timing/provenance/limits); reported_trading_mark_usd (optional complete non-gas trading subtotal, never PM-only once both sleeves funded); gas_kind (recorded/rounded_identity/missing); gas_rounding_bound_usd (rounding-only bound, not provider/timing/accounting uncertainty).
Minute timestamps use :00 anchor; scheduled windows documented start+check_window UI labels `~`; date-only midnight+day visibly date-only; anchors != invented quote times.
Oct-6 archive review expanded 36->130 obs (Apr25-Oct6; 118/165 calendar dates): 123 recorded account marks, 50 trading midpoints, 43 indicative depth estimates. Apr25-29 seven values sum contemporaneous PM positions+cash while crypto unfunded; gas-inclusive totals unknown. Account aggregates start Jun10. 16 gas values `rounded_identity` (incl 10 blank Sep). Reconstructed:
```text
gas = total − trading contributions − reported accounting residual − marked unrealized P&L
marked unrealized P&L = PM midpoint − PM cost
```
Estimates prefixed `~`; rounding ±$0.02 (±$0.015 Sep-4 three-input identity); no borrowed gas price; residual != audited cash ledger. Inputs/revisions/immutable hashes research/2026-10-06-performance-history.json.
Apr30-Jun9 + 6 later dates lack supported complete valuation; early unclear-scope manual totals excluded; cache-only records keep aggregate+time not components/warnings; failed captures excluded/replaced by later dated observation; connected points=observations not daily quotes/certified NAV. Blank unavailable cells, never zero/different-time quote, no snapshot mixing.
```text
trading midpoint = total mark − funded gas OR documented complete non-gas trading subtotal
trading depth = total mark − funded gas − PM midpoint + PM depth
return % = (trading value / external trading contributions − 1) × 100
```
Captures reserves/open losses; sequential depth != liquidation proceeds (omits routing/withdrawal); VM/API costs unreconciled/excluded; returns contribution ratios not time/money-weighted; gas-inclusive USD never divided by trading capital.
## Contributions/benchmarks
contributions.csv two verified receipts: $70 USDC.e Apr25 13:12:44 UTC, $100 native USDC Apr29 19:16:57 UTC; exact block timestamps replace old date/ack; $170 denominator unchanged. Separate gas/funding excluded (not all-in operator cost); bounded research/2026-10-25-initial-funding-audit.json records receipts/refund-dust/coverage limits. Apr29 02:00/14:00 observations still $70. Bridges/Aave moves/sleeve transfers/protocol refunds != contributions. Future external flows update ledger+contributions+observation denominator together; viewer checks agreement.
benchmarks.csv historical validated contribution-timed SPY obs; no longer plotted (live trajectory needs browser-readable API; Yahoo/Stooq CORS blocked).
Check `node --test tests/performance_chart.test.mjs`.
