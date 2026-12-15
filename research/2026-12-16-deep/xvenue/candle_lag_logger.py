"""Region B: read-only spot-lag logger for BTC 5m/15m Up/Down markets. NO ORDERS.
Binance bookTicker (direct) -> fair P(up)=Phi(ln(S/S0)/(sigma*sqrt(tau))); PM books via market websocket over the [redacted] route.
Opportunity = spot moved >=10 bp within 10 s AND side ask has >= $19 of depth with fair - p - fee(p) >= 4c.
For each opportunity: lifetime as seen by this box, and the executable ask/depth at +0.2/+0.5/+1/+2 s, plus the
window result (Binance mid at end vs S0; proxy for the Chainlink settle). Output: data/candle_opps.jsonl, data/candle_windows.jsonl"""
import asyncio, json, math, time, os, sys, collections
import websockets, httpx
sys.path.insert(0,'/workspace/polyclaude-live/scripts'); import _paths  # loads env; installs httpx [redacted] for polymarket hosts
PROXY=os.environ['[redacted]']
if '://' not in PROXY: PROXY='[redacted]://'+PROXY
OUT='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
FEE=0.05; EDGE=0.04; MINUSD=19.0; MOVE=0.0010
mid=None; hist=collections.deque(maxlen=20000)   # (t, mid)
var=None; last_sec=None; last_sec_mid=None
books={}   # token -> {'asks':{p:s},'bids':{p:s}}
mkts={}    # token -> dict(win_start, win_end, side, slug)
opps={}    # (token) -> record
def Phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def mid_at(t):
    for tt,m in reversed(hist):
        if tt<=t: return m
    return None
def avg_mid(a,b):
    v=[m for t,m in hist if a<=t<=b]
    return sum(v)/len(v) if v else None
def side_state(tok,now):
    m=mkts[tok]; b=books.get(tok)
    if not b or mid is None or var is None: return None
    S0=m.get('S0')
    if S0 is None: return None
    tau=m['win_end']-now
    if tau<=0.5: return None
    # settle = Chainlink 60 s TWAP at the end vs priceToBeat (TWAP at start): model both on Binance ratios
    if tau>=60:
        mu=math.log(mid/S0); v=var*((tau-60)+20.0)
    else:
        A=avg_mid(m['win_end']-60,now) or mid
        mean=((60-tau)*A+tau*mid)/60.0; mu=math.log(mean/S0); v=var*tau**3/(3*3600.0)
    sd=math.sqrt(max(v,1e-12))
    pu=Phi(mu/sd)
    fair=pu if m['side']=='Up' else 1-pu
    asks=sorted(b['asks'].items())
    best=asks[0][0] if asks else None
    dep=sum(p*s for p,s in asks if fair-p-FEE*p*(1-p)>=EDGE)
    return dict(fair=fair,ask=best,dep=dep,tau=tau)
def moved(now):
    old=mid_at(now-10)
    return old is not None and abs(mid/old-1)>=MOVE
def check(now):
    for tok in list(mkts):
        st=side_state(tok,now)
        if st is None: continue
        is_op=st['dep']>=MINUSD and st['ask'] is not None
        o=opps.get(tok)
        if is_op and o is None:
            o=opps[tok]=dict(tok=tok,slug=mkts[tok]['slug'],side=mkts[tok]['side'],t0=now,fair0=st['fair'],ask0=st['ask'],dep0=st['dep'],tau0=st['tau'],
                             move10=(mid/mid_at(now-10)-1) if mid_at(now-10) else None,move60=(mid/mid_at(now-60)-1) if mid_at(now-60) else None,S0=mkts[tok]['S0'],mid0=mid,snaps={},win_end=mkts[tok]['win_end'])
            for d in (0.2,0.5,1.0,2.0): asyncio.get_event_loop().call_later(d,snap,tok,d,o)
        elif o is not None and not is_op and 't1' not in o:
            o['t1']=now; o['life']=now-o['t0']
def snap(tok,d,o):
    b=books.get(tok)
    if not b: return
    asks=sorted(b['asks'].items()); p0=o['ask0']; f=o['fair0']
    dep=sum(p*s for p,s in asks if f-p-FEE*p*(1-p)>=EDGE)
    o['snaps'][str(d)]=dict(ask=asks[0][0] if asks else None,dep=round(dep,2))
    if d==2.0:
        if 't1' not in o: o['life']='>2'
        pending.append(o); opps.pop(tok,None)
pending=[]; windows={}
def gamma_markets():
    now=int(time.time()); out={}
    for k in (300,900):
        for s in (now-now%k, now-now%k+k):
            slug=f"btc-updown-{k//60}m-{s}"
            try: r=httpx.get('https://gamma-api.polymarket.com/events',params={'slug':slug},timeout=15).json()
            except Exception: continue
            if not r: continue
            for m in r[0]['markets']:
                toks=json.loads(m['clobTokenIds']); outs=json.loads(m['outcomes'])
                for t,o in zip(toks,outs): out[t]=dict(slug=slug,side=o,win_start=s,win_end=s+k,ptb=(r[0].get('eventMetadata') or {}).get('priceToBeat'))
    return out
async def binance():
    global mid,var,last_sec,last_sec_mid
    while True:
        try:
            async with websockets.connect('wss://data-stream.binance.vision/ws/btcusdt@bookTicker',ping_interval=20) as ws:
                async for msg in ws:
                    j=json.loads(msg); now=time.time()
                    mid=(float(j['b'])+float(j['a']))/2; hist.append((now,mid))
                    sec=int(now)
                    if last_sec is None: last_sec,last_sec_mid=sec,mid
                    elif sec>last_sec:
                        r=math.log(mid/last_sec_mid)/math.sqrt(sec-last_sec)
                        var=r*r if var is None else 0.997*var+0.003*r*r      # ~5 min EWMA of 1 s variance (seeded from 2h of 1m bars)
                        last_sec,last_sec_mid=sec,mid
                    for tok,m in mkts.items():
                        if m.get('S0') is None and now>=m['win_start'] and now<m['win_start']+2 and hist and hist[0][0]<m['win_start']-60:
                            m['S0']=avg_mid(m['win_start']-60,m['win_start'])
                    check(now)
        except Exception as e:
            print('binance err',repr(e)[:120],file=sys.stderr,flush=True); await asyncio.sleep(2)
async def pm():
    global mkts
    while True:
        new=gamma_markets()
        for t,m in new.items():
            if t in mkts:
                m['S0']=mkts[t].get('S0'); m['ptb']=m.get('ptb') or mkts[t].get('ptb')
        mkts=new; books.clear()
        if not mkts: await asyncio.sleep(10); continue
        nxt=min(m['win_end'] for m in mkts.values() if m['win_end']>time.time())
        try:
            async with websockets.connect('wss://ws-subscriptions-clob.polymarket.com/ws/market',proxy=PROXY,ping_interval=10,max_size=None) as ws:
                await ws.send(json.dumps({'assets_ids':list(mkts),'type':'market'}))
                while time.time()<nxt+1:
                    try: msg=await asyncio.wait_for(ws.recv(),timeout=max(0.5,nxt+1-time.time()))
                    except asyncio.TimeoutError: break
                    now=time.time(); js=json.loads(msg)
                    for j in (js if isinstance(js,list) else [js]):
                        et=j.get('event_type')
                        if et=='book':
                            books[j['asset_id']]={'asks':{float(l['price']):float(l['size']) for l in j.get('asks',[])},'bids':{float(l['price']):float(l['size']) for l in j.get('bids',[])}}
                        elif et=='price_change':
                            for c in j.get('price_changes',[]):
                                b=books.setdefault(c['asset_id'],{'asks':{},'bids':{}}); sd='bids' if c['side']=='BUY' else 'asks'
                                p=float(c['price']); s=float(c['size'])
                                if s==0: b[sd].pop(p,None)
                                else: b[sd][p]=s
                    check(now)
        except Exception as e:
            print('pm err',repr(e)[:160],file=sys.stderr,flush=True); await asyncio.sleep(2)
        # record window results for windows that ended
        for t,m in list(mkts.items()):
            if m['win_end']<=time.time() and m.get('S0') and (m['slug'],m['side']) not in windows:
                Se=avg_mid(m['win_end']-60,m['win_end']); windows[(m['slug'],m['side'])]=1
                try:
                    ev=httpx.get('https://gamma-api.polymarket.com/events',params={'slug':m['slug']},timeout=10).json()[0]
                    m['ptb']=(ev.get('eventMetadata') or {}).get('priceToBeat')
                except Exception: pass
                with open(OUT+'candle_windows.jsonl','a') as f: f.write(json.dumps(dict(slug=m['slug'],side=m['side'],S0=m['S0'],Send=Se,ptb=m.get('ptb'),win=int((Se>m['S0'])==(m['side']=='Up')) if Se else None))+'\n')
async def flusher():
    while True:
        await asyncio.sleep(15)
        if pending:
            with open(OUT+'candle_opps.jsonl','a') as f:
                while pending: f.write(json.dumps(pending.pop())+'\n')
        mx=[]
        for tok in list(mkts):
            st=side_state(tok,time.time())
            if st and st['ask'] is not None: mx.append(round(st['fair']-st['ask'],3))
        print(time.strftime('%H:%M:%S'),'maxgap',max(mx) if mx else None,'mkts',len(mkts),'books',len(books),'var',var,'open',len(opps),file=sys.stderr,flush=True)
def init_var():
    global var
    k=httpx.get('https://api.binance.com/api/v3/klines',params={'symbol':'BTCUSDT','interval':'1m','limit':120},timeout=15).json()
    c=[float(x[4]) for x in k]; r=[math.log(b/a) for a,b in zip(c[:-1],c[1:])]
    var=sum(x*x for x in r)/len(r)/60.0
    print('init var/s',var,file=sys.stderr,flush=True)
async def main():
    init_var(); await asyncio.gather(binance(),pm(),flusher())
asyncio.run(main())
