#!/usr/bin/env python3
"""Stage 1: Build complete, survivorship-bias-free universe of Upbit KRW & Binance Spot
listings of coins ALREADY trading as perpetuals on Hyperliquid (2023-2026)."""
import json, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

OUT = Path("/workspace/polyclaude-live/research/2026-12-27-cex-listing-fade")

def fetch_json(url, data=None, retries=3, timeout=15):
    for attempt in range(retries):
        try:
            if data is not None:
                req = urllib.request.Request(
                    url, data=json.dumps(data).encode(),
                    headers={"Content-Type": "application/json", "User-Agent": "polyclaude-research/1.0"},
                )
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "polyclaude-research/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(0.5 * (attempt + 1))

# 1. All HL perps (active + delisted)
hl_meta = fetch_json("https://api.hyperliquid.xyz/info", {"type": "meta"})
hl_coins = {}
for u in hl_meta["universe"]:
    hl_coins[u["name"]] = {"isDelisted": bool(u.get("isDelisted", False)), "maxLeverage": u.get("maxLeverage")}
print(f"Total HL perps (active+delisted): {len(hl_coins)} (delisted: {sum(1 for v in hl_coins.values() if v['isDelisted'])})")

# Normalize HL coin -> canonical CEX base ticker
def hl_to_cex(coin):
    if coin.startswith("k") and len(coin) > 2 and coin[1:].isupper():
        return coin[1:]  # kPEPE -> PEPE, kBONK -> BONK, kSHIB -> SHIB, kFLOKI -> FLOKI, kLUNC -> LUNC, kNEIRO -> NEIRO, kDOGS -> DOGS
    return coin

cex_to_hl = {}
for c in hl_coins:
    base = hl_to_cex(c)
    # Prefer active over delisted if collision
    if base not in cex_to_hl or (hl_coins[cex_to_hl[base]]["isDelisted"] and not hl_coins[c]["isDelisted"]):
        cex_to_hl[base] = c

# 2. Upbit KRW markets
upbit_all = fetch_json("https://api.upbit.com/v1/market/all?isDetails=false")
upbit_krw = {}
for m in upbit_all:
    if m["market"].startswith("KRW-"):
        sym = m["market"].split("-", 1)[1]
        if sym in cex_to_hl:
            upbit_krw[sym] = m["market"]
print(f"Upbit KRW markets matching HL perps: {len(upbit_krw)}")

# 3. Binance Spot USDT markets
bn_info = fetch_json("https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT")
bn_spot = {}
for s in bn_info["symbols"]:
    if s["quoteAsset"] == "USDT":
        base = s["baseAsset"]
        if base in cex_to_hl:
            bn_spot[base] = s["symbol"]
print(f"Binance Spot USDT markets matching HL perps: {len(bn_spot)}")

# Helper: get earliest HL 1d candle timestamp (ms)
def get_hl_first_ms(coin):
    now_ms = int(time.time() * 1000)
    start_ms = int(datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    c = fetch_json("https://api.hyperliquid.xyz/info", {
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": "1d", "startTime": start_ms, "endTime": now_ms}
    })
    if not c:
        return None
    return min(int(x["t"]) for x in c)

# Helper: get earliest Binance Spot 1h candle timestamp (ms)
def get_bn_first_ms(symbol):
    # 1M candle first to find earliest month
    k = fetch_json(f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1M&startTime=1500000000000&limit=1")
    if not k:
        return None
    m_start = int(k[0][0])
    # If before 2023-06-01, no need for 1h precision (HL launched mid-2023)
    if m_start < int(datetime(2023, 5, 1, tzinfo=timezone.utc).timestamp() * 1000):
        return m_start
    kh = fetch_json(f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1h&startTime={m_start}&limit=1")
    return int(kh[0][0]) if kh else m_start

# Helper: get earliest Upbit KRW 1h candle timestamp (ms)
def get_upbit_first_ms(market):
    # Fetch monthly candles (count=200 covers >16 years!)
    ms = fetch_json(f"https://api.upbit.com/v1/candles/months?market={market}&count=200")
    if not ms:
        return None
    oldest_m = ms[-1]["candle_date_time_utc"]  # e.g. "2025-03-01T00:00:00"
    dt_m = datetime.fromisoformat(oldest_m).replace(tzinfo=timezone.utc)
    if dt_m < datetime(2023, 5, 1, tzinfo=timezone.utc):
        return int(dt_m.timestamp() * 1000)
    # Fetch daily candles up to end of that month + 35 days
    to_dt = datetime.fromtimestamp(dt_m.timestamp() + 40 * 86400, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ds = fetch_json(f"https://api.upbit.com/v1/candles/days?market={market}&to={to_dt}&count=60")
    if not ds:
        return int(dt_m.timestamp() * 1000)
    oldest_d = ds[-1]["candle_date_time_utc"]
    dt_d = datetime.fromisoformat(oldest_d).replace(tzinfo=timezone.utc)
    # Fetch 60m candles around that day
    to_h = datetime.fromtimestamp(dt_d.timestamp() + 48 * 3600, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    hs = fetch_json(f"https://api.upbit.com/v1/candles/minutes/60?market={market}&to={to_h}&count=60")
    if not hs:
        return int(dt_d.timestamp() * 1000)
    oldest_h = hs[-1]["candle_date_time_utc"]
    return int(datetime.fromisoformat(oldest_h).replace(tzinfo=timezone.utc).timestamp() * 1000)

# Fetch HL first_ms for all matched coins
matched_hl_coins = sorted(set(cex_to_hl[s] for s in set(upbit_krw) | set(bn_spot)))
print(f"Fetching HL first_ms for {len(matched_hl_coins)} unique HL coins...")
hl_first = {}
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(get_hl_first_ms, c): c for c in matched_hl_coins}
    for f in as_completed(futs):
        c = futs[f]
        try:
            hl_first[c] = f.result()
        except Exception as e:
            print(f"  HL err {c}: {e}")

# Fetch Binance first_ms
print(f"Fetching Binance Spot first_ms for {len(bn_spot)} coins...")
bn_first = {}
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(get_bn_first_ms, sym): base for base, sym in bn_spot.items()}
    for f in as_completed(futs):
        base = futs[f]
        try:
            bn_first[base] = f.result()
        except Exception as e:
            print(f"  BN err {base}: {e}")

# Fetch Upbit first_ms (rate limit ~10 req/sec -> use 3 workers + tiny sleep)
print(f"Fetching Upbit KRW first_ms for {len(upbit_krw)} coins...")
upbit_first = {}
for i, (base, mkt) in enumerate(sorted(upbit_krw.items())):
    try:
        upbit_first[base] = get_upbit_first_ms(mkt)
    except Exception as e:
        print(f"  Upbit err {base}: {e}")
    time.sleep(0.15)

# Build events where HL was ALREADY live >= 7 days before CEX listing
SEVEN_DAYS_MS = 7 * 86400 * 1000
events = []
for venue, first_map in [("upbit_krw", upbit_first), ("binance_spot", bn_first)]:
    for base, list_ms in sorted(first_map.items()):
        hl_coin = cex_to_hl[base]
        hf = hl_first.get(hl_coin)
        if list_ms is None or hf is None:
            continue
        if hf <= list_ms - SEVEN_DAYS_MS:
            dt_list = datetime.fromtimestamp(list_ms / 1000, tz=timezone.utc)
            dt_hl = datetime.fromtimestamp(hf / 1000, tz=timezone.utc)
            events.append({
                "venue": venue,
                "base": base,
                "hl_coin": hl_coin,
                "hl_is_delisted": hl_coins[hl_coin]["isDelisted"],
                "hl_first_ms": hf,
                "hl_first_iso": dt_hl.strftime("%Y-%m-%d"),
                "list_ms": list_ms,
                "list_iso": dt_list.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "year": dt_list.year,
                "hl_age_days": round((list_ms - hf) / 86400000, 1),
            })

events.sort(key=lambda x: (x["venue"], x["list_ms"]))
(OUT / "universe_events.json").write_text(json.dumps(events, indent=2))

for venue in ("upbit_krw", "binance_spot"):
    sub = [e for e in events if e["venue"] == venue]
    by_yr = {}
    for e in sub:
        by_yr[e["year"]] = by_yr.get(e["year"], 0) + 1
    delisted_n = sum(1 for e in sub if e["hl_is_delisted"])
    print(f"\n=== {venue}: {len(sub)} events (HL age >= 7d; {delisted_n} now-delisted on HL) ===")
    print("  By year:", dict(sorted(by_yr.items())))
    for e in sub[:8]:
        print(f"  {e['list_iso']} {e['hl_coin']:8s} (hl_age={e['hl_age_days']:5.1f}d, delisted={e['hl_is_delisted']})")
    if len(sub) > 8:
        print(f"  ... ({len(sub)-8} more; last 5:)")
        for e in sub[-5:]:
            print(f"  {e['list_iso']} {e['hl_coin']:8s} (hl_age={e['hl_age_days']:5.1f}d, delisted={e['hl_is_delisted']})")
