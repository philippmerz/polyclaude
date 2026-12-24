#!/usr/bin/env python3
import time
import requests, numpy as np, pandas as pd

S = requests.Session()
def hl_post(payload):
    for i in range(5):
        r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
        if r.status_code == 429:
            time.sleep(1.5*(i+1)); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError("429")

now_ms = int(time.time()*1000)
start_ms = now_ms - 120*86400*1000

# Quick pre-flight directional check: on HIP-3 extreme funding assets, does fading extreme funding (+/-50% APR) survive 12-24h holding net of 2.5 bps RT (growth mode 1.8 bps + ~0.7 bps spread)?
# AND check isolated-only / price-move volatility (drawdown / liquidation risk)!
coins = ["xyz:XYZ100", "xyz:SP500", "xyz:NVDA", "xyz:TSLA", "xyz:SMSN", "xyz:KORU", "xyz:SOXL", "xyz:SOXS", "xyz:USAR", "xyz:ZHIPU", "xyz:GOLD", "xyz:SILVER"]
print("=== HIP-3 EXTREME FUNDING REVERSION PRE-FLIGHT (120d, causal 1h entry -> 24h hold, RT cost=2.5bps) ===")
print(f"{'coin':12s} {'n_sig':>5s} {'fund_b':>7s} {'px_b':>7s} {'gross_b':>8s} {'net_b':>7s} {'t_net':>6s} {'worst_b':>8s} {'sd_b':>6s}")

pooled = []
for coin in coins:
    frows = []
    cur = start_ms
    while cur < now_ms:
        rr = hl_post({"type":"fundingHistory","coin":coin,"startTime":cur,"endTime":now_ms})
        if not rr: break
        frows.extend(rr)
        nxt = rr[-1]["time"] + 1
        if nxt <= cur or len(rr) < 500: break
        cur = nxt
    time.sleep(0.12)
    crows = hl_post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start_ms,"endTime":now_ms}})
    time.sleep(0.12)
    if not frows or not crows:
        continue
    fdf = pd.DataFrame(frows)
    fdf["t_hr"] = pd.to_datetime(fdf["time"], unit="ms", utc=True).dt.floor("h")
    fdf["fr_bps"] = fdf["fundingRate"].astype(float) * 1e4
    fdf["apr"] = fdf["fundingRate"].astype(float) * 24 * 365 * 100
    fdf = fdf.drop_duplicates("t_hr").set_index("t_hr").sort_index()
    cdf = pd.DataFrame(crows)
    cdf["t_hr"] = pd.to_datetime(cdf["t"], unit="ms", utc=True).dt.floor("h")
    cdf["c"] = cdf["c"].astype(float)
    cdf = cdf.drop_duplicates("t_hr").set_index("t_hr").sort_index()
    m = cdf[["c"]].join(fdf[["fr_bps", "apr"]], how="inner")
    # Non-overlapping 24h holds: enter when |apr| > 40% (short if positive, long if negative)
    idx = m.index
    trades = []
    skip_until = pd.Timestamp("1970-01-01", tz="UTC")
    for i in range(len(m) - 24):
        ts = idx[i]
        if ts < skip_until: continue
        apr = m["apr"].iloc[i]
        if abs(apr) < 40.0: continue
        direction = -1.0 if apr > 0 else 1.0 # short to collect positive funding, long to collect negative
        px_ret_bps = direction * (m["c"].iloc[i+24] / m["c"].iloc[i] - 1.0) * 1e4
        # Funding collected over the NEXT 24 hours (strictly causal: i+1 .. i+24)
        fund_bps = -direction * m["fr_bps"].iloc[i+1:i+25].sum()
        gross = px_ret_bps + fund_bps
        cost = 2.5 if coin != "xyz:GOLD" else 10.0 # GOLD has growthMode=None (9 bps RT + spread)
        net = gross - cost
        trades.append((ts, direction, fund_bps, px_ret_bps, gross, net))
        pooled.append({"coin": coin, "ts": ts, "dir": direction, "fund": fund_bps, "px": px_ret_bps, "gross": gross, "net": net})
        skip_until = idx[i+24]
    if trades:
        ta = np.array([[x[2], x[3], x[4], x[5]] for x in trades])
        se = ta[:,3].std(ddof=1)/np.sqrt(len(ta)) if len(ta)>1 else np.nan
        tn = ta[:,3].mean()/se if se and se>0 else 0
        print(f"{coin:12s} {len(ta):5d} {ta[:,0].mean():+7.1f} {ta[:,1].mean():+7.1f} {ta[:,2].mean():+8.1f} {ta[:,3].mean():+7.1f} {tn:+6.2f} {ta[:,3].min():+8.0f} {ta[:,3].std():6.0f}")
    else:
        print(f"{coin:12s}     0 (no |APR|>40% events)")

if pooled:
    pdf = pd.DataFrame(pooled)
    se = pdf["net"].std(ddof=1)/np.sqrt(len(pdf))
    print(f"\nPOOLED (n={len(pdf)} trades across {pdf['coin'].nunique()} HIP-3 coins):")
    print(f"  mean fund={pdf['fund'].mean():+.1f}bps | mean px={pdf['px'].mean():+.1f}bps | gross={pdf['gross'].mean():+.1f}bps | net={pdf['net'].mean():+.1f}bps | t_net={pdf['net'].mean()/se:+.2f} | worst={pdf['net'].min():+.0f}bps")
