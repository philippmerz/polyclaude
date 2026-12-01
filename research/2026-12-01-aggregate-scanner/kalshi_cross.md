# Kalshi read-only cross-venue check — 1 Dec 2026 ~20:40 CET
Paged all 12,000 open Kalshi events (public trade-api/v2/events). Polymarket analogues compared top-of-book:

| Kalshi | K bid/ask | Polymarket | PM bid/ask (CLOB) | gap |
|---|---|---|---|---|
| KXHOUSETURNOUT 115–119.99M | .95/.96 | 2026-midterms-house-turnout 115-120m | .651/.938 | K bid − PM ask(+fee .003) ≈ +0.9c |
| KXHOUSEPOPVOTEMARGIN D 14–16% | .953/.96 | popular-vote-margin Democrats 14-16% | .936/.957 | ≈0 |
| KXHOUSERACE-LA06 Miguez | .957/.966 | la-06-house-election-winner Republican | .941/.961 | ≈0 |
| KXRHOUSEWON ≥174 / ≥178 | .95/1.00, 0/.01 | R House seats 175-179 (parent PASS 896351f5) | — | no 175 strike → not equivalent; consistent with our fair |
| KXHOUSETURNOUTD ≥119.3M | .51/.67 | (no PM analogue) | — | info only: turnout ≈119.2–119.4M, far from PM 120m edge |

Rules: Kalshi turnout/popular-vote use different sources/close dates (Clerk of House vs Kalshi's own source; 2027-11 close) — even a 1c gap would not be a clean arb. No gap ≥5c.
