"""Shared helpers for round 2 (touch strangle). Complete-universe print-based decision table (data/legs.pkl, built by
../build_legs.py from every closed ladder event, no volume filter). Decision at slot T uses only the last print < T.
Fill proxy: NO at (1 - p_print) + slip, fee = rate*v*(1-v) (2026 formula).  Outcomes only enter the `yes` column."""
import numpy as np, pandas as pd, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data")
def shaded(p):  # spec v1 shaded fair (p in [.5,.7) is the only band used by the spec; others are for the band variants)
    return 0.5 * p + 0.5 * np.where(p < 0.6, 0.70, np.where(p < 0.7, 0.77, np.where(p < 0.8, 0.845, 0.925))) * p
def load(kind="crypto", slip=0.01):
    L = pd.read_pickle(f"{D}/legs.pkl")
    L = L[(L.K > 0) & ~L.event.str.contains("may-1-june-7") & (L.kind == kind)].copy()
    vol = {}
    for e in json.load(open(f"{D}/ladder_events.json")):
        for m in e["markets"]: vol[m["id"]] = m.get("volumeNum") or 0.0
    L["vol"] = L.mid.map(vol)
    L["wk"] = pd.to_datetime(L.end, unit="s").dt.strftime("%G-W%V")
    L["half"] = np.where(L.end < pd.Timestamp("2026-06-01", tz="UTC").timestamp(), "H1(<2026-06)", "H2(>=2026-06)")
    return price(L, slip)
def price(L, slip=0.01, fee_rate=None):
    L = L.copy()
    L["v"] = np.minimum(0.999, (1 - L.p) + slip)
    fr = L.fee_rate if fee_rate is None else fee_rate
    L["cost"] = L.v + fr * L.v * (1 - L.v)
    L["pay"] = 1 - L.yes
    L["edge"] = (1 - shaded(L.p)) - L.cost
    return L
def make_pairs(df, lo=0.5, hi=0.7, gate=0.05, pick="edge", when="first", max_age=None):
    """Spec-v1 pair rule: at the first slot (3h UTC grid) where an up and a down leg of one event are both eligible
    (p in [lo,hi), edge >= gate), take best-edge (or closest-to-0.60) leg each side. Returns one row per pair."""
    E = df[(df.p >= lo) & (df.p < hi) & (df.edge >= gate)]
    if max_age is not None: E = E[E.age_s <= max_age]
    out = []
    for ev, g in E.groupby("event", sort=False):
        for s in np.sort(g["T"].unique()):
            h = g[g["T"] == s]; tau = h.tau_h.iloc[0]
            if when == "early" and tau < 96: continue
            if when == "late" and tau >= 96: continue
            u = h[~h.down]; d = h[h.down]
            if len(u) and len(d):
                if pick == "edge": a, b = u.loc[u.edge.idxmax()], d.loc[d.edge.idxmax()]
                elif pick == "mid": a, b = u.loc[(u.p - 0.6).abs().idxmin()], d.loc[(d.p - 0.6).abs().idxmin()]
                elif pick == "lowp": a, b = u.loc[u.p.idxmin()], d.loc[d.p.idxmin()]      # farthest strikes in the band
                elif pick == "highp": a, b = u.loc[u.p.idxmax()], d.loc[d.p.idxmax()]    # nearest strikes in the band
                else: raise ValueError(pick)
                out.append(dict(event=ev, wk=a.wk, coin=a.coin, period=a.period, half=a.half, T=s, tau_h=tau, end=a.end,
                                ret=0.5 * (a.pay / a.cost + b.pay / b.cost) - 1, yu=a.yes, yd=b.yes, pu=a.p, pd_=b.p,
                                cu=a.cost, cd=b.cost, xu=a.x, xd=b.x, spot=a.spot, rv7=a.rv7, Ku=a.K, Kd=b.K,
                                vol_min=min(a.vol, b.vol) if "vol" in a else np.nan, age_u=a.age_s, age_d=b.age_s,
                                mu=a.mid, md=b.mid))
                break
    return pd.DataFrame(out)
def week_ret(P, col="ret"):
    return P.groupby("wk")[col].mean()
def boot_ci(v, n=10000, seed=0, q=(0.05, 0.95)):
    v = np.asarray(v, float)
    if len(v) < 2: return (np.nan, np.nan)
    r = np.random.default_rng(seed); b = v[r.integers(0, len(v), (n, len(v)))].mean(1)
    return tuple(np.quantile(b, q))
def desc(P, label="", col="ret"):
    if len(P) == 0: return f"{label}: none"
    w = week_ret(P, col).values; lo, hi = boot_ci(w)
    return (f"{label}: pairs {len(P)} clusters {len(w)} mean {w.mean():+.3f} CI90 [{lo:+.3f},{hi:+.3f}] worst {w.min():+.3f} "
            f"n(-100%) {(w <= -0.999).sum()} touch/leg {(P.yu.mean()+P.yd.mean())/2:.3f} vs p {(P.pu.mean()+P.pd_.mean())/2:.3f} both {np.mean((P.yu+P.yd)==2):.3f}")
