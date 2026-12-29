#!/usr/bin/env python3
"""Pre-flight kill check (29 Dec 2026): Polymarket equity 'hit price' ladders vs option-implied touch probability.
Run DURING US HOURS (off-hours Yahoo chains are stale/one-sided). Snapshot only (no backtest possible: no free historical IV). Uses the latest live slot rows of the v1 candidate log
(books recorded at decision time) and today's Yahoo option chains (last-close IVs). Read-only.
Touch prob, driftless GBM reflection: P = 2*N(-|ln(K/S)|/(sig*sqrt(T))). Cost to take a side = ask VWAP for $10 + fee."""
import json, math, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yfinance as yf
from scipy.stats import norm
REPO = Path("/workspace/polyclaude-live")
rows = [json.loads(l) for l in (REPO/"research/2026-12-16-quant/touch_strangle/log/candidates.jsonl").read_text().splitlines() if l.strip()]
df = pd.DataFrame([r for r in rows if r.get("mode")=="live"])
last = sys.argv[1] if len(sys.argv)>1 else df["slot"].max(); df = df[df["slot"]==last].drop_duplicates("market_id")
TK = {"meta":"META","palantir":"PLTR","nvidia":"NVDA","tesla":"TSLA","amazon":"AMZN","netflix":"NFLX","apple":"AAPL","google":"GOOGL","microsoft":"MSFT","spy":"SPY"}
df["tk"] = df["series"].map(lambda s: TK.get(s.split("-")[0]))
df = df[df["tk"].notna() & (df["coarse_touch"]==False)]
print("slot", last, "equity rows", len(df), "fee_rates", df["fee_rate"].value_counts().to_dict())
def vwap(levels, stake=10.0):
    lv = sorted([(float(p), float(q)) for p, q in levels]); rem=stake; sh=0; paid=0
    for p,q in lv:
        c=p*q
        if c>=rem: sh+=rem/p; paid+=rem; rem=0; break
        sh+=q; paid+=c; rem-=c
    return (paid/sh) if rem<1e-6 and sh>0 else float("nan")
chains = {}; SCL = {}; SKIP = {}
out = []
T0 = pd.Timestamp(last)
for _, r in df.iterrows():
    tk=r["tk"]; end=pd.Timestamp(r["end"]); K=float(r["K"]); S=float(r["spot"])
    t = yf.Ticker(tk)
    if tk not in chains:
        chains[tk] = (t, list(t.options)); time.sleep(0.3)
    t, exps = chains[tk]
    exp = next((e for e in exps if pd.Timestamp(e).date() >= (end - pd.Timedelta(hours=12)).date()), None)
    if exp is None: SKIP['no_expiry']=SKIP.get('no_expiry',0)+1; continue
    key=(tk,exp)
    if key not in chains:
        oc=t.option_chain(exp); chains[key]=pd.concat([oc.calls.assign(kind="c"), oc.puts.assign(kind="p")]); time.sleep(0.3)
    ch=chains[key]
    # OTM side at strike K: call if K>S else put; nearest strike; require a quote
    side = ch[(ch["kind"]==("c" if K>S else "p")) & (ch["bid"]>0) & (ch["ask"]>ch["bid"])]
    if side.empty: SKIP['no_two_sided_quote']=SKIP.get('no_two_sided_quote',0)+1; continue
    if tk not in SCL: SCL[tk]=float(t.history(period="5d")["Close"].iloc[-1])
    Sc=SCL[tk]; tex=max((pd.Timestamp(exp+" 21:00Z")-pd.Timestamp.now(tz="UTC")).total_seconds()/(365.25*86400), 1e-4)
    ivs=[]
    for _,o in side.iloc[(side["strike"]-K).abs().argsort()[:2]].iterrows():
        mid=(o["bid"]+o["ask"])/2; k=float(o["strike"]); call=o["kind"]=="c"
        def bs(v):
            d1=(math.log(Sc/k)+.5*v*v*tex)/(v*math.sqrt(tex)); d2=d1-v*math.sqrt(tex)
            return Sc*norm.cdf(d1)-k*norm.cdf(d2) if call else k*norm.cdf(-d2)-Sc*norm.cdf(-d1)
        lo,hi=0.01,5.0
        if not (bs(lo)<mid<bs(hi)): continue
        for _ in range(60):
            m=(lo+hi)/2
            if bs(m)<mid: lo=m
            else: hi=m
        ivs.append(m)
    if not ivs: SKIP['iv_inversion_failed']=SKIP.get('iv_inversion_failed',0)+1; continue
    iv=float(np.mean(ivs))
    tau = max((end - T0).total_seconds()/ (365.25*86400), 1e-6)
    ptouch = min(1.0, 2*norm.cdf(-abs(math.log(K/S))/(iv*math.sqrt(tau))))
    fee=float(r.get("fee_rate") or 0)
    ya = vwap(((r.get("book_yes") or {}).get("asks")) or []); na = vwap(((r.get("book_no") or {}).get("asks")) or [])
    cy = ya + fee*ya*(1-ya) if ya==ya else float("nan"); cn = na + fee*na*(1-na) if na==na else float("nan")
    out.append(dict(tk=tk, K=K, S=round(S,2), tau_d=round(tau*365.25,1), exp=exp, iv=round(iv,3), p_mid=r["p"], p_iv=round(ptouch,3),
                    edge_yes=round(ptouch-cy,3) if cy==cy else None, edge_no=round((1-ptouch)-cn,3) if cn==cn else None,
                    spread=round((r.get("yes_ask") or np.nan)-(r.get("yes_bid") or np.nan),3)))
print("skipped:", SKIP)
if not out: sys.exit("no usable rows (run during US hours 15:30-22:00 CET; off-hours Yahoo chains are not two-sided)")
o=pd.DataFrame(out)
pd.set_option("display.width",200)
print(o.sort_values("tk").to_string(index=False))
e=o[["edge_yes","edge_no"]].max(axis=1)
print("n=%d  mean|p_mid-p_iv|=%.3f  median spread=%.3f  best-side edge: median %+.3f, p90 %+.3f, n>=+0.05: %d, n>=+0.10: %d" % (
  len(o), (o.p_mid-o.p_iv).abs().mean(), o.spread.median(), e.median(), e.quantile(.9), (e>=.05).sum(), (e>=.10).sum()))
print("mean (p_mid - p_iv) = %+.3f" % (o.p_mid-o.p_iv).mean())
o.to_csv(Path(__file__).parent/"equity_iv_snapshot.csv", index=False)
