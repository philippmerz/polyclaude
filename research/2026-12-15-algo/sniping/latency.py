"""Measure request latency: direct (box US egress) vs NL proxy, for PM endpoints and key resolution sources.
Usage: .venv/bin/python research/2026-12-15-algo/sniping/latency.py  -> out/latency.json"""
import os, time, json, statistics as st, httpx, datetime as dt
P = os.environ.get("POLYCLAUDE_PROXY")
PM = {"clob_time": "https://clob.polymarket.com/time",
      "clob_book": "https://clob.polymarket.com/markets?next_cursor=MA==",
      "gamma": "https://gamma-api.polymarket.com/markets?limit=1",
      "data_api": "https://data-api.polymarket.com/trades?limit=1",
      "geoblock": "https://polymarket.com/api/geoblock"}
SRC = {"bls_cpi": "https://www.bls.gov/cpi/", "usgs_feed": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson",
       "awc_metar": "https://aviationweather.gov/api/data/metar?ids=KLGA&format=json&hours=1",
       "fed_press": "https://www.federalreserve.gov/feeds/press_all.xml",
       "binance": "https://api.binance.com/api/v3/time", "coinbase": "https://api.coinbase.com/v2/time",
       "hl": "https://api.hyperliquid.xyz/info"}
def bench(c, url, n=8, post=False):
    ts = []; err = 0
    for i in range(n):
        t = time.perf_counter()
        try:
            r = c.post(url, json={"type": "meta"}) if post else c.get(url, headers={"User-Agent": "Mozilla/5.0 research"})
            r.read(); ts.append((time.perf_counter() - t) * 1000)
        except Exception as e:
            err += 1
    if not ts: return {"err": err}
    ts2 = ts[1:] or ts  # drop first (TLS handshake)
    return {"first_ms": round(ts[0]), "median_ms": round(st.median(ts2)), "min_ms": round(min(ts2)), "p90_ms": round(sorted(ts2)[int(0.9*(len(ts2)-1))]), "err": err}
out = {"when": dt.datetime.now().astimezone().isoformat(), "proxy": bool(P)}
with httpx.Client(timeout=20, http2=False) as d:
    out["direct_pm"] = {k: bench(d, u) for k, u in PM.items()}
    out["direct_src"] = {k: bench(d, u, post=(k == "hl")) for k, u in SRC.items()}
if P:
    with httpx.Client(timeout=20, proxy=P) as p:
        out["proxy_pm"] = {k: bench(p, u) for k, u in PM.items()}
json.dump(out, open(os.path.join(os.path.dirname(__file__), "out", "latency.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
