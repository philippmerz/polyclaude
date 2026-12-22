import requests, json, time
from datetime import datetime, timezone

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
S = requests.Session()

def hl_post(payload, retries=8):
    for a in range(retries):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=20)
            if r.status_code == 200:
                j = r.json()
                if j is not None:
                    return j
            time.sleep(1.0 * (1.6 ** a))
        except Exception:
            time.sleep(1.0 * (1.6 ** a))
    raise RuntimeError(f"HL API failed for {payload}")

meta = hl_post({"type": "meta"})
universe = {u["name"] for u in meta["universe"]}
want = ["ETH", "BTC", "ARB", "LINK", "PENDLE", "GMX", "VIRTUAL", "AERO", "MORPHO", "VVV", "BRETT"]
avail = [c for c in want if c in universe]
print("HL available:", avail, "missing:", [c for c in want if c not in universe])

start_ms = int(datetime(2025, 12, 26, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
end_ms   = int(datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)

funding_all = {}
for coin in avail:
    rows = []
    cur = start_ms
    while cur < end_ms:
        batch = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": end_ms})
        if not batch:
            break
        rows.extend(batch)
        last_t = batch[-1]["time"]
        if last_t <= cur:
            break
        cur = last_t + 1
        if len(batch) < 500:
            break
        time.sleep(0.35)
    seen = {x["time"]: float(x["fundingRate"]) for x in rows}
    funding_all[coin] = sorted(seen.items())
    ann = sum(v for _, v in funding_all[coin]) / max(1, len(funding_all[coin])) * 24 * 365 * 100
    print(f"  {coin:8s}: {len(funding_all[coin]):5d} hrs, mean funding APR={ann:+6.2f}%")

with open(f"{BASE_DIR}/data/hl_funding.json", "w") as f:
    json.dump(funding_all, f)
print("Saved hl_funding.json")
