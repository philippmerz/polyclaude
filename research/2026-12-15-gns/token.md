---
agent:
  instructions: Use this search API to find relevant content across this site with keywords or natural-language queries, instead of crawling individual pages. Results are returned in Markdown.
  endpoint: https://docs.gains.trade/.well-known/search?q={query}
  method: GET
  documentation: https://developers.cloudflare.com/ai-search/how-to/search-for-agents/
---

> ## Documentation Index
> Fetch the complete documentation index at: https://docs.gains.trade/llms.txt
> Use this file to discover all available pages before exploring further.

# GAINS Token

> The $GAINS utility token powers the Gains ecosystem.

## GAINS: The Utility Token Powering Gains

![](https://mintcdn.com/gains/FCyVOdVfN-_VqQ5X/images/wXOWvRhpSi3XTdH985Gr-img_9812.png?fit=max\&auto=format\&n=FCyVOdVfN-_VqQ5X\&q=85\&s=5cfdd878156cdfd361c5c8f69e805131)

*GAINS token mechanics: how revenue sharing, vault stability, and fee discounts work together within the Gains ecosystem.*

### Introduction

\$GAINS is the backbone of Gains, enabling efficient liquidity management, revenue distribution, governance, and long-term sustainability. Designed with flexibility in mind, its tokenomics evolve based on community decisions and market conditions. Over time, \$GAINS has been **net deflationary**, reinforcing its role in the ecosystem.

Originally launched as **\$GFARM2** on Ethereum, the token underwent a fair distribution through ETH and LP pools before being migrated to Polygon with a 1:1000 split, rebranding as \$GAINS. It now operates across multiple chains, supporting Gains' growth and stability.

> [!NOTE]
>
> The GFARM2 to \$GAINS migration contract has been paused since October 19, 2026, so GFARM2 can no longer be converted through it. If you still hold GFARM2, open a ticket in the #open-ticket channel of our [Discord](https://discord.gg/CZzb5XQpYQ) by December 31, 2026 (UTC). Explain your case and include your wallet address, the chain and the amount. Requests are reviewed one by one, and eligible GFARM2 can be converted to \$GAINS manually. Support will never ask for your seed phrase or private key. The migration contract is listed under [Old Contracts](https://docs.gains.trade/what-is-gains-network/contract-addresses.md#old-contracts).

### GAINS Utility and Tokenomics

\$GAINS serves multiple core functions within the Gains ecosystem:

1. **Revenue sharing** - Trading fees can be used for buyback and burn (BB\&B), with flexibility for direct staking rewards depending on governance decisions.
2. **Counterparty utility** - Acts as a balancing mechanism for vaults, supporting liquidity efficiency and protocol stability.
3. **Fee discounts** - \$GAINS can be staked for fee discounts in tiers up to 50%. See [\$GAINS Discounts](https://gains.trade/portfolio/gns-discounts).

#### **How Buyback & Burn (BB\&B) Works**

> [!WARNING]
>
> Buyback & burn is **currently paused**. Following the [Make Gains Great Again](https://gov.gains.trade/t/make-gains-great-again/226) vote (passed June 2026), the protocol is in a growth phase and the revenue described below is redirected into growth & marketing. Buyback/burn and staking rewards can be re-introduced by the DAO once \$GAINS reaches a 30-day TWAP at or above \$20. See [GAINS Staking](https://docs.gains.trade/liquidity-farming-pools/gains-staking.md) for the current status.

When active, BB\&B works as follows:

* **Trading Fees (55%)** – The majority of Gains' revenue (from open and close fees in USDC, DAI, WETH) is used to buy back \$GAINS from the market, reducing supply.
* **Dynamic % of Trader PnL** – Depending on the [gToken Vaults](https://docs.gains.trade/liquidity-farming-pools/gtoken-vaults.md)’ health, a portion of trader losses/profits are used for \$GAINS buybacks/mints.

BB\&B **creates sustained buy pressure**, followed by **supply reductions** — benefiting all \$GAINS holders through **organic deflation**. The revenue distribution model adapts based on governance votes, and can reintroduce the [**direct staking rewards (SSS)**](https://medium.com/gains-network/gns-single-sided-staking-real-yield-and-decentralization-e66d1089b664) or [**Buyback & Distribute (BB\&D)**](https://medium.com/gains-network/evolving-gains-network-tokenomics-introducing-buyback-and-distribute-c15ce1fa8fdb) model in the future.

Track GAINS burn and supply metrics on [GAINS staking](https://gains.trade/staking).

You can also use this [Dune dashboard](https://dune.com/midgetwhale/gns-burn).

#### **GAINS Tokenomics: Adaptive & Deflationary**

\$GAINS supply mechanics balance protocol needs with long-term sustainability:

* **Minting & Burning** – Vaults dynamically mint and burn \$GAINS to manage the protocol’s liquidity.
* **Max Supply** – Capped at **100,000,000 \$GAINS** as a failsafe mechanism (should never be reached under normal conditions).
* **Initial Supply** – **38,892,000 \$GAINS** at launch, with continued deflation over time.

### How to Get \$GAINS

\$GAINS is available on multiple decentralized exchanges (DEXs) and centralized exchanges (CEXs).

#### **DEXs**

* Arbitrum: [Camelot Exchange](https://app.camelot.exchange/pools/0x9b6FF025AeE245D314c09F57B72f0dE6E231c3a6)
* Base: [Uniswap](https://app.uniswap.org/explore/tokens/base/0xfb1aaba03c31ea98a3eec7591808acb1947ee7ac)

#### **CEXs**

* [Binance](https://www.binance.com/en/trade/GNS_USDT?ref=37754157\&type=spot)

[YouTube video](https://www.youtube.com/embed/40B9BVNy6tI)

**We do not guarantee price appreciation or depreciation in the future, nor promise any development of the project compared to its current state, and if you buy the token, you do so at your own risk.**


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.