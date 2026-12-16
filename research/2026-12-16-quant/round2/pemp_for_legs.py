"""Path-model (empirical, Binance 1m before T) touch probability P_emp for the spec-v1 pair legs and for all first-slot in-band legs.
Same model as ../empirical_fair.py (sha d40e74c3a839... function pemp), re-implemented here only so it can be applied to arbitrary
slots without running that script's analysis; the table is built from windows with s + H <= T only (no look-ahead)."""
import sys, time; sys.path.insert(0, "round2")
from r2lib import *
Dd = D; COIN = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}; HD = np.arange(1, 32); TAB = {}
t0 = time.time()
for name, s in COIN.items():
    z = np.load(f"{Dd}/kllong_{s}.npz"); t = z["t"]; lc = np.log(z["c"])
    r2 = np.zeros(len(t)); r2[1:] = np.diff(lc) ** 2; r2[1:][np.diff(t) > 300] = 0
    cs = np.concatenate([[0], np.cumsum(r2)]); h0 = (t[0] // 3600 + 1) * 3600; grid = np.arange(h0, t[-1] - 3600, 3600)
    hi_idx = np.searchsorted(t, grid)
    hh = np.maximum.reduceat(z["h"], hi_idx); ll = np.minimum.reduceat(z["l"], hi_idx); cl = z["c"][np.maximum(hi_idx - 1, 0)]
    lhh, lll, lcl = np.log(hh), np.log(ll), np.log(cl); starts = np.arange(7 * 24, len(grid) - 24, 3)
    var = np.array([(cs[hi_idx[i]] - cs[max(0, hi_idx[i] - 10080)]) / 10080 for i in starts]); Hmax = 31 * 24
    U = np.full((len(starts), len(HD)), np.nan); V = U.copy()
    for k, i in enumerate(starts):
        sh = lhh[i:i + Hmax] - lcl[i]; sl = lcl[i] - lll[i:i + Hmax]; cmx = np.maximum.accumulate(sh); cmn = np.maximum.accumulate(sl); n = len(sh)
        for j, d in enumerate(HD):
            H = d * 24
            if H <= n:
                sd = np.sqrt(var[k] * H * 60)
                if sd > 0: U[k, j] = cmx[H - 1] / sd; V[k, j] = cmn[H - 1] / sd
    TAB[name] = dict(st=grid[starts], U=U, V=V); print(name, round(time.time() - t0), "s", flush=True)
def pemp(coin, down, tau_h, x, T):
    tb = TAB[coin]; d = int(min(31, max(1, round(tau_h / 24)))); ok = tb["st"] + d * 86400 <= T
    col = (tb["V"] if down else tb["U"])[ok, d - 1]; col = col[~np.isnan(col)]
    return (col >= x * np.sqrt(tau_h / (d * 24))).mean() if len(col) > 200 else np.nan
L = load(); band = L[(L.p >= 0.4) & (L.p < 0.9) & np.isfinite(L.x) & (L.x > 0)].copy()
# legs needed: first slot per market in band (for calibration) + every spec pair leg
need = band.sort_values("T").groupby("mid").first().reset_index()
P = make_pairs(L); key = set(zip(P.mu, P["T"])) | set(zip(P.md, P["T"]))
extra = band[[(m, t) in key for m, t in zip(band.mid, band["T"])]]
X = pd.concat([need, extra]).drop_duplicates(["mid", "T"]).copy()
X["pemp"] = [pemp(r.coin, r.down, r.tau_h, r.x, r["T"]) for _, r in X.iterrows()]
X.to_pickle(Dd + "/r2_pemp_legs.pkl"); print("rows", len(X), "pemp nan", X.pemp.isna().sum())
