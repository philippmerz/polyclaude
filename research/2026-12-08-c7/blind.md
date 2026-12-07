# C7: cliff-unlock short event study (written ~00:18 CET 8 Dec, before any data)
Hunch: large cliff unlocks (≥2% of unlocked supply in one day, mostly team/investor) get front-run, but not fully. Shorting is constrained (few borrow venues), and HL perps now give shortable access. Priors: Keyrock 2024 found ~−25% over the 30d around large unlocks, though that's mostly beta.
BLIND prior: excess return vs BTC from T−30 to T+3 is −4% ± 4% per event. HL funding offsets 0–2% for shorts.
Bar: mean short return net of funding and fees > +5% per event, with t > 2.5 (events clustered by date), and the same sign in the 2026 subsample. Otherwise KILL.
Data: DefiLlama free emissions datasets (defillama-datasets.llama.fi/emissions/<slug>), CoinGecko 365d prices, HL fundingHistory.

## Result (~00:52 CET): study.py 0.02, 220 cliff events ≥ 2% of unlocked supply, 109 HL-listed tokens, Jan 2025 – Nov 2026
| Sample | n | Short net, T−30 → T+3 | t_month |
|---|---|---|---|
| ALL | 220 | +15.1% | 3.3 |
| **2025** | 182 | **+19.4%** | 5.0 |
| **2026** | 38 | **−5.3%** | −2.2 |
- In 2026 the excess return is +1.3% and short funding costs −3.9%: crowded.
- Insiders/private n=120: +12.7%. ≥ 5% cliffs n=81: +18.4%. Post-unlock T+3 → T+30 excess: −6.3% overall, +4.5% in 2026.
- Reading: the 2025 number is mostly the 2025 alt-vs-BTC bear (no alt-basket control), and the effect **flipped sign in 2026** once shorts got crowded (funding cost doubled).
- Bar requires the same sign in the 2026 subsample. FAILS. **KILL.** This also confirms the earlier ONDO kill.
