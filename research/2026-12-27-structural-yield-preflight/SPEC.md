# Frozen Paper Spec — Structural Yield Track (Veranta avUSDC & HL Market-Neutral Vaults vs HLP)

**Registered:** 2026-12-27 ~09:20 CET (08:20Z)
**Mode:** Stage 0 — LOG-ONLY PAPER (zero capital, zero wallets, zero orders)
**Benchmark:** Hyperliquid HLP (live APR `7.52%` HL API / `7.84%` DeFiLlama; 2026 YTD `10.72%`, MaxDD `-0.51%`)
**Do NOT modify this file after registration.** Changing any rule invalidates `SPEC.sha256` and resets the forward clock.

---

## Track A — Veranta `avUSDC` (Base ERC-4626 `0x944766f715b51967e56afde5f0aa76ceacc9e7f9`) vs HLP

**Mechanism:** Unified Base USDC perp-DEX counterparty vault earning `70%` of opening/closing/win fees + `100%` of margin fees (`0%` mgmt/perf fee). Non-directional target via trader-loss buffer; `100.0%` liquid Base USDC balance verified on-chain. NL/EU unrestricted in ToS (OFAC + US Persons only). Base gas ~`$0.01`; `$0` min deposit.

**Known risks logged at registration:**
1. Persistent `49.75 bps` exit fee (`previewRedeem` vs `convertToAssets`) both now and 120d ago → Vault Buffer Ratio in `[0.95, 1.00)` (tier jumps to `1.50%` at `[0.90, 0.95)`, `2.50%` below `0.90`).
2. EIP-1967 upgradeable proxy (`impl 0xe79184763b27fa8bb0eb2d6af1f0123d43af0e89`, `admin 0x2d898e46a20ebfc1424d4bbf69bacd92dc1ae8bb`).
3. Veranta v2 audits (Guardian, Sherlock, Zellic) marked "will be added shortly" on `docs.veranta.xyz/security/audits.md`.
4. Inverse TVL-to-APR law: full 1y net `+9.24%` (2y `+8.78%/yr` net) lagged HLP 2026 YTD `10.72%` during Q2–Q3 2026 (`+2.6%–+6.3%` ann).

**Forward Pass Bar (ALL required before asking Philipp for Stage 1 <= 5% tranche):**
- Observation window: **>= 90 consecutive forward days** from `2026-12-27` (earliest look: **2027-03-27**).
- Realized on-chain **net annualized share-price return** (after live `previewRedeem` exit fee amortized over the hold window, zero TVL look-ahead) **>= live HLP forward realized return + 200 bps** over the exact same window.
- Max peak-to-trough `convertToAssets` drawdown **>= -3.0%** (and single 7d drop >= -2.0%).
- Liquid backing ratio `USDC.balanceOf(vault) / totalAssets >= 98.0%` on every snapshot.
- Buffer-fee tier never hits `>= 1.50%` (i.e. exit fee stays <= `100 bps`).
- **Governance / audit gate:** Veranta v2 audit reports (Guardian/Sherlock/Zellic) published publicly before any real dollar is deployed.

**Kill Switch (immediate fail):**
- `USDC.balanceOf(vault) / totalAssets < 95%`, OR `exit_fee_bps >= 150`, OR share-price drawdown < `-5.0%`, OR exploit/pause/upgrade incident, OR forward 90d net APR < HLP forward APR.

---

## Track B — Hyperliquid Public Market-Neutral User Vaults (Shadow Control vs HLP)

**Why track (even after killing naive selection):** H1→H2 OOS on 50 mature open non-child vaults showed `corr = -0.135` and `68.3%` closed-vault survivorship bias. This frozen zero-lookahead basket tests whether a **strict** market-neutral filter avoids blowups and beats HLP *net of the 10% leader profit share*.

**Frozen Selection Rule (computed strictly from public live state at snapshot `t0 = 2026-12-27`, rebalanced NEVER during the 90d test):**
- Open (`isClosed == false`), non-child (`relationship.type != "child"`), `allowDeposits == true`, `leaderFraction >= 0.05`, `TVL >= $200,000`, `age >= 180d`.
- Current perp exposure: `|long - short| / accountValue <= 0.15` (strict net-delta cap) and `n_pos >= 10`.
- Historical all-time reconstructed max drawdown `>= -10.0%` and positive `apr > 0.08`.
- Rank eligible vaults by `apr / max(|allTime_mdd|, 0.02)`; hold **equal-weight top 3** (if fewer than 3 qualify, hold cash/HLP for unfilled slots — never relax thresholds).
- Fee model: deduct `10%` leader profit share on positive realized vault return (conservative if HL `apr` is already net; explicit note logged).

**Forward Pass Bar (ALL required, earliest look 2027-03-27):**
- **>= 90 consecutive forward days** (zero mid-window replacement; closed/blown-up vaults count at their terminal loss, zero survivorship removal).
- Equal-weight net basket return **>= HLP forward return + 300 bps**.
- Basket MaxDD **>= -5.0%**; no constituent vault closes or suffers > `-15%` drawdown or drifts past `|netExp| > 50%` for > 7 consecutive days.

**Kill Switch:**
- Any constituent vault loses `> 15%`, closes while down `> 5%`, or basket trails HLP over 90d.
