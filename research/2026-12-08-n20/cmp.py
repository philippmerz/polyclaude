import json,requests
F=json.load(open('opt_fairs2.json'))
rows=[]
for tk,v in F.items():
    ev=requests.get('https://gamma-api.polymarket.com/events',params={'slug':f'{tk.lower()}-above-on-december-11-2026'}).json()[0]
    for m in ev['markets']:
        K=float(m['groupItemTitle'].replace('$','').replace(',',''))
        f=v['fair'][str(K)] if str(K) in v['fair'] else v['fair'].get(K)
        yes,no=json.loads(m['clobTokenIds'])
        b=requests.get('https://clob.polymarket.com/book',params={'token_id':yes}).json()
        bids=sorted([(float(x['price']),float(x['size'])) for x in b.get('bids',[])],reverse=True)
        asks=sorted([(float(x['price']),float(x['size'])) for x in b.get('asks',[])])
        bb=bids[0] if bids else (0,0); ba=asks[0] if asks else (1,0)
        fee=lambda p:0.05*p*(1-p)
        e_yes=f-ba[0]-fee(ba[0]); e_no=(bb[0])-f-fee(bb[0])
        flag=''
        if e_yes>=0.04: flag='YES+%.3f'%e_yes
        if e_no>=0.04: flag='NO+%.3f'%e_no
        rows.append((tk,K,f,bb,ba,flag))
        print(f'{tk:5s} {K:7.1f} fair {f:.3f} bid {bb[0]:.3f}x{bb[1]:.0f} ask {ba[0]:.3f}x{ba[1]:.0f} {flag}')
json.dump(rows,open('cmp.json','w'))
