"""Live negRisk rebalancing scan (read-only, NL route): for active negRisk events, sum of best YES asks (buy-all
arbitrage if < 1 - fees) and sum of best YES bids (sell-all/mint arbitrage if > 1), with depth at those prices."""
import os, json, time, datetime as dt, numpy as np, httpx
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
env = {}
for line in open('/home/box/.polyclaude/env'):
    line = line.strip()
    if '=' in line and not line.startswith('#'):
        k, v = line.split('=', 1); env[k.replace('export ', '').strip()] = v.strip().strip('"').strip("'")
C = httpx.Client(timeout=30, proxy=env['POLYCLAUDE_PROXY'], headers={'User-Agent': 'polyclaude-research/1.0'})
evs = []
for off in (0, 100):
    evs += C.get('https://gamma-api.polymarket.com/events', params={'active': 'true', 'closed': 'false', 'order': 'volume24hr', 'ascending': 'false', 'limit': 100, 'offset': off}).json()
out = []; lines = []
for e in evs:
    if not e.get('negRisk'): continue
    ms = [m for m in e.get('markets', []) if m.get('active') and not m.get('closed') and m.get('enableOrderBook')]
    if len(ms) < 3: continue
    asks = []; bids = []; ok = True
    for m in ms:
        toks = json.loads(m.get('clobTokenIds') or '[]')
        b = C.get('https://clob.polymarket.com/book', params={'token_id': toks[0]}); time.sleep(0.06)
        if b.status_code != 200: ok = False; break
        b = b.json()
        a = sorted((float(x['price']), float(x['size'])) for x in b.get('asks', []))
        bb = sorted(((float(x['price']), float(x['size'])) for x in b.get('bids', [])), reverse=True)
        asks.append(a[0] if a else (1.0, 0.0)); bids.append(bb[0] if bb else (0.0, 0.0))
    if not ok: continue
    sa = sum(p for p, s in asks); sb = sum(p for p, s in bids)
    depth_a = min(s for p, s in asks) ; depth_b = min(s for p, s in bids)
    out.append(dict(slug=e.get('slug'), n=len(ms), sum_ask=sa, sum_bid=sb, min_ask_size=depth_a, min_bid_size=depth_b))
ts = dt.datetime.now(dt.timezone.utc).isoformat()
sa = np.array([o['sum_ask'] for o in out]); sb = np.array([o['sum_bid'] for o in out])
lines.append(f'snapshot {ts}: {len(out)} active negRisk events (>=3 live outcomes) among top-200 events by 24h volume')
lines.append(f'sum of best YES asks: min={sa.min():.3f} p10={np.percentile(sa,10):.3f} median={np.median(sa):.3f}; events with sum_ask<1: {int((sa<1).sum())}, <0.99: {int((sa<0.99).sum())}')
lines.append(f'sum of best YES bids: max={sb.max():.3f} p90={np.percentile(sb,90):.3f} median={np.median(sb):.3f}; events with sum_bid>1: {int((sb>1).sum())}, >1.01: {int((sb>1.01).sum())}')
for o in sorted(out, key=lambda o: o['sum_ask'])[:3]: lines.append(f"  lowest ask-sum: {o['slug']} n={o['n']} sum_ask={o['sum_ask']:.3f} min size at ask={o['min_ask_size']:.0f} sh")
for o in sorted(out, key=lambda o: -o['sum_bid'])[:3]: lines.append(f"  highest bid-sum: {o['slug']} n={o['n']} sum_bid={o['sum_bid']:.3f} min size at bid={o['min_bid_size']:.0f} sh")
json.dump(dict(taken_utc=ts, events=out), open(os.path.join(ROOT, 'results', 'negrisk_scan.json'), 'w'))
open(os.path.join(ROOT, 'results', 'negrisk_scan.txt'), 'w').write('\n'.join(lines)); print('\n'.join(lines))
