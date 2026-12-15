"""Taker-side tapes for a cid list -> one parquet per batch in <outdir> (resumable). Usage: <cids.txt> <outdir> [workers]"""
import sys, os, threading
sys.path.insert(0,'/workspace/polyclaude-live/research/2026-12-15-algo/copytrade')
from common import DAPI, get_json, RateLimiter
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa, pyarrow.parquet as pq
lim=RateLimiter(25)
def pull(cid):
    rows,cur,pages=[],None,0
    while True:
        p=dict(condition=cid,taker_only='true')
        if cur: p['cursor']=cur
        else: p['limit']=1000
        j=get_json(f'{DAPI}/trades',p,lim)
        for r in j.get('data') or []:
            rows.append((cid,int(r['timestamp']),r['proxy_wallet'],r['side']=='BUY',int(r.get('outcome_index',9)),float(r['price']),float(r['size'])))
        pages+=1; cur=(j.get('pagination') or {}).get('next_cursor')
        if not cur or pages>=200: break
    return cid,rows
cids=[l.strip() for l in open(sys.argv[1]) if l.strip()]; od=sys.argv[2]; os.makedirs(od,exist_ok=True)
W=int(sys.argv[3]) if len(sys.argv)>3 else 10
done=set(l.split()[0] for l in open(od+'/done.txt')) if os.path.exists(od+'/done.txt') else set()
todo=[c for c in cids if c not in done]; print('todo',len(todo),file=sys.stderr)
part=len([f for f in os.listdir(od) if f.endswith('.parquet')])
B=300
with ThreadPoolExecutor(W) as ex:
    for i in range(0,len(todo),B):
        res=list(ex.map(pull,todo[i:i+B]))
        R=[r for _,rows in res for r in rows]
        if R:
            c=list(zip(*R))
            t=pa.table({'cid':pa.array(c[0]).dictionary_encode(),'ts':pa.array(c[1],pa.int64()),'wallet':pa.array(c[2]).dictionary_encode(),'buy':pa.array(c[3]),'oi':pa.array(c[4],pa.int16()),'price':pa.array(c[5],pa.float32()),'size':pa.array(c[6],pa.float32())})
            pq.write_table(t,f'{od}/part-{part:05d}.parquet',compression='zstd'); part+=1
        with open(od+'/done.txt','a') as f:
            for cid,rows in res: f.write(f'{cid} {len(rows)}\n')
        print(i+B,len(R),file=sys.stderr,flush=True)
