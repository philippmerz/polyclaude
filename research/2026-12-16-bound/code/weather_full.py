"""Selection-bias-free re-test of the weather 'favourite overpricing' signal.
The copytrade universe kept only markets with >= $20k FINAL volume; in bracket families final volume is
correlated with the outcome (the bracket the temperature drifts into gets traded), which manufactures
'cheap brackets win too often'. Here every bracket of each city-day event is used (gamma event -> all
markets), whatever its volume. Data via data-api v2 /trades over the Mullvad NL route (POLYCLAUDE_PROXY).
Decision times tau = t0 - {24h,12h,6h,3h}; t0 = local day end (sniping/events_weather.json).
 price      = last taker print (YES space) before tau
 exec YES   = first taker print buying YES at >= tau (within 2h);  exec NO = first taker print buying NO
Outputs results/weather_full.json, results/weather_full.txt."""
import os, sys, json, gzip, hashlib, time, datetime as dt, numpy as np, httpx
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..'))
CACHE = os.path.join(ROOT, 'cache'); os.makedirs(CACHE, exist_ok=True)
env = {}
for line in open('/home/box/.polyclaude/env'):
    line = line.strip()
    if '=' in line and not line.startswith('#'):
        k, v = line.split('=', 1); env[k.replace('export ', '').strip()] = v.strip().strip('"').strip("'")
PROXY = env.get('POLYCLAUDE_PROXY'); assert PROXY, 'no NL proxy configured'
C = httpx.Client(timeout=40, proxy=PROXY, headers={'User-Agent': 'polyclaude-research/1.0'})
def get(url, params):
    key = hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    f = os.path.join(CACHE, key + '.json.gz')
    if os.path.exists(f): return json.load(gzip.open(f))
    for i in range(5):
        try:
            r = C.get(url, params=params)
            if r.status_code == 429: time.sleep(2 + 3*i); continue
            if 400 <= r.status_code < 500: return {'data': [], 'err': r.status_code}
            r.raise_for_status(); v = r.json(); json.dump(v, gzip.open(f, 'wt')); time.sleep(0.12); return v
        except httpx.HTTPError as e:
            time.sleep(1 + 2*i)
    raise RuntimeError(f'failed {url} {params}')
def trades(cid, stop_before):
    out = []; cur = None
    for _ in range(40):
        p = {'condition': cid, 'limit': 1000, 'taker_only': 'true'}
        if cur: p['cursor'] = cur
        b = get('https://data-api.polymarket.com/v2/trades', p); rows = b.get('data') or []; out += rows
        if not rows or int(rows[-1]['timestamp']) < stop_before: break
        pg = b.get('pagination') or {}; cur = pg.get('next_cursor')
        if not cur or not pg.get('has_more'): break
    return out
evs = json.load(open(os.path.join(ROOT, '..', '2026-12-15-algo', 'sniping', 'events_weather.json')))
TAUS = [24, 12, 6, 3]
rows = []; T = []
for n, e in enumerate(evs):
    v = get('https://gamma-api.polymarket.com/events', {'slug': e['slug']})
    if not v: continue
    ev = v[0]; t0 = int(dt.datetime.fromisoformat(e['t0'].replace('Z', '+00:00')).timestamp())
    for m in ev.get('markets', []):
        pr = [float(x) for x in json.loads(m.get('outcomePrices') or '[]')]
        if len(pr) != 2 or max(pr) < 0.99: continue
        y = 1 if pr[0] > pr[1] else 0
        toks = json.loads(m.get('clobTokenIds') or '[]')
        rate = float((m.get('feeSchedule') or {}).get('rate') or 0)
        try:
            tr = trades(m['conditionId'], t0 - 26*3600)
        except RuntimeError as ex:
            print('skip', m['conditionId'][:12], flush=True); continue
        pts = []
        for t in tr:
            ts = int(t['timestamp']); p = float(t['price']); yes_tok = t['token_id'] == toks[0]
            pyes = p if yes_tok else 1 - p
            buy_yes = (t['side'] == 'BUY') == yes_tok
            pts.append((ts, pyes, buy_yes, float(t['size'])))
        pts.sort()
        vol = sum(p[1]*p[3] for p in pts)
        for h in TAUS:
            tau = t0 - h*3600
            before = [p for p in pts if p[0] < tau]
            last = before[-1][1] if before else None
            ey = next((p[1] for p in pts if tau <= p[0] < tau + 7200 and p[2]), None)
            en = next((p[1] for p in pts if tau <= p[0] < tau + 7200 and not p[2]), None)
            rows.append(dict(event=e['slug'], cid=m['conditionId'], h=h, last=last, exec_yes=ey, exec_no=en, y=y, rate=rate, vol_usd_in_window=vol))
    if n % 20 == 0: print(n, e['slug'], len(rows), flush=True)
json.dump(rows, open(os.path.join(ROOT, 'results', 'weather_full_rows.json'), 'w'))
print('DONE fetch', len(rows), flush=True)
