# O22 Trump Truth Social weekly post-count markets — KILL (efficient)
Data: the resolution source's public API (xtracker.polymarket.com/api/users/realDonaldTrump/posts, 7,144 posts). Blind fair (BLIND_FAIR.json = xt_fair2_N28.json, written before the books) uses a block bootstrap of 24h blocks aligned to the 17:00Z boundary over the last 28 days (12.3 posts/day, sd 11), with a 15% "hot regime" mixture drawn from days 29–60 (41.5/day, election period).
Books read ~00:40 CET 8 Dec (books.txt):
- Dec 1–8 (obs 102, 17h left): 100–119 fair .91 vs ask .846 (+6.6c raw; robust ✗). 120–139 .064 vs .109/.145.
- Dec 4–11 (obs 71): fair 80–99 .20 / 100–119 .40 / 120–139 .18 / 140–159 .09 vs mids .20 / .35 / .21 / .09. All within ±5c.
- Dec 8–15: fair 60–79 .245 / 80–99 .206 / 200+ .11 vs mids .24 / .225 / .04. 200+ +6.5c raw but it hinges on my arbitrary 15% hot-regime weight; robust ✗.
The market prices the same tracker data. No ≥4c robust edge. KILL.
