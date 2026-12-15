"""Build the market universe: binary markets resolved in the study window, from Gamma.

Gamma caps offset paging (~2000 rows per query), so we walk endDate in windows and
split a window in half whenever it would overflow.
"""
from __future__ import annotations
import json, sys, os
from datetime import datetime, timezone
from common import GAMMA, DATA, get_json, RateLimiter

WIN_START = datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp()
VOL_MIN = 20000
lim = RateLimiter(15)

def ts(s):
    if not s: return None
    s = s.strip().replace(' ', 'T').replace('Z', '+00:00')
    if s.endswith('+00'): s += ':00'
    try: return datetime.fromisoformat(s).timestamp()
    except ValueError: return None

def iso(t): return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def walk(a, b, sink):
    rows_all, off = [], 0
    while True:
        rows = get_json(f'{GAMMA}/markets', dict(closed='true', limit=100, offset=off, end_date_min=iso(a), end_date_max=iso(b),
                                                  volume_num_min=VOL_MIN, order='id', ascending='true'), lim)
        rows_all += rows; off += len(rows)
        if len(rows) < 100: break
        if off >= 1900:   # would overflow the offset cap: split
            mid = (a + b) / 2
            walk(a, mid, sink); walk(mid, b, sink); return
    sink.extend(rows_all)
    print(iso(a), iso(b), len(rows_all), file=sys.stderr)

def parse(m):
    try:
        prices = [float(x) for x in json.loads(m.get('outcomePrices') or '[]')]
        toks = json.loads(m.get('clobTokenIds') or '[]')
    except Exception:
        return None
    if len(toks) != 2 or len(prices) != 2 or max(prices) < 0.99: return None
    ev = (m.get('events') or [{}])[0]
    return dict(cid=m['conditionId'], q=m.get('question'), slug=m.get('slug'), vol=m.get('volumeNum'),
                end=ts(m.get('endDate')), closed=ts(m.get('closedTime')), start=ts(m.get('startDate') or m.get('createdAt')),
                tok=toks, outcomes=m.get('outcomes'), win=int(prices[1] > prices[0]), fees=bool(m.get('feesEnabled')),
                fee_type=m.get('feeType'), neg_risk=bool(m.get('negRisk')), event=ev.get('slug'), ticker=ev.get('ticker'))

def main():
    raw = []
    day = 86400
    t = WIN_START
    end = datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp()
    while t < end:
        walk(t, min(t + 7 * day, end), raw); t += 7 * day
    walk(end, datetime(2030, 1, 1, tzinfo=timezone.utc).timestamp(), raw)   # long-dated, resolved early
    seen, out = set(), []
    for m in raw:
        p = parse(m)
        if p and p['cid'] not in seen and p['closed'] and p['closed'] >= WIN_START:
            seen.add(p['cid']); out.append(p)
    json.dump(out, open(os.path.join(DATA, 'markets.json'), 'w'))
    print('raw', len(raw), 'markets', len(out))

if __name__ == '__main__':
    main()
