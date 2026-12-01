
import json,math,urllib.request,datetime as dt
H={'User-Agent':'Mozilla/5.0'}
def get(u):
  return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20))
legs=[('HOOD',72.5,'H','will-hood-reach-72-50-by-november-30-2026'),('MSFT',480,'L','will-msft-dip-to-480-by-november-30-2026'),('COIN',100,'L','will-coin-dip-to-100-by-november-30-2026'),('META',620,'L','will-meta-dip-to-620-by-november-30-2026'),('META',650,'H','will-meta-reach-650-by-november-30-2026'),('PLTR',177,'H','will-pltr-reach-177-by-november-30-2026'),('MSTR',85,'H','will-mstr-reach-85-by-november-30-2026')]
now=dt.datetime.now(dt.timezone.utc)
end=dt.datetime(2026,12,4,21,0,tzinfo=dt.timezone.utc)
cal=(end-now).total_seconds()/86400
td=cal*5/7
N=lambda x:0.5*(1+math.erf(x/math.sqrt(2)))
cache={}
for t,K,s,slug in legs:
  if t not in cache:
    d=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=2mo&interval=1d')['chart']['result'][0]
    c=[x for x in d['indicators']['quote'][0]['close'] if x]
    r=[math.log(c[i]/c[i-1]) for i in range(len(c)-21,len(c))]
    sd=(sum(x*x for x in r)/len(r))**0.5
    q=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1m&includePrePost=true')['chart']['result'][0]
    ts=q['timestamp'];qq=q['indicators']['quote'][0]
    last=[x for x in qq['close'] if x][-1]
    # Monday RTH high/low (30 Nov 14:30-21:00Z)
    a=dt.datetime(2026,11,30,14,30,tzinfo=dt.timezone.utc).timestamp();b=dt.datetime(2026,11,30,21,0,tzinfo=dt.timezone.utc).timestamp()
    hi=max([h for x,h in zip(ts,qq['high']) if h and a<=x<b] or [0]); lo=min([l for x,l in zip(ts,qq['low']) if l and a<=x<b] or [0])
    cache[t]=(sd,last,hi,lo,d['meta'].get('regularMarketPrice'))
  sd,last,hi,lo,rmp=cache[t]
  model=min(1,2*(1-N(abs(math.log(K/last))/(sd*math.sqrt(max(td,1e-3))))))
  printed=(hi>=K) if s=='H' else (lo<=K and lo>0)
  try:
    m=get(f'https://gamma-api.polymarket.com/markets?slug={slug}')[0]
    p=(float(m['bestBid'])+float(m['bestAsk']))/2; bb,ba=m['bestBid'],m['bestAsk']
  except Exception as e: p=None;bb=ba=str(e)[:40]
  fy=-0.027+0.682*p+0.174*model if p is not None else None
  fno=1-(p-0.5*(p-fy)) if p is not None else None
  print(t,s,K,'spot',round(last,2),'rmp',rmp,'monRTH hi/lo',round(hi,2),round(lo,2),'printed',printed,'sd',round(sd,4),'model',round(model,3),'YES bid/ask',bb,ba,'fairNO',round(fno,3) if fno else None)
print('cal days',round(cal,2))
