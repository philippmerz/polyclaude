# DECISION MEMO (candidate, NOT executed) — Warsh Dec presser "AI / Artificial Intelligence" YES
Prepared 00:08 CET 8 Dec 2026 by the overnight hunt executor. New position → needs a high-effort decision by the operator session.

## Market
- Event `what-will-kevin-warsh-say-during-december-press-conference`, leg "AI / Artificial Intelligence" (conditionId 0x0151fa6906…). Presser Wed 9 Dec 2026 14:30 ET = 20:30 CET (intro statement + Q&A both count).
- Rules (PM Event Mentions contract, read in full): chair's own words only; "AI" and "artificial intelligence" both listed; hyphenated constructs count ("AI-related" qualifies); acronym must be pronounced A-I. Reporters' use does not count.
- Fee: feeSchedule rate 0.01, taker-only → ~0.2c/share at .73.

## Blind fair (written before the book; `warsh_blind_fair.md`, counts corrected by `count2.py`)
- Warsh chair-only "AI/artificial intelligence" counts: Jun 6, Jul 4, Sep 2, Oct 2 → **4/4 pressers**. Powell 2026: 2/3. Reporters asked about AI in all 4 Warsh pressers; in Jun/Jul he raised it in the intro statement himself; in Sep/Oct he said it in Q&A answers.
- Dec context: AI boom framed as main driver of capex and some inflation (Oct Q&A), Nov payrolls −6k (AI-and-jobs question likely), hike meeting.
- **Fair 0.85** (Laplace on 4/4 = .83; bumped for topic salience). Pessimistic .75.

## Book (CLOB 00:07 CET)
- YES bid .71×460 / ask **.73×281**, .74×62. Size ≤ 5% of account (~$6.4 at whole account ≈ $128) → **8 shares @ .73 = $5.84** fills entirely at the top level.

## Economics
- Edge = .85 − .73 − .002 = **+11.8c/share**; robust (10c haircut) p = .75 > .73 → passes the gate by 2c only. EV ≈ +$0.94 on 8 shares; max loss $5.84.
- Bankroll cap: $5.84 ≪ 15%.

## Invalidation / no-trade triggers
- Ask above .75 at decision time (edge after haircut gone).
- Presser cancelled/moved, or chair not Warsh → rules track the scheduled event.
- News that the Fed has asked staff/chair to avoid AI commentary (none known).
- Honest weakness: n=4 sample, declining count (6→4→2→2). A presser with no AI question and no intro mention is the loss path (~15%).

## Other legs checked (no memo)
Volatility NO @ .63 vs fair .70–.75 (Warsh 1/4, Oct "bouts of volatility") → 7–12c, fails haircut at fair .70. Geopolitical NO @ .32 vs .42 → fails haircut. Inflation 20+ (19/28/18/20 → .55) ask .51 → 4c. Job 5+, Family Fight, Gas, Dollar, Japan, President within 3–8c.
