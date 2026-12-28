#!/usr/bin/env python3
"""
Pre-flight Step 1: Build complete Upbit DAXA delisting / investment-warning / warning-lift
notice universe (2024-01-01 to 2026-12-28) and match against ALL Hyperliquid perps
(active + isDelisted) to check exact sample size before any backtest.
"""
import json
import re
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("/workspace/polyclaude-live/research/2026-12-28-upbit-delisting-short")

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
                wait = 5.0 * (attempt + 1)
                print(f"  [429] sleeping {wait}s...", flush=True)
                time.sleep(wait)
                continue
            raise
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(2.0)
    raise RuntimeError(f"Failed {url}")

# 1. Fetch Hyperliquid full perp meta (active + delisted)
hl_meta = fetch_json("https://api.hyperliquid.xyz/info", data={"type": "meta"})
hl_universe = {}
for idx, u in enumerate(hl_meta["universe"]):
    name = u["name"]
    hl_universe[name.upper()] = {
        "name": name,
        "idx": idx,
        "szDecimals": u.get("szDecimals"),
        "maxLeverage": u.get("maxLeverage"),
        "isDelisted": bool(u.get("isDelisted", False)),
    }
print(f"HL universe: {len(hl_universe)} total ({sum(1 for v in hl_universe.values() if v['isDelisted'])} delisted)")

# 2. Fetch Upbit trade notices back to 2023-12-01 (using per_page=100, polite 0.8s delay)
notices = []
page = 1
stop_date = "2023-12-01"
sample_keys_printed = False

while page <= 15:
    url = f"https://api-manager.upbit.com/api/v1/announcements?os=web&page={page}&per_page=20&category=trade"
    resp = fetch_json(url)
    batch = resp.get("data", {}).get("notices", [])
    if not batch:
        break
    if not sample_keys_printed:
        print("Notice keys:", list(batch[0].keys()))
        print("Sample notice:", json.dumps(batch[0], ensure_ascii=False))
        sample_keys_printed = True
    notices.extend(batch)
    oldest = batch[-1].get("first_listed_at") or batch[-1].get("listed_at") or ""
    if True:
        print(f"  page {page}: total={len(notices)}, oldest={oldest}", flush=True)
    if oldest and oldest[:10] < stop_date:
        break
    page += 1
    time.sleep(4.0)

# Deduplicate by id
by_id = {n["id"]: n for n in notices}
all_notices = sorted(by_id.values(), key=lambda x: x.get("first_listed_at") or x.get("listed_at") or "", reverse=True)
print(f"Fetched {len(all_notices)} unique trade notices")

# 3. Classify notices
def classify(title):
    t = title.strip()
    # Delisting / termination of trading support
    if "거래지원 종료" in t:
        # Exclude simple schedule-change / reminder if any? We'll keep and inspect!
        return "DELISTING"
    # Investment warning LIFTED (check before DESIGNATED!)
    if ("유의" in t and "종목" in t) and ("해제" in t):
        return "WARNING_LIFT"
    # Investment warning EXTENDED
    if ("유의" in t and "종목" in t) and ("연장" in t):
        return "WARNING_EXTEND"
    # Investment warning DESIGNATED
    if ("유의" in t and "종목" in t) and ("지정" in t):
        return "WARNING_DESIGNATE"
    # Caution urged (유의 촉구)
    if "유의 촉구" in t:
        return "CAUTION_URGED"
    return None

# Extract ticker symbols in parentheses e.g. 이니시아(INIT) or 사이버(CYBER)
# Ignore non-ticker parens like (1/25 15:00), (KRW), (BTC), (USDT), (완료)
IGNORE_PARENS = {"KRW", "BTC", "USDT", "ERC20", "BEP20", "TRC20", "SOL", "ETH", "KST", "UTC", "DAXA"}
# Note: BTC/ETH/SOL could theoretically be tickers, though Upbit wouldn't delist them; we check parens before keywords.

def extract_tickers(title):
    # Find all parenthesized uppercase/alphanumeric tokens like (INIT), (1INCH), (GMT), (LUNA2)
    # Usually format is KoreanName(TICKER)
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
    # Check 1000-prefixed or k-prefixed HL perps (e.g. kPEPE, kSHIB, kBONK, kFLOKI, kLUNC)
    for prefix in ("K", "1000"):
        if (prefix + t) in hl_universe:
            return hl_universe[prefix + t]
    # Known aliases
    aliases = {"TON": "GRAM", "MATIC": "POL", "RNDR": "RENDER", "EOS": "A", "FTM": "S"}
    if t in aliases and aliases[t] in hl_universe:
        return hl_universe[aliases[t]]
    return None

events = []
counts_all = {}
counts_hl = {}

for n in all_notices:
    ts = n.get("first_listed_at") or n.get("listed_at") or ""
    if ts[:10] < "2024-01-01":
        continue
    cat = classify(n["title"])
    if not cat:
        continue
    tickers = extract_tickers(n["title"])
    counts_all[cat] = counts_all.get(cat, 0) + len(tickers)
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

print("\n=== EVENT COUNTS (2024-01-01..2026-12-28) ===")
for cat in ["DELISTING", "WARNING_DESIGNATE", "WARNING_EXTEND", "WARNING_LIFT", "CAUTION_URGED"]:
    print(f"  {cat:20s}: total_tickers={counts_all.get(cat,0):3d}, HL_matched={counts_hl.get(cat,0):3d}")

print("\n=== HL-MATCHED EVENTS ===")
for cat in ["DELISTING", "WARNING_DESIGNATE", "WARNING_LIFT", "CAUTION_URGED"]:
    sub = [e for e in events if e["event_type"] == cat and e["hl_coin"]]
    print(f"\n--- {cat} (n={len(sub)}) ---")
    for e in sub:
        dl = " [HL-DELISTED]" if e["hl_is_delisted"] else ""
        edited = " [EDITED]" if e["first_listed_at"] != e["listed_at"] else ""
        print(f"  {e['first_listed_at']} | {e['ticker']:8s} -> HL:{e['hl_coin']:8s}{dl}{edited} | {e['title']}")

with open(OUT_DIR / "upbit_notices_raw.json", "w") as f:
    json.dump({"fetched_at": datetime.now(timezone.utc).isoformat(), "notices": all_notices, "events": events}, f, ensure_ascii=False, indent=2)
print("\nSaved to", OUT_DIR / "upbit_notices_raw.json")
