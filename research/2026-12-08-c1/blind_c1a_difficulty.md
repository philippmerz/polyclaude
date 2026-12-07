# C1a — BTC difficulty adjustment at block 979,776 (PM event bitcoin-difficulty-adjustment-at-block-979776)
Written 2026-12-08 ~00:15 CET BEFORE pulling any PM price/book.
Hunch: a mechanically computable outcome (epoch 72% done) where PM liquidity is retail-sized ($80-170/bracket); prices may lag the live estimate.
Data (mempool.space 23:10Z): tip 979,207; 1,447 of 2,016 blocks; epoch avg 640.5s; last 144/288/432/576-block avg 648.7/646.8/638.2/649.1s; mempool estimate -6.30%.
Model: remaining 568 intervals ~ Gamma(568)*mu*hashrate factor N(1,3.5%); change = 1209600/actual - 1.
mu 640 / 646 / 652 -> P(<-7%) .30/.36/.42, P(-7..-3) .69/.63/.57, P(-3..0) .01, P(up) 0.
**Blind fair: Down>7% .36, Down 3-7% .63, Down 0-3% .01, Up* .00**
