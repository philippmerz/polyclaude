"""Core data model for the copy-trade study.

Everything is expressed in YES-space: outcome index 0 is "YES".  A taker fill that
buys outcome 1 at q is the same exposure as selling outcome 0 at 1-q.  So each fill
becomes (ts, wallet, d, p0, shares) with d=+1 long outcome-0, d=-1 short outcome-0.
The resolved payoff of outcome 0 is Y0 = 1 - win (win = index of winning outcome).
"""
from __future__ import annotations
import glob, json, os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')

FEE_RATE = {   # docs.polymarket.com/trading/fees: fee = C * rate * p * (1-p), takers only
    'sports_fees_v3': .05, 'sports_fees_v2': .05, 'sports_fees_nfl_cfb_oct26': .05,
    'crypto_btc_5m_15m_fees': .05, 'crypto_fees_v2': .01, 'politics_fees': .01,
    'politics_elections_fees': .05, 'tech_fees': .05, 'finance_prices_fees': .05,
    'economics_fees': .01, 'culture_fees': .01, 'weather_fees': .01, 'mentions_fees': .01,
    'general_fees': .05, 'zero_fees': 0.0,
}
SHIFT = np.int64(1) << 33   # key = market_idx * SHIFT + ts  (ts < 2^33)


def fee_rate(m: dict) -> float:
    if not m.get('fees'):
        return 0.0
    return FEE_RATE.get(m.get('fee_type'), 0.05)


def taker_fee_per_share(rate, p):
    """Fee per share bought at price p (USDC)."""
    return rate * p * (1 - p)


def to_yes_space(oi, buy, price):
    """Vectorised: returns (d, p0) for fills given outcome index, buy flag, price."""
    oi = np.asarray(oi); buy = np.asarray(buy, bool); price = np.asarray(price, float)
    d = np.where(buy, 1, -1) * np.where(oi == 0, 1, -1)
    p0 = np.where(oi == 0, price, 1.0 - price)
    return d.astype(np.int8), p0


def load_markets():
    M = json.load(open(os.path.join(DATA, 'markets.json')))
    mk = pd.DataFrame(M)
    mk['fee_rate'] = [fee_rate(m) for m in M]
    mk['y0'] = 1 - mk['win']
    return mk


def load_fills(markets: pd.DataFrame, parts=None, chunk=None) -> pd.DataFrame:
    """Load tape parts memory-efficiently: cid -> market index, tx -> 64-bit hash, wallet categorical."""
    import pyarrow as pa, pyarrow.parquet as pq
    files = sorted(glob.glob(os.path.join(DATA, 'tapes', 'part-*.parquet')))
    if parts: files = files[:parts]
    mi_of = {c: i for i, c in enumerate(markets['cid'])}
    tabs = []
    for f in files:
        t = pq.read_table(f)
        cid = t.column('cid').combine_chunks()
        if not pa.types.is_dictionary(cid.type): cid = cid.dictionary_encode()
        lut = np.array([mi_of.get(c, -1) for c in cid.dictionary.to_pylist()], np.int32)
        mi = lut[cid.indices.to_numpy(zero_copy_only=False)]
        if chunk is not None:            # (k, n): keep markets with mi % n == k
            keep = (mi >= 0) & (mi % chunk[1] == chunk[0])
            t = t.filter(pa.array(keep)); mi = mi[keep]
        txh = pd.util.hash_array(t.column('tx').to_numpy(zero_copy_only=False)).view(np.int64)
        w = t.column('wallet').combine_chunks()
        if not pa.types.is_dictionary(w.type): w = w.dictionary_encode()
        tabs.append(pa.table({'mi': mi, 'ts': t.column('ts'), 'wallet': w, 'buy': t.column('buy'), 'oi': t.column('oi'),
                              'price': t.column('price'), 'size': t.column('size'), 'tx': txh}))
    tab = pa.concat_tables(tabs).unify_dictionaries().combine_chunks()
    del tabs
    df = tab.to_pandas()
    del tab
    df = df[(df['mi'] >= 0) & df['oi'].isin([0, 1])]
    d, p0 = to_yes_space(df['oi'].to_numpy(), df['buy'].to_numpy(), df['price'].to_numpy())
    df['d'] = d; df['p0'] = p0.astype(np.float32)
    df = df[(df['p0'] > 0) & (df['p0'] < 1)]
    df = df.drop(columns=['oi', 'price']).sort_values(['mi', 'ts'], kind='stable').reset_index(drop=True)
    return df


def make_orders(fills: pd.DataFrame) -> pd.DataFrame:
    """Collapse fills of one taker transaction into one order (net direction, VWAP).
    The v2 taker feed is already one row per (wallet, tx) in practice; only duplicates are grouped."""
    key = ['mi', 'wallet', 'tx']
    dup = fills.duplicated(key, keep=False).to_numpy()
    single = fills[~dup].copy()
    single['shares'] = single['size'].astype(np.float64); single['gross'] = single['shares']; single['nfill'] = 1
    parts = [single.drop(columns=['size'])]
    if dup.any():
        f = fills[dup]
        f = f.assign(sd=f['d'].astype(np.float64) * f['size'], sp=f['size'] * f['p0'])
        g = f.groupby(key, observed=True, sort=False).agg(
            ts=('ts', 'min'), buy=('buy', 'max'), net=('sd', 'sum'), gross=('size', 'sum'), sp=('sp', 'sum'),
            nfill=('ts', 'size')).reset_index()
        g = g[g['net'].abs() > 1e-9]
        g['d'] = np.sign(g['net']).astype(np.int8)
        g['shares'] = g['net'].abs()
        g['p0'] = (g['sp'] / g['gross']).astype(np.float32)
        parts.append(g.drop(columns=['net', 'sp']))
    o = pd.concat(parts, ignore_index=True)
    o['cost'] = np.where(o['d'] > 0, o['p0'], 1 - o['p0']) * o['shares']
    return o.sort_values(['mi', 'ts'], kind='stable').reset_index(drop=True)


class Tape:
    """Vectorised point-in-time lookups over all fills (sorted by market, ts)."""

    def __init__(self, fills: pd.DataFrame):
        mi = fills['mi'].to_numpy(np.int64); ts = fills['ts'].to_numpy(np.int64)
        d = fills['d'].to_numpy(); p0 = fills['p0'].to_numpy(np.float64)
        notional = (fills['size'] * np.where(d > 0, fills['p0'], 1 - fills['p0'])).to_numpy(np.float64)
        self.side = {}
        for s in (1, -1):
            k = d == s
            self.side[s] = dict(key=mi[k] * SHIFT + ts[k], mi=mi[k], ts=ts[k], p0=p0[k], usd=notional[k],
                                cum=np.concatenate([[0.0], np.cumsum(notional[k])]))

    def last(self, s, mi, t, max_age=6 * 3600):
        A = self.side[s]; q = np.asarray(mi, np.int64) * SHIFT + np.asarray(t, np.int64)
        i = np.searchsorted(A['key'], q, 'right') - 1
        ok = (i >= 0)
        ic = np.clip(i, 0, None)
        ok &= (A['mi'][ic] == mi) & (np.asarray(t) - A['ts'][ic] <= max_age)
        return np.where(ok, A['p0'][ic], np.nan)

    def mid(self, mi, t, max_age=6 * 3600):
        """Mid proxy: average of last aggressor-buy (≈ask) and aggressor-sell (≈bid) prints."""
        a = self.last(1, mi, t, max_age); b = self.last(-1, mi, t, max_age)
        m = np.where(np.isnan(a), b, np.where(np.isnan(b), a, (a + b) / 2))
        return m

    def fill(self, s, mi, t, max_wait=3600):
        """First same-direction taker print at or after t (≤ t+max_wait): our achievable price.
        Returns (p0, ts, depth_usd_10min_within_1c)."""
        A = self.side[s]; mi = np.asarray(mi, np.int64); t = np.asarray(t, np.int64)
        i = np.searchsorted(A['key'], mi * SHIFT + t, 'left')
        ic = np.clip(i, 0, len(A['key']) - 1)
        ok = (i < len(A['key'])) & (A['mi'][ic] == mi) & (A['ts'][ic] - t <= max_wait)
        p = np.where(ok, A['p0'][ic], np.nan)
        j = np.searchsorted(A['key'], mi * SHIFT + t + 600, 'right')
        depth = np.where(ok, A['cum'][np.maximum(j, ic)] - A['cum'][ic], np.nan)
        return p, np.where(ok, A['ts'][ic], -1), depth


def per_share_pnl(d, entry_p0, y0, fee_rate=0.0):
    """PnL per share held to resolution for a position in direction d entered at YES-price p0,
    net of taker fee on entry.  Cost basis per share is p0 (d=+1) or 1-p0 (d=-1)."""
    d = np.asarray(d); p0 = np.asarray(entry_p0, float); y0 = np.asarray(y0, float)
    c = np.where(d > 0, p0, 1 - p0)
    pay = np.where(d > 0, y0, 1 - y0)
    return pay - c - taker_fee_per_share(fee_rate, c), c
