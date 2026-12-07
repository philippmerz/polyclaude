import json,requests,sys,time
H="https://api.hyperliquid.xyz/info"
rows=json.load(open(sys.argv[1]))
out=[]
for r in rows:
    res={}
    for side in (0,1):
        b=requests.post(H,json={"type":"l2Book","coin":f"#{10*r['outcome']+side}"},timeout=20).json()
        lv=b.get('levels',[[],[]]) if b else [[],[]]
        res[side]={"bids":[(float(x['px']),float(x['sz'])) for x in lv[0][:5]],"asks":[(float(x['px']),float(x['sz'])) for x in lv[1][:5]]}
    r2=dict(r); r2['book']=res
    yb=res[0]['bids'][0][0] if res[0]['bids'] else None
    ya=res[0]['asks'][0][0] if res[0]['asks'] else None
    # NO bid implies YES ask = 1-NOBid
    nb=res[1]['bids'][0][0] if res[1]['bids'] else None
    na=res[1]['asks'][0][0] if res[1]['asks'] else None
    r2['yes_bid']=max([v for v in [yb,(1-na) if na else None] if v is not None],default=None)
    r2['yes_ask']=min([v for v in [ya,(1-nb) if nb else None] if v is not None],default=None)
    out.append(r2); time.sleep(0.05)
json.dump(out,open(sys.argv[2],'w'),indent=1)
for r in out:
    f=r['fair']; b=r['yes_bid']; a=r['yes_ask']
    eb = (f-a) if a else None; es=(b-f) if b else None
    flag = '**' if ((eb or -1)>=0.04 or (es or -1)>=0.04) else ''
    print(f"{flag}{r['outcome']:>6} {r['name'][9:22]:13} {r['perp']:10} K={r['K']} d={r['days']} fair={f:.3f} bid={b} ask={a} buyEdge={eb and round(eb,3)} sellEdge={es and round(es,3)}")
