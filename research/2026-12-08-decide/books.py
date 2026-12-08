import json,requests,sys
legs={}
for f,k in [('ev_what-will-kevin-warsh-say-during-december-press-conference.json','AI'),('ev_what-will-howard-lutnick-say-during-his-senate-hearing.json','Trump (10'),('ev_nitrous-first-week-album-sales.json','160k')]:
    for m in json.load(open(f))[0]['markets']:
        if m['groupItemTitle'].startswith(k): legs[k]=m
legs['Bill']=json.load(open('m_obama_bill.json'))[0]; legs['LMBC']=json.load(open('m_obama_lmbc.json'))[0]
for k,m in legs.items():
    toks=json.loads(m['clobTokenIds']); 
    print('=====',k,m['slug'],'fees',m.get('feesEnabled'),m.get('feeSchedule'),'negRisk',m.get('negRisk'),'tick',m.get('orderPriceMinTickSize'),'min',m.get('orderMinSize'),'end',m.get('endDate'))
    for side,t in zip(['YES','NO'],toks):
        b=requests.get('https://clob.polymarket.com/book',params={'token_id':t},timeout=20).json()
        bids=sorted(b['bids'],key=lambda x:-float(x['price']))[:4]; asks=sorted(b['asks'],key=lambda x:float(x['price']))[:4]
        print(' ',side,'bids',[(x['price'],x['size']) for x in bids],'asks',[(x['price'],x['size']) for x in asks])
