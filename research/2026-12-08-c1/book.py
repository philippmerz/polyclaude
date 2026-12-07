import httpx, json, sys
d=[e for e in json.load(open(sys.argv[1])) if isinstance(e,dict)]
c=httpx.Client(timeout=20)
for e in d:
    if e['slug'] not in sys.argv[2:]: continue
    print("=====",e['title'])
    for m in e['markets']:
        if m.get('closed'): continue
        toks=json.loads(m['clobTokenIds']); 
        out=[]
        for side,t in zip(["Y","N"],toks):
            b=c.get("https://clob.polymarket.com/book",params={"token_id":t}).json()
            bids=sorted([(float(x['price']),float(x['size'])) for x in b.get('bids',[])],reverse=True)[:3]
            asks=sorted([(float(x['price']),float(x['size'])) for x in b.get('asks',[])])[:3]
            out.append(f"{side} bid {bids} ask {asks}")
        print(" -",m.get('groupItemTitle') or m['question'],"|",m['id'],"|"," || ".join(out))
