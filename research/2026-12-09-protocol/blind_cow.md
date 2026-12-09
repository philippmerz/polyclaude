# 3.36 CoW Protocol (COW) — BLIND section (written before pulling COW price/mcap/FDV)
Written: 2026-12-09 ~14:45 CET. No COW price/mcap fetched in this session.
Pre-existing leak (disclosed): a Token Terminal Q3-2026 dashboard snippet in a search result listed "Fully diluted market cap: $130…" (truncated). Treated as stale (Q3) and not used for the fair below. A forum comment (casadar, 8 Jun 2026) also said "Current FDV = 141 million usd".

## What it does for real users
- Intent-based DEX/aggregator: users sign off-chain orders; competing "solvers" settle them in batch auctions with uniform clearing prices → MEV protection, gasless orders, coincidence-of-wants matching. Also MEV Blocker (RPC).
- November 2026 (CoW DAO recap, 3 Dec): volume $4.8B, 758,503 trades, 155.5k active wallets (108.2k new), 22.8% DEX-aggregator market share, #2 across supported chains. Cumulative $224.2B.
- Distribution push: B2B integrations — Aave V4 (position/loan swaps, leverage), Lido UI, Kamino Swap, SquadsX, Bitget/Trust/Base wallets. Native Solana launch + Robinhood Chain in Nov 2026.
- Organic vs incentive: solver competition is subsidised in COW (solver rewards, docs 3 Dec 2026). CIP-90 cut fees on correlated pairs/RWAs/tokenized stocks 0.3→0.0 bps (Nov) — buying share with lower take.

## Economics (DefiLlama, fetched 9 Dec ~14:35 CET)
- DAO revenue monthly ($M): Apr 1.41, May 1.01, Jun 1.76, Jul 0.84, Aug 1.09, Sep 1.21, Oct 1.29, Nov 1.83, Dec 1–8 1.65 (3-day volatility spike 3–5 Dec). Trailing ~ $16–20M/yr run-rate; 30d $3.16M.
- Aggregator volume monthly ($B): Oct 3.28, Nov 5.00, Dec 1–9 2.44.
- DefiLlama holders revenue: $0 every month (buybacks recycle into solver rewards).
- Costs: Service Agreement 2027 (CIP-91) 10.45M USDC; 2026 was 12.6M. Foundation budget 0.5M (CIP-92). → cash opex ≈ $11M/yr.
- Treasury (KPK Oct-2026 report, 11 Nov): AUM $23.01M (managed $17.65M mostly stablecoin lending/idle stables + 14.3% ETH LSTs; Defence Reserve $5.36M sDAI). Quarterly CIP-79 outflow $3.15M. AlphaGrowth 6 Dec shows $33.4M (probably includes DAO-Safe COW) — not used.
- Buybacks: target 120% of solver-reward emissions; bought COW goes to the buyback wallet → payouts safe for solver rewards (May-2026 forum post: since Apr-2024 buybacks 78.6M COW vs solver emissions 66.6M). Team grant CIP-83: 50M COW 4-yr stream + up to $15M stables to buy COW for team grants. Value-distribution mechanism: proposed May 2026 (burn of DAO-Safe COW matching emissions, 60–85M), "Q4 initiative" slipped (10 Sep), still not shipped by 25 Nov (community asks).
- Supply: total 1.0B; CoinGecko circulating 574.5M (price not read).

## Blind fair
- Operating cash after opex ≈ revenue $17M − $11M = ~$6M/yr, but solver subsidies + buyback recycling + team-grant market purchases consume it; **cash reaching COW holders today ≈ $0**.
- Treasury ~$23M (mostly stables) is a floor-ish asset but is the operating runway (~2 yrs at $11M/yr opex) and not distributable.
- Value = option on (a) a shipped burn/distribution mechanism and (b) revenue growth from Solana/B2B integrations. Assign 8–12x on a *potential* $3–5M/yr holder cash = $24–60M, plus partial treasury credit → **blind fair circulating mcap ≈ $45M (range $30–70M)**.

## PRICE (CoinGecko, last_updated 14:06 CET, pulled AFTER the blind fair; fair NOT revised)
COW **$0.08407**, circulating mcap **$48.3M**, FDV **$84.1M**. −15.5% 7d, −21.6% 30d, −57.6% 1y.
Vs blind fair $45M (30–70M): ≈1.07x → inside the range, near fair.

## Verdict: KILL (for now) / no lead
Real #2 aggregator with growing B2B distribution, but the token captures nothing today (holders revenue $0; buybacks recycle to solver rewards; burn proposal not shipped) and cash opex (~$11M/yr) eats most of ~$17M/yr DAO revenue. Price ≈ blind fair. Re-open if a burn/distribution CIP ships and is executed on-chain, or if mcap ≤ $30M with DAO revenue ≥ $1.5M/month.
