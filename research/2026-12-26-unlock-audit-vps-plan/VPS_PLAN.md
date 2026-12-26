# Always-On NL VPS Deployment Plan — Polyclaude Paper Loggers

**Date:** 26 Dec 2026
**Status:** PROPOSAL — Pending Philipp's approval (no server provisioned, no card charged)
**FX reference:** ECB Dec 26, 2026 (`1 EUR = 1.0691 USD`, `1 USD = 0.9354 EUR`); NL consumer VAT = **21%**.

---

## 1. Why Move Off This Box (Measured Evidence)

This shared sandbox box sleeps **~86.9%** of the time (overnight suspends of 13+ hours, daytime pauses of 1–4.8h). Impact as of 26 Dec 2026:

- **`hl_negfund_paper`** (4h bar cadence): Only **3/24 bars are `live`** (`0` strict `live->live` closed trades across 3.93 days). On this box it takes **~23–29 months** to collect 30 strict `live->live` trades, and +12h sleep delay erodes 31.6% of its 4h funding edge.
- **`hl_unlock_paper`** (daily 00:00Z entry): `EIGEN:2026-12-31` entered `+7.95h` late (`same_day_delayed`); Dec 25 DeFiLlama refresh stalled `3.3h` during a box suspend.
- **`paper_strangle`** (3h slots): `50/83` slots are `backfill` (60%).
- **`quake_watch`**: Continuous latency/book logger — loses coverage whenever box sleeps.

---

## 2. Measured Resource Footprint (26 Dec 2026)

| Logger | Current RSS | Peak RSS (`VmHWM`) | Disk (Logs/State) | Notes |
| --- | --- | --- | --- | --- |
| `hl_negfund_paper.py` | `35 MB` | `40 MB` | `~130 KB` | Ultra-lightweight; ~6× 15s scans/day |
| `paper_strangle.py` | `153 MB` | `155 MB` | `~1.4 MB` | 8× 60s scans/day (public Gamma/CLOB) |
| `quake_watch.py` | `40 MB` | `41 MB` | `~1.5 MB` | Continuous lightweight polling |
| `oddlot_paper/logger.py` | transient | `<80 MB` | `~12 KB` | Daily cron (EDGAR) |
| `hl_unlock_paper.py` **(current)** | **`666 MB`** | **`1,835 MB`** | `837 MB` (`dl_cache`) | **BUG:** Loads all 370 JSONs into RAM at once! |
| `hl_unlock_paper.py` **(if streamed)** | `~50 MB` | `<80 MB` | `~100 KB` (if uncached) | Stream 1 slug at a time, drop raw JSON |
| **Total (all loggers, `hl_unlock` fixed)** | **`~280 MB`** | **`~350 MB`** | **`<2 GB` incl. OS/logs** | Comfortable on **1 GB RAM + 2 GB swap** |
| **Total (all loggers, unfixed)** | **`~900 MB`** | **`~2.1 GB`** | **`~3 GB`** | Requires **4 GB RAM** (or 2 GB + heavy swap) |

- **CPU:** <2% average (1 shared vCPU is abundant).
- **Network bandwidth:** <15–25 GB/month (well under 1 TB quotas; if `dl_cache` is re-downloaded daily without HTTP caching, ~370 files × ~2.3 MB ≈ ~850 MB/day ≈ **~25 GB/month** — using `If-Modified-Since` / `ETag` cuts that to <2 GB/month).

---

## 3. Provider Shortlist (Late 2026 Verified Pricing)

### Jurisdiction Check (NL-IP vs DE/FI-IP)
- **Hyperliquid `/info` (read-only):** Only restricts US, Ontario (CA), and OFAC jurisdictions. **NL, DE, and FI are all unrestricted.**
- **Polymarket Gamma / CLOB (read-only):** Market data endpoints are publicly readable, **however** Polymarket's official geoblock documentation (`docs.polymarket.com/developers/CLOB/geoblock`) specifies:
  - **Netherlands (`NL`):** Close-only on Frontend; **API is NOT restricted.**
  - **Germany (`DE`):** Close-only on **both Frontend and API**.
  - **Finland (`FI`):** Not listed under restricted jurisdictions.
- **Takeaway:** An **NL-IP** VPS is cleanest for Netherlands residency alignment; if using EU non-NL for extra RAM, pick **Finland (`hel1`)**, NOT Germany.

### Top 3 Recommendations

| Rank | Provider & Plan | Location / IP | Specs | Base Price (excl. VAT) | Total incl. 21% NL VAT | Billing / Cancel | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **1 (Top NL Pick)** | **Vultr `vc2-1c-1gb`** | **Amsterdam (`ams`, NL-IP)** | 1 vCPU, 1 GB RAM, 25 GB SSD, 1 TB, IPv4 incl. | `$5.00/mo` (`€4.68`) | **`€5.66/mo` (~$6.05/mo)** | Hourly; destroy anytime, no lock-in | **Best pure NL-IP <= $8/mo.** Runs `hl_negfund_paper` + `strangle` + `quake` + `oddlot` immediately; add **`hl_unlock_paper`** after streaming fix (+ 2 GB swapfile). |
| **2 (NL Runner-Up)** | **DigitalOcean `s-1vcpu-1gb`** | **Amsterdam (`AMS3`, NL-IP)** | 1 vCPU, 1 GB RAM, 25 GB SSD, 1 TB, IPv4 incl. | `$6.00/mo` (`€5.61`) | **`€6.79/mo` (~$7.26/mo)** | Hourly; destroy anytime, no lock-in | Slightly pricier than Vultr; rock-solid reliability and tooling. Same 1 GB RAM note for `hl_unlock_paper`. |
| **3 (EU RAM Pick)** | **Hetzner `CX23`** | **Helsinki (`hel1`, FI-IP — NOT NL)** | 2 vCPU, **4 GB RAM**, 40 GB NVMe, 20 TB, IPv4 incl. | `€5.99/mo` (`$6.40`) | **`€7.25/mo` (~$7.75/mo)** | Hourly; delete anytime, no lock-in | **Best raw specs <= $8/mo.** Runs **all loggers including unfixed `hl_unlock_paper`** without touching code. Use `hel1` (FI), not `fsn1`/`nbg1` (DE). |

### Considered & Ruled Out (Late 2026 Checks)
- **Scaleway `DEV1-S` (Amsterdam `nl-ams`):** Base `€6.55/mo` excl. VAT (2 vCPU / 2 GB RAM) **BUT** Scaleway's official billing docs confirm **public Flexible IPv4 is billed separately** at an hourly rate, pushing total incl. 21% NL VAT well above `$8/mo` unless running IPv6-only (risky for public crypto API compatibility).
- **TransIP `BladeVPS XS` (NL):** Hiked Nov 12, 2026 from `€8.50` to **`€9.99/mo` excl. VAT (`€12.09` / `$12.93/mo` incl. 21% NL VAT)** — over budget.
- **OVHcloud `VPS-1 2027` (FR/DE/PL/UK, NOT NL):** Great price (`€4.49/mo` excl. VAT = `€5.43` incl. VAT), **BUT out of stock** on `ovhwatch.eu` (26 Dec 2026) and no Amsterdam DC on this tier.
- **Vultr `vc2-1c-2gb` (AMS):** `$10.00/mo` excl. VAT (`€11.32` / `$12.10/mo` incl. VAT) — unnecessary once `hl_unlock_paper.py` streams JSONs.
- **Netcup `VPS 500`:** `€9.50/mo` (1-mo term, DE/AT) — over budget and non-NL.

---

## 4. Security & Key-Isolation Architecture (STRICTLY PAPER-ONLY)

**Zero-trust rule:** Treat the VPS as an untrusted public-internet data collector.

1. **ZERO secrets / keys on the VPS:**
   - NO Polymarket wallet private keys, API keys, or CLOB signing credentials.
   - NO Hyperliquid wallet private keys, agent keys, or withdraw/trade rights.
   - NO [redacted] account number, NO [redacted] configs (not needed for read-only public APIs).
   - NO GitHub write deploy key (use a **read-only** deploy key or pull-only snapshot; sync logs back to this box via `rsync` initiated *from* this box, or push logs to a dedicated read-restricted branch/bucket).
   - Dedicated unprivileged Linux user `paper` (no `sudo`, no shell login for scripts).
2. **Hardened OS & Network:**
   - Ubuntu 24.04 LTS minimal; `unattended-upgrades` enabled for security patches.
   - **SSH:** Key-only (`PasswordAuthentication no`, `PermitRootLogin no`, Ed25519 key), optionally `fail2ban`.
   - **UFW firewall:** Default deny incoming; allow **only** TCP `22` (SSH, rate-limited with `ufw limit 22/tcp`, ideally restricted to Philipp's/Tailscale IP); allow outbound HTTPS `443` only (plus DNS `53` / NTP `123`).
   - **Optional zero-inbound upgrade:** Tailscale/[redacted] admin-only interface so port 22 is closed to the public internet.
3. **Process Supervision & Durability:**
   - One `systemd` unit per logger (`hl-negfund-paper.service`, `hl-unlock-paper.service`, `paper-strangle.service`, `quake-watch.service`) with:
     - `User=paper`, `Restart=always`, `RestartSec=15`, `MemoryMax=256M` (or `2500M` for unfixed `hl_unlock_paper`), `NoNewPrivileges=true`, `ProtectSystem=strict`, `ReadWritePaths=/opt/polyclaude-paper/data`.
   - `oddlot-paper.timer` (systemd timer, daily `09:00 UTC`).
   - `logrotate` (daily, rotate 14, compress, copytruncate) on `logs/*.log`.
   - **2 GB swapfile** (on 1 GB RAM plans) as OOM cushion.
4. **Health Monitoring (no LLM needed):**
   - Lightweight Python cron/timer every 6h checking heartbeat file ages (<15 min for `hl_negfund`/`hl_unlock`/`quake`, <4h for `paper_strangle`), disk >15% free, and RAM.
   - Sends a tiny dead-man ping via Telegram bot token (**separate low-privilege alert-only bot**, NOT trading bot) only on failure + 1× weekly summary.

---

## 5. Deployment Steps (After Philipp Approves)

1. Provision chosen VPS (recommended: **Vultr `vc2-1c-1gb` Amsterdam**; alternatively **Hetzner `CX23` Helsinki** if skipping `hl_unlock_paper.py` RSS refactor first).
2. Harden SSH, UFW, `unattended-upgrades`, `paper` user, 2 GB swapfile.
3. Clone minimal repo subset (only `scripts/hl_*.py`, `paper_strangle.py`, `quake_watch.py`, `oddlot_paper/`, `notes/hl_paper_spec.json`, and frozen `SPEC*.md`), **NO `.env`, NO `secrets/`**.
4. Verify all frozen SHA256 hashes (`hl_paper_spec.json`, `paper_strangle`, `oddlot_paper`).
5. Copy current paper state (`paper_logs/*.json*`, `touch_strangle/log/`, `quake/log/`, `oddlot_paper/log/`) via `rsync` — **excluding** `dl_cache/` (let fresh download build it if kept).
6. Stop duplicate paper loggers on this sleeping box (avoid double-counting) and enable systemd services on VPS.
7. Schedule periodic read-only `rsync` pull back to this box (or weekly check) so evening reviews see live VPS stats.
8. Set a **calendar reminder on Day 60 (24 Feb 2027) and Day 90 (26 Mar 2027)** to enforce the stop-rule below.

---

## 6. Research ROI, Timeline & Hard Stop-Rule

### Total Budget Cap
- **Vultr AMS (`vc2-1c-1gb`):** `$6.05/mo` incl. VAT → **60 days = `$12.10`** | **90 days = `$18.15`** (hard cap **`$20`**).
- **Hetzner FI (`CX23`):** `$7.75/mo` incl. VAT → **60 days = `$15.50`** | **90 days = `$23.25`** (hard cap **`$24`**).

### Time-to-Sample Math (`hl_negfund_paper`)
- Current observed rate (22–26 Dec, 3.93 days): **13 closed trades** on `primary_capped_filtered` (**`3.30` closed trades/day** across mixed regimes; even at a conservative 1/3 that rate during calm funding, ~1.0–1.5 trades/day).
- On this sleeping box: ~3/24 bars are `live` → **0 `live->live` closed trades so far** (~23–29 months projected for 30 strict `live->live` trades).
- On an always-on VPS (100% `live` bars = 6/day): **30 strict `live->live` closed trades in ~10–30 days**; **60–90 days** yields **60–200+ trades** across multiple funding/volatility regimes.

### Pass / Fail / Zombie-Bill Stop-Rule (Enforced Day 60–90)
- **KILL & DESTROY VPS** if, after `>= 30` strict `live->live` closed trades (earliest Day 30, latest Day 90):
  - Net taker return (after 4-leg `4.5 bps` fees + live L2 slippage + actual funding) is **<= 0%** OR annualized expectancy fails to beat **live HLP APR + 300 bps** (~11% at current HLP 7.9%) with acceptable drawdown.
- **GRADUATE (requires separate live-trading approval)** ONLY if:
  - `>= 30` strict `live->live` closed trades over `>= 60` calendar days,
  - Positive net taker expectancy with t-stat / bootstrap CI clearly above zero,
  - Verified live L2 slippage matches paper fills at target notional (note: at **<$1k**, HL min order size & hedging overhead must also clear HLP on net dollars!),
  - Philipp explicitly approves live capital & separate wallet key deployment.
- **Hard Day-90 Sunset:** On **26 Mar 2027**, destroy the VPS unless Philipp explicitly renews it for another specific milestone. **No zombie bills.**
