#!/usr/bin/env python3
import json, time, os, datetime, requests

OUT = "/tmp/preflight2"
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (polyclaude-research)"})

def hl_post(payload, timeout=25, retries=6):
    for attempt in range(retries):
        r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=timeout)
        if r.status_code == 429:
            wait = 2.5 * (attempt + 1)
            print(f"    HL 429, sleeping {wait:.1f}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"HL 429 exhausted for {payload}")

print("1. Finishing HL fundingHistory + candles (SOL, LIT)...")
start_ms = int(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
now_ms = int(time.time() * 1000)

for sym in ["BTC", "ETH", "SOL", "LIT"]:
    fpath = f"{OUT}/hl_funding_{sym}.json"
    rows = []
    if os.path.exists(fpath):
        with open(fpath) as f:
            rows = json.load(f)
    if len(rows) > 0 and rows[-1]["time"] > now_ms - 6 * 3600 * 1000:
        print(f"  HL funding {sym}: cached {len(rows)} rows")
    else:
        cur = rows[-1]["time"] + 1 if rows else start_ms
        all_f = list(rows)
        while cur < now_ms:
            batch = hl_post({"type": "fundingHistory", "coin": sym, "startTime": cur, "endTime": now_ms})
            if not batch:
                break
            all_f.extend(batch)
            last_t = batch[-1]["time"]
            if last_t <= cur or len(batch) < 500:
                break
            cur = last_t + 1
            time.sleep(0.55)
        seen = {r["time"]: r for r in all_f}
        rows = [seen[k] for k in sorted(seen)]
        with open(fpath, "w") as f:
            json.dump(rows, f)
        print(f"  HL funding {sym}: fetched {len(rows)} rows, first={datetime.datetime.fromtimestamp(rows[0]['time']/1000, tz=datetime.timezone.utc).strftime('%Y-%m-%d') if rows else 'none'}, last={datetime.datetime.fromtimestamp(rows[-1]['time']/1000, tz=datetime.timezone.utc).strftime('%Y-%m-%d %H:%M') if rows else 'none'}")

    cpath = f"{OUT}/hl_candles_{sym}.json"
    if os.path.exists(cpath) and os.path.getsize(cpath) > 100:
        with open(cpath) as f:
            c_all = json.load(f)
        print(f"  HL candles {sym}: cached {len(c_all)} bars")
    else:
        c_all = hl_post({"type": "candleSnapshot", "req": {"coin": sym, "interval": "1d", "startTime": start_ms, "endTime": now_ms}})
        with open(cpath, "w") as f:
            json.dump(c_all, f)
        print(f"  HL candles {sym}: fetched {len(c_all)} bars")
        time.sleep(0.5)

print("2. Fetching DeFiLlama yields pools...")
r = S.get("https://yields.llama.fi/pools", timeout=60)
r.raise_for_status()
pools = r.json()["data"]
with open(f"{OUT}/llama_pools.json", "w") as f:
    json.dump(pools, f)
print(f"  Total DeFiLlama pools: {len(pools)}")

print("3. Fetching DeFiLlama coins chart for JLP, SOL, ETH, BTC...")
coins = {
    "JLP": "solana:27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4",
    "SOL": "coingecko:solana",
    "ETH": "coingecko:ethereum",
    "BTC": "coingecko:bitcoin",
}
start_s = int(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc).timestamp())
for k, cid in coins.items():
    try:
        rc = S.get(f"https://coins.llama.fi/chart/{cid}?start={start_s}&span=370&period=1d&searchWidth=600", timeout=30)
        rc.raise_for_status()
        with open(f"{OUT}/coin_{k}.json", "w") as f:
            json.dump(rc.json(), f)
        pts = rc.json().get("coins", {}).get(cid, {}).get("prices", [])
        print(f"  Coin {k}: {len(pts)} pts, first={pts[0] if pts else None}, last={pts[-1] if pts else None}")
    except Exception as e:
        print(f"  Coin {k} err: {e}")
    time.sleep(0.2)

print("4. Fetching DeFiLlama fees summaries...")
for slug in ["jupiter-perpetual-exchange", "gmx-v2-perps", "lighter-llp", "ostium", "drift", "hyperliquid-hlp", "hyperliquid"]:
    try:
        rf = S.get(f"https://api.llama.fi/summary/fees/{slug}", timeout=20)
        if rf.status_code == 200:
            d = rf.json()
            with open(f"{OUT}/fees_{slug}.json", "w") as f:
                json.dump(d, f)
            print(f"  Fees {slug}: 24h={d.get('total24h')} 7d={d.get('total7d')} 30d={d.get('total30d')} all={d.get('totalAllTime')}")
        else:
            print(f"  Fees {slug}: HTTP {rf.status_code}")
    except Exception as e:
        print(f"  Fees {slug}: err {e}")
    time.sleep(0.15)

print("DONE!")
