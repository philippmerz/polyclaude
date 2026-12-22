#!/usr/bin/env python3
"""Mechanism 3 — Stage 1: Fetch Binance/OKX delisting article details, extract exact coins & delist dates, match to ALL 235 HL perps (active + delisted)."""
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
hl_uni = pd.read_csv("/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks/data/hl_universe.csv")
hl_coins = set(hl_uni["coin"].astype(str).str.upper())
hl_delisted_map = dict(zip(hl_uni["coin"].astype(str).str.upper(), hl_uni["is_delisted"]))

# Map spot ticker -> HL perp symbol (handling k-prefix for meme coins, 1000-prefix on Binance)
spot_to_hl = {c: c for c in hl_coins}
for c in hl_coins:
    if c.startswith("K") and len(c) > 2 and c[1:] not in hl_coins and c not in ("KAS", "KAITO"):
        spot_to_hl[c[1:]] = c
        spot_to_hl["1000" + c[1:]] = c
# Also 1000-prefixed Binance futures contracts like 1000SATS, 1000PEPE, 1000BONK, 1000SHIB, 1000FLOKI, 1000LUNC, 1000XEC, 1000CHEEMS, 1000CAT
for c in list(spot_to_hl.keys()):
    if "1000" + c not in spot_to_hl:
        spot_to_hl["1000" + c] = spot_to_hl[c]
# Also common rebrands/aliases
spot_to_hl["MATIC"] = "MATIC" if "MATIC" in hl_coins else "POL"
spot_to_hl["RNDR"] = "RNDR" if "RNDR" in hl_coins else "RENDER"

def fetch_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

with open(f"{OUT}/binance_delistings_raw.json") as f:
    bin_arts = json.load(f)

min_ts = int(pd.Timestamp("2023-05-01", tz="UTC").timestamp() * 1000)
bin_recent = [a for a in bin_arts if a["releaseDate"] >= min_ts]

def classify_binance(title):
    t = title.lower()
    if "postponed" in t or "update on" in t or "adjust" in t or "notice of removal of" not in t and "will delist" not in t and "will remove" not in t:
        return "other"
    if "alpha" in t:
        return "alpha"
    if "futures" in t or "perpetual" in t or "usdⓢ-m" in t or "coin-m" in t:
        return "futures"
    if "margin" in t or "loans" in t:
        return "margin"
    if "spot trading pairs" in t or "removal of spot" in t:
        return "spot_pair_removal"
    if "will delist" in t and ("margin" not in t) and ("futures" not in t) and ("leverage" not in t) and ("nft" not in t) and ("pool" not in t):
        return "spot_full_delist"
    return "other"

relevant = [a for a in bin_recent if classify_binance(a["title"]) in ("spot_full_delist", "futures", "margin", "spot_pair_removal")]
print(f"Fetching detail bodies for {len(relevant)} Binance delisting articles...")

cache_path = f"{OUT}/binance_details_cache.json"
if os.path.exists(cache_path):
    with open(cache_path) as f:
        details = json.load(f)
else:
    details = {}

to_fetch = [a for a in relevant if a["code"] not in details]
def _fetch_one(a):
    code = a["code"]
    url = f"https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode={code}"
    for attempt in range(3):
        try:
            j = fetch_json(url, timeout=15)
            body = j.get("data", {}).get("body", "")
            return code, body
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return code, ""

with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(_fetch_one, a) for a in to_fetch]
    for i, fut in enumerate(as_completed(futs), 1):
        code, body = fut.result()
        details[code] = body
        if i % 50 == 0 or i == len(futs):
            print(f"  Fetched {i}/{len(futs)} details")

with open(cache_path, "w") as f:
    json.dump(details, f)

# Strip HTML/JSON tags from Binance body to plain text
def clean_body(raw):
    if not raw:
        return ""
    # Binance body is often a JSON tree of nodes with "text" fields, or HTML
    if raw.strip().startswith("{"):
        texts = re.findall(r'"text"\s*:\s*"([^"]+)"', raw)
        return " ".join(texts)
    return re.sub(r"<[^>]+>", " ", raw)

# Ambiguous short English words that are ALSO HL coin tickers — only match these when explicitly paired with USDT/USDC/BUSD/FDUSD/BTC or inside parentheses (TICKER) or comma-separated ticker lists!
AMBIGUOUS = {"ON", "IN", "TO", "AI", "ME", "IP", "MOVE", "GRASS", "INIT", "LISTA", "BIO", "PROVE", "HYPER", "LINEA", "PUMP", "SKY", "TRUMP", "VIRTUAL", "RESOLV", "SUPER", "BIGTIME", "PROMPT", "STORY", "OPEN", "TRUST", "SAFE", "PRIME", "BLAST", "MODE", "CAT", "DOG", "DOGS", "PEOPLE", "PIXEL", "PORTAL", "OMNI", "NOT", "IO", "SAGA", "REZ", "W", "T", "F", "X", "Z", "S", "H", "M", "B", "A", "E", "G", "K", "L", "O", "P", "R", "U", "V", "Y"}

QUOTES = ("USDT", "USDC", "FDUSD", "BUSD", "BTC", "ETH", "BNB", "TRY", "EUR", "BRL", "TUSD")

def extract_coins_from_article(title, text, cat):
    """Extract matched HL coins with high precision (zero false positives from English prose)."""
    found = set()
    # 1. Explicit trading pair mentions like XXXUSDT, XXX/USDT, XXXUSDC, 1000XXXUSDT
    pair_pat = re.compile(r'\b([A-Z0-9]{2,12})(?:/|\s)?(USDT|USDC|FDUSD|BUSD|BTC|ETH|BNB|TRY|EUR|BRL)\b')
    # Focus on first 2500 chars of body + title (where the delisted assets are listed, before boilerplate disclaimers)
    head_text = title + " " + text[:2500]
    for m in pair_pat.finditer(head_text):
        base, quote = m.group(1), m.group(2)
        if base in ("USD", "USDT", "USDC", "FDUSD", "BUSD", "BTC", "ETH", "BNB", "MARGIN", "SPOT", "CROSS", "ISOLATED", "COIN"):
            continue
        if base in spot_to_hl:
            # Exclude BTC/ETH/BNB/SOL/USDC quote/major noise unless explicitly in title
            hl_c = spot_to_hl[base]
            if hl_c in ("BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "DOT", "LTC") and cat != "spot_pair_removal":
                continue
            found.add(hl_c)

    # 2. For spot_full_delist & margin: tickers in title (e.g., "Binance Will Delist GLMR, GNS, HEI, MOVR on 2026-12-22" or "PNUT")
    # Also parenthesized tickers in body like "Peanut the Squirrel (PNUT)"
    if cat in ("spot_full_delist", "margin", "futures"):
        # Parse title after "Delist " and before " on " / " USD" / " Perpetual" / " ("
        m_title = re.search(r'Delist\s+(.+?)(?:\s+on\s+\d|\s+USD|\s+Perpetual|\s+COIN-M|\s*\(|$)', title)
        if m_title:
            chunk = m_title.group(1)
            for tok in re.findall(r'\b[A-Z0-9]{2,12}\b', chunk):
                # strip trailing USDT/USDC if present
                base = tok
                for q in ("USDT", "USDC", "BUSD", "USD"):
                    if base.endswith(q) and len(base) > len(q) + 1:
                        base = base[:-len(q)]
                        break
                if base in spot_to_hl and base not in ("USD", "USDT", "USDC", "BTC", "ETH", "BNB", "AND", "THE", "ALL", "NEW", "OLD", "VIP"):
                    found.add(spot_to_hl[base])
        # Parenthesized tickers in first 1500 chars of body: e.g. "(PNUT)", "(INIT)"
        for tok in re.findall(r'\(([A-Z0-9]{2,10})\)', text[:1500]):
            if tok in spot_to_hl and tok not in ("UTC", "USD", "USDT", "USDC", "BTC", "ETH", "BNB", "VIP", "API", "FAQ", "APR", "TGE", "NFT", "ETF"):
                if tok not in AMBIGUOUS or tok in title:
                    found.add(spot_to_hl[tok])
    return sorted(found)

def extract_delist_date(title, text, ann_ts_ms):
    """Extract scheduled delisting date (YYYY-MM-DD) >= announcement date."""
    ann_dt = pd.to_datetime(ann_ts_ms, unit="ms", utc=True)
    # Search YYYY-MM-DD dates in title first, then first 1500 chars of body
    for src in (title, text[:1500]):
        dates = re.findall(r'(202[3-6]-\d{2}-\d{2})', src)
        for d in dates:
            dt = pd.Timestamp(d, tz="UTC")
            if dt >= ann_dt.normalize() - pd.Timedelta(days=1) and dt <= ann_dt + pd.Timedelta(days=45):
                return d
    return None

rows = []
for a in relevant:
    cat = classify_binance(a["title"])
    text = clean_body(details.get(a["code"], ""))
    coins = extract_coins_from_article(a["title"], text, cat)
    ddate = extract_delist_date(a["title"], text, a["releaseDate"])
    for c in coins:
        rows.append({
            "venue": "binance",
            "category": cat,
            "coin": c,
            "hl_is_delisted": bool(hl_delisted_map.get(c, False)),
            "announce_ts_ms": a["releaseDate"],
            "announce_utc": pd.to_datetime(a["releaseDate"], unit="ms", utc=True).isoformat(),
            "delist_date": ddate,
            "article_code": a["code"],
            "title": a["title"],
        })

df_ev = pd.DataFrame(rows)
df_ev.to_csv(f"{OUT}/binance_hl_delist_events_raw.csv", index=False)
print(f"\nTotal Binance x HL matched events: {len(df_ev)} across {df_ev['coin'].nunique() if len(df_ev) else 0} unique HL coins")
if len(df_ev):
    print("\nBy category:")
    print(df_ev.groupby("category").agg(events=("coin", "count"), unique_coins=("coin", "nunique"), hl_delisted=("hl_is_delisted", "sum")))
    print("\nSample spot_full_delist & futures events:")
    sub = df_ev[df_ev["category"].isin(["spot_full_delist", "futures"])]
    print(sub[["announce_utc", "category", "coin", "hl_is_delisted", "delist_date", "title"]].head(30).to_string(index=False))
