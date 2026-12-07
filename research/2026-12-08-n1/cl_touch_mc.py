# MC for xyz:CL touch-by-2027-01-01 00:00Z markets, with the Dec 7-11 F7->G7 oracle roll and weekend/holiday vol.
import numpy as np,datetime as dt,sys
F7=81.26; G7=80.32   # implied from HL mark 81.07 at 23:50 CET 7 Dec (80/20 weight, spread 0.94)
now=dt.datetime(2026,12,7,23,0)  # UTC
end=dt.datetime(2027,1,1,0,0)
steps=int((end-now).total_seconds()/300)  # 5-min steps
ts=[now+dt.timedelta(minutes=5*i) for i in range(steps+1)]
def w(t):  # F7 weight; changes at 23:00Z (6pm ET) daily
    rolls=[(dt.datetime(2026,12,7,23),0.8),(dt.datetime(2026,12,8,23),0.6),(dt.datetime(2026,12,9,23),0.4),(dt.datetime(2026,12,10,23),0.2),(dt.datetime(2026,12,11,23),0.0)]
    x=1.0
    for r,v in rolls:
        if t>=r: x=v
    return x
def open_(t):
    # CME Globex: Sun 23:00Z - Fri 22:00Z, daily pause 22-23Z; closed 25 Dec, 1 Jan
    if t.date() in (dt.date(2026,12,25),): return False
    wd=t.weekday(); h=t.hour
    if wd==5: return False
    if wd==6 and h<23: return False
    if wd==4 and h>=22: return False
    if h==22: return False
    return True
op=np.array([open_(t) for t in ts[:-1]])
wt=np.array([w(t) for t in ts])
def run(sig,offvol=0.10,n=20000,seed=1):
    rng=np.random.default_rng(seed)
    n_open=op.sum()
    # trading-time variance: sig^2 per 252 days of ~23h
    dt_open=1/(252*23*12); dt_off=1/(365*24*12)
    v=np.where(op,sig**2*dt_open,offvol**2*dt_off)
    z=rng.standard_normal((n,len(v)))
    lg=np.cumsum(np.sqrt(v)*z-0.5*v,axis=1)
    G=G7*np.exp(np.hstack([np.zeros((n,1)),lg]))
    mark=G+wt*(F7-G7)
    return mark
Ks=[75,77.5,80,82.5,85,87.5,90]
for sig in [0.29,0.35,0.41]:
    m=run(sig)
    mx=m.max(1); mn=m.min(1)
    s=" ".join(f"{K}:{((mx>=K) if K>m[0,0] else (mn<=K)).mean():.3f}" for K in Ks)
    print(f"sig={sig} start={m[0,0]:.2f} {s}")
