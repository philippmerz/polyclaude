#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np, pandas as pd

S = requests.Session()
def hl_post(payload):
    for i in range(4):
        r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
        if r.status_code == 429:
            time.sleep(1.5*(i+1)); continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("429")

now_ms = int(time.time()*1000)
start_ms = now_ms - 90*86400*1000

coins = ["xyz:XYZ100", "xyz:SP500", "xyz:NVDA", "xyz:TSLA", "xyz:AAPL", "xyz:GOLD", "xyz:SILVER", "xyz:SOXL", "xyz:SOXS", "xyz:SMSN", "xyz:KORU", "xyz:CL"]
print("=== HIP-3 (xyz) 90-DAY HOURLY FUNDING & WEEKEND BEHAVIOR (2026-09-25 to 2026-12-24) ===")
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
    time.sleep(0.1)
    crows = hl_post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start_ms,"endTime":now_ms}})
    time.sleep(0.1)
    if not crows:
        print(f"  {coin:14s}: NO CANDLES")
        continue
    df = pd.DataFrame(crows)
    df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    for col in ["o","h","l","c","v"]: df[col] = df[col].astype(float)
    df["ret_bps"] = (df["c"]/df["o"] - 1.0)*1e4
    df["abs_ret_bps"] = df["ret_bps"].abs()
    df["dow"] = df["ts"].dt.dayofweek
    df["hr"] = df["ts"].dt.hour
    df["is_wknd"] = ((df["dow"]==5) | ((df["dow"]==6) & (df["hr"]<22)) | ((df["dow"]==4) & (df["hr"]>=22)))
    wknd = df[df["is_wknd"]]
    wkdy = df[~df["is_wknd"]]
    if frows:
        fdf = pd.DataFrame(frows)
        fdf["ts"] = pd.to_datetime(fdf["time"], unit="ms", utc=True)
        fdf["apr"] = fdf["fundingRate"].astype(float)*24*365*100
        fdf["dow"] = fdf["ts"].dt.dayofweek
        fdf["hr"] = fdf["ts"].dt.hour
        fdf["is_wknd"] = ((fdf["dow"]==5) | ((fdf["dow"]==6) & (fdf["hr"]<22)) | ((fdf["dow"]==4) & (fdf["hr"]>=22)))
        f_all = f"{fdf['apr'].mean():6.1f}% (med {fdf['apr'].median():5.1f}%)"
        f_wk = f"{fdf[fdf['is_wknd']]['apr'].mean():6.1f}%"
        f_wd = f"{fdf[~fdf['is_wknd']]['apr'].mean():6.1f}%"
        f_p95 = f"{fdf['apr'].abs().quantile(0.95):5.1f}%"
        n_fh = len(fdf)
    else:
        f_all = f_wk = f_wd = f_p95 = "N/A"; n_fh = 0
    print(f"  {coin:12s} n={len(df):4d}h fh={n_fh:4d}h | vol_wknd/wkdy={wknd['v'].mean()/(wkdy['v'].mean()+1e-9):.2f}x | absRet wknd={wknd['abs_ret_bps'].median():4.1f}bps wkdy={wkdy['abs_ret_bps'].median():4.1f}bps | fund={f_all} wk={f_wk} wd={f_wd} |f|p95={f_p95}")
    df["week"] = df["ts"].dt.to_period("W-FRI")
    w_stats = []
    for wk, g in df.groupby("week"):
        g = g.sort_values("ts")
        fri = g[(g["dow"]==4) & (g["hr"]==21)]
        sun = g[(g["dow"]==6) & (g["hr"]==23)]
        mon_open = g[(g["dow"]==0) & (g["hr"]==15)]
        if len(fri) and len(sun) and len(mon_open):
            w_ret = (sun["c"].iloc[0]/fri["c"].iloc[0] - 1)*1e4
            re_ret = (mon_open["c"].iloc[0]/sun["c"].iloc[0] - 1)*1e4
            w_stats.append((w_ret, re_ret))
    if len(w_stats) >= 5:
        wa = np.array(w_stats)
        corr = np.corrcoef(wa[:,0], wa[:,1])[0,1] if wa[:,0].std()>0 and wa[:,1].std()>0 else 0
        fade_mean = np.mean(-np.sign(wa[:,0]) * wa[:,1])
        print(f"     weekend->Mon(15UTC) ({len(wa)} wks): mean|wknd|={np.mean(np.abs(wa[:,0])):.1f}bps | corr(wknd,Mon)={corr:+.2f} | naive fade={fade_mean:+.1f}bps/wk")
