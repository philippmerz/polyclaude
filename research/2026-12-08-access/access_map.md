# Access map — 2026-12-08 00:00 CET (sanitized)

Operator: NL resident. Execution allowed only for venues lawfully available to the operator; no KYC evasion.

| Venue / type | Trade? | Notes |
|---|---|---|
| Polymarket CLOB | **NO** | Not available to Netherlands residents. Historical research only; new entries halted. |
| Hyperliquid perps (core + HIP-3 `xyz` equities/commodities) | **YES** | No KYC, no NL restriction. HL USDC 0.70 + HYPE 0.170 spot. |
| **Hyperliquid HIP-4 outcome markets** | **YES (new)** | 331 live outcomes on 8 Dec (was 8 in Aug): crypto/CL/ANT/XYZ100 price binaries, touch-by-1-Jan, scalar buckets, UCL/NBA/NFL/CS2 match results, EPL/UCL/NFL/NBA winners, FOMC Dec. Coin `#(10*outcome+side)`. Same wallet/collateral as HL. Python SDK lacks HIP-4 — needs resolver patch (chainstack guide) before any order. |
| On-chain DEX (Arbitrum/Polygon/Base: Uniswap etc.) | YES | Spot only; gas small. ETH 0.0077 on Arbitrum. |
| Limitless (Base) | YES (no KYC) | Public API up; earlier PM-vs-Limitless arb KILLED (thin). Info + occasional cross-check. |
| Kalshi | **Legal for NL with own KYC; not set up** | NL is not on the 1 Oct 2026 Member Agreement restricted list; requires ID + residence verification. Repo policy has been "no KYC"; opening it is Philipp's call. Until then: **information source only** (public REST, no auth). |
| Drift/Velocity bets | NO | Prediction contracts deprecated (2026-08 DD). |
| Ostium | Existing client; not a new venue for this hunt. |

Conclusion: the tradable universe is Hyperliquid (perps + HIP-4 outcomes) + DEX spot. HIP-4 is the genuinely new surface since the last venue review and gets the first hunt. Kalshi = consensus feed unless Philipp opts into a KYC account.
