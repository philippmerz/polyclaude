import json,asyncio,httpx,random,sys
M={m['id']:m for m in json.load(open('closed_5k.json'))}
R=json.load(open('touch_rows.json'))
ids=sorted({r['id'] for r in R if 0.45<=r['p']<0.92})
random.seed(7); random.shuffle(ids); ids=ids[:int(sys.argv[1])]
print(len(ids),file=sys.stderr)
async def one(c,sem,i,f):
    cond=M[i]['conditionId']; rows=[]; cur=None
    async with sem:
        for page in range(30):
            p=dict(condition=cond,limit=500)
            if cur: p['cursor']=cur
            for t in range(3):
                try:
                    b=(await c.get("https://data-api.polymarket.com/v2/trades",params=p,timeout=40)).json(); break
                except Exception: b=None; await asyncio.sleep(2)
            if not b or 'data' not in b: break
            rows+= [[x['timestamp'],x['price'],x['outcome_index'],x['size']] for x in b['data']]
            cur=(b.get('pagination') or {}).get('next_cursor')
            if not cur: break
    f.write(json.dumps({'id':i,'t':rows})+"\n"); f.flush()
async def main():
    sem=asyncio.Semaphore(16)
    with open('touch_trades.jsonl','w') as f:
        async with httpx.AsyncClient() as c:
            await asyncio.gather(*[one(c,sem,i,f) for i in ids])
asyncio.run(main())
