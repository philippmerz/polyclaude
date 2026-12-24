#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np, pandas as pd

S = requests.Session()

# 1. Check 2026-12-05 on DefiLlama for ETH/wstETH/rETH/stETH/SOL/jitoSOL to see if timestamp mismatch!
print("=== VERIFY 2026-12-05 DEFILLAMA SPIKE ===")
for sym, cid in [
    ("ETH", "ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"),
    ("rETH", "ethereum:0xae78736Cd615f374D3085123A210448E74Fc6393"),
    ("wstETH", "ethereum:0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0"),
    ("SOL", "solana:So11111111111111111111111111111111111111112"),
    ("jitoSOL", "solana:J1toso1uCk3RLmjorhTtrVwY9HJ7X8V9yYac6Y7kGCPn"),
]:
    end_ts = int(dt.datetime(2026, 12, 8, 0, 0, tzinfo=dt.timezone.utc).timestamp())
    r = S.get(f"https://coins.llama.fi/chart/{cid}", params={"end": end_ts, "span": 7, "period": "1d"}, timeout=15).json()
    pts = r["coins"][cid]["prices"]
    print(f"  {sym:8s}:", [(dt.datetime.fromtimestamp(p["timestamp"], dt.timezone.utc).strftime("%m-%d %H:%M"), round(p["price"], 2)) for p in pts])

# Also check Binance ETHUSDT on 2026-12-05 to compare intraday move!
t0 = int(dt.datetime(2026, 12, 4, 0, 0, tzinfo=dt.timezone.utc).timestamp()*1000)
t1 = int(dt.datetime(2026, 12, 7, 0, 0, tzinfo=dt.timezone.utc).timestamp()*1000)
bk = S.get("https://api.binance.com/api/v3/klines", params={"symbol":"ETHUSDT","interval":"1d","startTime":t0,"endTime":t1}, timeout=10).json()
print("  Binance ETHUSDT 1d:", [(dt.datetime.fromtimestamp(x[0]/1000, dt.timezone.utc).strftime("%m-%d"), f"o={x[1]} h={x[2]} l={x[3]} c={x[4]}") for x in bk])
wb = S.get("https://api.binance.com/api/v3/klines", params={"symbol":"WBETHETH","interval":"1d","startTime":t0,"endTime":t1}, timeout=10).json()
print("  Binance WBETHETH 1d:", [(dt.datetime.fromtimestamp(x[0]/1000, dt.timezone.utc).strftime("%m-%d"), f"o={x[1]} l={x[3]} c={x[4]}") for x in wb])

# 2. Check xyz:NVDA vs Lighter NVDA live basis + funding
print("\n=== HIP-3 (xyz) vs LIGHTER RWA/EQUITY COMPARISON ===")
lt_meta = {x["symbol"]: x for x in S.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails", timeout=15).json()["order_book_details"] if x.get("market_type")=="perp"}
xyz_m, xyz_c = S.post("https://api.hyperliquid.xyz/info", json={"type":"metaAndAssetCtxs","dex":"xyz"}, timeout=15).json()
xyz_map = {u["name"].replace("xyz:",""): (u, c) for u, c in zip(xyz_m["universe"], xyz_c)}
lt_fr = {x["symbol"]: x["rate"] for x in S.get("https://mainnet.zklighter.elliot.ai/api/v1/funding-rates", timeout=15).json()["funding_rates"] if x.get("exchange")=="lighter"}

for sym in ["NVDA", "TSLA", "AAPL", "GOOGL", "META", "MSFT", "AMZN", "INTC", "SNDK", "MU", "PLTR", "COIN", "HOOD", "SPY", "QQQ"]:
    if sym in xyz_map and sym in lt_meta:
        u, c = xyz_map[sym]
        xm = float(c["markPx"] or 0)
        xf_apr = float(c["funding"] or 0)*24*365*100
        lm = float(lt_meta[sym]["mark_price"] or 0)
        lf_apr = float(lt_fr.get(sym, 0))*24*365*100 # verify if lighter rate is 8h or 1h!
        lvol = float(lt_meta[sym]["daily_quote_token_volume"] or 0)/1e6
        xvol = float(c["dayNtlVlm"] or 0)/1e6
        diff_bps = (lm - xm)/xm*1e4 if xm>0 else 0
        print(f"  {sym:6s} | xyz_px={xm:8.2f} vol=${xvol:6.1f}M fund={xf_apr:+6.1f}% | LT_px={lm:8.2f} vol=${lvol:5.1f}M rate_raw={float(lt_fr.get(sym,0))*1e4:+.2f}bps | LT-xyz={diff_bps:+6.1f}bps")

# 3. Check Lighter remaining HIP-3-style funding reversion on SOXS/USAR/ZHIPU/GOLD/SILVER
print("\n=== HIP-3 REMAINING EXTREME FUNDING COINS (120d) ===")
now_ms = int(time.time()*1000); start_ms = now_ms - 120*86400*1000
for coin in ["xyz:SOXS", "xyz:USAR", "xyz:ZHIPU", "xyz:GOLD", "xyz:SILVER"]:
    try:
        frows = []; cur = start_ms
        while cur < now_ms:
            r = S.post("https://api.hyperliquid.xyz/info", json={"type":"fundingHistory","coin":coin,"startTime":cur,"endTime":now_ms}, timeout=15)
            if r.status_code == 429: time.sleep(2); continue
            rr = r.json()
            if not rr: break
            frows.extend(rr); nxt = rr[-1]["time"]+1
            if nxt<=cur or len(rr)<500: break
            cur = nxt
        time.sleep(0.3)
        crows = S.post("https://api.hyperliquid.xyz/info", json={"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start_ms,"endTime":now_ms}}, timeout=15).json()
        time.sleep(0.3)
        fdf = pd.DataFrame(frows); fdf["t_hr"] = pd.to_datetime(fdf["time"],unit="ms",utc=True).dt.floor("h")
        fdf["fr_bps"] = fdf["fundingRate"].astype(float)*1e4; fdf["apr"] = fdf["fundingRate"].astype(float)*24*365*100
        fdf = fdf.drop_duplicates("t_hr").set_index("t_hr").sort_index()
        cdf = pd.DataFrame(crows); cdf["t_hr"] = pd.to_datetime(cdf["t"],unit="ms",utc=True).dt.floor("h")
        cdf["c"] = cdf["c"].astype(float); cdf = cdf.drop_duplicates("t_hr").set_index("t_hr").sort_index()
        m = cdf[["c"]].join(fdf[["fr_bps","apr"]], how="inner")
        tr = []; skip = pd.Timestamp("1970-01-01", tz="UTC")
        for i in range(len(m)-24):
            ts = m.index[i]
            if ts < skip or abs(m["apr"].iloc[i]) < 40.0: continue
            d = -1.0 if m["apr"].iloc[i]>0 else 1.0
            px = d*(m["c"].iloc[i+24]/m["c"].iloc[i]-1)*1e4
            fd = -d*m["fr_bps"].iloc[i+1:i+25].sum()
            cost = 10.0 if coin=="xyz:GOLD" else 2.5
            tr.append((fd, px, fd+px-cost))
            skip = m.index[i+24]
        if tr:
            ta = np.array(tr); se = ta[:,2].std(ddof=1)/np.sqrt(len(ta)) if len(ta)>1 else np.nan
            print(f"  {coin:12s}: n={len(ta):3d} fund={ta[:,0].mean():+5.1f}b px={ta[:,1].mean():+6.1f}b net={ta[:,2].mean():+6.1f}b t={ta[:,2].mean()/se if se else 0:+.2f} worst={ta[:,2].min():+.0f}b")
        else:
            print(f"  {coin:12s}: 0 events")
    except Exception as e:
        print(f"  {coin:12s}: err {e}")
