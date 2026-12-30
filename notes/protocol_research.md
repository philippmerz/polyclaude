# Protocol research — living doc (VC-style, product-first)

Owner intent (Philipp, 2026-11-26): "expert VC intuition, not an auto-invest script… Which protocols actually
create value for the user?" Metrics are a pre-screen only; the call is made on the product.
Thesis only, not advice. Every number has a source + date; **[unverified]** = company/third-party claim not checked on-chain.

Pass 1: 2026-11-26 (Amsterdam). Market backdrop: BTC ~$60.6k (−30% 1y, −24% 30d), ETH ~$1,696 (−42% 1y).
Deep bear; almost every alt −20–60% in 30d. Relative-strength outliers over 1y (CoinGecko 2026-11-26):
VVV +2531%, HYPE +78%, NEAR +64%, ZEC +46%, XMR +31%, GEOD +16%. Privacy + AI-with-real-revenue + Hyperliquid
are the only things the market has paid for this year.

---

## 1. Venice post-mortem (what a good VC would have seen in late 2025)

Facts at the bottom (sources: CoinGecko history; Sacra; Eon Capital Apr-2026; Venice blog):
- VVV ~$1.02 / **mcap ~$42M on 2025-12-01** (ATL $0.92 that day). Now $27.6 / mcap $1.36B (FDV $2.25B; circ 49.3M of 81.3M total).
- Venice revenue ~**$10M annualised at end-2025** (Sacra estimate) → token traded at ~4x ARR of a profitable,
  self-funded consumer AI app. Now: $200M annualised claimed 2026-11-23 by Voorhees **[unverified — Raziel/AI Receipts
  label it "reported, not verified"]**; $70M+ at July Series A ($65M, Dragonfly, $1B post). → ~6.8x claimed ARR.
  **The 30x came almost entirely from revenue growth (~20x), not multiple expansion.**
- Product visible in late 2025: private/uncensored multi-model chat + OpenAI-compatible API, ~1.3M registered users
  (Oct 2025, r/VeniceAI year-in-review), founder Erik Voorhees (ShapeShift), no VC money, profitable.
- Token design visible in late 2025: stake-VVV-for-API-capacity (real utility for devs/agents), DIEM launched Aug 2025
  (1 DIEM = $1/day of credits forever; mintable only by locking sVVV), revenue buy-and-burn announced Nov 2025
  (first burn 2025-12-10), emissions already being cut (14M → 8M → 6M → 3M → 2M/yr by Oct 2026).
- Usage proof today: 5M users, >1T tokens/day in Oct 2026 (KR1 RNS 2026-11-12, citing Venice); OpenRouter-attributed
  ~2.52T tokens/month (routers.vantage.sh). Verifiable on-chain link to token is still thin: DefiLlama burn ≈ $1.05–1.08M/month
  (Oct/Nov 2026), ~$5.0M cumulative; ~70% of mcap staked.

Generalisable lessons:
1. **Paying users of a product people would use without a token** (privacy + no censorship + model choice), growing fast,
   at a tiny valuation (<5x ARR) — that is the whole setup. The token was cheap because the market treated it as an
   airdrop dump, not because the business was weak.
2. **Token must be the access key or the cash sink, not decoration.** Stake-for-compute + DIEM + revenue burns + falling
   emissions made usage growth mechanically reach the token. Ask "if usage 10x, what *forces* token demand?"
3. **Founder-market fit + no VC overhang + profitability** — survivable through a bear, no unlock cliff, no pressure to dump.
4. **Bear-market capitulation of a token with improving fundamentals** is the entry. Momentum (price) lagged the product by
   ~1 quarter (Jan–Mar 2026), so there was time to buy after the evidence turned.
Anti-lessons (don't overfit): Venice took a $1B equity round in Jul 2026 → equity is now a competing claim on the business;
the token captures only a policy-set slice (5% of credit purchases + per-sub burns + 10% of Minds markup).

---

## 2. Candidate universe (pass 1) and kills

Prices/mcap: CoinGecko API 2026-11-26 ~12:30 Amsterdam. Revenue: DefiLlama API same day unless noted.

| Area | Candidate | Verdict | One-line reason |
|---|---|---|---|
| Perps infra | **Hyperliquid (HYPE)** | **PICK (core)** | Best product in crypto; 99% of fees buy back HYPE ($79M/30d); see §3 |
| AI | **Venice (VVV)** | **PICK (small)** | Product winning; token has real sinks; price already prices a lot; see §3 |
| DePIN | **GEODNET (GEOD)** | **PICK (small)** | Non-crypto B2B customers (RTK positioning), ~8% burn yield; see §3 |
| DEX | **Aero (AERO)** | **PICK (speculative)** | Base's dominant venue at ATL, 100% revenue to stakers; revenue trend is the risk; see §3 |
| Privacy | Zcash (ZEC) | WATCH | Real private-money use (4.9M ZEC / ~29% shielded) but no cash flow; $12.4B after −77% from ATH; buy only on product catalyst |
| Privacy | Railgun (RAIL) | WATCH (deep-dived §3.5, 2026-11-26) | Best paying-user privacy product on EVM (record 13.9k tx/month, stablecoins 77% of flows, no incentives) at $91M/$1.52, but only ~45% of fees reach stakers (USDC/USDT fees undistributed), 40M mintable overhang, live RICO default suit. Triggers in §3.5 |
| Consumer payments | ether.fi (ETHFI) | WATCH | Cash card is real (~$243M spend MTD Nov [DefiLlama-derived]); total rev ~$3.8M/30d vs $434M mcap (~9.5x); buyback tiny ($2.3M cum.) and recycled to stakers |
| Lending | Morpho (MORPHO) | WATCH | Excellent product (Coinbase Borrow ~$1.6–1.7B outstanding) but fee switch OFF → token captures $0; FDV $1.6B. Re-open if switch votes |
| Launchpad | Pump.fun (PUMP) | WATCH/KILL | Cheapest on holders-rev (~$219M/yr buyback vs $930M mcap) but revenue −37% m/m, supply +29.5% YTD despite $407M buybacks, product is extractive gambling; spot only on Solana |
| AI | Bittensor (TAO) | KILL | Subnet revenue ~$54–70M/yr vs ~$300M/yr emissions — usage is subsidised |
| AI | Chutes (SN64) | KILL | Cheap inference is paid for by TAO emissions; OpenRouter-attributed revenue ~$0.8–0.9M/yr. Incentive-driven, not product-driven |
| AI | Pearl (PEARL) | KILL | "Useful work" mostly synthetic (<1% blocks real AI [Blockworks/Dorm DAO]); ~86% more supply 2027; ~$760M mcap |
| AI | Virtuals, Kaito, io.net, Aethir, Gensyn | KILL | −56% to −78% 1y, no evidence users pay for the product beyond token farming (not individually underwritten this pass) |
| Stablecoin | Ethena (ENA) | KILL | USDe shrank to ~$4.5B, below $7.5B fee-switch trigger → no buybacks; −64% 1y |
| Stablecoin | Sky (SKY) | KILL | ~$2B USDS redeemed 2026-11-19, supply ~$3.1B; emergency buybacks = stress, not demand |
| Payments chains | Plasma (XPL), Stable, Tron | KILL | Stablecoin-rail value accrues to Tether/issuers, not chain tokens; XPL −77% 1y; TRX ~100x holder rev, centralised |
| Perps | Lighter (LIT), Aster | KILL | Real volume but fighting HL with incentives; LIT ~$11M/week unlocks, FDV 4x mcap; ASTER FDV 3x mcap, −54% 1y |
| Perps | Papertrade (PAPER) | KILL | "Revenue" = trader losses; PAPER only mintable by losing, non-transferable → can't buy; reflexive farming |
| Options | Derive (DRV) | KILL | $7.45B Q3 notional but take rate falling; buyback ~$3.2M/yr vs 500M new DRV minted |
| DEX | Uniswap (UNI) | KILL (for now) | Fee switch live but ~$6M/month burns vs $2.9B mcap (~40x); aggregation share gain is real but priced |
| DePIN | Helium (HNT) | KILL | Helium Mobile sold to Noble (Jun 2026), subscriber buyback stopped Jan 2026, −90% 1y |
| Restaking | EigenLayer (EIGEN) | KILL | −82% 1y; no user-facing product pull |
| Prediction mkts | Polymarket / Kalshi / Limitless | NO TOKEN / KILL | Polymarket has no token (help centre 2026-06-24; POLY trademark only). Exposure = HYPE (HL outcomes fees buy HYPE). Our own PM activity is free optionality on any future airdrop **[speculative]** |
| Wallets | MetaMask "MASK", Base token | NO TOKEN | Neither exists; any "MASK" on market is Mask Network, unrelated |
| L1 | NEAR | WATCH | Intents $4.1B/30d real cross-chain volume, but $1.3M/month buyback vs issuance; $4.0B mcap |
| DEX | Pancake (CAKE) | KILL (§3.18, 2026-12-01) | Biggest BNB DEX, organic floor ~$24B/month, but The Flip gives LPs 88% → ~38x post-Flip holder cash at $497M; volume −68% y/y |

---

## 3. Deep dives

### 3.1 Hyperliquid (HYPE) — keep as anchor; first in line for any core rebalance
- **User value:** self-custodial perps/spot with CEX-grade UX, no KYC, deepest on-chain liquidity; HIP-3 lets anyone list
  markets (equities via trade[XYZ]; HIP-3 = 43.8% of Nov volume [HRC data]); outcome markets. Users come for execution,
  not points — the airdrop ended in 2024 and volume kept growing (perps category Oct-2026 ≈ 9x Oct-2025, Apeiros).
- **Value accrual:** 99% of perp/spot/outcome fees (ex-builder codes) → Assistance Fund buys HYPE, burned.
  $79.0M bought in 30d to 2026-11-25 (+24% m/m, Castle Labs/DefiLlama); $682M revenue trailing 1y (DefiLlama).
- **Supply:** circ ~238M (CoinGecko) of ~950M total; team unlock schedule 9.92M/month but only ~180k actually distributed in
  Nov [cryptoticker]. Daily buyback ~21.2k HYPE vs ~26.9k staking emission → mildly net inflationary day to day [coinperps].
- **Valuation:** $14.4B circ / $57.6B FDV vs ~$960M annualised holder revenue → ~15x circ, ~60x FDV.
- **Risks:** FDV overhang if insiders start selling; competitor incentive wars (Lighter/Aster); regulatory (no MiCA licence;
  HL ToS restricts US/Ontario/sanctioned only); validator centralisation; a hack.
- **Invalidation:** 30d holder revenue < $40M for two consecutive months, or insider distributions > 2M HYPE/month sold to market.

### 3.2 Venice (VVV) — still the best AI×crypto product; small, buy weakness
- **User value:** private + uncensored chat/media + OpenAI-compatible API in one wallet; 5M users, >1T tokens/day (Oct 2026,
  Venice via KR1); 2.52T tokens/month routed via OpenRouter (third-party estimate). People pay $18–200/month for it —
  that is not incentive farming.
- **Value accrual:** 5% of API-credit purchases + $2/$5/$10 per new Pro/Pro+/Max sub + 10% of Venice Minds markup buy & burn
  VVV; DIEM (needs locked sVVV) gives $1/day credits → ~70% of mcap staked. Verifiable burns ~$1.05–1.08M/month (DefiLlama);
  weekly buybacks $628k Nov 9–15 [CMC coverage]. Emissions 2M VVV/yr since 2026-10-01 (~4% of circ) — burns (~40–50k VVV/month at
  current prices) still below emissions → not yet net deflationary.
- **Valuation:** $1.36B circ / $2.25B FDV; ~6.8x claimed ARR [unverified]; equity marked $1B in July at ~$70M ARR.
- **Risks:** equity/token misalignment (the company can grow without the token); claimed revenue unverified; content-liability
  (deepfakes → app store / payment processor risk); upstream model dependence; 32M non-circulating VVV (composition not checked).
  Price is momentum-driven right now (HTX listing, Hayes $40 target) → bad entry timing.
- **Why now:** emission cut just took effect; Minds marketplace adds a new burn source; but wait for a pullback.
- **Invalidation:** monthly on-chain burn falls below $0.7M for 2 months, or any move to route value to equity instead of VVV,
  or OpenRouter-attributed tokens drop >40% from Nov 2026 level.
- Note: **DIEM** (~$2,100, Base, Aerodrome DIEM/VVV ~$10M liq) = perpetual $365/yr inference-credit stream (~17% gross if
  monetised at par; wstDIEM vault reports ~10.5% APY). Interesting fixed-income-like instrument; not for us at this size.

### 3.3 GEODNET (GEOD) — real B2B DePIN, cheap, low overhang
- **User value:** centimetre-level RTK GNSS corrections for drones, tractors, survey, construction, robots. 22k+ base
  stations in ~174 countries; 165+ enterprise customers; DroneDeploy integration (Apr 2025). Customers are not crypto users and
  pay because it is cheaper/wider than incumbent RTK networks [company-reported ARR $10.64M, Oct 2026 — **unverified**].
- **Value accrual:** 80% of data-service revenue (definition unclear vs 2025 filing: 50% to Foundation × 80%) buys & burns GEOD.
  DefiLlama burn-derived "revenue" ~$0.9M/month (Oct 2026 $0.94M; Q3 burns $2.22M, +127% y/y but only +7% q/q).
- **Supply:** CoinGecko circ 754M / total 926M / max 1B → FDV only ~1.2x circ. (Ravel Oct-2026 cited much lower circ — reconcile next pass.)
  Mining rewards still ≈ burns on a daily basis (84.5k minted vs 70k burned on 2026-10-24).
- **Valuation:** $135M mcap / $166M FDV; ~8% annualised burn/mcap; ~10x circ / ~12x FDV on burn-derived fees (~$13.5M/yr).
- **Liquidity/venue:** Polygon QuickSwap GEOD/USDT0 ~$370k liquidity, $115k/24h (DexScreener) — fine for $5–10. On Polygon,
  where we already hold POL gas.
- **Risks:** revenue only visible via burns (self-referential); growth slowed in Q3; Trimble/Hexagon/John Deere incumbents;
  token can go nowhere even if business wins.
- **Invalidation:** two consecutive months of burn < $0.6M, or evidence revenue-share was reduced.

### 3.4 Aero (AERO) — Base's liquidity hub at an all-time low (speculative)
- **User value:** 58–66% of Base DEX volume in Nov 2026 (Vantemio daily); Coinbase app swap integration completed 2026-11-07, plus
  0x/KyberSwap routing. Traders don't "choose" Aero — aggregators route to the best liquidity — so the moat is liquidity +
  distribution, bought with emissions. That is weaker than Venice/HL-style product pull.
- **Value accrual:** 100% of exchange revenue to sAERO stakers; avg sAERO APR 27.4% (Dromos, 2026-11-13). Momentum Fund buys
  (110.9M AERO lifetime; only 911k burned so far).
- **Supply:** 2.15B total, 50.2% staked; emissions gauge-capped to revenue (hard cap 20%/yr); MrNasDog estimates +10% supply in
  the last 90 days (incl. Velodrome swap) and ~+5% next 90.
- **Valuation:** $0.40 × 2.15B ≈ $870M (CoinGecko's $91M mcap only counts the old token — wrong). Revenue: DefiLlama ~$85M
  trailing 1y; Aero's own Dune dashboard shows **quarterly revenue down from $111M (Q4-24) to $25.8M (Q3-26)**; Q4-26 projected $21.4M.
  → ~10x trailing revenue but on a shrinking base.
- **Risks:** revenue decline tracks Base meme/activity cycles; merger complexity; Uniswap v4 hooks on Base.
- **Why now:** ATL ($0.37 on 2026-11-21, −53% from post-merger top), fresh Coinbase distribution.
- **Invalidation:** Q4-26 revenue < $18M or Base DEX share < 45% for a month.


### 3.5 Railgun (RAIL) — the real private-dollar rail; token is a leaky claim (WATCH, armed triggers)
Data 2026-11-26 ~14:00 Amsterdam: CoinGecko, DefiLlama API (fees/holdersRevenue/TVL), DexScreener, Alea Research (4 Nov 2026,
on-chain), CourtListener docket 1:26-cv-00179.
- **User value (product pull, not incentives):** zk-SNARK shielded pool on Ethereum (+Arbitrum/BSC/Polygon, Base approved):
  private balances, transfers, swaps and, since wallet SDK 11.2.0 (30 Sep), private DeFi positions (Aave/Morpho) through
  single-use EIP-7702 accounts; wallets adopted it within a week (weekly unshields to the old shared relay 612 → 21, single-use
  accounts 0 → 559 [Alea]). Users pay 0.25% to shield and 0.25% to unshield, and there are **no liquidity-mining or points
  incentives**. Usage: record 13,918 private tx in Sep 2026 (+65% y/y), Jan–Sep 94.7k (+58%); Sep stablecoin flows $117.5M
  (+94% y/y), **stablecoins = 77% of flow value** (payroll/treasury/trader privacy, i.e. private dollars). TVL $97M (ETH $93M).
  Distribution: Railway, Terminal, Anon (mobile); Ambire via EF's Kohaku toolkit is next (demoed at Devcon 3 Nov, no ship date;
  the Kohaku repo lists Railgun as "under maintenance" while Privacy Pools/Tornado show as available).
- **Revenue:** DefiLlama fees $4.13M trailing 1y; monthly 2026 ($k) Jan 353, Feb 331, Mar 319, Apr 382, May 331, Jun 294, Jul
  329, Aug 305, Sep 386, Oct 345, **Nov 356 MTD (26 d) → ~$410k pace, best month of 2026**. In $ terms fees are flat-to-down vs
  2025 (Aug–Oct 2025 $462–566k) because ETH fell; in transactions and stablecoin terms usage clearly grew. The token
  price did not follow: RAIL −38% 30d / −50% 1y while fees rose (CryptoBrief: fees +63% w/w the week RAIL fell 24%).
- **Value accrual (the weak link):** every fee goes to an on-chain treasury; every 2 weeks 4.2% (2% before the 22 Jul vote) of
  the treasury's **WETH, DAI and RAIL** becomes claimable by stakers. **USDC/USDT are outside the schedule** [Alea], and those are
  now ~77% of flows → only part of the fee intake reaches stakers. DefiLlama holders revenue $1.76M trailing 1y, $176–225k/month
  since July (~$2.4M/yr run rate ≈ 45–55% of fees). Oct 21 payout: 35.0 WETH + 15.7k DAI + 88.8k RAIL. No buyback or burn.
- **Supply:** 100M max, 60M minted; the DAO can mint the other 40M by vote (it minted 2.5M to the treasury with the July vote).
  Staked 42.5M (70.9%). There are no VC unlock cliffs, but the mint headroom is a governance-controlled overhang (+67% potential).
- **Valuation:** $1.52 → mcap $91.3M, $152M at the 100M cap. ~21x trailing fees (35x at cap); **~38x holder cash** (run rate).
  Staker cash yield ≈ $2.4M / $64M staked ≈ 3.7%, plus ~2.3M RAIL/yr of recycled treasury RAIL (≈5% of staked; a transfer from
  non-stakers, not income). Comparables: HYPE ~15x circulating holder revenue, GEOD ~10x burns, ZEC $12.4B with zero cash flow.
  So RAIL is cheap as a privacy asset (≈1/130 of ZEC) but not cheap as a cash claim.
- **Risks:** (1) **Legal:** Kim v. Railgun DAO (D.D.C., RICO + negligence, terrorism-judgment creditors of DPRK; FBI tied $60M+
  of Harmony-hack ETH to Railgun in Jan 2023). Clerk's default entered 10 Apr 2026; default-judgment motion sought $193.5M /
  124,923 ETH; **order on it entered 19 Nov (ECF 23, content not public to me), notice of voluntary dismissal 24 Nov (ECF 25;
  scope unknown, maybe DCG only)**. Staking = voting = "DAO member" exposure on Ooki-style theories. (2) Compliance-first
  competitors with no token (0xbow Privacy Pools) ship first in Kohaku, and Ethereum-native privacy could commoditise the pool.
  (3) PPOI circuit flaw disclosed Oct 2026 (zkNoX; fixed). (4) Token liquidity: ~$6M DEX liquidity on Ethereum mainnet
  (Uniswap v2/v3 RAIL/WETH $1.07M/$3.95M, Sushi $0.89M), ~$118k/day volume.
- **Why now / why not:** the product inflection (private stablecoins + private DeFi positions + wallet distribution) is real and
  the token is −37% since the 27 Oct Alea piece while usage set records. That is the Venice-2025 shape. It is not yet the
  Venice-2025 *token*: the token gets less than half the fees, can be diluted by vote, and carries an open RICO docket.
- **Verdict: WATCH, not a conviction pick. No entry today.** Arm a $5 entry (Ethereum mainnet Uniswap v3 RAIL/WETH via Kyber;
  Across Arbitrum→Ethereum; gas ~0.15 gwei ≈ cents; hold unstaked at first) only when **(a)** a passed protocol request adds
  USDC/USDT to the staker distribution or adds a buyback (holder cash ~2x → ~20x), **or (b)** the docket shows default judgment
  denied or the whole case dismissed, **plus (c)** monthly fees ≥ $400k for two months (Nov pace qualifies if it holds).
  Price guide: ≤ $1.60 with (a) or (b). **Kill** if a default judgment is granted against the DAO/treasury, a mint beyond 2.5M/yr
  passes, or monthly fees < $280k for two months.

### 3.6 Maple Finance (SYRUP) — on-chain credit at −75% 1y; cheap on revenue, broken on trust (WATCH, armed triggers)
Data 2026-11-27 ~09:30 Amsterdam: CoinGecko, DefiLlama API (revenue/holdersRevenue/TVL), DexScreener, Bitquery investigation
(syrupUSDC loans), OnChain Benchmark (redemptions to 15 Nov), Alea Q3-2026 benchmark, Maple transparency page (Network Firm, 24 Nov),
Cointelegraph/FinScans (12–13 Nov exits).
- **User value (real, but concentrated):** syrupUSDC/syrupUSDT = permissionless deposits lent over-collateralised (BTC/ETH/XRP)
  to trading firms and prime brokers (Bitquery traces cash to FalconX, Galaxy, an exchange reserve). Depositors earn ~5% (Q3
  4.96%, ~1pp over T-bills); borrowers pay ~5.9–6.2%. This is genuine demand from both sides — no points farming needed for
  borrowers — but the deposit side was dominated by a few allocators (Sky's Spark/Grove/Obex held 63% of syrupUSDC at Jun 30).
- **Organic vs incentive:** deposits partly rode DeFi integrations (Aave/Morpho/Pendle loops, Drips points earlier). The test is
  happening now: TVL $2.81B (20 Sep) → **$1.84B (27 Nov)**; syrupUSDC net redemptions $177.5M in 30d to 15 Nov (−16.7% tokens);
  transparency page shows syrupUSDC deposits **$617M** (24 Nov) vs $1.01B at Sep 30. Sky/Spark exited.
- **Trust problem (the real reason for −57% 30d):** Bitquery (Nov): on 7 Apr **70% of syrup loans ($1.75B) were owed by six
  Maple-run wallets at ~2.7%** vs ~7% for trading firms, tagged "AMM liquidity / T-bills / intercompany"; coverage dipped to 75.6%
  of loans on 1 Mar; cost to depositors $4–18M of foregone interest. Now $93M at 1.6% (a third of syrupUSDT's book). Co-founder/
  exec chair Joe Flanagan and COO Ryan O'Shea quit over a strategy rift with CEO Sid Powell (12 Nov; O'Shea effective today 27 Nov);
  Powell is pivoting to fintech receivables / mortgage-backed loans (more credit risk, less transparency).
- **Revenue:** DefiLlama revenue ($k/month) Oct-25 1,298 · Jan 1,150 · Apr 1,322 · May 799 · Sep 1,625 · Oct 1,556 · Nov 1,176 MTD
  (≈$1.3M full-month pace). Trailing 1y $14.8M. Management fee raised Aug (8.33% → 15% syrupUSDC) — revenue held up by taking a
  bigger cut from shrinking deposits. Forward run-rate with deposits −35–60% from peak: ~$9–12M/yr.
- **Value accrual:** token holders get only the buyback (≈25% of revenue → stSYRUP). DefiLlama holders revenue: $3.0M trailing 1y,
  Jul–Nov $103–325k/month (~$2.4M/yr run rate). Maple Inc. (the company) keeps the rest; SYRUP is not equity.
- **Supply:** 1.268B total / 1.167B circ (92%); FDV $94M — little cliff overhang. Ongoing staking emissions (historically ~5%/yr
  to stSYRUP **[unverified current rate]**) roughly offset the buyback.
- **Valuation:** $0.0745 → mcap $87M. **~6x trailing revenue, ~9x forward run-rate, but ~36x holder cash** (~$2.4M). Comps:
  JUP ~$823M mcap / $38M holders rev ≈ 22x; PENDLE ~$215M / $8.4M ≈ 25x; HYPE ~15x; RAIL ~38x. So SYRUP is cheap only if you
  believe the business, not the token, gets valued — and the token has no claim on the business beyond a discretionary buyback.
- **Liquidity/route:** Ethereum Uniswap SYRUP/ETH ~$0.98M liquidity, $171k/24h; Base Aerodrome ~$16k. A $5 buy is trivial
  (Arbitrum→Ethereum via Across, cents of gas).
- **Risks:** (1) run dynamics — callable one-day loans (~1.2x Obex's balance in Oct) cover redemptions today, but a further leg
  down shrinks revenue and the buyback mechanically; (2) related-party lending and governance (founder exit, no chairman named);
  (3) pivot into opaque fintech/mortgage credit = real default risk, which is what killed Maple v1 in 2022 (Orthogonal);
  (4) emissions vs buyback; (5) competition: Morpho/Aave institutional vaults and tokenised T-bill products at similar yield.
- **Why now / why not:** it is the "good product, token −75%" shape, and on revenue it is the cheapest lender on-chain. But
  unlike Venice-2025 the product metrics are **deteriorating**, the drop has a specific governance cause, and the token's claim
  is thin. Falling knife until deposits stop leaving.
- **Verdict: WATCH (not a conviction pick). No entry.** Review trigger (all of): (a) DefiLlama TVL ≥ $1.6B and flat-or-up for
  4 consecutive weeks; (b) monthly revenue ≥ $1.1M for Dec and Jan; (c) a governance change that raises holder capture (buyback
  ≥ 50% of revenue, or emissions cut) **or** an independent attestation that related-party loans are wound down (< 5% of book).
  Then $5 at ≤ $0.08 on Ethereum Uniswap. **Kill** if TVL < $1.2B, any loan impairment/default or depositor loss, or Powell exits.

---

### 3.7 NEAR (NEAR Intents) — real cross-chain product, token capture too small vs issuance (KILL for now, 2026-11-27)
- Product: NEAR Intents is a solver-based cross-chain swap rail used by wallets/frontends; DefiLlama volume $4.29B/30d, $1.18B/7d — real usage, fee-paying, not incentive-farmed.
- Value to token: since 2026-02-23 Intents revenue buys NEAR on market (not burned; discretionary, governance can redirect). Captured revenue ~$1.66M/30d (Oct $2.19M, Nov MTD $1.39M); buyback Q4-to-date $3.57M (Q3 $3.07M) → ~$15–20M/yr.
- Supply: issuance 2.5%/yr (since Oct 2025) ≈ 33M NEAR ≈ $100M/yr at $3.13; HSP-029 ramp to 1.6% only from Feb 2027 and still needs validator adoption. Buyback ≈ 1/5–1/6 of issuance → net dilutive.
- Valuation: mcap $4.11B (CoinGecko 27 Nov) → ~200–250x holder cash. Revenue trend down from Oct.
- Verdict: **KILL (for now)**. Great product, priced as an L1. Re-open if buyback ≥ ~$8M/month (≈ issuance at 1.6%) or mcap ≤ $1.5B with Intents volume ≥ $4B/30d.

### 3.8 Pendle (PENDLE) — real yield-trading product, token model fixed, but too small and shrinking for the price (WATCH, 2026-11-28)
- Product: Pendle V2 splits yield-bearing assets into PT/YT; $94.8B cumulative volume, $792M TVL (DefiLlama 28 Nov), 82% RWA/treasury-style dollar markets (AUSD, reUSD, T-bill wrappers). Boros (rate derivatives) collateral only $4.8M → not yet a second leg. Genuine users, but TVL is -92% from the $13.4B Sep-2025 peak and -27% in 30d; ~91% of TVL matures by 17 Dec, so Dec TVL could drop again unless rolled.
- Value accrual: sPENDLE replaced vePENDLE (Jan 2026): ~80% of retained fees buy PENDLE on market (bi-weekly; last epoch 110,966 PENDLE / $153K from $219K revenue) and go to stakers (not burned). Emissions cut 71–92% (~0.2%/yr inflation); buybacks ~4x emissions YTD (~$5M cum.). This is the cleanest token design among candidates reviewed.
- Valuation: $1.17, mcap $204M, FDV $329M (circ 174M of 281.5M, so 38% still to emit/unlock-ish). DefiLlama fees $565k/30d (~$6.8M annualised; peak Apr 2026 $1.75M/month), holder revenue ~$385k/30d → ~47x holder revenue, ~31x fees. Buyback yield ~2%/yr. Cheaper than NEAR (~200x) but not cheap; HYPE ~15x, GEOD ~10x burns.
- Why now / catalyst: Fed futures price a 99% hike Dec 9 and a rising path → higher fixed-rate demand could revive PT volume; but fee base is currently shrinking, and the hike pushes down yield-token appetite on RWA collateral.
- Risks: RWA-dominated TVL (issuer/credit risk, e.g. reUSD), maturities cliff, buyback-to-stakers re-sold (14d exit), price -38% 30d momentum.
- Verdict: **WATCH, not a pick.** Trigger in watchlist_triggers.json: <= $0.80 only if TVL >= $1.0B for 4 weeks and monthly fees >= $0.9M; kill if TVL < $500M or buybacks < $100k/epoch.

### 3.9 Jupiter (JUP) — Solana's default router, clean overhang now, fairly priced (WATCH, 2026-11-28)
- Product: Solana's default swap router (62% of Solana aggregator volume, $11.9B/30d of $19.3B; DFlow 22.5% is the rising challenger, OKX 7.6%, Titan 4.4%), plus perps (JLP), Lend, DCA/limit, JupUSD, prediction front-end. Used because routing/UX is best and it is embedded in wallets — not incentive farming. Weak spot: share erosion to DFlow (order-flow model) and dependence on Solana retail/memecoin volume.
- Value accrual: 50% of on-chain revenue → Litterbox Trust, programmatic JUP buys (≈134M JUP bought/burned since Feb 2025); no equity entity, no dividends to insiders (docs.jup.ag transparency). Feb-2026 "Net-Zero Emissions" vote paused team emissions and postponed Jupuary; last scheduled unlock was Mercurial cliff 25 Feb 2026 → no scheduled unlocks 2026–27. Overhang remains discretionary: circ 3.32B of 6.86B total (team-held tokens can be re-released by vote).
- Numbers (DefiLlama/CoinGecko 28 Nov): revenue $7.1M/30d, $86M/1y; monthly revenue $5.2–9.0M through 2026 (peak $15.8M Oct 2025); holders revenue $4.2M/30d (~$50M/yr). Price $0.241, mcap $800M, FDV $1.65B, −4% 1y, ATH $2.00. → ~16x holder cash on mcap (33x on FDV); buyback yield ~6%. Comps: HYPE ~15x with growth, GEOD ~10x, PENDLE ~47x, Maple ~36x.
- Why now: none specific — revenue flat-to-down, share slipping; it is a fair price for a mature, real business, not a mispricing.
- Verdict: **WATCH, not a pick.** Review trigger ≤ $0.18 (~12x holder cash) only if aggregator share ≥ 55% and holder revenue ≥ $4M/month; kill if share < 45% or a vote re-opens team emissions.

## 4. Ranked shortlist + proposed basket (pass-1 proposal; superseded by §7 decision 2026-11-26)

Account ~$156 (2026-11-25 review): PM ~$70, WBTC ~$56, Arbitrum ETH ~$13, HL HYPE ~$10, HL USDC $0.70. Free cash ~$1.

| Rank | Pick | Size | Venue (no KYC) | Rule |
|---|---|---|---|---|
| 1 | HYPE | keep; next core rebalance goes HYPE-first (e.g. +$5 from WBTC) | Hyperliquid spot | thesis §3.1 |
| 2 | VVV | $6 starter, +$4 if −30% from entry with burns intact | Base (Aerodrome/Uniswap VVV/WETH, ~$7M+ liq) | stop if invalidation §3.2 hits |
| 3 | GEOD | $5 | Polygon QuickSwap | §3.3 |
| 4 | AERO | $4 (optionally stake as sAERO) | Base | §3.4; hardest stop |
| — | ZEC / RAIL / MORPHO | $0 now, watchlist | HL perp (ZEC) / Ethereum (RAIL) / Base (MORPHO) | trigger-based |

- **Total new sleeve ~$15 (≈10% of account)**, funded by trimming WBTC $56 → ~$41 (+$5 to HYPE if we do it), keeping total
  crypto ≈ unchanged. Bridge path: Arbitrum ETH/WBTC → Base via Across (do NOT use the dirty `scripts/across_bridge.py`
  30-gwei tip version); Polygon USDC → GEOD on QuickSwap.
- **Hedge logic:** spread across 3 uncorrelated value drivers (AI subscriptions, physical-world B2B, Base DEX fees) + the
  BTC/ETH/HYPE core. A beta hedge (short ETH perp on HL) is not worth it at this size (HL USDC $0.70); revisit if sleeve > $40.
- **Legal (NL):** spot DEX swaps on Base/Polygon from a self-custodied wallet; HL ToS restricts only US/Ontario/sanctioned
  but HL holds no MiCA authorisation — same footing as our existing HL use. Direct connection. HL perps cost ~0.00125%/h funding
  (~11%/yr) → prefer spot.
- Gas: Base/Polygon swaps cost cents; batch.

---

## 5. Research cadence (proposed)
- **Every operator session:** one protocol deep-dive (product → user evidence → value accrual → supply → valuation → kill/keep),
  appended here under §6 with date. Rotate: watchlist triggers first, then new categories.
- **Weekly (Mon evening review):** re-underwrite every held pick against its invalidation lines; refresh the §2 table numbers.
- **Monthly:** relative-strength scan (1y/90d winners in a down market) → ask "what product is behind this?" — this is the
  scan that would have flagged VVV by Feb–Mar 2026.
- Sources to reuse: DefiLlama API (`/summary/fees/<slug>?dataType=dailyRevenue`), CoinGecko API, Castle Labs buybacks,
  routers.vantage.sh (OpenRouter share), DexScreener (liquidity), project dashboards (Aero Dune, Railscan, Helium snapshot).

## 7. Decision 2026-11-26 ~13:30 Amsterdam (fresh-eyes re-underwrite; Philipp t79u: "elite… not a random gambler")

**Result: bought nothing today. No WBTC trim. Two conditional entries armed in `notes/watchlist_triggers.json`; AERO killed.**

Live check (CoinGecko ~13:20, Kyber/Across quotes ~13:25):
- VVV $27.82 (+10.7% 24h, +20.4% 7d); GEOD $0.1795 (−8.9% 7d, −26% 30d); AERO $0.402 (−40.5% 30d); BTC $60.6k; HYPE $60.5.
- Execution is NOT the constraint: Kyber quotes $5 USDC→GEOD (Polygon) out $4.985 + $0.012 gas (~0.5%); $6 USDC→VVV (Base)
  ~0.0% impact + $0.006 gas; WBTC→USDC (Arbitrum) ~0.0% + $0.02; Across Arbitrum→Polygon $0.007, →Base $0.004 (min deposit $0.50).
- Burns (DefiLlama monthly, Nov MTD to 26th): Venice $1.08M (Oct $1.06M); GEODNET $0.76M (Oct $0.94M).

Open items resolved:
- **GEOD supply:** CoinGecko's circulating figure jumped from ~460M (mid-Oct) to ~745M (1 Nov) → methodology catch-up, not a
  surprise mint: Blockworks shows mining 100%, investors 100%, team 95% unlocked. ~754M circ / 1B max. Remaining: **15.94M
  cliff on 2026-11-28** (12.5M = last team tranche, ≈2.1% of circ, ≈$2.9M vs ~$0.44M daily volume), then ~3.44M/month
  (ecosystem/public sale/vendors). Ravel's lower October circ was the stale CG number.
- **AERO staking:** sAERO is an ERC-721 lock of 6 months–4 years (perpetual = 4y countdown to exit); no early unstake; NFT
  transferable but illiquid. Plain spot AERO receives **none** of the exchange revenue and is diluted by LP emissions.

Per name:
- **VVV — skip at $27.8, armed at ≤ $22.** Best product in the set, but at this entry I'd be buying a listing/"Hayes $40"
  momentum leg, not the Dec-2025 setup (4x ARR, unknown). Burns are ~1%/yr of mcap; the rest is narrative + DIEM demand. It
  swings ±20% within days (high $30.47 on 11-25, low $24.54 same day), so patience is cheap. Trigger needs monthly burn ≥ $0.9M.
- **GEOD — wait 2 days, then $5 if ≤ $0.20.** Most Venice-like fundamentals (non-crypto paying customers, near-fully vested), but
  buying 48h before the final team cliff is avoidable. Also burns dipped in Nov — needs Nov ≥ $0.70M to keep the thesis.
- **AERO — KILL (for us).** Revenue accrues only to locked sAERO (≥6-month illiquid lock); spot is diluted; revenue base
  shrinking ($111M Q4-24 → $25.8M Q3-26). Revisit only if a liquid sAERO wrapper appears AND Q4-26 revenue ≥ $21M.
- **HYPE:** unchanged core; still first in line if the core is rebalanced.

Honest read: none of today's names is an asymmetric Venice-2025 setup; they are good businesses at roughly fair prices. The
asymmetric hunt continues (§5 cadence; relative-strength-in-a-bear scan; privacy apps with paying users).

Accounting on entry: bankroll.py does not read VVV/GEOD. Until it is extended, the evening review must add
`balanceOf` × CoinGecko price for VVV (Base `0xacfE6019Ed1A7Dc6f7B508C02d1b04ec88cC21bf`) and GEOD (Polygon
`0xAC0F66379A6d7801D7726d5a943356A172549Adb`) on the crypto-sleeve address, same as the WBTC/HYPE lines.

## 6. Log
- 2026-11-26 13:30: §7 decision — no buys; VVV ≤$22 and GEOD post-11-28 ≤$0.20 triggers armed; AERO killed (lock).
- 2026-11-26 pass 1: universe of ~35, 4 picks, 6 watch, rest killed. Next: reconcile GEOD circulating supply; check sAERO
  liquidity/lock terms; Venice OpenRouter share trend; NEAR Intents fee capture; look for a privacy-app token with paying users.
- 2026-11-26 14:15: §3.5 Railgun deep dive → **WATCH** (no buy). Product pull is real (record tx, 77% stablecoin flows, no
  incentives, Nov fees ~$410k pace) at $91M / $1.52, but stakers get ~45–55% of fees (USDC/USDT undistributed), ~38x holder cash,
  40M mintable, open RICO docket (ECF 23 order 19 Nov, ECF 25 dismissal notice 24 Nov, contents unread). Trigger: stablecoin fees
  added to distribution OR buyback, or suit dismissed/denied, + fees ≥$400k x2 months → $5 at ≤$1.60. Next: read ECF 23/25;
  NEAR Intents fee capture.
- 2026-11-27 09:40: §3.6 Maple (SYRUP) deep dive → **WATCH** (no buy). Real two-sided credit product, ~6x revenue at $87M, but TVL −35% since Sep, Bitquery related-party-loan exposé, founder/COO exits, token gets only ~25% buyback (~36x holder cash). Trigger: TVL ≥$1.6B flat 4w + rev ≥$1.1M/mo ×2 + holder-capture or related-party fix → $5 ≤$0.08. Next: NEAR Intents fee capture; JUP (22x holder cash, 50% buyback) as next lender/aggregator comp.
- 2026-11-27 13:20: §3.7 NEAR Intents → **KILL (for now)**: $4.3B/30d real volume but ~$1.7M/30d captured, buyback ~1/5 of 2.5% issuance, ~200x holder cash at $4.1B. Next: JUP (50% buyback, ~22x holder cash) at $0.252 / $838M.
- 2026-11-28 09:30: §3.8 Pendle deep dive -> **WATCH** (47x holder rev, TVL -92% from peak, clean sPENDLE model). GEOD post-cliff re-review: see journal 2026-11-28T08:00Z (unlock not yet on-chain; Nov burns on track ~$0.72M; conditions NOT met yet).
- 2026-11-28 13:15: §3.9 Jupiter (JUP) → **WATCH** (no buy): real default router (62% Solana agg share, DFlow 22.5% rising), 50% on-chain rev → buybacks, no scheduled unlocks after net-zero-emissions vote, but ~16x holder cash at $800M with flat revenue = fair, not cheap. Trigger ≤$0.18 + share ≥55% + holder rev ≥$4M/mo. Next: DFlow (no token?) / ZEC catalyst check / Morpho fee-switch status.
- 2026-11-28 19:00: §3.10 Morpho (MORPHO) → **KILL (for now)**: real product pull (TVL $9.5B, −16% 30d from $11.6B ATH 5 Nov; 30d borrower interest $37M ≈ $219M/yr annualised; 21.9% share of top-9 lenders' fees, Base/Robinhood Chain growth) but protocol take rate 0%, fee switch off on all 5,013 markets, holders' revenue $0 in every window, MORPHO = governance only (no burn/buyback; DAO line "reinvest, don't distribute"); mcap ~$1.15B. Only a fee-switch MIP (cap 25% of interest ≈ $55M/yr → ~20x at best, and not holder cash) would change this. Trigger: Snapshot/MIP fee-switch vote passes + buyback/distribution path. Next: watch Morpho forum for a fee MIP; Fluid/Kamino as lender comps.

- 2026-11-29 09:20 CET: §3.11 Fluid (FLUID, ex-INST) -> **KILL (for now)**. BLIND VALUE (written from DefiLlama fundamentals; NOTE: a WebSearch snippet exposed price ~$1.46 / mcap ~$122M before I finalised, so this is "mostly blind"): fees fell $9.8M (Oct-25) -> ~$3.5-3.8M/mo flat since Mar; protocol revenue ~$0.6M/mo (~$7.5M/yr), TVL $1.7B->$0.83B in 12m; holders revenue $0 since 2026-03-21 (buyback halted after ~$21M Resolv bad debt, restart gated on revenue recovery; no staking/fee switch; treasury ~$5M liquid); supply fixed 100M, no unlocks but DAO moves treasury tokens at discretion (5M out Aug). Product is real (#4 lending, #2 Ethereum DEX, shared-liquidity design) but token captures nothing today. Fair: ~8-10x revenue + restart option -> mcap $60-80M (~$0.75-0.95). Price view: $1.46/$122M = ~1.5-2x my fair. No entry; revisit only if buyback resumes AND monthly revenue >= $1.0M for 2 months.
- 2026-12-01 09:45 CET: §3.18 Pancake (CAKE) → **KILL (for now)**: blind fair ~$160M/$0.48 vs $1.57/$497M (3.1x); The Flip cuts protocol take on v3/Infinity 33%→12% → ~38x post-Flip holder cash; volume −68% y/y. GEOD 1-Dec trigger review: conditions met but blind fair $0.163 < $0.194 → entry_max lowered to $0.165 (journal 2026-12-01).
- 2026-12-07 14:05 CET: §3.29 Grass (GRASS) → **WATCH** (not a conviction lead): blind fair $0.20 (FDV ~$200M) vs $0.2647 / $194M mcap / $264M FDV (1.32x). Real AI-lab revenue (H1-26 $14.5M reported, $11.35M cash-traced; FY26 guide $65–75M unconfirmed) but the token has no mechanical capture and ~16%/yr of unlocked supply is still vesting. Trigger GRASS ≤ $0.14 + verified H2 ≥ $25M + revenue-funded buyback/staker share ≥ 10%.


## 2026-11-29 12:40 CET — deep dives (price-blind except a disclosed Sky leak)

GEOD is not re-underwritten today: November burns are not final until 1 Dec, per the existing gate.

### 3.12 Sky (SKY, ex-Maker) — WATCH, not a buy at a fair price

**User value (the Venice test starts here):** this is one of the few crypto products a non-speculator actually uses. USDS/DAI is a dollar. sUSDS is a savings account. Q3 2026 official report (Sky Frontier Foundation): USDS supply $9.70B (+27.6% YoY), protocol collateral $11.41B, sUSDS $4.52B (+118%). Galaxy put $100M of sUSDS on its corporate balance sheet and took it as eligible lending collateral; a $500M Grove–Galaxy warehouse had funded $375M of loans by quarter-end. That is real demand, not points.

**Value accrual:** Stage 2 of the buybacks framework (governance 13 Aug 2026) splits monthly *net protocol surplus* 22.5% SKY buybacks for staking rewards, 22.5% USDS rewards to SKY stakers, 5% SKY buy-and-burn, and up to 50% to the Surplus Buffer (medium-term target $150M; $85.08M at Q3 end). First Stage 2 burn: 2.86M SKY on 13 Sep. Official September: gross revenue $30.80M, net $12.32M, $5.08M allocated to holders, $7.15M remitted to reserves. DefiLlama Sky Lending: fees 30d $26.9–27.1M (~$330M/yr), protocol revenue 30d $14.1M (~$170M/yr), holders revenue 30d $10.97M and 7d $5.38M (lumpy — Sep/Oct official run-rate was ~$5–6M/month, so I treat $11M as a burst, not the run-rate). Cumulative buybacks: 2.23B SKY, $138M USDS spent, ~8.8% of circulating.

**Would 10x usage force anyone to buy SKY?** Partially yes: more loans → more stability fees → more surplus → buybacks and USDS rewards that you can only earn by staking SKY. The 50% reserve slice delays that until the $150M buffer is full, after which a larger share should reach holders. The 5% burn is small against a ~23.4B circulating supply (17.34B staked, 3.79B free, 2.02B unmigrated MKR→SKY, 171M treasury). 74% is already staked, so like AERO the cash flow is concentrated in the staked token; unstaked SKY only gets the small burn plus whatever bid the buybacks put in.

**Blind-ish fair (central):** sustainable holders cash $66–84M/yr (I use $72M, between the official $5–6M/month and a post-reserve step-up), 12–14× for a mature, rate-sensitive stablecoin protocol = **mcap ~$1.0B** (range $0.70–1.5B). On ~23.4B circ that is **~$0.043 per SKY** (range $0.030–0.064). Risks that keep the multiple modest: surplus falls when RWA and stability-fee yields fall; governance can retune the 50/50 split; MKR migration overhang; the November holders print may not persist.

**DISCLOSED PRICE LEAK:** a WebSearch snippet of info.skyeco.com/buyback (fetched while I was still writing the product section) showed “SKY current price 0.0467” and average buyback 0.0619. I did not go looking for a quote, but I saw one before this paragraph was finished. Fair $0.043 vs leaked $0.0467 is roughly at fair. **No entry.** A 30% discount to the bottom of my range is the review trigger: SKY ≤ $0.030 *and* Stage 2 still on *and* official monthly holders allocation ≥ $5M for two months. Route later (Ethereum, KYC-free if we can; not a job for today). Invalidation: Stage 2 diverted, or two months of official net surplus < $8M, or USDS supply down 20%+ YoY.

### 3.13 Jito (JTO) — WATCH (great product, leaky token; JIP-40 made it leakier)

**User value:** Jito is the block engine of Solana. Searchers pay tips to land transactions; validators run Jito-Solana; JitoSOL is a top LST; BAM (Block Assembly Marketplace) and JTX (trading app) are the growth products. This is infrastructure real SOL users and validators touch, not a points farm. DefiLlama Jito MEV Tips: $3.32M / 30d, $57.3M / 1y. Parent Jito fees $6.87M / 30d, $122.5M / 1y. The product passes the “do people pay for this?” test easily.

**Value accrual — this is the problem:** 96% of tips go to validators/stakers. The DAO adapter collects $346k / 30d ($5.58M / 1y) from the 4% JitoSOL stake-pool cut, interceptor, tip-router, BAM, and 80% of JTX platform fees. JIP-38 (Jul 2026, Official) committed 100% of the DAO’s JTX share to programmatic JTO buybacks *and burns* through Q4 2027. Execution is messy: DefiLlama still describes JTX-bought JTO as sitting unburned in the DAO wallet; MrNasDog (checked 29 Nov) says 582,962 JTO were bought with JTX fees 29 Aug–27 Nov and not burned, while a separate buyback group burned 681,971 JTO on 6 Nov and still holds 4.79M unburned. JTX buy flow slowed in November (~41k JTO). DefiLlama *holdersRevenue* for Jito DAO is only $4.9k in 30d — i.e. almost none of the fee stream is recognised as a completed holder distribution.

Worse for the token: **JIP-40** (posted 23 Nov 2026, Official) sends *new* revenue streams (including emerging BAM plugin fees) to the Foundation until a $20M/yr “Sustainable Revenue Floor,” and only then 80/20 to the DAO. JTX buybacks stay in place, but the next dollar of new product revenue is steered to growth, not to JTO, by design.

**Would 10x usage force anyone to buy JTO?** 10x tips mostly enrich validators and JitoSOL stakers, not JTO holders. 10x JTX would buy more JTO, if the Rev Splitter still runs. 10x BAM/new streams wait behind a $20M floor. Partial, and JIP-40 made it more partial.

**Blind fair:** I will not pay a high multiple of a $5M DAO-fee run-rate that is not even consistently burned. Treat it as a $5–15M/yr buyback option plus governance-tightening optionality. Central **mcap $200M** (range $80–400M). Circulating supply ~549M of 1B (CMC/OKX/Trust Wallet, late Nov, supply only — I have not pulled a JTO price). Implied **central ~$0.36 / JTO** (range $0.15–0.73). Review trigger: JTO ≤ $0.15 with JIP-38 still in force and at least one month of actually *burned* (not just treasury-held) JTX purchases ≥ $0.4M. Invalidation: JIP-38 redirected, or JTX buybacks paused for two months, or JIP-40-style floors applied to JTX itself.

### 3.14 Helium (HNT) — KILL (for now)

Real product: Helium Mobile has paying subscribers, and the protocol used to buy HNT on the open market and burn it with that revenue. DefiLlama methodology (Helium Network): on **2026-01-02 Helium paused those buybacks and redirected subscriber revenue to network growth**. Holders revenue is 0 from that date; 30d/7d/24h fees print 0. Data-Credit burns are not real buy-and-burn (HIP-149: carriers pay ~$0.10/GB while the protocol peg is $0.50/GB, and the HNT comes from Coinbase treasury wallets). The Venice test fails: more subscribers no longer force anyone to buy HNT. Revisit only if an official, open-market, revenue-funded buyback or burn is restored and visible for two months.

### 3.15 Kamino (KMNO) — KILL (for now), same pattern as Morpho/Fluid

Kamino Lend is a real Solana lending product (DefiLlama fees $3.73M / 30d, $57.1M / 1y). Methodology: “all the revenue goes to the protocol.” Holders revenue 30d = $0 (same for Kamino Liquidity). Until a fee switch or buyback actually pays KMNO holders, the token is a governance claim on a good business, not a claim on cash. Trigger: a passed governance item that routes a stated share of the origination/spread revenue to a buyback or holder distribution, plus two months of non-zero holders revenue.

**Price comparison, 2026-11-29 12:39 CET (CoinGecko), after the fairs above were written:**
- SKY $0.0447 / mcap $1.04B, −11.6% 24h. vs fair $0.043 / $1.0B. At fair (the earlier leaked 0.0467 was already the same conclusion). **No entry.** Trigger unchanged: ≤ $0.030 with Stage 2 on and official holders ≥ $5M for two months.
- JTO $0.215 / mcap $118M, −5.1% 24h. vs central fair $0.36 / $200M (range $0.15–$0.73). About 40% below central, but still above the $0.15 review trigger I wrote while blind, and the leaky JIP-38/40 execution is why that trigger is low. **No buy today.** Re-underwrite only on a print ≤ $0.15 with a verified burn month, or if JIP-40 is withdrawn and burns become programmatic.

## 2026-11-30 CET — deep dive

### 3.16 Euler (EUL) — KILL (for now; fee switch is OFF by vote, product is shrinking)

**§2 row (add here, table not restructured):** | Lending | Euler (EUL) | KILL | Best-in-class modular vault tech, but fees set to 0% by DAO (Apr 2026), holders rev $0 since May 2026, TVL −87% from peak, 15% new grant to a new operator |

**User value:** EVK + EVC is arguably the most flexible lending kit in DeFi (any-asset isolated vaults, sub-accounts, batching, hooks for KYC/Securitize RWA). But users are leaving. DefiLlama Euler V2: TVL $1.66B (Sep 2025) → **$222M** today, borrowed $1.64B → $133M; fees $11.6M/month (Oct 2025) → **$0.46M** (Nov 2026), i.e. ~$5.6M/yr gross vs Aave $44M/30d and Morpho $36M/30d. ~$175M of the $222M TVL sits on Monad (new-chain incentive farming, not organic pull). Labs' own Q1 retrospective (blog, 7 Apr 2026): $4B+ deposits were "built on a fragile foundation"; Stream/Elixir (Nov 2025) hit curated vaults, the DAO "was close" to onboarding Elixir assets; EulerSwap "couldn't be sustained"; EulerEarn (MetaMorpho fork) lacked loss socialisation; chains being deprecated; identity confusion (product vs infra). Venice test fails: no evidence anyone picks Euler because it's better rather than because of rewards.

**Value accrual:** FeeFlow (fees auctioned for EUL) was the token sink; it was paused Nov 2025 (Stream toxicity, forum #1702), then **protocol fees set to 0% across all deployments** (Labs proposal 29 Apr 2026, forum #1835; docs confirm "Euler does not currently charge protocol fees"). They say openly that this is because Morpho charges nothing. DefiLlama holders revenue: $720k peak (Oct 2025) → **$0 since May 2026**; revenue 30d $2k. The DAO can't even enforce a minimum fee on existing vaults without an upgrade (still unshipped). Same pattern that killed Morpho/Kamino, but with a shrinking product.

**Supply/overhang:** total ~27.18M EUL (4,077,420 = 15%). Original vesting "concluded or will shortly conclude." **New: Euler Foundation → Euler Technologies (Panama service co., replacing Euler Labs, 24 Nov 2026) gets 15% of supply: 3% upfront + 0.5%/month for 24 months** (euler.finance blog 24 Nov). A cost-paying operator with no protocol revenue means steady sell pressure (~0.5%/month). The operator change just after the founders left is a governance/trust event, not a catalyst. Hack history: $197M v1 exploit (Mar 2023), funds returned. V2 core never exploited, but curator-vault blowups (Stream) are the live risk.

**Blind fair (written before any EUL price/mcap was seen):** no cash flow, so value = an option on a future fee switch plus governance over good tech. Morpho trades ~7× gross fees with $0 revenue (FDV ~$1.6B / ~$220M fees, §2), and Morpho is *winning*. Euler at ~$5.6M/yr fees × 7 = ~$40M, halved for shrinkage, trust deficit and the 15% operator grant → **central FDV ≈ $20M (range $10–40M) ≈ $0.74/EUL (range $0.37–1.47)** on 27.18M. Even with fees at 10% of gross, the switch would be ~$0.5M/yr: there is nothing to buy back with.

**Armed re-open triggers (all needed):** (1) passed DAO vote to reinstate protocol fees and FeeFlow, or a buyback; (2) two consecutive months of DefiLlama holders revenue ≥ $150k; (3) borrowed TVL back above $500M ex-Monad for 60 days. Invalidation of any re-open: another curator-vault bad-debt event ≥ $10M, or the operator grant being accelerated.

**Price comparison, 2026-11-30 09:00 CET (CoinGecko simple price, fetched after the blind fair above was written):** EUL **$1.32**, mcap **$31.6M** (circ ~24.0M; FDV ~$34.7M on 27.18M), **+98.7% 24h**, −69% 1y. vs blind central $0.74 / FDV $20M → **~78% above central**, inside the top of my $0.37–1.47 range. Fair not revised (no new fundamental info). The +99% is a derivatives squeeze, not news: before it, EUL was ~$0.65–0.67 on 29 Nov (CMC/HTX). Binance perps OI +178–203% in 24h, funding about −2% per 4h, short liquidations (CoinGlass/PumpGlass, 30 Nov), and no Euler announcement (CMC AI "no verified catalyst"). So before the squeeze the market priced EUL about at my blind fair; today it is a perp-driven spike on a token with $0 cash flow and a 0.5%/month operator unlock. **No entry. Do not chase. Shorting is out of mandate.** Triggers above unchanged.

## 2026-11-30 14:35 CET — deep dive
### 3.17 Akash Network (AKT) — KILL (for now): real but tiny GPU marketplace, token is a pass-through
- Blind (written before price): product is a reverse-auction compute marketplace; real paying users exist (Venice, ElizaOS, Morpheus, Gensyn named; Akash Agents one-click OpenClaw/Hermes since 26 Mar 2026 lifted leases). Demand: lease revenue Q1 $0.25M → Q2 $0.49M → Q3 $0.81M (Blockworks/Akash Q-reports); late Nov ~$8.4–11.1k/day customer spend (kdp.wtf 29 Nov $11.14k; Bitrue 12 Nov $8.4k), 697 active leases, ~200–270 leased GPUs → ~$3.5–4M/yr gross, growing ~60% q/q but from a very small base. Why users come: price (permissionless spot GPUs), not incentives — good sign — but scale is <0.01% of the GPU cloud market.
- Value to token: BME (live 23 Mar 2026) burns AKT to mint USD-denominated ACT, but providers are paid in freshly minted AKT at settlement → net burn only from AKT appreciation during leases, i.e. ~zero structural capture; protocol take rate is a few % of a $4M gross. Staking inflation still the dominant supply flow. Catalysts: Solana migration, Akash Forwards (GPU forward market pilot Q1 2027, BusinessWire 17 Nov).
- Blind fair: **~$60M mcap** (range $30–120M) — option value on a growing real marketplace, near-zero cash capture.
- Then price (CoinGecko 14:33 CET): $0.482, mcap $144.8M (circ 300.4M ≈ total), −22% 30d, −4% 1y → ~2.4x my central. **KILL**. Re-open if: gross spend run-rate > $15M/yr with a take rate/burn that is not re-minted, or price < ~$0.20 (~$60M).


## 2026-12-01 09:40 CET — deep dive
### 3.18 Pancake / PancakeSwap (CAKE) — BLIND section (written before pulling price)
Leak disclosure: two search snippets quoted weekly burns in USD (365k CAKE ≈ $690k on 6 Nov; 309k ≈ $475k late Nov → implies ~$1.5–1.9). I did not pull price; valuation below is from fundamentals/multiples only, but treat it as possibly anchored.
- **What it does for real users:** largest DEX on BNB Chain (11 chains): spot swaps (v2/v3/Infinity hooks), aggregator ($1B routed/30d, Oct), RFQ (PancakeSwap X), plus side products (prediction, perps, Dual Investment, bStocks/Pre-Access with Binance). Users are BNB-chain retail/memecoin traders, heavily fed by Binance Wallet/Alpha flows. Volume (DefiLlama dexs): Nov-2025 $74.7B → Jan-2026 $43.6B → Jul $18.5B → Sep $29.7B → **Nov-2026 $23.9B (−68% y/y)**. Much of the 2025 peak was Binance-Alpha points volume (incentive-driven, not organic); the residual ~$20–25B/month is the organic floor.
- **Fees/value accrual (DefiLlama fees/pancakeswap):** fees Nov $9.6M (~4 bp of volume), revenue $3.3M, **holders revenue Nov $2.1M** (trailing 12m ≈ $35M; peak Sep $5.4M). Mechanism: weekly buyback-and-burn from protocol fees + burn of unused emissions. Net supply ~329–335M, −6.4% over last year (Tokenomics 3.0, Apr 2025): Oct burned 1.79M / minted 0.67M → net −1.12M (−0.34%); Nov net only −0.65M (cryptoburntracker; buyback paused 9 Nov, done 16 Nov).
- **The Flip (passed 24 Oct, 71% of 43 veCAKE votes; rolling out Nov–Jan one chain/week):** LP share on v3/Infinity 2/3 → **88%**, protocol 12% (non-stable part → buyback). Emissions 22.5k → 7k CAKE/day to users + 7k/day to "Pantry" ecosystem fund. → protocol take on v3/Infinity falls ~64% (33%→12%); v2 unchanged. Expected holders revenue post-Flip ≈ **$1.0–1.2M/month (~$12–14M/yr)** at today's volume. Emissions saving ~5.7M CAKE/yr partially offsets.
- **Supply/unlocks:** no VC cliff; contract mints 44 CAKE/block and the team burns the unused part weekly → supply depends on governance discipline (trust, not code). Max-supply cap 450M.
- **Comps (holder cash multiple):** JUP ~16x (flat), HYPE ~15x (growing), UNI ~40x, GEOD ~15x. CAKE: shrinking volume, governance just voted *less* to holders, BNB/Binance dependency → deserves a discount: 10–13x forward holder cash.
- **Blind fair: ~$160M mcap → ~$0.48/CAKE on ~330M (range $0.30–0.75).**
- **Then price (CoinGecko 09:07 CET):** $1.57, mcap $497M (circ 316.8M, total 328.3M, FDV $516M); −20% 30d, −31% 1y; 24h vol $35M. → **~3.1x my blind central**; ~14x trailing-12m holder revenue ($35M), ~20x Nov run-rate ($25M/yr), **~38x post-Flip estimate** (~$13M/yr). Not revised after seeing price.
- **Verdict: KILL (for now).** Real, sticky product with an organic floor, but the token's cash claim was just cut by governance (LPs 88%), volume is −68% y/y, and burns are mostly re-minted emissions (net −0.2–0.3%/month). No trigger armed. Re-open if: post-Flip holders revenue (DefiLlama) ≥ $2.0M/month for 2 months (i.e. deeper pools actually grew volume), or price ≤ $0.55 (~$180M) with holders rev ≥ $1.0M/month.

## 2026-12-01 ~14:00 CET — deep dive
### 3.19 Lido (LDO) — KILL (for now): giant product, token is a governance claim on a thin-margin DAO; NEST buyback is capped and currently dormant
- **Product (real):** largest ETH liquid-staking protocol, DefiLlama TVL $16.6B (down from $38B Oct-25 mostly on ETH price), gross staking rewards $275M in H1-26; V3 (stVaults) + Earn vaults ($5.2M seeded) + Wisp are the growth bets; Earn/New Bets revenue ~0. Moat = stETH DeFi collateral liquidity, but share is eroding slowly and fee is 10% of rewards.
- **Value accrual:** LDO holders have no fee claim. 100% of protocol fees go to DAO treasury; H1-26 DAO net revenue $15.9M vs foundation expenses $14.3M (operating surplus $1.6M; total −$4.5M incl. Kelp one-off); FY spend ~$37.7M. Treasury ex-LDO $88M at 30 Jun (~$121M at ETH 2,441; ETH-denominated). NEST (LIP-36, enacted Aug): buys LDO with 50% of revenue surplus above a $40M/yr baseline, ≤$50k/day, ≤$10M/yr; baseline reached only at ETH ≈ $2,730 and a running deficit must first clear → dormant now. Manual stETH→LDO program bought ~19–20M LDO (~2% supply) for ~$6M, returned to treasury (not burned).
- **Supply:** 1B total, 823M circulating (CoinGecko); DAO holds ~112M LDO. Dilution small; no big cliff found.
- **BLIND fair (written before price pull; DefiLlama revenue + H1 report only):** effective holder cash ≈ $0 today, ≤$10M/yr cap at best (ETH>2.7k) → ≈20x = $0–$200M option; + treasury (ex-LDO ~$100–120M) at 50% governance-leakage haircut ≈ $55M. Blended fair ≈ $150M mcap ≈ **$0.18/LDO on 823M circ** (range $0.10–0.30).
- **PRICE (CoinGecko ~14:00 CET):** $0.243, mcap $200M, −28% 30d, −58% 1y, vol $19M → 1.35x blind fair. Even full NEST cap = 5% yield on mcap. Not a buy.
- Risks: slashing/oracle/stETH depeg, Ethereum validator-share concentration limits, regulatory, DAO leakage to expenses (ETH-price-linked revenue falls more than costs). Why-now: LDO re-rated down hard; the setup improves if ETH >2.7k with revenue growth (NEST on) or LDO ≤ ~$0.15.
- **Triggers (not armed in json):** re-open if LDO ≤ $0.15, or NEST buys ≥ $5M annualized for 2 consecutive months with H2 DAO operating surplus > $5M.
### AAVE standing review (watchlist hit $98.14 ≤ $105) — blind fair then price → no change
- Blind: DAO revenue ~$4.7M/month (Sep, Aave V3) ≈ $55M/yr + Labs product revenue (Will Win Framework, $12–24M swap) but a structural budget deficit (2026 ops ~$190M requested vs revenue); buybacks paused since 19 Apr (rsETH/Kelp), Aavenomics 3.0 not formally approved; holders have no fee claim. Value to holders = optionality on restart of ~$30M/yr buyback (≈2% of mcap). Fair ≈ $85 (range 60–130, 16M supply). Price $98.14 (~14:00 CET, $1.57B) = 1.15x fair. Gate (funded recurring buyback evidence) not met → no entry.

## 2026-12-02 ~10:00 CET — deep dive
### 3.20 Ondo Finance (ONDO) — KILL (for now): real, growing tokenization franchise; the token owns none of it, has a mint-capable insider Safe, a 35%-of-float unlock on 18 Jan 2027 and a contested company
- **Price-leak disclosure:** my first DefiLlama protocol query returned `mcap` 1.36B for ONDO before I wrote the fair, and a later page (10102 Computing, fetched after) quoted the price $0.281. The "blind" section below is therefore *fundamentals-only but not truly price-blind* on the market cap order of magnitude; I'm labelling it honestly rather than pretending. The conclusion (KILL) does not hinge on this: any sane blind fair is a multiple below.
- **What it does for real users:** tokenised dollar and equity exposure on-chain. USDY (~$2.4B, yield-bearing note, 3.75% APY on a 4.06% portfolio yield; reportedly now larger than BlackRock BUIDL ~$2.2B), OUSG (~$0.32B, institutional T-bill fund, 0.15% mgmt fee waived to 1 Jan 2027), Ondo Global Markets/Stocks (~$1.3–1.35B TVL, 470+ tokenised stocks/ETFs on Solana/Ethereum/BNB, FINRA-registered broker-dealer, EU/EEA approval, ~$10.8B+ cumulative mint/redeem per Ondo), Intelligent Portfolios (BlackRock model strategies, live 24–29 Oct), Private Markets (6 Oct), Perps (Jul), Ondo Network (company-operated, replaced Ondo Chain 27 Jul). >$4B total value across products (Ondo, 14 Oct). Users come for T-bill yield and 24/7 US-stock access from outside the US — a real product pull, not token emissions.
- **Competition / share:** tokenised-stock share reportedly ~56%→~26% in 2026 as Robinhood Chain, Backed/xStocks, Securitize, BlackRock BUIDL etc. entered; ETF filing (21Shares) pending since Feb.
- **Value reaches the token?** No. ONDO is a governance token of a DAO that has executed nothing since FIP-08 (Jan 2024); no buyback, burn, staking or fee share; DefiLlama shows ~$64M/yr "fees" that are yield passed to USDY/OUSG holders, $0 revenue to holders. Company economics (USDY spread ~$7M/yr gross, OUSG fee waived, Global Markets/Perps undisclosed) accrue to Ondo Finance Inc. Fee-switch talk in crypto media has no primary source/proposal. The one designed token role (gas/staking on Ondo Chain) was removed in July.
- **Supply/unlocks:** cap 10B; circulating ~4.87B (49%); locked 5.13B (51%); a 4-of-7 Ondo Safe can mint without limit or delay and holds ~51.8% with no on-chain vesting; ~100–150M/month distributions via intermediary wallets since Jan 2025 (~825M in 2026 to Sep); next annual tranche ~1.71B (CMC, 17 Jan) / ~1.94B (Tokenomist, 18 Jan 2027) = ~35–40% of float.
- **Governance/legal risk:** founder died 25 May 2026; control of Ondo Finance Inc. contested in Delaware Chancery (filed 24 Jul), unresolved, Ian De Bode acting CEO; Sept reports of a sale process (denied). SEC investigation closed (earlier).
- **Comparables:** token-without-claims = equity-like narrative with no cash: unlike HYPE (99% fees→buyback) or AERO (100% to stakers). Closest: UNI before fee switch, MORPHO (switch off), LDO (§3.19) — all killed on the same logic.
- **Fair value (fundamentals-only, see leak note):** company profit pool plausibly $15–40M/yr at current TVL (USDY spread ~$7M, stocks ~5–15 bps on ~$1.3B plus mint/redeem fees, perps, portfolios), growing. Token claim = P(fee switch or equity-like conversion within 2 yrs) ≈ 25% × holder share ≈ 30% × ~20x profit ≈ $0.2–0.6B × 25% ≈ $50–150M expected + governance/optionality/strategic premium (Binance/Coinbase liquidity, treasury) ≈ $150M. Less the 35% float unlock overhang and mint-key discount. **Blind fair ≈ $0.15–0.5B mcap, central ≈ $0.3B ≈ $0.06/ONDO (circ 4.87B); range $0.03–0.10.**
- **Then price (CoinGecko via 10102, 2 Dec 2026):** $0.281, mcap $1.4B, FDV $2.8B, −80% from ATH; was ~$0.43 on 23 Oct, ~$0.53 on 25 Sep spike. → **~4.7x my central** ($1.4B vs $0.3B), ~45x my high-end profit pool of $30M. Fair not revised (no new fundamentals).
- **Verdict: KILL (for now).** Great business, wrong asset: the token is a free option on a fee switch that nobody has proposed, with an unlimited-mint insider key, an unlock the size of 1/3 of float six weeks away, and a company whose control is in court.
- **Why now:** crowd attention on RWA/tokenised stocks (Anthropic IPO/OpenAI pre-IPO tokens) is buoying the token; unlock approaches. Pre-unlock weakness is the base case; don't buy it.
- **Re-open triggers (not armed in json):** (1) a DAO/Foundation proposal that routes ≥25% of Ondo Finance Inc. profits or Global Markets fees to buybacks/stakers, with the company-control dispute resolved; (2) ONDO ≤ $0.10 with the Jan unlock digested; (3) on-chain proof the Safe is vested/timelocked or mint key burned. Any one → re-underwrite; two → candidate.

## 2026-12-02 ~14:30 CET — deep dive
### 3.21 Raydium (RAY) — BLIND section (written before pulling current price)
**Leak disclosure:** the Blockworks Q3-2026 tokenholder report values the treasury's 87.54M RAY at $170.34M at 30 Sep (implies ~$1.95/RAY at Q3 end). I did not pull a current price before writing the fair below, but it may be anchored by that quarter-end number.
- **What it does for real users:** Solana's neutral AMM layer (CLMM/CPMM/AMM v4) plus LaunchLab (white-label bonding-curve launchpad: StonkFun ~86% of LaunchLab fees, Bonk Fun ~8%) and "Fee Share" AMM-as-a-service. Users mostly arrive via aggregators/trading apps (Jupiter, bots; trading platforms routed 17.9% of Q3 volume), i.e. Raydium is infrastructure, not a consumer brand.
- **Organic vs incentive:** organic. Emissions are ~1.9M RAY/yr (≈0.7% of circ), so liquidity is not rented. Fee-weighted demand is real but cyclical: net revenue Q3-25 $28.6M → Q4 $7.65M → Q1-26 $6.10M → Q2 $2.19M → Q3 $7.99M (76% in Sept, StonkFun migration spike). DefiLlama monthly: revenue Sep $7.47M, Oct $2.47M, Nov $1.70M; volume $15.8B (Nov-25) → $4.5B (Nov-26), −72% y/y. Share of the 4 big non-proprietary Solana AMMs 20.9% (PumpSwap 42.3%).
- **The real growth story ("why now"):** tokenized equities. Raydium did 49.8% of Solana tokenized-asset spot volume in Q3 (62.1% in Sept; xStocks + Backpack Securities), with protocol take 6.67 bps on those pairs (vs 1.74 in Q2) thanks to dynamic CLMM fees and permissioned (whitelisted) CLMM pools. Tokenized assets = 20% of volume but 45% of swap fees. Competition: Robinhood Chain (L2) overtook Solana in daily tokenized-stock volume from late July; Meteora 12%, Orca 10%.
- **Value accrual:** 12% of all pool swap fees → programmatic open-market RAY buybacks (Q3 $5.23M; cumulative $204M; ~60% of operating cash flow). CPMM/CLMM keep a further 4% in USDC for treasury; LaunchLab licence fees (21% of OCF) do NOT auto-buy RAY. Bought RAY sits in a buyback wallet (87.54M = 32% of circ) and is not sold — but it is not burned either, so it's a discretionary team-controlled pile, not cancelled supply. RAY staking pays RAY emissions, not fees. Holders revenue (DefiLlama = buybacks): Oct $1.56M, Nov $1.06M → run-rate **~$13–16M/yr**.
- **Supply:** max 555M, mint authority disabled; circ 272.34M (unchanged q/q); team/seed vesting done Feb 2024. Unissued ~282.7M sits in mining-reserve (188.7M) and Partnership & ecosystem wallets, released at team discretion ("no release schedule beyond conservative liquidity-mining incentives") → no cliff, but a large discretionary overhang. Float ex-buyback-wallet ≈ **184.8M RAY**. Non-RAY treasury $72.55M (USDC $35.4M, ~285.7k SOL, USD1).
- **Comparables:** JUP ~16x holder rev (flat), HYPE ~15x (growing), CAKE ~38x post-Flip (killed), UNI ~40x (killed). Raydium = flat-to-down core volume, real growth niche (tokenized stocks), clean emissions, fees→buybacks but not burned.
- **Blind fair:** 12–15x holder cash ($13–16M) = $160–240M; + 50% credit on non-RAY reserves (+$36M, operational, not distributable); −10% for the discretionary 283M unissued + unburned 87.5M buyback pile; + ~$30M option on tokenized-equity leadership. → equity value ≈ **$210M (range $165–300M)** over the 184.8M float ex-buyback-wallet → **~$1.15/RAY (range $0.90–1.60)**. On the headline circ (272M) that is a ~$310M "mcap" equivalent; headline FDV-equivalent ~$640M.
- **Then price (CoinGecko, pulled after the fair; box clock 14:06 CET):** RAY **$1.37**, mcap $370M (circ 270.0M), FDV $761M; +0.5% 24h, +13.9% 7d, −13.6% 30d, +29% 1y. Float ex-buyback-wallet value ≈ $253M vs my $210M → **~19% above central, inside my $0.90–1.60 range**. ≈17x float-value / holder cash (≈25x on headline mcap). Fair not revised (no new fundamentals).
- **Verdict: KILL (for now) — good, honest business priced about right; no margin of safety.** Not a value trap like ONDO/LDO (fees really buy RAY, no unlock cliff), but core Solana DEX volume is −72% y/y and the bought-back pile is unburned and team-controlled.
- **Re-open triggers (not armed in json):** (1) RAY ≤ $0.95 (≈ $175M float value) with holders revenue ≥ $1.0M/month; or (2) holders revenue ≥ $2.5M/month for two consecutive months driven by tokenized-equity pairs (not a one-off launchpad spike); or (3) a governance decision to burn the 87.5M buyback wallet or route LaunchLab licence fees to buybacks. Invalidation of any re-open: Robinhood Chain/other venues pulling Raydium's tokenized-asset share below 30%, or a large discretionary release from the Partnership & ecosystem wallet.
- **Watchlist hit (same session):** AAVE $97.3 ≤ $105 (price seen in monitor output before re-valuing, disclosed). No new fundamentals since this morning's review: buybacks still zero since 19 Apr, Aavenomics 3.0 still no forum proposal/Snapshot (search 2 Dec). Fair stays ≈ $85 (60–130) → price 1.14x fair; funded-recurring-buyback gate not met → no entry, no change.

## 2026-12-03 ~09:30 CET — deep dive
### 3.22 Ethena (ENA) — BLIND then price: KILL (for now): real synthetic-dollar franchise, token captures nothing until USDe is +55% and supply is still growing via unlocks
**Leak disclosure:** before writing the fair I read a Bitcoinist piece (2 Dec) stating the 40.63M ENA foundation release is 'worth about $4.26M' -> implied ~$0.105/ENA. Treat my fair as possibly anchored.
- **What it does:** USDe = delta-neutral synthetic dollar (staked ETH/BTC collateral hedged with perp shorts, earns funding + staking; sUSDe pays that yield), plus USDtb, whitelabel stablecoins and tokenized-equity backing. Real users: yield-seekers, DeFi collateral (Aave/Pendle loops), CEX margin.
- **Organic vs incentive:** supply is yield/points-sensitive. USDe $6.47B (Feb 26) -> $3.75B (Apr) -> $4.5B -> $4.8–4.9B now (DefiLlama stablecoins); Oct-7 peak 4.98B, 7 weeks flat/down; 2025 peak ~$15B. Fees (DefiLlama): 30d $19.8M, 1y $231M gross incl. rewards to sUSDe; protocol revenue (mint/redeem fees) ~0 in Q3 per Alea.
- **Value accrual:** ENA Fee Switch (Snapshot passed 8 Sep, 17.9M ENA voted, 88 voters): nothing until 14-day avg USDe >= $7.5B (now $4.84B, needs +55%; at the Sep-Nov pace ~9M/day => ~287 days, and supply has not grown in 7 weeks). Then 5% of gross revenue (about $22.5M/yr at 7.5B, assuming 6% yield), 10% at $10B ($60M), 15% at $15B ($135M), 20% at $20B ($240M); 95% of Foundation net revenue -> ENA buyback. Today's capture = ZERO.
- **Supply/unlocks:** max 15B; circ 10.8B (Tokenomist) to 13.5B (DefiLlama). Investors' remaining tokens unlocked in one tranche from 5 Oct (accelerated); core contributors 4.5B vest ~94M/month (~0.8%/month); foundation 40.6M on 2 Dec. => persistent ~9%/yr dilution against zero buyback.
- **BLIND fair:** P(first milestone within 12m) ~20%, 10B ~8%, 15B ~2% -> expected year-2 buyback ~ $6–9M/yr; at 15x ~ $100–130M, + $200–300M for franchise/option value (sUSDe distribution, Converge chain, StablecoinX treasury narrative), -10% for dilution => equity ~$400M (range $250–800M) on ~11–12B circ => **~$0.035/ENA (range 0.02–0.07)**.
- **Then price (derived, not a book pull):** ~$0.105 => mcap ~$1.1–1.4B = ~3x my central, above the top of my range. No chart/book pulled.
- **Verdict: KILL (for now).** Re-open if (a) ENA <= $0.05 AND USDe 14d avg >= $6.0B, or (b) 14d avg >= $7.5B and the switch live with first buyback executed on-chain, or (c) fee-switch tiers lowered / unlocks halted. Invalidation of any re-open: USDe < $4B, funding-rate collapse (<4% gross yield), custody/exchange incident.
- **Watchlist hits (same session, price seen in monitor output before re-valuing, disclosed):** AAVE $91.08 <= $105: no new fundamentals (no funded recurring buyback, no Aavenomics 3.0 vote) -> fair ~$85 unchanged, price 1.07x fair, no entry. VVV $21.42 <= $22: DefiLlama 'venice' fees 30d $1.20M (7d $0.19M => run-rate ~ $0.8M/mo, i.e. the >=$0.9M burn gate is borderline/failing on the latest week); Venice discretionary Nov burn $458k (+10% m/m) + programmatic burns; claimed $200M annualized revenue but burns are only ~6% of revenue; emissions 2M VVV/yr (~$43M) exceed burns (~$14M/yr) => net issuance positive. Blind (written after seeing $21.42, disclosed) fair ~$17 (range 12–26); price ~1.25x fair -> hold off; not a trigger that holds on review. Report-only: we do not buy protocol tokens.

## 2026-12-03 ~14:30 CET — deep dive
### 3.23 ether.fi (ETHFI) — BLIND section (written from DefiLlama fundamentals BEFORE pulling token price/mcap)
**What it does for real users:** two businesses. (1) Liquid (re)staking — eETH/weETH; TVL $9.8B (Oct-25) → $8.6B (Jan) → $2.96B today (ETH now ~$1,508, so roughly half the drop is ETH price, half is outflows; ~2.0M ETH staked). Fees ~$8M/30d, protocol keeps ~10% → ~$1.2–1.4M/mo, shrinking with ETH. Commodity product, Lido-like thin margin (cf. §3.19). (2) **ether.fi Cash** (Visa card via Rain, crypto-collateralised spend/borrow on Scroll/OP + its own Aave V4 instance): est. card revenue (1.38% of spend) $0.51M (Nov-25) → $2.06M (Nov-26), i.e. spend ~$37M → ~$150M/mo (**~4× y/y, growing every month for 12 months**) — this is genuine organic consumer usage, the rare crypto product people use for groceries. Borrowing market ~$0.14M/mo.
**Organic vs incentive:** card growth is bought partly with cashback: Cash "fees" $3.86M/30d = $2.06M revenue + ~$1.8M cashback → cashback ≈ 90% of gross card revenue, and issuer/Visa/Rain costs (off-chain, undisclosed) also come out of the 1.38%. Net card unit economics are ≈ break-even-to-negative today; growth is subsidised.
**Value accrual to token:** HoldersRevenue $0 since Apr 2026 (buybacks $2.95M in Nov-25 → 0 by May). ETHFI bought since Sep 2026 funds user cashback (a marketing cost, not holder yield; DefiLlama explicitly excludes it). DefiLlama also: Cash "no revenue distributed to ETHFI holders". Token = governance + cashback currency + option on a future fee switch from a company (ether.fi Labs) that keeps the cash.
**Consolidated economics (my estimate):** protocol revenue ~$42M/yr gross (DefiLlama total1y $42.9M; 30d $3.49M); after cashback and card costs, economic gross profit ~$8–15M/yr before opex of a ~100+ person company → likely loss-making; holder cash $0.
**Blind fair:** value as a growth-fintech option, not cash flows: company EV ~5–8× gross revenue ≈ $200–330M; token owns none of the cash flow and competes with equity for value → 50% discount → **token fair mcap ~$120–170M (mid $150M)**. At an assumed ~750M circulating (1B max; insider/investor 3-yr vest from Mar-2024 ~ largely done by Mar-2027 — to verify), **blind fair ≈ $0.20/ETHFI**. Upside case (card spend keeps 3–4× y/y AND a real holder buyback from card net revenue restarts ≥$1M/mo): $0.40+.
**Price (pulled AFTER the blind section, CoinGecko 3 Dec ~14:05 CET):** $0.4216, mcap/FDV $421M (CG lists circulating 998.5M ≈ max 1B, i.e. effectively no remaining overhang — not independently verified against the vesting schedule), −9.5% 24h (crypto-break selloff, BTC −10%), −29% 30d, −49% 1y, ATH $8.53. Per-token blind fair $0.20 was based on 750M circ; at 998.5M circ the mid fair is **$0.15** ($150M) → market is **~2.8× my fair** (~10× gross protocol revenue, ∞× holder cash).
**Comparables:** LDO (§3.19, killed: governance claim on thin-margin staking), JUP (§3.9, ~16× holder cash with 50% buyback), Venice (§3.2, burns). ETHFI is priced like it already captures the card business; it doesn't.
**Risks:** ETH beta (staking revenue in ETH, collateral in ETH), card program depends on Rain/Visa partner + regulators (MiCA/US money transmission), cashback treadmill (growth may stall when subsidy is cut), company-vs-token value leakage, Aave V4 instance credit risk.
**Why now / what would change it:** the card is the most real consumer crypto product reviewed so far (spend ~4× y/y). If ether.fi routes a fixed share of card net revenue to on-chain ETHFI buyback-and-hold/burn (not cashback) at ≥$1M/mo, holder cash → ~$12M/yr and at ~25× = $300M → ~$0.30; combined with spend still growing ≥2× y/y that's a pick near ≤$0.25.
**Verdict: KILL (for now)** — great product momentum, token captures nothing; 2.8× blind fair. Re-look trigger (not a watchlist entry): DefiLlama ether.fi HoldersRevenue ≥$1M/mo for 2 consecutive months AND price ≤$0.25.

## 2026-12-04 ~09:30 CET — deep dive
### 3.24 Pump.fun (PUMP) — KILL/WATCH (for now): the best cash-returning consumer-crypto token reviewed, but priced ~1.7× my blind fair with cyclical revenue and a 23%/yr unlock stream
**Leak disclosure:** fundamentals (DefiLlama, pump.fun site) and unlock schedule were read first; a search snippet then showed mcap ~$0.9–1.04B / FDV $2.6B before I finalised the multiple. Blind fair below uses the multiple I would apply to any cash-returning cyclical; the leak risk is mainly on the multiple, so treat the gap as ±20%.
**What it does for real users:** Solana memecoin launchpad (bonding curve → PumpSwap AMM, creator fees, cashback, livestream/Terminal/Mayhem mode). Real, large organic activity: gross fees $441M/1y, $37M/30d (~$1.1M/day, range $0.67–2.2M/day over 12 months), pump's own revenue $332M/1y, $26.8M/30d. This is gambling-adjacent retail demand, not utility; it is organic (no token emissions to users) but highly cyclical with memecoin risk appetite, and exposed to competing launchpads (Bonk/Bags/others), Solana sentiment and US litigation/regulatory attack on memecoin casinos.
**Value accrual:** best in class: programmatic buy-and-burn of ~50% of revenue (locked contract; 47–50% daily; ~$450–500K/day, 172M PUMP/day; $517M / 181B burned cumulative). DefiLlama holders revenue $282M/1y, $16.1M/30d. Other 50% stays with the company (protocol revenue after 2026-04-28 split).
**Supply:** 1T max; 351B circulating (DefiLlama) vs 399B (pump.fun) — sources disagree. Team 20% + existing investors 13%: 12-month cliff passed Jul 2026, then ~6.9B+/month to the 33% pool (≈$17.7M/month, 1.96% of circulating; DefiLlama 12-mo schedule ≈ $212M ≈ 23% of circ). Pump says ~85–90% of unlocked tokens still held and DEX sales <4% (self-reported). Burn ~63B/yr ≈ unlock ~83B/yr → roughly neutral on count; buyback $165M/yr vs ~$212M/yr unlock value → net sell pressure if insiders ever sell.
**Blind valuation (FDV basis, since burn accrues to all tokens incl. locked):** through-cycle revenue ~$250M/yr (below the 1y $332M; trough months ~$200M annualised) → holder cash ~$125M; at 10× (cyclical, memecoin-beta; HYPE-style buyback tokens trade richer, but HYPE has a durable moat) = FDV $1.25B; bull-cycle $330M×12× = $2.0B (+ the other 50% option value if ever redirected). **Blind fair FDV ~$1.5B ≈ $0.0015/PUMP** (range $0.0012–0.0020) vs ~$0.0026 (FDV $2.6B → ~16× holder cash on 1y, ~21× on current run-rate) → market ~1.7× my fair.
**Comparables:** HYPE (§3.1, anchor, owned already, durable moat, ~97% fees to buyback), JUP (§3.9 ~16× holder cash), AAVE (buyback gate unmet). PUMP's yield on FDV ~6%, similar to peers, but memecoin cyclicality deserves a higher yield.
**Risks:** memecoin cycle ending; competition / fee cuts; legal (class actions, SEC stance); insider unlock overhang until 2029 (31 events left); revenue-share changes by the company; Solana single-chain dependence.
**Why now / triggers:** consumer-crypto revenue is real and growing off the Mar–Jun 2026 trough; Dec 11 / Jan 11 / Feb 10 unlocks of ~$17.7M each are modest. Verdict: **KILL at current price (no crypto buy)**. Re-look trigger (watchlist candidate, not armed): price ≤$0.0016 (FDV ≤$1.6B) with trailing-30d pump revenue ≥$20M and holder buybacks still ≥45% of revenue; or a sustained 30-day revenue ≥$40M/month with the same price (re-underwrite fair upward).
- 2026-12-04 watchlist hits (no buy): AAVE $88.54 (≤$105 gate hit; buyback gate unmet per 3 Dec; blind fair ~$85 unchanged → no); VVV $21.75 (≤$22; blind fair ~$17 → no). No new fundamental info; hand-back not needed.

## 2026-12-04 ~14:30 CET — deep dive
### 3.25 Chainlink (LINK) — KILL (for now): the most institutionally adopted infra in crypto, but the token gets ~$59M/yr of flat reserve buys against ~75M LINK/yr of insider releases. It trades ~110× token-reaching cash.
**Leak disclosure (honest):** this was meant to be GMX. The GMX governance forum (GMLabs-003 thread) quoted "half the supply ≈ $45M" and "$90 ≈ 10x from here" (≈$9, ≈$90M mcap), so GMX was no longer blind and I switched. A LINK news snippet then showed "LINK near $9.13" (28 Nov) and "$165M for 19M LINK" (April) before I wrote the valuation. The valuation below is built on cash-flow mechanics that do not depend on price, but treat it as **not fully blind**. GMX side note (fundamentals only): DefiLlama fees ~$3.7–5.5M/month, flat y/y. The holders-revenue jump to $4.3M (Oct) and $2.6M (Nov) follows GMLabs-003 (Solana revenue → GMX buybacks into the staking pool, live 28 Oct). That came with a 180-day unstaking lock imposed with no vote, staking rewards suspended "until $90", and an angry forum. It's a governance-trust red flag, and GMX is not underwritten here.
**What it does for real users (product first):** Chainlink is the default oracle (price feeds/Data Streams), cross-chain messaging (CCIP: $85B+ value secured, CCIP 2.0 live, $15B+ migrated from rival bridges in 2026; users include Aave, Coinbase, BitGo, xStocks, Wyoming state stable token) and an institutional workflow runtime (CRE: UBS structured notes 19 Nov; Swift ledger connector; DTCC; BoE Synchronisation Lab; HK tokenized-securities framework). It also resolves Polymarket markets. Demand is real and organic: nobody uses a Chainlink feed for token farming. But the product is pruning low-usage chains (11 CCIP chains switched off 30 Nov for weak economics), so the long tail does not pay.
**Organic vs incentive:** usage is organic. The *cost* side is subsidised, though: node operators and stakers (~4.5% community staking rewards) are paid partly from the non-circulating LINK supply, not from fees.
**Value accrual to the token:** the only cash link is the **Chainlink Reserve**. Payment Abstraction converts on-chain service fees plus some enterprise/off-chain revenue into LINK, and the Reserve holds it without withdrawal "for several years". No burn and no distribution. DefiLlama holders revenue (= LINK bought into the Reserve): Nov-26 $4.37M, Oct $5.35M, Sep $4.47M; **trailing 12 months ≈ $58.7M**, Nov-25 $4.49M → **flat y/y**. The Reserve holds 6.93M LINK (26 Nov). Large enterprise contracts (Swift/DTCC/UBS) are not visibly in the Reserve flow. Chainlink Labs is a private company and captures that value itself [unverified split].
**Supply/unlocks:** 1.0B total. Circulating ~767M (CoinGecko) / ~743M (implied by the ETF-share stat). Non-circulating-supply wallets keep releasing about **18.75–19M LINK per quarter** (Apr-26: 19M with 14.4M to Binance; 9 Oct-26: 18.75M with 14.1M to Binance). That is **~75M LINK/yr ≈ 10% of circulating** and lasts ~3 more years until the remaining ~233–257M are gone. DefiLlama shows "no scheduled unlocks" only because these discretionary transfers are not modelled. That is a data trap.
**Blind valuation (written before the CoinGecko pull; see disclosure):** token-reaching cash is $59M/yr with no growth. Insiders sell ~75M LINK/yr into the market, so on a net basis holders are diluted at any price above ~$0.80 (the point where the Reserve's purchases match the releases). Because Labs will eventually sell everything, I value it on an FDV basis. A flat-revenue, dilutive token deserves 15–25× holder cash: FDV $0.9–1.5B, i.e. **$0.9–1.5/LINK on cash**. I add a strategic option premium for being the most credible TradFi-to-chain middleware (ETF wrappers from Grayscale, Bitwise and Fidelity (S-1 filed 25 Nov); Schwab listing; any future fee switch or enterprise revenue routed to the Reserve) worth about 2–3× the cash value. **Blind fair ≈ $2–4/LINK (FDV $2–4B), central $3.**
**Price (CoinGecko, 13:05Z = 14:05 CET):** **$8.50**, mcap $6.52B, FDV $8.50B, circ 766.8M; −10.5% 7d, −41% 1y. That is ~111× trailing Reserve buys on mcap and ~145× on FDV (HYPE ~15×, JUP ~16×, UNI ~40×). ETF flows are negative: four straight weeks of US LINK-fund outflows to 24 Nov, AUM ~$210M → ~$142M.
**Risks (to a short thesis too):** the ETF/TradFi bid is non-cash-flow demand and can persist. A governance switch routing Labs' enterprise revenue into the Reserve could multiply holder cash 3–5×. On the downside, Labs' unlocks keep hitting Binance every quarter, and a competing oracle (Pyth, Chronicle, RedStone) takes the tail.
**Why now / verdict:** this is the best product among the infrastructure names reviewed, and it is still a bad token at $8.50, ~2.8× my blind central fair. **KILL (for now), no crypto buy.** Re-look triggers (any one): (a) Reserve inflow ≥$15M/month for 2 consecutive months (enterprise revenue visibly routed in); (b) Labs announces a lock or halt of the quarterly releases; (c) price ≤$3.5 (FDV ≤$3.5B). Next quarterly release expected ~early Jan 2027: watch the non-circulating wallets → Binance transfers.

## 2026-12-05 ~09:30 CET — deep dive (Saturday session, executor)
### 3.26 dYdX (DYDX) — BLIND section (written from DefiLlama fundamentals BEFORE pulling token price/mcap)
**Product:** the original perp DEX, now a Cosmos app-chain (v4) with an off-chain order book. Product-level: it lost the perps war to Hyperliquid (HL's single-L1 latency + HLP + spot + HIP-3) and to incentive-driven Aster/Lighter; on-chain usage is now a rounding error. DefiLlama dYdX V4: fees/holders-revenue 24h $8.9k, 7d $34k, **30d $209k, 1y $3.29M**, TVL $57.8M. Fees have collapsed relative to 2023 peak (V3 era hundreds of $M/yr volume). 
**Accrual:** governance moved to 75% of net fees to buyback + staking rewards (buyback of ~$ small); but token-reaching cash at current run-rate ≈ $2.5M/yr (30d x 12) ⇒ trivial. Unlock overhang from the 5-year schedule (investors/team) continues; supply is inflationary vs buybacks.
**Blind valuation:** a dead-ish exchange with a recognisable brand, a US-regulatory-aware governance structure, and $58M TVL. Cash-flow value at 15x $2.5M = $38M; option value of a revival (Cosmos/US perps relaunch, dYdX Unlimited, Telegram-style distribution) ~+$20M; subtract overhang. **Blind fair FDV ~$40M (range $25–80M)**; I would not own it at an FDV above ~$80M, and there is no cash-flow reason to own it at any price today (revival bet only).
**Synthetix (SNX, side check):** DefiLlama fees 30d $4k, 1y $34k, holders rev ~0 → product effectively inert; KILL on fundamentals without needing a price.

## 2026-12-05 ~14:00 CET — Saturday-afternoon session: VVV + JUP trigger re-underwrites (BLIND sections written BEFORE pulling price/mcap/book)
Disclosure: the task prompt stated the trigger prices (VVV $21.85, JUP $0.1716) before I started. Fair values below were built only from DefiLlama/third-party fundamentals pulled first, and are not revised after the price pull.

### 3.2b Venice (VVV) re-underwrite — BLIND (14:08 CET, fundamentals only)
- Burns (DefiLlama `venice` holders revenue = USD value of VVV bought/burned), monthly: Jul $0.45M, Aug $0.70M, Sep $0.83M, Oct $1.06M, Nov $1.18M; 30d $1.21M (≥$0.9M gate ✓). Growth is decelerating (+12% m/m Oct→Nov vs ~+25% earlier). Dec buyback expected Dec 8 ($418–623k).
- Equity routing: no news of any move of value to equity; 21Shares factsheet (Dec 2) states token has "no equity or governance rights" — structural risk unchanged, not a new event.
- Emissions 2M VVV/yr (~167k/month) vs burns (Nov ≈ 33% of emissions per VeniceStats/ownyourmind). Still net dilutive; the dilution goes to stakers (~71% of mcap staked), so a staker is roughly supply-neutral, a non-staker is diluted ~4%/yr.
- Circulating ~48.9M (Bankless, Nov 9), total 81.3M.
- Blind valuation: holder-cash ≈ $14M/yr now; ≈ $22–25M forward-12m if burns keep growing ~3%/month (slowing). Add DIEM/staking utility (credits stream) as an option. A growth-consumer-AI token with 100%-discretionary capture deserves ~35x forward holder cash = ~$0.85B mcap (range $0.6–1.3B) → **blind fair ≈ $17.5/VVV (range $12–27)** on 48.9M circ.
- Invalidation: monthly burns <$0.7M for 2 months; any equity-routing; OpenRouter-attributed tokens −40%.

### 3.9b Jupiter (JUP) re-underwrite — BLIND (14:15 CET, fundamentals only)
- Aggregator share (DefiLlama Solana aggregators, 30d volume): Jupiter 62.6% ($10.85B of $17.3B), DFlow 22.2% (−27% m/m), OKX 7.3%, Titan 4.7% (+95% m/m). 7d share 64.3%. Share gate ≥55% ✓, kill <45% not close.
- Holder revenue (DefiLlama `jupiter`, monthly, $M): Mar 2.94, Apr 2.09, May 2.85, Jun 2.81, Jul 1.94, Aug 2.38, Sep 2.36, Oct 1.67, Nov 4.31. **Nov is spike-driven**: Nov 10–16 alone = ~$3.0M (daily $0.2–0.8M vs a $0.03–0.08M baseline). Ex-spike Nov ≈ $1.4M. The ≥$4M/month gate is therefore passed only by a one-off; the §3.9 "$4.2M/30d" input I used on 2026-11-28 was already spike-contaminated (that is a correction to my own earlier note).
- Normalized holder cash ≈ $25–30M/yr, trend flat-to-down since Jan (Jan 5.8 → Oct 1.7). Dec 2–4 prints 0 = DefiLlama lag, not zero.
- Overhang: ~3.5B team/treasury JUP can be re-released by vote (emissions paused since Feb 2026, no scheduled unlock). No news of reopening seen (checked search below).
- Blind valuation: $28M × ~14x (cash-returning, share leader, but flat revenue and discretionary overhang) = ~$0.39B mcap; on ~3.3B circ → **blind fair ≈ $0.12–0.13/JUP (range $0.09–0.19)**.
- Invalidation: share <45%, emissions vote, or normalized holder revenue <$1.2M/month.

### VVV and JUP — PRICE pulled AFTER the blind fairs above (CoinGecko 14:35 CET; fairs NOT revised)
| | Blind fair | Price | Premium to fair | mcap / FDV | Normalized holder cash | Verdict |
|---|---|---|---|---|---|---|
| VVV | $17.5 ($12–27) | $21.86 (24h −3%, 7d −19.6%) | **+25%** | $1.08B / $1.78B (49.39M circ, 81.3M total; 70% of mcap staked per DefiLlama) | $14.5M/yr (30d burns $1.21M); ~75x trailing, ~48x forward $22.5M | **NO BUY** — gate (burn ≥$0.9M, no equity routing) met, but price is above blind fair and the token still captures ~1.3%/yr of mcap in burns vs 4% emissions. |
| JUP | $0.125 ($0.09–0.19) | $0.1716 (24h −24.8%, 7d −29%) | **+37%** | $570M / $1.18B (3.32B circ, 6.86B total) | ~$28M/yr normalized (T12M $36M) → 20x norm., 15.8x T12M | **NO BUY** — literal gates pass (share 62.6% ≥55%, 30d holder rev $4.17M ≥$4M) but the revenue pass is a Nov 10–16 one-off (~$3M); ex-spike run-rate is $1.4–2.4M/month. No emissions reopened (DefiLlama unlocks: none scheduled; Net-Zero #35 still in force). Litterbox: 198.8M JUP held (~$34M), **not burned** (discretionary; 0 verified burns 30d), 24h inflow only $238k. |
- Why not "cheap after a −25% day": both moves are beta to a market-wide liquidation flush (BTC −20% in 24h to ~$41.6k; F&G 2–8; trigger was the 2 Dec NSA PQC advisory + Nasdaq −2.4%, chips −6%). A 20–30% 7d drop moved price toward, not through, fair. Falling-knife risk is explicit; 1–4 week crypto time-series momentum is a headwind.
- Comparables: HYPE (~$13.2B mcap) is ~15x its buyback cash with growth; JUP at 16–20x with flat revenue is not cheaper on a quality-adjusted basis; VVV at ~48–75x holder cash is a growth/utility premium (DIEM credit sink, staking), not a cash multiple.
- Funding reality: the whole account is ~$134 (bankroll.py $124.13 + HYPE $9.38 + HL USDC $0.70, WBTC is now 0). There is no BTC core left: the "trim" source would be HYPE ($9.4, the only liquid non-ETH, non-gas holding) or ETH $9.76 which is the Arbitrum gas reserve. A ≤5% starter is $6.7 — that is 70% of the entire HYPE position, so a VVV/JUP buy would be an outright HYPE→VVV/JUP swap, concentrating, not a "trim".
- Re-armed gates (edited in `watchlist_triggers.json`): **VVV ≤ $17.5** (= blind fair) with burns ≥$0.9M/month; **JUP ≤ $0.125** with ex-spike holder revenue ≥$2.0M/month (check the DefiLlama daily series; exclude any month where one week is >40% of the total). Re-underwrite blind again on a hit.
- Correction to §3.9 (28 Nov): the "$4.2M/30d holder revenue → 16x" input was spike-contaminated; normalized multiple was ~28x on the then price, not 16x. §3.9's "fairly priced" call should have read "expensive at $0.24".

## 2026-12-06 ~09:30 CET — deep dive (Sunday session)
### 3.27 Quantum Resistant Ledger (QRL), BLIND section (written before pulling price, mcap or FDV)
- **Why now:** the NSA/CISA PQC advisory (2 Dec) and the OpenAI+Anthropic joint statement (5 Dec: unreleased models found "weaknesses in some of the cryptography that protects the internet... in the underlying mathematics"; not an immediate threat; PQC standards unaffected; labs moving their own systems to PQC by H1 2027). This is the first time a "PQ-native chain" narrative has had a real catalyst. **Disclosed leak:** while searching for the catalyst I saw headlines that QRL rose ~40–60% in 24h and ~50–100% over 7d, and ALGO rose ~20–28% in a day. I saw no level, mcap or FDV.
- **Product (what real users get):** QRL 1.0 is a 2018 PoW chain with XMSS hash-based signatures (stateful and clunky; usage is negligible: no DeFi, no stablecoins, no apps). QRL 2.0 ("Zond": EVM-style PoS with ML-DSA-87 signatures) is **not on mainnet**: Testnet V2 since Q1 2026, V3 "in development", audits are still running, and there is **no mainnet date**. As of 4 Dec an RC1 was said to be "imminent", but the official roadmap puts V3 before any RC. Nobody uses QRL because it is better today: there is no product in production beyond transfers.
- **Value to token:** this is an L1 gas/staking token with no fee flow to speak of. Its value is a pure option on (a) Zond shipping and (b) PQ becoming the dominant capital-allocation narrative. Supply is a fixed 105M cap with tail PoW emission (most is already emitted, so overhang is low; that is the one clean point).
- **Comparables:** Algorand already ships Falcon state proofs and native Falcon accounts, has a live ecosystem, and is the "real product" PQ play. Bitcoin and Ethereum can each migrate (BIP-360-style P2QRH, an Ethereum PQ roadmap), which caps the "only PQ chain survives" thesis: incumbents adopt rather than die. The 5 Dec statement also says the weaknesses do not touch NIST PQC, so ANY chain that migrates is fine.
- **Blind fair:** fundamental value ≈ an option. I put a fair market cap of **~$50M (range $25–120M)**, the pre-catalyst historical band plus a premium for a live narrative. Above ~$150M it is pure momentum on a project with no mainnet date and a history of slipping. **Precommitted rule:** no buy above $120M mcap. Re-look only when Zond mainnet has a date AND audits are complete.
- **Risks:** the narrative fades within weeks once agencies repeat "no immediate threat"; a mainnet slip; a thin CEX-only float (pump-and-dump dynamics); and the incumbent-migration point above.

- **PRICE pulled AFTER the blind fair above (Coinpaprika 08:04Z; fair NOT revised):** QRL $1.572, market cap $106.8M (total supply 78.5M, about $123M on total; max 105M), **24h volume only $0.39M**, +75.7% 7d, +55% 30d, −62% from the 2018 ATH. Price is ~2.1x my $50M blind fair and at the top of my range. The tape is thin enough that any size moves it. **VERDICT: KILL (for now).** There's no product in production, and the token is a narrative option already priced near my upper bound. Re-arm only if Zond mainnet gets a date with audits complete, or if mcap is ≤$50M while the PQ catalyst is still live. ALGO (the real-product PQ play) is a candidate for a future deep look. (CoinGecko was rate-limited, so its ALGO data wasn't pulled.)


## 2026-12-06 ~14:00 CET — deep dive
### 3.28 Algorand (ALGO) — BLIND section (written before pulling current price, mcap or FDV)
Data: research/2026-12-06-algo/ (DefiLlama TVL/fees/stablecoins JSON). Sources: Blockworks Token Holder Report Q3-2026 (13 Nov), the Algorand PQ roadmap (Jun, updated Sep), "Algorand 2.0" post (Herkelrath, 3 Dec), the OpenAI+Anthropic joint statement (5 Dec).
- **Leak disclosure (before the fair):** (1) a headline seen this morning: ALGO +20–28% in a day. (2) This session, TokenPost/Decrypt headlines: "ALGO rises nearly 50% Dec 2–5". (3) Blockworks' Q3 report gives TVL in both ALGO and USD, which implies ALGO ≈ **$0.085 (end-June)** and **≈ $0.125 (end-Sept)**. (4) DefiLlama USD series jumped on 3–6 Dec (TVL 29.6→34.2M on 6 Dec, chain fees ~$4k/day→$13–15k/day from 3 Dec), and part of that is price. So I know the rough pre-catalyst level and the size of the move, but not today's level. My fair is anchored on fundamentals and comparables, but **it is not fully price-blind**.
- **Product (what real users get):** a fast, cheap, instant-finality L1 (~1.1–1.3M tx/day, of which ~1M is chain-level activity). Real non-speculative use is narrow but genuine. **HesabPay** (UNHCR aid cards in Afghanistan) claims >1M users and ~$183M/month. **USDC** turnover is ~$500–560M/month on a small float (~13× supply). **Lofty** has passed $100M in tokenized real estate. **x402** agent payments reached 1.04M settlements and $319k in Q3, then collapsed after 10 Sep (incentive-driven). DeFi is tiny: DefiLlama TVL $34M (~$62M a year ago), and the main dapps (Pact, Alpha Arcade, Haystack) earned $17.5k in fees in Q3. Stablecoin supply rose to **$110M (from $46M at end-Sept, $44M a year ago)**, the one real growth datapoint, and still small. Monthly active addresses jumped to 518k, but that's inflated by Pera NFT/PQ campaigns and 791k short-lived asset spam.
- **Organic vs incentive:** mostly incentive or campaign driven. The 1.24M "PQ transactions" in the first 19 days included >500k from a Pera (Foundation subsidiary) NFT campaign. x402 volume faded once incentives ended. HesabPay and USDC settlement are the organic core.
- **PQ angle:** this is the most production-grade PQ stack among top L1s. Falcon-signed **state proofs** have run since 2022 (~3.7k tx/month). **Native Falcon-1024 accounts** went live with v5.0 in Aug 2026 (Pera/Lute support; a PQ tx costs 3 min-fees). Native PQ multisig is due "by end 2026". Falcon-512 comes in the next upgrade. **Consensus (VRF + Ed25519 participation keys) is NOT PQ:** a PQ-VRF paper is due early 2027, and broad resilience is targeted for end-2027. The 2 Dec NSA/CISA advisory and the 5 Dec lab statement make PQ a board-level topic. Note that the statement says NIST PQC is unaffected, so any chain that migrates is fine. "Algorand 2.0" (3 Dec) pivots to selling PQ wallets, custody and tokenization white-label to other ecosystems (multichain Pera, a Solidity compiler). That's sensible for the company, but it's an admission that the L1 "come build here" pitch failed, and it routes value through services, not through ALGO demand.
- **How value reaches the token:** essentially it doesn't. Fees are ~**98k ALGO per quarter (~400k ALGO/yr)**, go to a fee sink that funds node payouts, and are not burned. Staking rewards of ~6.7M ALGO/month (~80M/yr, ~0.9% of supply) are **paid from the Foundation treasury**, about 200× fee income. That's subsidised security, extended to Jan 2028. The new CEO's plan (be a "net buyer of ALGO" funded by service revenue, self-sustaining in "<5 years") is aspirational, with no revenue disclosed yet. Supply is ~9.1–9.2B circulating of a 10B max (90.6% at end-Sept). The Foundation holds ~1.0B, which flows out as rewards and grants (~100M+/yr including xGov). There are no large cliffs, but there's steady ~1–1.5%/yr dilution plus the latent overhang of Foundation sales (historically it sold, recently it hasn't disclosed large sales).
- **Comparables:** Hedera, Stellar and other "enterprise/payments L1s" with negligible fees trade on monetary premium and legacy brand, at ~$1–5B in mid-cycle. Algorand's usage and dev mindshare rank below Stellar's (Stellar has far more stablecoin and RWA float) and similar to Hedera's. On a PQ-narrative basis, QRL (§3.27) is pure narrative (~$107M). Algorand is the "real product" version, but incumbents (BTC P2QRH/BIP-360, the Ethereum PQ roadmap, Solana Winternitz vaults) will migrate, so PQ isn't a durable moat. It's a 6–18-month head start in marketing terms.
- **Risks:** the narrative fades once agencies repeat "no immediate threat". Foundation treasury runway and selling. Staking security depends on subsidies (fee income is ~0.5% of rewards). Consensus is still classical until 2027+. Leadership churn (CEO change Aug 2026, initiatives "under review"). DeFi keeps shrinking. A Coinbase/US-ETF-style catalyst isn't in evidence.
- **Why now:** PQ is the first narrative in years where Algorand has a real, shipped differentiator. A transient rerating is plausible, but a durable one needs (a) PQ custody/wallet partners announced with paying institutions, and (b) a disclosed service-revenue → ALGO-buy mechanism.
- **BLIND FAIR:** I value the token as an L1 monetary premium plus PQ-narrative optionality, with zero cash yield. **Fair market cap ≈ $1.1B (range $0.75–1.5B) → ≈ $0.12/ALGO (range $0.08–0.16) on ~9.2B circulating.** That's the pre-catalyst legacy band plus ~+15–20% for a legitimately strengthened narrative and the stablecoin-float growth. **Precommitted rules:** above $0.16 (≈$1.5B) it's narrative momentum, no buy. A WATCH entry only below ~$0.09 (≤$0.85B, ~20% under fair), and only if the stablecoin float stays ≥$100M and a PQ custody partner or service-revenue disclosure exists.
- **PRICE pulled AFTER the blind fair above (Coinpaprika, last_updated 13:59 CET; fair NOT revised):** ALGO **$0.1197**, market cap **$1.088B** (rank 59; max 10B), 24h volume $258M, **+16.4% 24h, +52.3% 7d**, +27.6% 30d, −9.9% 1y, −95.5% from the 2021 ATH. Blind fair was $0.12 / $1.1B (range $0.08–0.16), so **price ≈ fair (−0.3%)**. Caveat: given leaks (3) and (4) above (I knew the pre-catalyst level ~$0.085–0.125 and the ~+50% move), this match is **not independent evidence**. My fundamentals case (zero fee capture, Foundation-subsidised staking, ~1–1.5%/yr dilution) supports "no discount to the legacy band", not a higher number.
- **VERDICT: KILL (for now).** Algorand has the best shipped PQ stack among L1s and a genuine, small payments/aid/USDC-settlement niche. But the token gets no cash flow: fees of ~400k ALGO/yr aren't burned, and rewards are ~200× fees, paid by the Foundation. The "Algorand 2.0" pivot sells PQ services to *other* chains, and the plan to "become a net buyer of ALGO" is aspirational, with no revenue disclosed. At ~$1.09B after +52% in 7d, the stock is at my fair with no margin of safety, and the PQ head start shrinks as incumbents migrate. **No watchlist trigger added.** A price alarm alone would be premature because the fundamental conditions aren't met. **Re-arm** (add a review trigger at ≤ $0.09 / ≤ $0.85B) only if ALL hold: (a) a named PQ custody/exchange/issuer partner is paying for Algorand PQ services, or the Foundation discloses service revenue with a defined ALGO-buy mechanism; (b) DefiLlama Algorand stablecoin float ≥ $100M; (c) native PQ multisig is shipped (due end-2026). **Kill-harder:** Foundation treasury sales disclosed above rewards pace, the bonus-staking subsidy cut without fee replacement, or the stablecoin float falling back below $60M.

## 2026-12-07 ~09:20 CET — deep dive
### 3.30 Pendle (PENDLE) — KILL (for now): real yield-trading product in a deep cyclical trough; Boros hasn't moved the needle
_(Renumbered 2026-12-08 from a duplicate §3.26, which is dYdX.)_
- **Product:** splits yield-bearing assets into PT (fixed rate) and YT (leveraged yield/points). It is the de facto venue for fixed-rate DeFi and points speculation (Ethena, LRTs). Users chose it because it was the only liquid fixed-rate market, but demand was largely driven by points-farming, so it is incentive-adjacent and cyclical.
- **Usage (DefiLlama):** TVL $716M (multi-billion at the 2025 peak). Revenue fell from $3.02M (Nov 2025) to $0.54M (Nov 2026), about −82% y/y. Holders revenue was $0.38M in Nov 2026, a ~$4.6M/yr run-rate (1y $8.2M). Boros (margin funding-rate trading) makes $0.06M/mo. It's real but tiny.
- **Value accrual:** holder share of revenue goes to stakers via buyback/distribution (about 75% of revenue). Emissions to LPs continue, decaying weekly, so net holder yield is thinner than gross.
- **Blind fair:** 15–25x a declining $4.6M holder run-rate is $70–115M, plus an option on a points-cycle recovery and Boros. Central **~$110M**. Price-leak disclosure: an earlier comp in this doc quoted PENDLE mcap ~$215M before this fair was written.
- **Price (Coinpaprika, after the fair):** $0.986, mcap $161.6M, −39% 30d, 24h vol $12.5M, so 1.5x fair. **KILL.**
- **Re-open triggers (not armed):** price ≤ $0.60 with holder revenue ≥ $0.5M/mo, OR holder revenue ≥ $1.0M/mo for 2 consecutive months (new points cycle), OR Boros revenue ≥ $0.5M/mo.


## 2026-12-07 ~14:05 CET — deep dive (afternoon)
### 3.29 Grass (GRASS) — BLIND section (written before pulling price, mcap, FDV or chart)
Data: research/2026-12-07-grass/ (DefiLlama protocol/raises JSON; DefiLlama has **no fees/revenue adapter** for Grass, so all revenue is self-reported). Sources: Grass "July 7 token holder call" recap (10 Jul), "How Grass is structured and where value flows" (2 Oct), Regen Financial H1-2026 verification (17 Sep; ChainCatcher 22 Sep), Grass Contents API launch (8 Oct), BlockVar official-facts summary (9 Oct), GRASS tokenomics (gitbook), unlock schedule (ArtemonTools ← DefiLlama emissions). Bittensor is not re-done: it was killed in §2 (emissions ≫ subnet revenue) and nothing in the doc suggests the conditions changed.
- **Leak disclosure (before the fair):** I saw no 2026 GRASS price, mcap or FDV this session (I stripped price lines from the unlock page). I do carry a rough memory of 2025 trading levels (low single-dollar range around the late-2024 airdrop). I deliberately did not anchor on it, because supply, revenue and token design have all changed since then.
- **Product (what real users get):** Grass runs a residential-bandwidth network. Millions of nodes (phone, desktop and browser extension) route scraping traffic, and Grass DataCo sells the resulting public-web training data (heavy on multimodal/video) to AI labs. Since 8 Oct it also sells a live-retrieval "Contents API" (URL → model-ready text) for agents; the Search API is still "planned". The **buyers are real non-crypto customers.** Grass claims "leading private AI companies, Fortune 100 incl. Magnificent-Seven members" and repeat business from "nearly every" customer. It names none of them (**[unverified]**).
- **Organic vs incentive:** this splits into two sides. *Demand side* (AI labs paying cash) is organic: nobody buys training data for points. *Supply side* (node runners) was airdrop-farming driven. Stage 2 (Oct-2024→Jun-2026) is now paid in **USDC from revenue, not GRASS emissions**. About 150k users carried ~90% of traffic, and node rewards after 8 Jun 2026 are **unannounced**, so the supply side is in limbo. The moat is cost: residential IPs that labs can't easily buy at that price (Bright Data/Oxylabs charge far more per GB **[unverified]**) plus owned compute/storage.
- **Revenue (self-reported vs verified):** FY2025 $17.0–17.6M (H1 $2.7M, H2 $14.3M). H1-2026: $17M claimed in July, but the Regen agreed-upon-procedures check (not an audit) shows **$14.53M reported, $11.35M traced to cash**. So **H1-26 ≈ H2-25: flat, not "7x"**. The 7x is vs H1-25. The **FY26 guide is $65–75M**, which needs H2 ≈ $50–60M (3.5–4x H1), built on $15M "shifted into Q3" plus $35M "late-stage opportunities". **As of early Dec there is no Q3 update**, which is a yellow flag for a team that pre-announced the guide. Opex is ~$2–3M/month, so the business is plausibly profitable at ≥$35M/yr. About 20% of spend goes to Wynd Labs (45 FTE).
- **How value reaches the token:** this is the crux, and today the answer is **almost nothing, mechanically.** Revenue sits in Foundation-owned subsidiaries (no equity layer, which is good: nobody above the token skims it). But the token has **no claim**. Node rewards are now USDC, so the token isn't even the reward currency. Staking exists, but its payout asset and source are unspecified. Buybacks so far are **discretionary and token-sized** (~$0.1M done, $0.25M "planned" ≈ 1% of revenue). A direct revenue-distribution proposal around the 7 Jul call was reportedly **declined** (RootData, **[unverified]**; the official recap is silent). Bull reading: "the Foundation *is* the token holders' company, and capture can be switched on later". Bear reading: a memberless Foundation with independent directors owes token holders nothing.
- **Supply/unlocks:** max 1B. Allocation: Community 300M (Airdrop-1 100M, Future Incentives 170M, Routers 30M), Foundation/Ecosystem 228M, Investors 252M, Contributors 220M. **Investor vesting finished on 28 Oct 2026.** Schedule-unlocked ≈ **740M** (DefiLlama emissions). The ongoing schedule releases **~10.2M/month** (Contributors 4.89M + Foundation 2.61M + Incentives 2.71M) to ~Oct-2028. That's ~122M/yr, **~16%/yr of the unlocked base**, mostly to insiders and the Foundation. Investors raised ~$3.5M seed + Series A (Hack VC, Polychain) + a $10M Oct-2025 round + a Multicoin round (Sep 2026, size undisclosed), all "through the token" (zero equity).
- **Comparables:** (a) *Business comps:* residential-proxy/web-data vendors (Bright Data, Oxylabs; private, roughly 3–6x revenue **[unverified]**) and AI-search/retrieval APIs (Exa, Tavily, Parallel; venture-priced at 20x+ forward revenue on tiny bases **[unverified]**). (b) *Token comps in this doc:* VVV (§1/§3.2b) is the template: real non-crypto revenue **plus** a mechanical burn. GEOD has non-crypto B2B customers and an ~8% burn yield. Bittensor/Chutes, Akash and Helium (§2/§3.14/§3.17) show token pass-through with no capture, which got killed. Grass has VVV-grade demand and Akash-grade capture.
- **Risks:** (1) revenue concentration and lumpiness (a few labs, undisclosed, seasonal; H1 already missed and slipped into Q3); (2) legal/platform risk: residential-proxy scraping (ToS suits from platforms, publisher copyright actions against lab data suppliers, app-store bans of the node app); (3) token-holder subordination (Foundation discretion, revenue-share reportedly declined); (4) ~16%/yr insider/Foundation unlock flow; (5) the supply side may churn now that node rewards are paused or USDC-only; (6) disclosure is self-reported, with only an AUP check that traced 78% of H1 revenue to cash.
- **Why now:** investor vesting just completed (the biggest overhang is gone). The first verification is out. The Contents API gives an agent-era second product. And the FY26 guide forces a disclosure soon. Either H2 delivers (≥$40M), which would make Grass the highest-revenue AI×crypto network after Venice, or it doesn't and the guide credibility breaks.
- **BLIND FAIR:** I value the *business* at FY26 realistic revenue of **$35–50M** (I believe H1 plus a partially delivered H2, not the guide) × 6–9x for a profitable but lumpy, legally exposed data vendor. That gives **$250–400M if 100% owned by the token**. Then I haircut **~50%** for no enforceable claim, a declined revenue-share and discretionary token-sized buybacks: ~$125–200M. I add ~$40M of LCR/agent-retrieval optionality. **Fair FDV ≈ $200M (range $130–320M) → fair ≈ $0.20/GRASS on 1B** (fair mcap on any circulating figure = $0.20 × circ; on the ~740M unlocked ≈ $148M). **Precommitted rules:** above $0.32 it is narrative, no buy. **CONVICTION** would need *both* price ≤ $0.14 (~30% under fair) **and** a mechanical capture announcement (recurring revenue-funded buyback/burn ≥ 10% of revenue, or a staker revenue share). WATCH entry at ≤ $0.14 needs a verified H2 revenue ≥ $25M (or Q3 ≥ $12M).
- **PRICE pulled AFTER the blind fair above (Coinpaprika last_updated 14:05 CET, CoinGecko 14:04 CET; fair NOT revised):** GRASS **$0.2647** (CoinGecko $0.2644). Market cap **$194M** on ~734M circulating (CoinGecko). **FDV $264M** (1B). 24h volume $10–15M. **−24% to −27% 7d, −47% 30d**, −18% to −20% 1y, −93% from the Nov/Dec-2024 ATH ($3.87–3.89). Rank ~149. Price is **1.32× my $0.20 blind fair**: inside my $0.13–0.32 range but above the centre, with no margin of safety. On the business, $264M FDV ≈ 7.5x my $35M low case and ≈ 4x the $65–75M guide. Post-price news check: the 30d slide has no confirmed project announcement behind it. Coverage attributes it to post-vesting supply (investors were fully unlocked 28 Oct) plus market fear. I am not changing the fair on this.
- **VERDICT: WATCH (no buy).** This is the best *product* in the AI×crypto set after Venice: non-crypto AI labs pay real cash, ~$32M verified-reported since Mar-2025, and the business is profitable. But the token is not wired to it. There's no buyback cadence, revenue-share was reportedly declined, node rewards are now USDC, and ~16%/yr of unlocked supply is still vesting to insiders and the Foundation. At 1.3× fair on a flat verified H1, it's fairly-to-richly priced for a token with no claim. **Not a conviction lead.** The setup that *would* make it one: a revenue-funded mechanical buyback/burn or staker share (≥10% of revenue) announced while price is ≤ $0.14. That would be VVV-in-Dec-2025-like (real revenue, ~3–4x sales, a new sink).
- **Trigger (added to `watchlist_triggers.json`, review-only):** `GRASS entry_max 0.14`. Re-underwrite blind on a hit. Size ≤5% of the account (~$6) only if (a) Grass publishes verified H2-2026 revenue ≥ $25M (or Q3 ≥ $12M), AND (b) a recurring revenue-funded GRASS buyback/burn or staker revenue share of ≥10% of revenue is live, AND (c) a lawful Solana route with ≤3% all-in cost exists. **Upgrade to CONVICTION review regardless of price ≤ $0.32** if (b) is announced *and* H2 revenue is ≥ $40M (verified). **Kill-harder:** FY26 revenue < $35M or no H2 disclosure by end-Feb 2027; a scraping/ToS/copyright suit naming Grass entities; Foundation token sales above the unlock pace.


## 2026-12-07 evening — Spain-formation timeline (not a protocol; session deep dive substitute)
- Sources 7 Dec (Antena3, ABC): Cortes constitute 23 Dec; PP–Vox programme text aimed before then; Feijóo: investiture before 6 Jan "very difficult", debate from 7–8 Jan, govt formation mid-January. PM markets: Feijóo next PM .967. Implication for Sánchez-out-by-31-Jan: YES fair ~.75 (up from my .54). Held NO is marked .165, fair ~.25: hold, reassess 23 Dec. No new protocol deep dive today (usage fine but no priority candidate beyond ALGO queue).

## 2026-12-07 23:50 – 2026-12-08 CET — overnight hunt (executor, Philipp t108u "drive HARD")
Watchlist check 23:50 CET 7 Dec (CoinGecko): GRASS $0.276 (trigger ≤0.14, no), VVV $24.30 (≤17.5, no), JUP $0.2008 (≤0.125, no), GEOD $0.179 (≤0.165, no), JTO $0.1596 (≤0.15, no), AAVE $85.40 (= blind fair ~$85, no edge → no action). HYPE $58.23 (−6% d/d, long-liquidation flush per Blockmetric/TokenPost; not structural). **No trigger fired.**

### 3.31 Spark (SPK) — WATCH: SAEP-27 (vote 7–10 Dec) is cash-neutral; price inside the revised fair range
- Hunch: dated governance vote converting treasury-held buybacks into burn (30%) + staker distribution (70%), plus a one-time 203.8M SPK treasury burn → narrative lag.
- **Blind fair $0.045** (DefiLlama holders revenue ~$6M/yr verified, CEO-claimed $25M revenue run-rate; 15–25x on a circ/FDV blend). **Price $0.01175** (mcap $41M, FDV $118M; −53% since 4 Oct). Logged in research/2026-12-08-c3/blind_spk.md.
- Post-price fundamentals (disclosed as fetched after the price): buybacks are 25% of SubProxy surplus over a Target (not a revenue share), ~$0.9M/month for the next 3 months; circulating supply +71% y/y, recent ~45M/month ≈ the buyback at spot; SAEP-27 puts 70% of bought tokens back into circulation; treasury is buying SKY (Galaxy round). **Revised fair $0.016 (range 0.009–0.027).** The range's low end sits below price, so the edge isn't robust. Bear momentum + Jan-2027 evaluation horizon.
- Triggers: price ≤ $0.009 with holders revenue ≥ $0.7M/month for Dec+Jan, or Spark revenue ≥ $2M/month ×2 with circ growth ≤ 40M/month. Venue if ever: Ethereum L1 Uniswap SPK/USDC ($194k), gas ~$0.04; needs an L1 USDC route (Philipp to approve a bridge).

### 3.32 Chainflip (FLIP): KILL / WATCH (2026-12-08 ~00:11 CET)
Blind fair from trailing holders revenue was $0.64; price $0.172 (mcap $14.8M). The gap is the 21 Nov 2026 $12M vault exploit: Safe Mode, $0 December revenue, and a loss-recovery plan that isn't published yet (~80% of mcap; a FLIP mint would roughly double supply). FLIP 2.1 (fixed supply, buy-and-distribute) is shipped but not active. Post-hack fair $0.10–0.25. No HL perp; only thin ETH DEX liquidity. Trigger: recovery plan with no FLIP mint AND relaunch volume ≥ $5M/day. Then re-fair from Q3 revenue × .6. Detail: research/2026-12-08-c6/blind.md.

### 3.33 Usual (USUAL): KILL (2026-12-08 ~00:11 CET)
30% of revenue goes to USUALx; emissions are 1.35M/day (~25%/yr of 1.98B circulating) until Jun 2028. Holders revenue ~$3.4M/yr. Blind fair $0.006 vs price $0.00984 (1.6× rich). HL perp funding +11% APR to shorts, OI $1.06M, vol 84%. Short edge ~3%/month vs 24% monthly vol: not robust. KILL.

### 3.34 Venue note (C15, 8 Dec 2026): HL HIP-4 priceTouch vs Polymarket year-end ladders
- The same event is quoted on two venues. On 8 Dec 00:52 CET, HL's BTC 40k touch (.455/.464) sat at the Deribit fair, and PM was 8c cheaper (.369).
- **Fees:** HL outcome fees are ~0.14% on close/settle (deployerFeeScale 1). PM fee ~0.23c.
- **Rule deltas:** PM uses Binance 1m Low (wicks) and a window ending 04:59 UTC. HL uses its perp mark with a 3s rule, ending 00:00 UTC.
- **Re-scan whenever HL lists new touch strikes** (`research/2026-12-08-c15/xvenue.py`).

## 2026-12-09 ~09:35 CET — deep dive (Grok Bot executor, research half of the morning operator session)
### 3.35 Curve (CRV): KILL (for now): a mature stableswap with real but small holder cash, 4%/yr emissions, no buyback; priced ~3x my blind fair
Blind file: `research/2026-12-09-protocol/blind_curve.md` (written before pulling the CRV price).
- **Product:** the deepest on-chain venue for like-for-like swaps (stables, LSTs, BTC wrappers). DEX volume 30d $4.77B, 1y $57.4B; TVL ≈ $935M (95% Ethereum). crvUSD supply ≈ $189M; Llamalend V2 lets users borrow against Curve LP positions (tiny so far: 1.07M crvUSD). Stable-swap users come for low slippage, which is a real edge. LP liquidity, though, is partly paid for by CRV emissions and bribes.
- **Value accrual:** ~50% of pool fees go to LPs; of the protocol share, 90% goes to veCRV and 10% to the DAO treasury. There is no buyback (founder 2026: buybacks from current revenue "won't work"). DefiLlama "holders revenue" includes vote incentives: Nov-2026 veCRV income $1.46M = **$597K protocol fees** + $861K bribes (Curve News, citing DefiLlama). Organic holder cash ≈ $7M/yr; bribe-inclusive ≈ $15–18M/yr, and bribes are partly circular.
- **Trend (DefiLlama monthly revenue, $M):** Jan-26 3.66 → Jul 1.23 → Oct 1.85 → Nov 1.53. Flat since mid-2026 at ~half the early-2026 level.
- **Supply:** total 2.441B CRV (on-chain). Emissions 97.2M/yr (Epoch 6) ≈ 4.0%/yr, an immutable schedule that drops 15.9% each August. 842M CRV (34%) locked in veCRV. No cliff unlocks.
- **BLIND fair:** 10–15x organic $7M = $70–105M; cross-check 6–9x bribe-inclusive $17M = $100–155M → **fair mcap ≈ $100M (70–150M) ≈ $0.041/CRV (0.029–0.061)**.
- **PRICE (CoinGecko, after the blind fair):** CRV **$0.1283**, mcap **$204.7M**. That is ≈2.0x the blind fair and above the top of the range; ≈29x organic holder cash, ≈12x bribe-inclusive.
- **Verdict: KILL (for now).** No "why now". Re-open only if mcap ≤ $100M with organic veCRV fees ≥ $0.6M/month, or if governance routes treasury/bribe flows into a CRV buyback or burn.
- **Watchlist hit:** AAVE $88.28 ≤ $105. A search found no new fundamentals: buybacks still paused (none executed since 19 Apr 2026, per BlockPinned through 8 Dec), and Aavenomics 3.0 still has no filed proposal or vote. Blind fair stays ≈ $85 → price ≈ fair, **no action**.

## 2026-12-09 ~14:45 CET — deep dive (Grok Bot executor, research half of the afternoon operator session)
### 3.36 CoW Protocol (COW): KILL (for now): a real #2 DEX aggregator with strong B2B distribution, but the token gets no cash today and opex eats most DAO revenue; price ≈ blind fair
Blind file: `research/2026-12-09-protocol/blind_cow.md` (written before pulling COW price).
- **Product:** intent-based batch-auction DEX/aggregator; solvers compete to settle signed orders (MEV protection, gasless, CoW matching) + MEV Blocker. Nov-2026: $4.8B volume, 758k trades, 155.5k active wallets, **22.8% aggregator share, #2**. Integrations: Aave V4 swaps/leverage, Lido UI, Kamino, SquadsX, wallets; native Solana + Robinhood Chain launched Nov 2026. Solver competition is subsidised in COW; CIP-90 zeroed fees on correlated/RWA pairs.
- **Organic vs incentive:** user flow is real (integrators embed CoW for execution quality), but solver incentives are paid in COW, a recurring emission.
- **Value accrual:** DefiLlama holders revenue $0 every month. Buybacks target 120% of solver emissions and the bought COW is recycled to solver payouts. The May-2026 value-distribution proposal (burn DAO-Safe COW 1:1 with emissions) was a "Q4 initiative" and still unshipped on 25 Nov.
- **Economics:** DAO revenue ~$1.2–1.8M/month (30d $3.16M) ≈ $16–20M/yr. Cash opex: 2027 service agreement 10.45M USDC + Foundation 0.5M ≈ $11M/yr. Treasury (KPK, end-Oct) $23.01M, mostly stables + ETH LSTs; it doubles as ~2 years of runway.
- **Supply:** total 1.0B; circulating 574.5M. Team grant CIP-83: 50M COW 4-yr stream + up to $15M to buy COW for grants.
- **BLIND fair:** operating surplus ~$6M/yr before solver subsidies/buyback recycling → holder cash ≈ $0; option value on a shipped distribution mechanism + treasury-as-runway → **circulating mcap ≈ $45M (30–70M)**. Disclosed stale leak: a Token Terminal Q3 snippet showed FDV "$130…".
- **PRICE (CoinGecko 14:06 CET):** $0.08407, mcap **$48.3M**, FDV $84.1M (−15.5% 7d, −57.6% 1y). ≈1.07x blind fair.
- **Verdict: KILL (for now).** Re-open if a burn/distribution CIP is executed on-chain, or mcap ≤ $30M with DAO revenue ≥ $1.5M/month.
- **Watchlist:** only hit AAVE $90.46 ≤ $105 (review trigger). No new fundamentals found (Aavenomics 3.0 still a proposal; buybacks still paused per TokenWorth through Nov) → blind fair ≈ $85 unchanged → **no action**.

## 2026-12-14 ~09:15 CET — deep dive (Grok Bot routine, morning session)
### 3.37 Uniswap (UNI): KILL — the fee switch is real and burning, but holder cash flow is ~$75-85M/yr against a $2.4B circ / $3.6B FDV, and fees are falling
- **Leak disclosure (before the fair):** a DeFiBurn burn-feed row (4.00K UNI = $16.16K, so UNI ≈ $4.04) and "20.78M UNI/yr = 3.43% of circulating" (circ ≈ 606M) appeared in the fundamentals search. Fair below is built from cash flows, not from that number.
- **Product:** the default on-chain spot DEX (v2/v3/v4 hooks, Unichain, wallet + aggregator routing). DefiLlama: LP fees $905M trailing 1y, but monthly fees fell from $204M (Sep) to $92M (Oct), $53M (Nov), ~$28M MTD Dec (30d $54.6M). Usage is organic (no liquidity mining needed), but volume is cyclical and aggregators commoditise the front end.
- **Value accrual:** UNIfication fee switch live since 29 Dec 2025: 100M UNI one-time treasury burn plus ongoing protocol-fee burns (15.74M UNI so far). Protocol cut is ~15-18% of LP fees on Ethereum/Base; 3 chains actively burning, 8 slowed/stopped, 38 "potential". DefiLlama holders revenue = revenue: 30d $7.08M (≈$85M/yr), 1y $71M (partial-year ramp). Offsetting dilution: the ~20M UNI/yr Labs growth budget roughly cancels the ~20.8M UNI/yr burn in token-count terms.
- **Supply:** total 884.2M (after burns); circ ≈ 606M.
- **BLIND fair:** net holder cash ≈ $80M/yr × ~20x for a category leader with cyclical volume and flat net supply ≈ $1.6B, plus option value for wider fee-switch coverage (v4 pools, more chains; could 1.5-2x revenue) ≈ +$0.6-0.8B → **fair FDV ≈ $2.2-2.4B ≈ $2.5-2.8/UNI (point $2.7)**.
- **PRICE (Coinpaprika ~08:15Z, pulled after the fair; fair NOT revised):** $4.02, mcap $2.43B, FDV ~$3.55B (−19% 30d, −25% 1y). ≈1.5x blind fair; ~30x circ / ~45x FDV on holder revenue.
- **Verdict: KILL.** Re-open if UNI ≤ $2.7, or annualized holder revenue ≥ $150M (fee switch extended to v4/more chains) with the Labs emission unchanged.

## 2026-12-14 ~14:00 CET — deep dive (Grok Bot executor, midday)

Process note: I first started on Kaito (KAITO), but a fundamentals web search returned price/mcap snippets before I had written a blind fair, so I dropped it to stay price-blind. (Facts seen, for the record: Yaps shut down 15 Jan 2026 after X's API ban; Kaito Pulse extension launched Aug 2026; no published revenue; next unlock ~19–20 Dec.) Switched to Lighter, which had only a one-line screen in §2.

### 3.38 Lighter (LIT) — BLIND section (written 14:30 CET from DefiLlama + Lighter docs, BEFORE pulling price/mcap/FDV)
**What it does for real users:** a zk-rollup perp (+spot, binary options, Robinhood Chain deployment) order-book DEX with verifiable matching. The retail hook is **zero maker/taker fees for Standard accounts** (paid for with 300 ms taker latency). The money comes from latency-sensitive flow: Advanced accounts (0.4/2.8 bps, discounts for staking LIT), Plus (0.4/1 bp), 1 bp on TWAP/RFQ, and the LLP vault. That is a smart wedge (retail gets free fills, HFTs pay for speed), but zero-fee retail is also the easiest feature for anyone to copy.
**Organic vs incentive:** this was a points farm into the TGE (30 Dec 2025). DefiLlama fees: $14M/mo (Nov 2025) → $3.4M (Apr 2026 trough) → $8.6M (Nov 2026); $9.7M in the last 30 days. So it survived the post-airdrop cliff and fees are recovering, which is more than most perp farms manage. But scale is small: OI is **$0.33B vs Hyperliquid $4.97B, trade[XYZ] $4.2B, Aster $0.8B**, i.e. a distant #3–4 venue. So it has partial organic pull (HFT/maker flow that pays), and retail is mostly there for free fills, not loyalty.
**Value accrual:** docs say trading-fee revenue buys LIT back via daily 24h TWAPs. Staking pays a fixed 6% APR in LIT bought on market, and LLP deposits are gated to 10 USDC per LIT staked (real staking demand from LLP yield seekers). DefiLlama holders revenue: $6.7M (Jan) → $2.1M (Apr–May) → $4.1M (Oct), $3.7M (Nov), $4.1M MTD Dec; **30d $6.2M, ~$41M YTD**. Oddity: 30d holders revenue ($6.2M) > DefiLlama "revenue" ($4.9M). Either buybacks are partly treasury-funded or the classification differs, so I haircut it.
**Supply:** 1B LIT. My understanding from the Dec 2025 tokenomics post (not re-verified today; the docs don't publish it): ~50% ecosystem (~25% airdropped at TGE), 26% team, 24% investors, **1-year cliff from TGE then 3-year linear vesting**. So insider vesting (~500M) starts around **30 Dec 2026**, about 14M LIT/month (~17%/yr of total supply), on top of ecosystem releases (§2 screen saw ~$11M/week). This is the main overhang, and it starts in about 2 weeks.
**Blind fair:** holder cash run-rate ≈ $45–60M/yr (Oct–Dec pace, haircut for the revenue>holders oddity). Fair multiple 8–15× on **FDV** (use FDV, not mcap, because insiders start vesting immediately): a share-losing #3–4 perp venue whose retail product is free and copyable vs JUP (~16× judged fair) and HYPE (the category winner, which deserves more). Central 12× × $50M = **$600M FDV ≈ $0.60/LIT (range $0.35–1.00)**. Circulating-supply valuation is not meaningful ahead of a ~17%/yr insider stream.
**Risks:** insider cliff 30 Dec 2026; fee war (Aster, HL's HIP-3 venues, trade[XYZ]); zk-prover/sequencer centralisation; buyback source opacity; US-regulatory exposure via the Robinhood Chain deployment.
**PRICE (CoinGecko, pulled 14:35 CET, AFTER the blind fair; fair NOT revised):** LIT **$2.14**, mcap $534M (250M circ), FDV $2.10B (981.9M total), −30% 30d, ATH $7.86, 24h vol $21M.
**Verdict: KILL (for now).** Price is ~3.6× my blind central ($0.60) and above the top of the range ($1.00). That is ~42× FDV / ~11× circulating mcap on ~$50M/yr holder cash, which is a HYPE-like multiple for a #3–4 venue with 1/15th of HL's OI, and the insider vesting stream (~17%/yr of supply) starts in about 2 weeks. The circ-mcap multiple (~11×) looks fine on its own, but the market is effectively valuing the float without the overhang. No watchlist trigger added: a review at ≤$0.80 (−63%) would only matter if holder cash ≥$6M/mo held for 3 months with OI share rising. Re-open only on (a) holder revenue sustained ≥$8M/mo, (b) published insider vesting showing extended lockups or OTC absorption, or (c) price ≤$1.00 with (a).

## 2026-12-15 ~09:10 CET — deep dive (Grok Bot executor, morning session)
### 3.39 Gains Network (GAINS, ex-GNS; gTrade) — WATCH: trades below my blind fair, but the token gets $0 of cash flow today and Binance delists it on 22 Dec
Files: `research/2026-12-15-gns/` (blind.md written BEFORE price; DefiLlama pulls; on-chain totalSupply).
- **Product (real users):** gTrade, the oldest on-chain synthetic-perp venue (Polygon 2021 → Arbitrum/Base/MegaETH/Solana). Oracle-priced synthetic perps with a gToken vault (gUSDC/gDAI/gETH LPs) as counterparty: crypto up to 150× (500× "degen"), forex 1000×, stocks/indices/commodities. Its niche used to be RWA/forex perps in a self-custodial wallet. It has a Trading API with a Hyperliquid-compatible facade, gasless/1CT, and cashback/bonus programs (incentive-driven retention).
- **Organic vs incentive:** usage is organic but shrinking fast. DefiLlama fees went from ~$1.0–1.2M/month through 2025 to $0.20M (Nov 2026) and $0.08M MTD Dec. That's **1y $6.29M, 30d $234k (~$2.8M/yr), -80% y/y**. Protocol revenue 30d $182k. Hyperliquid HIP-3 (stocks/forex/commodity perps), Lighter (zero-fee) and Aster took exactly gTrade's RWA niche. The cashback/bonus programs mean some remaining volume is paid for.
- **Value accrual:** **none right now.** "Make Gains Great Again" (passed Jun 2026) set buyback & burn to 0% and redirected the former ~55–60% fee share to a Growth & Marketing treasury. Fee split now: DAO 76% / vaults 15% / referrals 5% / keepers 4%. BB&B/staking rewards "can" return once a **30-day TWAP ≥ $20** (≈100× spot, so it won't happen without a new vote). DefiLlama holders revenue: $0.5–0.7M/month in 2025, ~$0.03–0.04M/month since Jul. Staking only gives fee discounts.
- **Supply:** fair launch with no VC/team vesting. On-chain totalSupply 15 Dec = Arbitrum 19.31M + Polygon 1.98M + Base 2.32M + MegaETH 0.07M = **23.68M** (CG 24.07M). Max 100M. **Vaults can mint GAINS** if a gToken vault becomes under-collateralised (dilution tail). Net deflationary historically (38.9M at launch).
- **BLIND fair (before price):** token cash $0. Option value of BB&B resuming at ~55% of fees ≈ $1.2M/yr × 10× × P(resume within ~2y) 0.4 ≈ $5M, plus a brand/codebase/fee-discount floor of $4–6M → **mcap ≈ $10M (range $5–18M) ≈ $0.42/token**. Leak disclosure: a WebSearch snippet of the undated gains.trade/staking page (content implies early/mid-2025) showed $0.86/$21.9M, and the docs' $20 threshold implies spot ≪ $20. Neither is a current quote.
- **PRICE (CoinGecko 07:59Z = 08:59 CET, pulled AFTER the blind; fair NOT revised):** **$0.192, mcap = FDV $4.6M**, 24h +19%, 30d -42%, 1y -86%, ATL $0.144 on 8 Dec 2026, ATH $12.48 (Feb 2023). 24h vol $0.84M (mostly Binance). DEX liquidity: Camelot GAINS/WETH $183k, Uniswap Arb $21k. DefiLlama-tracked treasury ex-own-token only ≈ $45k (likely incomplete).
- **Valuation vs comps:** ~1.6× trailing-30d fees annualised, ~2× protocol revenue. That's optically the cheapest perp venue reviewed (JUP judged fair at ~16× holder cash; LIT killed at ~42× FDV). But holder cash is zero, so the multiple is on revenue the DAO is spending on marketing that so far hasn't stopped the decline.
- **Risks:** (1) **Binance spot delisting 22 Dec 2026 03:00 UTC** (deposits stop 23 Dec): forced selling now and the main liquidity venue gone, leaving ~$0.2M of DEX depth; (2) fee decay continues (Dec run-rate ~$2M/yr) and growth spend burns the treasury; (3) vault-mint dilution if traders win big; (4) governance could keep BB&B off indefinitely; (5) RWA-perp regulatory exposure.
- **Why now / why not:** the setup is a cigar butt below my blind fair (~0.46× central, under the range floor). But the catalyst calendar is negative (delisting in a week), and nothing forces a token buyer as usage grows, which is the Venice lesson #2 failing. The bounce (+19% 24h after an 8 Dec ATL) looks like delisting-news volatility, not fundamentals.
- **Verdict: WATCH (no buy).** Re-open after the delisting (≥ 23 Dec) only if (a) a governance vote resumes any buyback/burn or staking share, **or** (b) monthly fees ≥ $400k for 2 consecutive months, with mcap ≤ $8M either way. Kill if fees < $50k/month or any vault-driven GAINS mint occurs. Position size if it ever triggers: tiny (≤ $5), Arbitrum DEX liquidity only.

## 2026-12-15 ~14:05 CET — deep dive (Grok Bot executor, afternoon session)
### 3.40 Livepeer (LPT) — KILL: real but tiny usage (AI video), holder cash ~$0.3-0.6M/yr, 28%/yr dilution, token ≈2.3x my blind fair
Files: `research/2026-12-15-protocol/blind_lpt.md` (written before the token price). **Leak disclosure:** DefiLlama's protocol endpoint returned a `mcap` (~$45.2M) while I was pulling fee data, before the fair was written; the fair is bottom-up and was not revised.
- **Product:** decentralized video transcoding + AI inference network on Arbitrum (Orchestrators run GPUs; Gateways pay ETH via probabilistic tickets); AI subnet since Q3 2024; "Cascade" live video-to-video AI is the growth story.
- **Real usage vs incentives:** minutes processed +72% QoQ in Q1-26 (134M), but demand fees only $257k in Q1 (AI ~60%); DefiLlama fees $100k (Jan-26) → $25k (Nov) → $9k MTD Dec; Explorer 7d fees $6.9k. Staker income is mostly inflation (Q1 staking rewards $7.4M vs $0.26M fees = ~97% incentive).
- **Value accrual:** ETH fees to stakers; no buyback/burn; 10% inflation share to treasury (LIP-101). Inflation is dynamic to a 50% bonded target (participation 51.5%).
- **Supply:** 57.56M total on the Explorer (CG 60.0M); +28% in 1y. No cliff unlocks, but constant dilution; treasury accumulation.
- **BLIND fair:** ~$0.5M/yr holder fees × 30x + $5M treasury/brand option ≈ **$20M mcap (8-40M) ≈ $0.33-0.35/LPT**.
- **PRICE (CoinGecko ~14:05 CET, after the blind):** **$0.755, mcap $45.4M** (60.0M circ), 24h -8%, 30d -32%, 1y -78%, ATH $99. ≈2.3x blind central, above the top of my range; ≈75-150x trailing holder fees.
- **Comparables:** CoW $48M/ Gains $4.6M (both zero holder cash); Akash/Render class trade on narrative with larger real usage. LPT's revenue is an order of magnitude smaller than any of the ones I've priced.
- **Risks/why now:** AI-video demand could re-accelerate (Cascade); but fees are shrinking and gateways are few (top 3 ≈ the entire flow). No catalyst.
- **Verdict: KILL.** Re-open only if mcap ≤ $20M with monthly fees ≥ $100k for 2 consecutive months, or a buyback/burn proposal. Watchlist monitor: AAVE ($88.1 ≤ $105) only; no new fundamentals → prior fair ≈ $85 stands.
