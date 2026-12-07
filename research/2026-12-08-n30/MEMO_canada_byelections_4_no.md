# MEMO O30 — Canada 6 by-elections (7 Dec), "Liberals win exactly 4" → buy NO  (written 00:54 CET 8 Dec)
Event: how-many-of-the-6-canadian-federal-by-elections-on-december-7-will-the-liberals-win · market id 7515141 · negRisk · NO token …469889 · taker fee 1% sched (≈0.25–0.5c, takerOnly)
**TIME-CRITICAL:** polls close 21:30 ET = 03:30 CET; Elections Canada results within ~1–2 h; market end 05:59 CET. Decide before 03:30 CET or drop.

## Blind fair (blind.py / blind.out, 00:53 CET, before any book)
Per-seat Liberal P: LSM .98, Scarborough N .98, Brantford .62, Rosemont .52, St-Hyacinthe .25, Yorkton .005; common-shock rho .3 → P(0..6) = .001 .019 .196 .333 .316 .133 .002.
## Book (book_0054.txt, 00:53 CET)
"4" YES bid .47/49, .46/200 · NO ask .53/48.9, .54/200. "3" YES ask .39 · "2" ask .149 · "5" ask .25.
## Post-book check (new info search, sens.py)
Model spread is huge on Rosemont: Vote-Scope Lib 92%, Northern Vibe 45% (says it likely underrates Boulerice personal-vote loss → "Liberal-leaning toss-up"), CDNProjections 44%, PollingForecast 12%; Grenier leans Lib. Brantford: NV 72%, Vote-Scope 78%, 338 toss-up; Carrol (independent ex-CPC) splits the right.
Revised (BBS .72, RPP .50–.60, SHBA .22–.25): P(4) = .34–.37 → NO fair .63–.66. Lib-high case (BBS .85, RPP .65): P(4) .43 → NO .57. Market ≈ Vote-Scope's numbers taken at face value.
## Edge / gates
NO ask .53 + ~0.4c fee vs fair .63–.66 → 9.6–12.6c. Haircut: fair−10c = .53–.56 ≥ .534 → **passes marginally** (at the low end it is exactly at the bar). Fails in the Lib-high scenario (4c).
## Size
≤5% of ~$128 = $6.4 → **12 NO @ ≤ .53** (fills inside the 48.9-share top level). Max loss $6.36.
## Rules reading
Counts by-elections won by an official LPC candidate; independents count for nobody (Carrol win ⇒ BBS not Lib). Consensus credible reporting, Elections Canada if ambiguous.
## Invalidation
Any riding-level poll published 7 Dec showing Rosemont Lib +5 or more; any early results (do not trade after 03:30 CET — the book will reprice on live counts and the info edge flips to the faster side).
## Verdict
CANDIDATE (small, marginal haircut pass). Correlation note: a strong-Liberal night pushes to 5 (NO wins), a weak night to 3 (NO wins); NO loses only on the "exact" split LSM+SN+BBS+RPP Lib, SHBA Bloc.
