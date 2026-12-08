# Blind fair — "Total crypto market cap dip to 1.5T in 2026" NO (written before reading c10 memo fair/book)
Rules: CoinGecko Total Crypto Market Cap chart, value on "any date" through 31 Dec 2026; a point finalizes when next day's point is published → effectively DAILY points (intraday wicks below the daily snapshot likely don't count; ambiguity is a YES-tail risk).
Data 22:35 CET 8 Dec: CG global total = $1.751T (−3.2% 24h). CMC hourly (cmc_total_now.json): crash 2→3 Dec from $2.03T to intraday low $1.566T on 5 Dec 13:00 UTC; CG runs ~1.3% above CMC → CG intraday low ≈1.59T, daily ≈1.61T. Did NOT reach 1.5T.
BTC: $59–60k late Nov → $43.0k low → $47.5k now. Deribit BTC DVOL 132 (crash) → 75.5 now; ETH DVOL 80.
Model: barrier ln(1.5/1.751)=−15.5%, 23 daily points, GBM with discrete-monitoring shift (0.5826σ√Δt).
σ=.75 → .34; σ=.70 → .32; σ=.60 → .25. Implied vol is mean-reverting after the spike; post-crash continuation (contagion, forced sellers) fattens the left tail.
**Blind fair YES = .29 → NO = .71** (robust NO .61).
