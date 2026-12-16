"""Public, non-Polymarket context series for the double-touch predictor study: Deribit DVOL (BTC, ETH; hourly) and Binance USD-M
funding rates (BTC/ETH/SOL/XRP; 8h). Direct HTTPS (these are not Polymarket endpoints). Saved to data/ (gitignored)."""
import requests, numpy as np, time, json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"); c = requests.Session()
out = {}
for cur in ("BTC", "ETH"):
    rows = []; s = int(time.mktime((2025, 5, 1, 0, 0, 0, 0, 0, 0))) * 1000; e_all = int(time.time() * 1000)
    while s < e_all:
        e = s + 30 * 86400 * 1000
        j = c.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params=dict(currency=cur, start_timestamp=s, end_timestamp=e, resolution=3600), timeout=30).json()
        rows += j["result"]["data"]; s = e
    a = np.array(rows)[:, [0, 4]]; a = a[np.argsort(a[:, 0])]; a = a[np.r_[True, np.diff(a[:, 0]) > 0]]; out["dvol_" + cur] = a; print(cur, len(a), a[0], a[-1])
for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"):
    rows = []; s = 1746057600000
    while True:
        j = c.get("https://fapi.binance.com/fapi/v1/fundingRate", params=dict(symbol=sym, startTime=s, limit=1000), timeout=30).json()
        if not j: break
        rows += [(x["fundingTime"], float(x["fundingRate"])) for x in j]; s = j[-1]["fundingTime"] + 1
        if len(j) < 1000: break
    a = np.array(rows); out["fund_" + sym] = a; print(sym, len(a))
np.savez(D + "/r2_aux.npz", **out)
