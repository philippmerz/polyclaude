"""LOG-ONLY paper scanner for post-deadline near-certain harvesting. Places NO orders, needs no keys.

Each cycle:
  1. gamma: open (closed=false) binary markets whose endDate passed >= MIN_AGE ago, volume >= VMIN.
  2. CLOB book (read-only) for the favourite: best ask in [0.90, 0.995] and depth at that ask.
  3. Deterministic verifier by category (only these may ever become 'actionable'):
       crypto_px  - 'Binance 1 minute candle ... closing at HH:MM ET' or '1 hour candle': fetch the Binance kline,
                    compare close vs strike from the question; verified if |close-strike|/strike >= 0.2%.
     everything else -> 'unverified' (logged for statistics only).
  4. Append a JSON line to out/paper_harvest.jsonl.
Usage: paper_scanner.py [--loop SECONDS]"""
from __future__ import annotations
import json, re, sys, time, datetime as dt
from zoneinfo import ZoneInfo
from pathlib import Path
import httpx
import os as _os, sys as _sys
_sys.path.insert(0, '/workspace/polyclaude-live/scripts'); import _paths  # noqa: loads ~/.polyclaude/env
[redacted] = _os.environ['[redacted]']  # Polymarket hosts only via the [redacted] [redacted] (fails closed if unset)
[redacted] = {'all://polymarket.com': httpx.HTTPTransport(proxy=[redacted]), 'all://*.polymarket.com': httpx.HTTPTransport(proxy=[redacted])}
HERE = Path(__file__).resolve().parent; OUT = HERE / "out" / "paper_harvest.jsonl"
C = httpx.Client(mounts=[redacted], timeout=20, headers={"User-Agent": "polyclaude-paper/1.0"})
ET = ZoneInfo("America/New_York"); VMIN = 2000; MIN_AGE = 1800; LO, HI = 0.90, 0.995
def jl(x): return json.loads(x) if isinstance(x, str) else (x or [])
def iso(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def open_past_deadline():
    now = dt.datetime.now(dt.UTC); out = []; off = 0
    while off < 2000:
        b = C.get("https://gamma-api.polymarket.com/markets", params={"closed": "false", "active": "true", "end_date_min": (now - dt.timedelta(days=10)).isoformat(),
                  "end_date_max": (now - dt.timedelta(seconds=MIN_AGE)).isoformat(), "volume_num_min": VMIN, "limit": 100, "offset": off}).json()
        if not b: break
        out += b; off += 100
        if len(b) < 100: break
    return out
def best_ask(token):
    b = C.get("https://clob.polymarket.com/book", params={"token_id": token}).json()
    asks = sorted(((float(a["price"]), float(a["size"])) for a in b.get("asks", [])))
    return asks[0] if asks else (None, 0.0)
def verify_crypto(m):
    d = m.get("description") or ""; q = m.get("question") or ""
    if "Binance" not in d: return None
    sym = re.search(r"(\w+)/USDT", d); strike = re.search(r"\$([\d,]+(?:\.\d+)?)", q)
    if not sym or not strike: return None
    k = float(strike.group(1).replace(",", "")); end = iso(m["endDate"])
    interval = "1h" if "1 hour candle" in d else "1m"
    start_ms = int((end - (dt.timedelta(hours=1) if interval == "1h" else dt.timedelta(minutes=1))).timestamp() * 1000)
    kl = C.get("https://api.binance.com/api/v3/klines", params={"symbol": sym.group(1) + "USDT", "interval": interval, "startTime": start_ms, "limit": 1}).json()
    if not kl or not isinstance(kl, list): return None
    close = float(kl[0][4]); above = close > k
    yes_wins = above if re.search(r"above|higher|over", q, re.I) else (not above if re.search(r"below|under", q, re.I) else None)
    if yes_wins is None: return None
    return {"close": close, "strike": k, "yes_wins": yes_wins, "margin": abs(close - k) / k}
def cycle():
    now = dt.datetime.now(dt.UTC); n = 0
    for m in open_past_deadline():
        toks = jl(m.get("clobTokenIds")); prices = [float(x) for x in jl(m.get("outcomePrices")) or [0, 0]]
        if len(toks) != 2: continue
        fav = 0 if prices[0] >= prices[1] else 1
        try: ask, size = best_ask(toks[fav])
        except Exception: continue
        if ask is None or not (LO <= ask <= HI): continue
        v = None; status = "unverified"
        try:
            v = verify_crypto(m)
            if v: status = "verified" if (v["yes_wins"] == (fav == 0) and v["margin"] >= 0.002) else "CONTRADICTED"
        except Exception as ex: status = f"verify_error:{type(ex).__name__}"
        row = dict(ts=now.isoformat(), slug=m.get("slug"), q=m.get("question"), end=m.get("endDate"), age_h=round((now - iso(m["endDate"])).total_seconds() / 3600, 2),
                   fav=jl(m.get("outcomes"))[fav], ask=ask, ask_size=size, edge=round(1 - ask, 4), status=status, verifier=v, uma=m.get("umaResolutionStatus"))
        with OUT.open("a") as f: f.write(json.dumps(row) + "\n")
        n += 1
    return n
if __name__ == "__main__":
    if "--loop" in sys.argv:
        sec = int(sys.argv[sys.argv.index("--loop") + 1])
        while True:
            try: print(dt.datetime.now().isoformat(timespec="seconds"), "logged", cycle(), flush=True)
            except Exception as ex: print("cycle error", ex, flush=True)
            time.sleep(sec)
    else:
        print("logged", cycle())
