# Deep hunt (16 Dec 2026) — work in progress

Round 1 (15 Dec 22:15–23:15 CET). Full report follows at the end of the run.
- Maker segments on the copytrade tape (maker/): contaminated by the ≥$20k final-volume universe (see bound REPORT §2.1).
- Weather on ALL brackets of 1,500 random city-days (maker/weather_allbrackets.py): the sign of the "edge" flips with the fill proxy
  (first post-decision buy print: favourites +10c; worst buy print in 30 min +1c: favourites −16c). Print-based tests in thin bracket books
  cannot identify edge; treated as dead (agrees with bound study + PolyTrading null).
- negRisk live scan (negrisk/scan.py, 1,934 complete events): min buy-all-YES 0.963 (World Cup 2030, ~1%/yr), no buy-all-NO < payout.
- Live loggers started (read-only): xvenue/candle_lag_logger.py (region B), xvenue/sharp_logger.py (region C).
