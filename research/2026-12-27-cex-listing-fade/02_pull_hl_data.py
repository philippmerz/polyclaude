#!/usr/bin/env python3
"""Stage 2: Pull exact HL 1h candles & hourly fundingHistory for all 103 CEX listing events
(plus BTC hedge) and pre-event 7d HL volume. Zero look-ahead."""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

OUT = Path("/workspace/polyclaude-live/research/2026-12-27-cex-listing-fade")
events = json.loads((OUT / "universe_events.json").read_text())

def hl_post(payload, retries=4, timeout=20):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                "https://api.hyperliquid.xyz/info",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(0.8 * (attempt + 1))

def get_candles_1h(coin, start_ms, end_ms):
    return hl_post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h", "startTime": start_ms, "endTime": end_ms}})

def get_funding(coin, start_ms, end_ms):
    # HL fundingHistory returns up to 500 records per call (~20.8 days), paginate if needed
    out = []
    cur = start_ms
    while cur < end_ms:
        chunk = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms})
        if not chunk:
            break
        out.extend(chunk)
        last_t = int(chunk[-1]["time"])
        if len(chunk) < 500 or last_t <= cur:
            break
        cur = last_t + 1
    # Deduplicate by time
    seen = {}
    for x in out:
        seen[int(x["time"])] = float(x["fundingRate"])
    return sorted(seen.items())

def fetch_event(ev):
    coin = ev["hl_coin"]
    t0 = ev["list_ms"]
    start_c = t0 - 8 * 86400 * 1000   # -8d for pre-event 7d volume & -24h pump
    end_c = t0 + 16 * 86400 * 1000    # +16d
    start_f = t0 - 48 * 3600 * 1000   # -48h to verify HL perp was genuinely live
    end_f = t0 + 16 * 86400 * 1000

    alt_c = get_candles_1h(coin, start_c, end_c)
    btc_c = get_candles_1h("BTC", t0 - 48 * 3600 * 1000, end_c)
    alt_f = get_funding(coin, start_f, end_f)
    btc_f = get_funding("BTC", start_f, end_f)

    # Pre-event funding count strictly before t0
    pre_f = [t for t, _ in alt_f if t < t0]
    # Pre-event 7d daily USD volume strictly before t0 - 24h
    v_start = t0 - 8 * 86400 * 1000
    v_end = t0 - 24 * 3600 * 1000
    pre_bars = [c for c in alt_c if v_start <= int(c["t"]) < v_end]
    pre_vol_usd = sum(float(c["v"]) * float(c["c"]) for c in pre_bars)
    pre_days = max(1.0, len(pre_bars) / 24.0)
    pre_adv_usd = pre_vol_usd / pre_days if pre_bars else 0.0

    return {
        "event": ev,
        "pre_funding_hrs": len(pre_f),
        "pre_7d_adv_usd": round(pre_adv_usd, 2),
        "alt_candles": [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in alt_c],
        "btc_candles": [[int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]), float(c["c"]), float(c["v"])] for c in btc_c],
        "alt_funding": alt_f,
        "btc_funding": btc_f,
    }

print(f"Pulling HL 1h candles & funding for {len(events)} events...")
results = []
errors = []
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(fetch_event, ev): ev for ev in events}
    for i, f in enumerate(as_completed(futs), 1):
        ev = futs[f]
        try:
            r = f.result()
            results.append(r)
        except Exception as e:
            errors.append((ev["venue"], ev["hl_coin"], ev["list_iso"], str(e)))
        if i % 25 == 0 or i == len(events):
            print(f"  done {i}/{len(events)} (errors={len(errors)})")

results.sort(key=lambda r: (r["event"]["venue"], r["event"]["list_ms"]))
(OUT / "hl_event_data.json").write_text(json.dumps(results))

# Summary of valid events (pre_funding_hrs >= 24)
for venue in ("upbit_krw", "binance_spot"):
    sub = [r for r in results if r["event"]["venue"] == venue]
    valid = [r for r in sub if r["pre_funding_hrs"] >= 24]
    invalid = [r for r in sub if r["pre_funding_hrs"] < 24]
    by_yr = {}
    for r in valid:
        y = r["event"]["year"]
        by_yr[y] = by_yr.get(y, 0) + 1
    print(f"\n{venue}: total={len(sub)}, valid(pre_fund>=24h)={len(valid)}, dropped={len(invalid)}")
    print("  valid by year:", dict(sorted(by_yr.items())))
    if invalid:
        print("  dropped:", [(r["event"]["hl_coin"], r["event"]["list_iso"], r["pre_funding_hrs"]) for r in invalid[:10]])
if errors:
    print("ERRORS:", errors[:10])
