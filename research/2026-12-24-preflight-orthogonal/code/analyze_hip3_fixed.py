#!/usr/bin/env python3
import time, datetime as dt
import requests, numpy as np, pandas as pd

S = requests.Session()
def hl_post(payload):
    for i in range(5):
        r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
        if r.status_code == 429:
            time.sleep(1.5*(i+1)); continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("429")

now_ms = int(time.time()*1000)
# HL candleSnapshot keeps up to ~5000 bars -> 5000h = ~208 days!
start_ms = now_ms - 205*86400*1000

coins = ["xyz:XYZ100", "xyz:SP500", "xyz:NVDA", "xyz:TSLA", "xyz:AAPL", "xyz:GOOGL", "xyz:META", "xyz:GOLD", "xyz:SILVER", "xyz:CL", "xyz:SOXL", "xyz:SOXS", "xyz:SMSN", "xyz:KORU"]
print("=== HIP-3 (xyz) STRICTLY CAUSAL WEEKEND -> REOPEN GAP TEST (~205 DAYS TO 2026-12-24) ===")
print(f"{'coin':12s} {'n_wk':>4s} {'mean|wk|':>8s} {'corr':>6s} {'fade_bps':>9s} {'t_stat':>7s} {'win%':>6s} {'mom_bps':>8s} {'fundAPR':>8s}")

all_trades = []
for coin in coins:
    crows = hl_post({"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start_ms,"endTime":now_ms}})
    time.sleep(0.12)
    if not crows or len(crows) < 300:
        print(f"{coin:12s} insufficient candles ({len(crows) if crows else 0})")
        continue
    df = pd.DataFrame(crows)
    df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    for col in ["o","h","l","c","v"]: df[col] = df[col].astype(float)
    df = df.set_index("ts").sort_index()
    # Find every Friday 21:00 UTC bar (US cash close ~20:00/21:00 UTC depending on DST)
    fris = df[(df.index.day_of_week == 4) & (df.index.hour == 21)]
    rows = []
    for fri_ts in fris.index:
        sun_ts = fri_ts + pd.Timedelta(hours=50)     # Sunday 23:00 UTC (futures reopen / late Sun)
        mon_open_ts = fri_ts + pd.Timedelta(hours=66) # Monday 15:00 UTC (30-90m after NYSE open)
        tue_close_ts = fri_ts + pd.Timedelta(hours=96) # Tuesday 21:00 UTC
        if sun_ts not in df.index or mon_open_ts not in df.index:
            continue
        p_fri = df.loc[fri_ts, "c"]
        p_sun = df.loc[sun_ts, "c"]
        p_mon = df.loc[mon_open_ts, "c"]
        wknd_ret = (p_sun / p_fri - 1.0) * 1e4
        reopen_ret = (p_mon / p_sun - 1.0) * 1e4
        rows.append((fri_ts, sun_ts, mon_open_ts, wknd_ret, reopen_ret))
    # Also fetch last 90d funding mean
    frows = hl_post({"type":"fundingHistory","coin":coin,"startTime":now_ms-90*86400*1000,"endTime":now_ms})
    f_apr = np.mean([float(x["fundingRate"]) for x in frows])*24*365*100 if frows else np.nan
    time.sleep(0.12)
    if len(rows) < 6:
        print(f"{coin:12s} too few weeks ({len(rows)})")
        continue
    r_df = pd.DataFrame(rows, columns=["fri","sun","mon","wknd","reopen"])
    # Sanity print for XYZ100 first 2 weeks
    if coin == "xyz:XYZ100":
        print("  [Sanity XYZ100 sample]", [(str(x.fri)[:16], str(x.sun)[:16], str(x.mon)[:16], round(x.wknd,1), round(x.reopen,1)) for x in r_df.tail(3).itertuples()])
    corr = r_df["wknd"].corr(r_df["reopen"])
    # Fade strategy: trade at sun_ts close opposite sign of wknd_ret, exit mon_open_ts close
    fade = -np.sign(r_df["wknd"]) * r_df["reopen"]
    mom = np.sign(r_df["wknd"]) * r_df["reopen"]
    se = fade.std(ddof=1) / np.sqrt(len(fade)) if len(fade) > 1 else np.nan
    tstat = fade.mean() / se if se and se > 0 else 0.0
    win = (fade > 0).mean() * 100
    print(f"{coin:12s} {len(r_df):4d} {r_df['wknd'].abs().mean():7.1f}b {corr:+6.2f} {fade.mean():+8.1f}b {tstat:+7.2f} {win:5.1f}% {mom.mean():+7.1f}b {f_apr:7.1f}%")
    for x in r_df.itertuples():
        all_trades.append({"coin": coin, "sun": x.sun, "wknd": x.wknd, "reopen": x.reopen, "fade": -np.sign(x.wknd)*x.reopen})

# Equal-weight pooled weekly portfolio across indices + major US stocks (avoids overfitting single coin)
tdf = pd.DataFrame(all_trades)
major = tdf[tdf["coin"].isin(["xyz:XYZ100","xyz:SP500","xyz:NVDA","xyz:TSLA","xyz:AAPL","xyz:GOOGL","xyz:META"])]
wk_port = major.groupby("sun")["fade"].mean()
print(f"\nPooled 7-major US eq/idx weekly fade (n={len(wk_port)} wks): mean={wk_port.mean():+.1f}bps/wk | sd={wk_port.std(ddof=1):.1f}bps | t={wk_port.mean()/(wk_port.std(ddof=1)/np.sqrt(len(wk_port))):+.2f}")
wk_big = major[major["wknd"].abs() > 50].groupby("sun")["fade"].mean()
if len(wk_big) > 3:
    print(f"Pooled |wknd|>50bps filter (n={len(wk_big)} wks): mean={wk_big.mean():+.1f}bps/wk | sd={wk_big.std(ddof=1):.1f}bps | t={wk_big.mean()/(wk_big.std(ddof=1)/np.sqrt(len(wk_big))):+.2f}")

# Also check Fri->Mon (entire weekend) fade? No, check Fri 21 -> Sun 22 UTC (pure weekend) AND Mon 14 -> Tue 14 UTC, AND funding extremes!
print("\n=== HIP-3 (xyz) EXTREME FUNDING PERSISTENCE (90d check on top active coins) ===")
for coin in ["xyz:KORU", "xyz:SMSN", "xyz:SOXS", "xyz:SOXL", "xyz:XYZ100", "xyz:NVDA", "xyz:USAR", "xyz:KIOXIA", "xyz:ZHIPU"]:
    try:
        frows = []
        cur = now_ms - 90*86400*1000
        while cur < now_ms:
            rr = hl_post({"type":"fundingHistory","coin":coin,"startTime":cur,"endTime":now_ms})
            if not rr: break
            frows.extend(rr)
            nxt = rr[-1]["time"] + 1
            if nxt <= cur or len(rr) < 500: break
            cur = nxt
        if frows:
            aprs = np.array([float(x["fundingRate"])*24*365*100 for x in frows])
            print(f"  {coin:12s}: n={len(aprs):4d}h ({len(aprs)/24:.0f}d) | mean={aprs.mean():+6.1f}% med={np.median(aprs):+5.1f}% | p5={np.percentile(aprs,5):+6.1f}% p95={np.percentile(aprs,95):+6.1f}% | %<-20%={(aprs<-20).mean()*100:4.1f}% %>+20%={(aprs>20).mean()*100:4.1f}%")
    except Exception as e:
        print(f"  {coin:12s}: err {e}")
    time.sleep(0.1)
