"""Walk-forward copy-trading backtest: pick wallets on formation window A, follow them on B.

Strictly out-of-sample: selection uses only orders placed before T0 on markets that had
resolved before T0 (outcome stats) plus CLV of orders placed before T0-1d.  The test uses
orders placed in [T0, T1) on markets that resolved before T1.
"""
from __future__ import annotations
import os, sys, json
from datetime import datetime, timezone
import numpy as np, pandas as pd
from core import DATA, per_share_pnl
from stats import cluster_t, eb_shrink, bh, one_sided_p, cluster_bootstrap_mean

LAT = [5, 30, 120, 600]
STAKE = 5.0
BANKROLL = 77.0   # current Polymarket sleeve; capital-constrained $/month uses this
DAY = 86400


def ts(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


FOLDS = [('2026-08-01', '2026-10-15', '2026-11-15'), ('2026-08-01', '2026-11-15', '2026-12-15')]


def load(name='orders.parquet'):
    o = pd.read_parquet(os.path.join(DATA, name))
    from core import load_markets
    mk = load_markets()
    end = mk['end'].fillna(mk['closed']).to_numpy()
    o['end'] = np.minimum(end[o['mi'].to_numpy()], 4e9).astype(np.int64)
    return o


def period(o, a, t0, formation):
    """Orders placed in [a, t0) on markets whose SCHEDULED end is before t0.
    Selecting on scheduled end (not actual close) avoids the early-resolution bias: a
    'by date X' market closes early only when the event happens, so filtering on close
    time would keep the YES-wins and drop the still-open NOs.  For formation the outcome
    must also be public before t0 (closed < t0)."""
    m = (o['ts'] >= a) & (o['ts'] < t0) & (o['end'] < t0)
    if formation:
        m &= o['closed'] < t0
    return o[m]


# ---------------------------------------------------------------- formation stats
def wallet_table(o: pd.DataFrame, min_units=5) -> pd.DataFrame:
    """Per-wallet skill on formation orders.  Unit = (wallet, market), cost-weighted within unit;
    standard errors clustered by event (correlated markets of one event are one cluster)."""
    o = o.assign(we=o['edge'] * o['cost'], wc=o['clv_3600'].fillna(0) * o['cost'],
                 wcn=np.where(o['clv_3600'].notna(), o['cost'], 0.0),
                 pnl=o['edge'] * o['shares'], pos=(o['d'] > 0).astype(np.int8), neg=(o['d'] < 0).astype(np.int8))
    u = o.groupby(['wallet', 'mi'], observed=True).agg(we=('we', 'sum'), wc=('wc', 'sum'), wcn=('wcn', 'sum'),
                                                       cost=('cost', 'sum'), pnl=('pnl', 'sum'), n=('ts', 'size'),
                                                       pos=('pos', 'max'), neg=('neg', 'max'), event=('event', 'first'),
                                                       cat=('cat', 'first')).reset_index()
    u = u[u['cost'] > 0]
    u['e'] = u['we'] / u['cost']
    u['c'] = np.where(u['wcn'] > 0, u['wc'] / u['wcn'].where(u['wcn'] > 0, 1), np.nan)
    cnt = u.groupby('wallet', observed=True)['mi'].size()
    keep = cnt[cnt >= min_units].index
    u = u[u['wallet'].isin(keep)]
    # cluster-robust mean/se per wallet, vectorised: residual sums per (wallet, event)
    rows = []
    for col in ('e', 'c'):
        x = u[['wallet', 'event', col]].dropna()
        g = x.groupby('wallet', observed=True)[col]
        m = g.mean(); n = g.size()
        x = x.join(m.rename('m'), on='wallet')
        x['r'] = x[col] - x['m']
        s = x.groupby(['wallet', 'event'], observed=True)['r'].sum() ** 2
        G = s.groupby(level=0, observed=True).size()
        se = np.sqrt(s.groupby(level=0, observed=True).sum()) / n * np.sqrt(G / np.maximum(G - 1, 1))
        rows.append(pd.DataFrame({f'{col}_mean': m, f'{col}_se': se, f'{col}_n': n, f'{col}_G': G}))
    W = rows[0].join(rows[1], how='left')
    agg = u.groupby('wallet', observed=True).agg(units=('mi', 'size'), cost=('cost', 'sum'), pnl=('pnl', 'sum'),
                                                 orders=('n', 'sum'), both=('pos', 'mean'), negs=('neg', 'mean'),
                                                 bothside=('pos', lambda s: 0.0))
    bs = (u['pos'] & u['neg']).groupby(u['wallet'], observed=True).mean()
    agg['bothside'] = bs
    W = W.join(agg)
    W['e_t'] = W['e_mean'] / W['e_se']; W['c_t'] = W['c_mean'] / W['c_se']
    W.loc[W['e_G'] < 3, 'e_t'] = np.nan
    W['e_post'], W['e_psd'], tau, mu0 = eb_shrink(W['e_mean'].to_numpy(), W['e_se'].fillna(np.inf).replace(0, np.inf).to_numpy())
    W.attrs['tau_e'] = tau; W.attrs['mu0_e'] = mu0
    ok = W['c_se'].notna() & (W['c_se'] > 0)
    W['c_post'] = np.nan
    if ok.sum() > 10:
        cp, _, tauc, mu0c = eb_shrink(W.loc[ok, 'c_mean'].to_numpy(), W.loc[ok, 'c_se'].to_numpy())
        W.loc[ok, 'c_post'] = cp; W.attrs['tau_c'] = tauc
    return W


def select(W: pd.DataFrame, k=50) -> dict:
    """Named wallet sets chosen from formation stats only."""
    S = {}
    Wq = W[(W['units'] >= 15) & (W['bothside'] < 0.5)]
    S['res_bh10'] = set(Wq.index[bh(one_sided_p(Wq['e_t'].to_numpy()), 0.10)])
    Wc = W[(W['c_n'] >= 15) & (W['bothside'] < 0.5)]
    S['clv_bh10'] = set(Wc.index[bh(one_sided_p(Wc['c_t'].to_numpy()), 0.10)])
    S['eb_top'] = set(W[W['units'] >= 10].sort_values('e_post', ascending=False).index[:k])
    S['clv_eb_top'] = set(W[W['c_n'] >= 10].sort_values('c_post', ascending=False).index[:k])
    S['both_t2'] = set(W[(W['units'] >= 15) & (W['e_t'] > 2) & (W['c_t'] > 2) & (W['bothside'] < 0.5)].index)
    S['naive_pnl_top'] = set(W.sort_values('pnl', ascending=False).index[:k])          # leaderboard-style
    S['fade_eb_bottom'] = set(W[W['units'] >= 15].sort_values('e_post').index[:k])
    S['all'] = set(W.index)
    return S


# ---------------------------------------------------------------- test-period evaluation
def signals(o: pd.DataFrame, wallets: set) -> pd.DataFrame:
    """First buy order per (wallet, market, direction): one copy bet each."""
    s = o[o['buy'] & o['wallet'].isin(wallets)]
    return s.drop_duplicates(['wallet', 'mi', 'd'], keep='first')


def evaluate(sig: pd.DataFrame, L: int | None, t0: int, t1: int, fade=False, cmin=0.03, cmax=0.97, bench=None) -> dict:
    """Per-$ returns of a $STAKE copy bet held to resolution, entering at the first same-direction
    print >= t+L (L=None: at the leader's own price).  fade=True takes the opposite side, entering
    at the first opposite-direction print (≈ the other side's ask)."""
    if len(sig) == 0: return dict(n=0)
    d = sig['d'].to_numpy() * (-1 if fade else 1)
    if L is None:
        p = sig['p0'].to_numpy(np.float64)
    elif not fade:
        p = sig[f'fp_{L}'].to_numpy(np.float64)
    else:
        p = sig[f'ofp_{L}'].to_numpy(np.float64) if f'ofp_{L}' in sig else np.full(len(sig), np.nan)
    pnl_ps, c = per_share_pnl(d, p, sig['y0'].to_numpy(), sig['fee_rate'].to_numpy())
    ok = np.isfinite(p) & (c >= cmin) & (c <= cmax)
    r = (pnl_ps / c)[ok]
    if ok.sum() < 3: return dict(n=int(ok.sum()), n_sig=len(sig))
    ev = sig['event'].astype(str).to_numpy()[ok]
    m, se, t = cluster_t(r, ev)
    lo, hi = cluster_bootstrap_mean(r, ev, B=500)
    days = (sig['ts'].to_numpy()[ok] - t0) // DAY
    nd = max(int((t1 - t0) // DAY), 1)
    daily = np.bincount(np.clip(days, 0, nd - 1), weights=r * STAKE, minlength=nd)
    sharpe = daily.mean() / daily.std() * np.sqrt(365) if daily.std() > 0 else np.nan
    hold = (np.minimum(sig['closed'].to_numpy()[ok], sig['end'].to_numpy()[ok] if 'end' in sig else 4e9) - sig['ts'].to_numpy()[ok]) / DAY
    hold = np.maximum(hold, 1 / 24)
    months = (t1 - t0) / (30 * DAY)
    # capital-constrained: the bankroll can turn over 30/mean_hold times a month at most
    turnover_cap = BANKROLL * 30 / max(float(np.mean(hold)), 1 / 24)
    usd_cap = float(m) * min(ok.sum() * STAKE / months, turnover_cap)
    ps = pnl_ps[ok]
    mps, seps, tps = cluster_t(ps, ev)
    cb = np.clip((c[ok] * 20).astype(int), 0, 19)
    if bench is not None:   # excess per-share edge over the copy-everyone baseline at the same price bucket
        xs = ps - bench[cb]; mx, _, tx = cluster_t(xs, ev)
    else:
        mx = tx = np.nan
    return dict(n_sig=len(sig), n=int(ok.sum()), fill=float(ok.mean()), mean_r=float(m), se=float(se), t=float(t),
                ps=float(mps), ps_t=float(tps), xs=float(mx), xs_t=float(tx),
                bucket_ps=np.bincount(cb, weights=ps, minlength=20) / np.maximum(np.bincount(cb, minlength=20), 1), med_r=float(np.median(r)), n_ev=int(len(set(ev))),
                ci=(float(lo), float(hi)), hit=float((r > 0).mean()), avg_c=float(c[ok].mean()),
                usd_month=float(r.sum() * STAKE / months), sig_month=float(ok.sum() / months),
                sharpe=float(sharpe), hold_med_d=float(np.median(hold)),
                usd_month_cap=usd_cap, hold_mean_d=float(np.mean(hold)),
                capital=float(np.mean(hold) * ok.sum() / ((t1 - t0) / DAY) * STAKE))


def run_fold(o, fs, f0, f1, verbose=True):
    a, t0, t1 = ts(fs), ts(f0), ts(f1)
    A = period(o, a, t0, True)
    # CLV is observable for unresolved markets too, but only once h has elapsed
    W = wallet_table(A)
    S = select(W)
    B = period(o, t0, t1, False)
    out = {'fold': (fs, f0, f1), 'n_wallets_scored': len(W), 'tau_e': W.attrs.get('tau_e'), 'tau_c': W.attrs.get('tau_c'),
           'mu0_e': W.attrs.get('mu0_e'), 'sets': {}}
    allsig = signals(B, set(B['wallet'].unique()))
    bench = {k: evaluate(allsig, L, t0, t1).get('bucket_ps') for k, L in [('own', None)] + [(f'L{L}', L) for L in LAT]}
    out['bench'] = bench
    for name, ws in S.items():
        sig = signals(B, ws)
        res = {'n_wallets': len(ws), 'active_in_B': int(sig['wallet'].nunique()) if len(sig) else 0}
        fade = name.startswith('fade')
        res['own'] = evaluate(sig, None, t0, t1, fade=fade, bench=bench['own'])
        for L in LAT:
            res[f'L{L}'] = evaluate(sig, L, t0, t1, fade=fade, bench=bench[f'L{L}'])
        out['sets'][name] = res
    return out, W, S


def fmt(res):
    if not res or res.get('n', 0) < 3: return f"n={res.get('n', 0)}"
    return (f"n={res['n']:5d} ev={res['n_ev']:4d} fill={res['fill']:.2f} c/sh={res['ps']*100:+5.2f} (t={res['ps_t']:+.2f}) xs={res.get('xs', float('nan'))*100:+5.2f} (t={res.get('xs_t', float('nan')):+.2f}) r={res['mean_r']*100:+6.2f}% (t={res['t']:+.2f}, CI {res['ci'][0]*100:+.1f}..{res['ci'][1]*100:+.1f}) "
            f"hit={res['hit']:.2f} c={res['avg_c']:.2f} sig/mo={res['sig_month']:.0f} hold={res['hold_mean_d']:.1f}d $/mo@$77={res['usd_month_cap']:+6.1f} SR={res['sharpe']:+.2f}")


if __name__ == '__main__':
    o = load(sys.argv[1] if len(sys.argv) > 1 else 'orders.parquet')
    allres = []
    for fold in FOLDS:
        out, W, S = run_fold(o, *fold)
        W.to_parquet(os.path.join(DATA, f'wallets_{fold[1]}.parquet'))
        allres.append(out)
        print('\n### fold', fold, 'wallets scored', out['n_wallets_scored'], 'tau_e', out['tau_e'], 'mu0_e', out['mu0_e'], 'tau_c', out['tau_c'])
        for name, res in out['sets'].items():
            print(f"-- {name}: wallets={res['n_wallets']} active={res['active_in_B']}")
            for k in ['own'] + [f'L{L}' for L in LAT]:
                print(f"   {k:5s} {fmt(res[k])}")
    json.dump(allres, open(os.path.join(DATA, 'backtest_results.json'), 'w'), default=str, indent=1)
