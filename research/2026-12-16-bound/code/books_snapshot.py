"""Live order-book snapshot (read-only) of the most active Polymarket markets, over the Mullvad NL route.
Measures quoted half-spread and depth within 1c/2c/5c of the touch, by price and 24h volume, to calibrate
the s/2 term and the capacity constraint. Output results/books_snapshot.json + .txt"""
import os, json, time, datetime as dt, numpy as np, httpx
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
env = {}
for line in open('/home/box/.polyclaude/env'):
    line = line.strip()
    if '=' in line and not line.startswith('#'):
        k, v = line.split('=', 1); env[k.replace('export ', '').strip()] = v.strip().strip('"').strip("'")
C = httpx.Client(timeout=30, proxy=env['POLYCLAUDE_PROXY'], headers={'User-Agent': 'polyclaude-research/1.0'})
mk = []
for off in range(0, 1000, 250):
    r = C.get('https://gamma-api.polymarket.com/markets', params={'active': 'true', 'closed': 'false', 'order': 'volume24hr', 'ascending': 'false', 'limit': 250, 'offset': off})
    mk += r.json(); time.sleep(0.2)
rows = []
for m in mk:
    try:
        toks = json.loads(m.get('clobTokenIds') or '[]')
        if len(toks) != 2 or not m.get('enableOrderBook'): continue
        b = C.get('https://clob.polymarket.com/book', params={'token_id': toks[0]})
        if b.status_code != 200: continue
        b = b.json(); time.sleep(0.08)
        bids = sorted(((float(x['price']), float(x['size'])) for x in b.get('bids', [])), reverse=True)
        asks = sorted((float(x['price']), float(x['size'])) for x in b.get('asks', []))
        if not bids or not asks: continue
        bb, ba = bids[0][0], asks[0][0]; mid = (bb + ba) / 2
        dep = {}
        for w in (0.01, 0.02, 0.05):
            dep[f'ask_usd_{int(w*100)}c'] = sum(p*s for p, s in asks if p <= ba + w + 1e-9)
            dep[f'bid_usd_{int(w*100)}c'] = sum(p*s for p, s in bids if p >= bb - w - 1e-9)
        rows.append(dict(slug=m.get('slug'), q=m.get('question'), vol24=float(m.get('volume24hr') or 0), liq=float(m.get('liquidityNum') or 0),
                         bb=bb, ba=ba, mid=mid, half_spread=(ba - bb)/2, tick=float(m.get('orderPriceMinTickSize') or 0.01), neg_risk=bool(m.get('negRisk')),
                         min_size=float(m.get('orderMinSize') or 0), rew_min=float(m.get('rewardsMinSize') or 0), rew_spread=float(m.get('rewardsMaxSpread') or 0), **dep))
    except Exception as e:
        continue
ts = dt.datetime.now(dt.timezone.utc).isoformat()
json.dump(dict(taken_utc=ts, rows=rows), open(os.path.join(ROOT, 'results', 'books_snapshot.json'), 'w'))
A = np.array([[r['half_spread'], r['mid'], r['ask_usd_1c'], r['ask_usd_2c'], r['ask_usd_5c'], r['vol24']] for r in rows])
out = [f'snapshot {ts} markets with two-sided books: {len(rows)} (of {len(mk)} by 24h volume)']
def q(x, ps=(10, 25, 50, 75, 90)): return ' '.join(f'p{p}={np.percentile(x, p):.4g}' for p in ps)
out.append('half-spread (USD/share): ' + q(A[:, 0]))
m = (A[:, 1] > .1) & (A[:, 1] < .9)
out.append('half-spread, mid in (0.1,0.9): ' + q(A[m, 0]))
for j, nm in [(2, 'ask depth within 1c of best ask (USD)'), (3, 'within 2c'), (4, 'within 5c')]:
    out.append(nm + ': ' + q(A[m, j]))
for lo, hi in [(0, 1e4), (1e4, 1e5), (1e5, 1e6), (1e6, 1e12)]:
    k = m & (A[:, 5] >= lo) & (A[:, 5] < hi)
    if k.sum() >= 5: out.append(f'vol24 {lo:.0e}-{hi:.0e}: n={k.sum()} median half-spread={np.median(A[k,0]):.4f} median depth1c_usd={np.median(A[k,2]):.0f} depth5c_usd={np.median(A[k,4]):.0f}')
rm = [r for r in rows if r['rew_min'] > 0]
if rm: out.append(f"rewarded markets in snapshot: {len(rm)}; rewardsMinSize median={np.median([r['rew_min'] for r in rm]):.0f} shares, p90={np.percentile([r['rew_min'] for r in rm],90):.0f}; maxSpread median={np.median([r['rew_spread'] for r in rm]):.1f}c")
out.append(f"orderMinSize median={np.median([r['min_size'] for r in rows]):.0f} shares")
open(os.path.join(ROOT, 'results', 'books_snapshot.txt'), 'w').write('\n'.join(out)); print('\n'.join(out))
