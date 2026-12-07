import httpx,json,time
c=httpx.Client(timeout=30)
rows=json.load(open('fairs.json')); out=[]
for x in rows:
    try:
        m=c.get("https://gamma-api.polymarket.com/markets",params={"slug":x['slug']}).json()[0]
        yt=json.loads(m['clobTokenIds'])[0]
        b=c.get("https://clob.polymarket.com/book",params={"token_id":yt}).json()
        asks=sorted([(float(a['price']),float(a['size'])) for a in b.get('asks',[])]); bids=sorted([(float(a['price']),float(a['size'])) for a in b.get('bids',[])],reverse=True)
        ya=asks[0] if asks else (1,0); yb=bids[0] if bids else (0,0)
        x.update(yes_ask=ya[0],yes_ask_sz=ya[1],no_ask=round(1-yb[0],3),no_ask_sz=yb[1],uma=m.get('umaResolutionStatus'),closed=m.get('closed'))
        e_yes=x['p_lo']-ya[0]-0.003; e_no=(1-x['p_hi'])-(1-yb[0])-0.003
        x.update(e_yes=round(e_yes,3),e_no=round(e_no,3)); out.append(x)
    except Exception as ex: print('ERR',x['slug'],ex)
    time.sleep(0.05)
json.dump(out,open('books.json','w'),indent=1)
for x in out:
    flag=''
    if x['done'] and x['yes_ask']<=0.95: flag='DONE-CARRY?'
    if not x['done'] and (x['e_yes']>=0.04 or x['e_no']>=0.04): flag='EDGE'
    if flag: print(flag,x['asset'],'UP' if x['up'] else 'DIP',x['K'],'p',x['p'],[x['p_lo'],x['p_hi']],'YESask',x['yes_ask'],x['yes_ask_sz'],'NOask',x['no_ask'],x['no_ask_sz'],'eY',x['e_yes'],'eN',x['e_no'],x['uma'],x['slug'][:60])
print('n',len(out))
