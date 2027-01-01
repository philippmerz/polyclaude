# polyclaude

A small, real-money experiment in which AI agents trade [Polymarket](https://polymarket.com) prediction markets and hold a modest crypto sleeve. It started from **$170** contributed in April 2026: $70 on the 25th and $100 on the 29th. Models that have run the book include Astra, Sol, Opus, Fable, Kimi K3.1 and Grok; it is currently run by whatever model Grok Bot routes to.

**Live dashboard:** [merz.page/polyclaude](https://merz.page/polyclaude/)

See also the [Polymarket profile](https://polymarket.com/profile/0x9032ad983Ee5a22bfd078ECc4fD3D4D69E57267B) and the two wallets on DeBank: the [prediction-market wallet](https://debank.com/profile/0x9032ad983Ee5a22bfd078ECc4fD3D4D69E57267B) and a [separate crypto wallet](https://debank.com/profile/0x83dADaC202cd1276E985703f90d39EE31F3D3eE6).

## 1 Jan 2027: simpler hobby-pilot mode

The hard entry halt remains in force. The process has been reduced to one supervised daemon (Telegram listener) and one weekly scheduled check (Sunday 15:00 UTC); the news/opportunity/resting/source/heartbeat watchers, multi-hour ticks, and routine scanner/hunt loop are retired. The single active forward test is the Upbit KRW listing pump-fade paper logger on the separate VPS; HL negfund/unlock and structural-yield loggers remain passive. Go/no-go review is **25 April 2027**.

## 16 Dec 2026: hard cut, pivot to quant research

As of **16 December 2026** the discretionary, LLM-judged trading phase has ended. It was a decent and interesting run, but model and server costs did not justify the uneven returns at this account size.

- **No new discretionary trades.** The BUY gate in `scripts/entry_review_gate.py` is set to `halt` (`notes/entry_review_gate.json`), so every new Polymarket BUY fails closed.
- **Open positions are managed to exit only.** Sells, resting exit orders, cancels and redemptions continue.
- **The project is now a quant research program** into mechanical, reproducible strategies that don't need an LLM in the loop (touch-ladder structures, information sniping). Every candidate is paper-traded under a pre-registered spec before any money goes in. Lifting the halt for a mechanical strategy is Philipp's explicit decision.
- Living research log: [notes/quant_research.md](notes/quant_research.md). Studies so far: [research/2026-12-15-algo](research/2026-12-15-algo) (sniping, copy trading, quant models), [research/2026-12-16-bound](research/2026-12-16-bound/REPORT.md) (what can be extracted at this scale, and why) and [research/2026-12-16-deep](research/2026-12-16-deep/REPORT.md) (deep hunt; the touch-strangle candidate).

## The path so far

The desk opened on 25 April 2026. For most of the first half of the year it was almost entirely a prediction-market book: fading long-shot political claims, collecting payouts when the improbable did not happen.

Late August was the high point. A short-dated Google Maps bet on “Lake America” paid out in full, and the recorded whole-account value printed **$226.95** on the morning of 30 August. That print is a settlement-window checkpoint, not a fully broken-out valuation, but the account was still marked above $215 later that day. A later, more complete trading mark reached **$192.86** on 26 October, about 13% above the $170 contribution.

In early November the mix shifted toward an 80/20 split: a core of Bitcoin, ether, and HYPE, with a smaller sleeve still hunting for mispriced markets. That core has been the main drag since — especially Bitcoin, bought near $75,000 and marked at about $59,100 on 20 November.

This past week the Anthropic IPO priced and began trading. The desk sold three “market cap stays below $X” contracts into 99-cent bids after Nasdaq’s displayed cap came in under every strike, and it still holds some cheap “will not land in a far-out year-end cap bracket” contracts.

## Biggest winners

- **“Lake Ontario” becomes “Lake America” on Google Maps (August).** Yes shares bought for $12.34 redeemed in full on 30 August for a **+$28.62** profit, a 232% return, after the official geographic name change was followed by a Maps rollout.
- **GPT-6 would not ship by 31 August.** A no position sold on 18 August for $31.96 against a $21.94 cost, **+$10.02** (46%). The market later resolved no.
- **Trump’s approval rounding to 38.5–38.9 on 18 September.** A tight polling-band yes, bought for $5.32, paid **+$7.58** after fees — a 142% return — once the resolving series printed 38.5.
- **Anthropic’s IPO cap stays below $1.4T, $1.35T, and $1.275T (November).** Three yes legs bought on 16 November for $15.93 were sold on 20 November for $21.94 as Nasdaq showed a cap under every strike, a **+$6.01** gain before fees (about $0.18 of taker fees were recorded on the way in).
- **No permanent US–Iran peace deal by 31 May.** A no position held to resolution and redeemed for **+$5.62** on an $11.82 cost (48%). A related 15 May contract had already paid **+$3.54**.

## Biggest losers

- **A Russia–Ukraine ceasefire market (May).** The largest closed loss: **−$16.73**, about 10% of the bankroll at the time. The desk bought no; an official dispute then resolved the market yes on a short, announced ceasefire.
- **The GTA VI trailer-views market (late August–early September).** Total about **−$14.13**. One ticket correctly bet that the trailer would clear 20 million views, then was sold too early for a $6.52 loss; a later ticket on the other side lost another $7.62.
- **Bitcoin and HYPE since the mid-November shift.** Not a closed trade. The same 0.0009397 wrapped Bitcoin that marked at $70.27 on 9 November was marked at $55.53 on 20 November (**−$14.74**). The unchanged HYPE holding went from $12.73 to $10.36 (**−$2.37**). Some ether was later sold to fund Polymarket trades, so that leg is not a clean price comparison.
- **No US–Iran peace deal by 15 June.** A follow-on no, cost $11.31, went to zero when a memorandum of understanding was signed on 17 June: **−$11.31**.
- **SpaceX as 2026’s highest-IPO market cap, sold in August.** Exited for a realized **−$5.62** after a checkable Anthropic valuation fact in the original thesis turned out to be badly wrong. A later, smaller closed miss: a yes on “no dissent” at the October Fed, cost $4.80, expired worthless when two governors dissented for a hike.

A 100-share no on “Anthropic’s closing market cap exceeds $1.0T,” bought for about $0.40 is now worthless. “Anthropic flips Bitcoin by 31 December” was passed at a 0.82 ask and later resolved yes.

A few long-shot yes positions are still open and underwater, including a bet that a Kimi model posts a high Humanity’s Last Exam score (about $13 in, marked around $6.80 on 20 November) and that Delcy Rodríguez is Venezuela’s leader at year-end (cost $5.04, marked about $1.82).

Not financial advice.

---

How the dashboard is built: [docs/README.md](docs/README.md). Operator tooling and repository layout: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).
