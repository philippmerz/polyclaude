#!/usr/bin/env python3
"""Resume fetching Upbit trade notices from page 16 back to 2024-01-01."""
import json
import re
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("/workspace/polyclaude-live/research/2026-12-28-upbit-delisting-short")
RAW_PATH = OUT_DIR / "upbit_notices_raw.json"

def fetch_json(url, data=None, retries=6):
    for attempt in range(retries):
        try:
            headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
            if data is not None:
                headers["Content-Type"] = "application/json"
                req = urllib.request.Request(url, data=json.dumps(data).encode(), headers=headers)
            else:
                req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 6.0 * (attempt + 1)
                print(f"  [429] sleeping {wait}s...", flush=True)
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2.0)
    raise RuntimeError(f"Failed {url}")

hl_meta = fetch_json("https://api.hyperliquid.xyz/info", data={"type": "meta"})
hl_universe = {}
for idx, u in enumerate(hl_meta["universe"]):
    hl_universe[u["name"].upper()] = {
        "name": u["name"],
        "idx": idx,
        "szDecimals": u.get("szDecimals"),
        "maxLeverage": u.get("maxLeverage"),
        "isDelisted": bool(u.get("isDelisted", False)),
    }

existing = json.loads(RAW_PATH.read_text())
by_id = {n["id"]: n for n in existing["notices"]}
print(f"Loaded {len(by_id)} existing notices", flush=True)

stop_date = "2023-12-15"
for page in range(16, 40):
    url = f"https://api-manager.upbit.com/api/v1/announcements?os=web&page={page}&per_page=20&category=trade"
    resp = fetch_json(url)
    batch = resp.get("data", {}).get("notices", [])
    if not batch:
        break
    for n in batch:
        by_id[n["id"]] = n
    oldest = batch[-1].get("first_listed_at") or batch[-1].get("listed_at") or ""
    print(f"  page {page}: total={len(by_id)}, oldest={oldest}", flush=True)
    if oldest and oldest[:10] < stop_date:
        break
    time.sleep(4.5)

all_notices = sorted(by_id.values(), key=lambda x: x.get("first_listed_at") or x.get("listed_at") or "", reverse=True)

def classify(title):
    t = title.strip()
    if "거래지원 종료" in t:
        return "DELISTING"
    if ("유의" in t and "종목" in t) and ("해제" in t):
        return "WARNING_LIFT"
    if ("유의" in t and "종목" in t) and ("연장" in t):
        return "WARNING_EXTEND"
    if ("유의" in t and "종목" in t) and ("지정" in t):
        return "WARNING_DESIGNATE"
    if "유의 촉구" in t:
        return "CAUTION_URGED"
    return None

def extract_tickers(title):
    matches = re.findall(r"\(([A-Z0-9]{2,12})\)", title)
    out = []
    for m in matches:
        if m in {"KRW", "USDT", "KST", "UTC", "DAXA", "ERC20", "BEP20", "NFT", "ETF", "USD"}:
            continue
        if m.isdigit():
            continue
        if m not in out:
            out.append(m)
    return out

def hl_match(ticker):
    t = ticker.upper()
    if t in hl_universe:
        return hl_universe[t]
    for prefix in ("K", "1000"):
        if (prefix + t) in hl_universe:
            return hl_universe[prefix + t]
    aliases = {"TON": "GRAM", "MATIC": "POL", "RNDR": "RENDER", "EOS": "A", "FTM": "S"}
    if t in aliases and aliases[t] in hl_universe:
        return hl_universe[aliases[t]]
    return None

events = []
counts_all = {}
counts_hl = {}
by_year_hl = {}

for n in all_notices:
    ts = n.get("first_listed_at") or n.get("listed_at") or ""
    if ts[:10] < "2024-01-01":
        continue
    cat = classify(n["title"])
    if not cat:
        continue
    tickers = extract_tickers(n["title"])
    counts_all[cat] = counts_all.get(cat, 0) + len(tickers)
    yr = ts[:4]
    for tk in tickers:
        m = hl_match(tk)
        ev = {
            "id": n["id"],
            "event_type": cat,
            "ticker": tk,
            "hl_coin": m["name"] if m else None,
            "hl_is_delisted": m["isDelisted"] if m else None,
            "first_listed_at": n.get("first_listed_at"),
            "listed_at": n.get("listed_at"),
            "title": n["title"],
        }
        events.append(ev)
        if m:
            counts_hl[cat] = counts_hl.get(cat, 0) + 1
            by_year_hl.setdefault(cat, {})
            by_year_hl[cat][yr] = by_year_hl[cat].get(yr, 0) + 1

print(f"\nTotal unique notices: {len(all_notices)}, oldest={all_notices[-1].get('first_listed_at')}")
print("=== EVENT COUNTS (2024-01-01..2026-12-28) ===")
for cat in ["DELISTING", "WARNING_DESIGNATE", "WARNING_EXTEND", "WARNING_LIFT", "CAUTION_URGED"]:
    print(f"  {cat:20s}: total={counts_all.get(cat,0):3d}, HL={counts_hl.get(cat,0):3d}, by_year={by_year_hl.get(cat,{})}")

for cat in ["DELISTING", "WARNING_DESIGNATE", "WARNING_LIFT"]:
    sub = [e for e in events if e["event_type"] == cat and e["hl_coin"]]
    print(f"\n--- {cat} (HL n={len(sub)}) ---")
    for e in sub:
        dl = " [HL-DELISTED]" if e["hl_is_delisted"] else ""
        print(f"  {e['first_listed_at']} | {e['ticker']:8s} -> HL:{e['hl_coin']:8s}{dl} | {e['title']}")

with open(RAW_PATH, "w") as f:
    json.dump({"fetched_at": datetime.now(timezone.utc).isoformat(), "notices": all_notices, "events": events}, f, ensure_ascii=False, indent=2)
print("\nUpdated", RAW_PATH)
