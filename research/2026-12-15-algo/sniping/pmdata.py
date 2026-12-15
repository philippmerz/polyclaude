"""Cached read-only Polymarket data helpers (gamma events/markets, data-api trades, CLOB price history).
Polymarket reads go via the [redacted] [redacted] only (policy 16 Dec 2026; earlier runs read direct).
Cache lives in ./cache (gitignored)."""
from __future__ import annotations
import hashlib, json, os, time, gzip
from pathlib import Path
import httpx
import os as _os, sys as _sys
_sys.path.insert(0, '/workspace/polyclaude-live/scripts'); import _paths  # noqa: loads ~/.polyclaude/env
[redacted] = _os.environ['[redacted]']  # Polymarket hosts only via the [redacted] [redacted] (fails closed if unset)
[redacted] = {'all://polymarket.com': httpx.HTTPTransport(proxy=[redacted]), 'all://*.polymarket.com': httpx.HTTPTransport(proxy=[redacted])}
HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"; CACHE.mkdir(exist_ok=True)
_C = httpx.Client(mounts=[redacted], timeout=40, headers={"User-Agent": "polyclaude-research/1.0"})
GAMMA = "https://gamma-api.polymarket.com"; DATA = "https://data-api.polymarket.com"; CLOB = "https://clob.polymarket.com"

def _get(url, params=None, ttl=None, tries=4):
    key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    p = CACHE / (key + ".json.gz")
    if p.exists() and (ttl is None or time.time() - p.stat().st_mtime < ttl):
        return json.loads(gzip.decompress(p.read_bytes()))
    for i in range(tries):
        try:
            r = _C.get(url, params=params)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(1.5 * (i + 1)); continue
            r.raise_for_status(); v = r.json()
            p.write_bytes(gzip.compress(json.dumps(v).encode())); return v
        except httpx.HTTPError:
            if i == tries - 1: raise
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"failed {url} {params}")

def event(slug):
    v = _get(f"{GAMMA}/events", {"slug": slug}); return v[0] if v else None

def search(q, status="all", n=20):
    return _get(f"{GAMMA}/public-search", {"q": q, "limit_per_type": n, "events_status": status}).get("events", []) or []

def events(ttl=None, **params):
    return _get(f"{GAMMA}/events", params, ttl=ttl)

def markets(ttl=None, **params):
    return _get(f"{GAMMA}/markets", params, ttl=ttl)

def trades(condition_id, stop_before=None, max_pages=60, taker_only=True, ttl=None):
    """Trades for a market via data-api v2 keyset feed, newest first. Walks back until timestamp < stop_before.
    Fields: proxy_wallet, side (taker side when taker_only), token_id, outcome, outcome_index, size (shares), price, timestamp (block ts, s)."""
    out = []; cursor = None
    for page in range(max_pages):
        params = {"condition": condition_id, "limit": 1000, "taker_only": str(taker_only).lower()}
        if cursor: params["cursor"] = cursor
        b = _get(f"{DATA}/v2/trades", params, ttl=ttl)
        rows = b.get("data") or []
        out.extend(rows)
        if not rows or (stop_before and int(rows[-1]["timestamp"]) < stop_before): break
        pg = b.get("pagination") or {}
        cursor = pg.get("next_cursor")
        if not cursor or not pg.get("has_more"): break
    return out

def prices_v2(token_id, **params):
    """data-api v2 prices-history (3h/12h permanent; 1-min ~7 days)."""
    b = _get(f"{DATA}/v2/prices-history", dict(params, token_id=token_id))
    return b.get("data") or []

def price_history(token_id, start, end, fidelity=1):
    v = _get(f"{CLOB}/prices-history", {"market": token_id, "startTs": int(start), "endTs": int(end), "fidelity": fidelity})
    return v.get("history", []) if isinstance(v, dict) else []

def jl(x):
    return json.loads(x) if isinstance(x, str) else (x or [])
