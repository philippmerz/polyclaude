"""Calibrate data-api block timestamp vs CLOB match_time using our OWN past fills (read-only).
Prints only offset statistics; never prints keys or addresses."""
import sys, statistics as st
sys.path.insert(0, "scripts")
import _paths  # noqa: F401  (installs [redacted] for polymarket hosts)
import clob_v2, httpx
res = clob_v2.list_authenticated_trades()
rows = (res.get("body") or {}).get("data") or []
addr, _ = clob_v2._load_wallet()
mt = {}
for r in rows:
    h = r.get("transaction_hash"); m = r.get("match_time")
    if h and m: mt[h.lower()] = int(m)
b = httpx.get("https://data-api.polymarket.com/v2/trades", params={"user": addr, "limit": 1000, "start": 1, "taker_only": "false"}, timeout=30).json()
offs = []
for t in b.get("data") or []:
    h = (t.get("transaction_hash") or "").lower()
    if h in mt: offs.append(int(t["timestamp"]) - mt[h])
offs = sorted(offs)
print("own fills matched:", len(offs))
if offs:
    print("block_ts - match_time (s): min", offs[0], "median", st.median(offs), "p90", offs[int(.9*(len(offs)-1))], "max", offs[-1])
    print("hist", {k: offs.count(k) for k in sorted(set(offs)) if -5 < k < 60})
