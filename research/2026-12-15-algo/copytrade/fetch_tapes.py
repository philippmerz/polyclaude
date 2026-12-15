"""Pull taker-side trade tapes for a list of markets into compact parquet parts (resumable).

Each /v2/trades row with taker_only=true is one fill on its taker side.  We keep
ts, wallet, side, outcome_index, price, size, tx and write parts of ~200 markets.
Usage: fetch_tapes.py <cids.txt> [workers]
"""
from __future__ import annotations
import os, sys, json, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import pyarrow as pa, pyarrow.parquet as pq
from common import DAPI, DATA, get_json, RateLimiter

TAPES = os.path.join(DATA, 'tapes'); os.makedirs(TAPES, exist_ok=True)
DONE = os.path.join(TAPES, 'done.txt')
lim = RateLimiter(26)          # /v2/trades limit is 300 req / 10 s
MAX_PAGES = 400                # 400k fills per market cap (flagged when hit)

def pull(cid):
    rows, cur, pages = [], None, 0
    while True:
        p = dict(condition=cid, taker_only='true', filter_type='CASH', filter_amount=1)
        if cur: p['cursor'] = cur
        else: p['limit'] = 1000
        j = get_json(f'{DAPI}/trades', p, lim)
        for r in j.get('data') or []:
            rows.append((r['timestamp'], r['proxy_wallet'], r['side'] == 'BUY', r.get('outcome_index', 999),
                         float(r['price']), float(r['size']), r.get('transaction_hash') or ''))
        pages += 1
        cur = (j.get('pagination') or {}).get('next_cursor')
        if not cur or pages >= MAX_PAGES: break
    return cid, rows, pages >= MAX_PAGES

def main():
    cids = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    done = set(l.split()[0] for l in open(DONE)) if os.path.exists(DONE) else set()
    todo = [c for c in cids if c not in done]
    print('todo', len(todo), 'done', len(done), file=sys.stderr)
    part_no = len([f for f in os.listdir(TAPES) if f.endswith('.parquet')])
    buf, bufc, lock = [], [], threading.Lock()
    def flush():
        nonlocal buf, bufc, part_no
        if not buf: return
        cols = list(zip(*[(c,) + r for c, rows in buf for r in rows])) if any(rows for _, rows in buf) else None
        if cols:
            t = pa.table({'cid': pa.array(cols[0]).dictionary_encode(), 'ts': pa.array(cols[1], pa.int64()),
                          'wallet': pa.array(cols[2]).dictionary_encode(), 'buy': pa.array(cols[3]),
                          'oi': pa.array(cols[4], pa.int16()), 'price': pa.array(cols[5], pa.float32()),
                          'size': pa.array(cols[6], pa.float32()), 'tx': pa.array(cols[7])})
            pq.write_table(t, os.path.join(TAPES, f'part-{part_no:05d}.parquet'), compression='zstd')
            part_no += 1
        with open(DONE, 'a') as f:
            for c, rows, capped in bufc: f.write(f'{c} {len(rows)} {int(capped)}\n')
        buf, bufc = [], []
    n = 0
    from concurrent.futures import wait, FIRST_COMPLETED
    it = iter(todo); pending = set()
    with ThreadPoolExecutor(workers) as ex:
        while True:
            while len(pending) < workers * 2:
                c = next(it, None)
                if c is None: break
                pending.add(ex.submit(pull, c))
            if not pending: break
            finished, pending = wait(pending, return_when=FIRST_COMPLETED)
            for fu in finished:      # results are dropped once buffered -> bounded memory
                try:
                    cid, rows, capped = fu.result()
                except Exception as e:
                    print('ERR', type(e).__name__, str(e)[:200], file=sys.stderr); continue
                buf.append((cid, rows)); bufc.append((cid, rows, capped)); n += 1
                if sum(len(r) for _, r in buf) > 400000 or len(buf) >= 300: flush()
                if n % 500 == 0: print('progress', n, len(todo), file=sys.stderr, flush=True)
    flush()

if __name__ == '__main__':
    main()
