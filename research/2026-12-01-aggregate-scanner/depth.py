import json,urllib.request,sys
H={'User-Agent':'Mozilla/5.0'}
targets=[l.split('|') for l in sys.argv[1:]]
E={}
for line in open('/tmp/events_slim.jsonl'):
    e=json.loads(line)
    if e['slug'] in {t[0] for t in targets}: E[e['slug']]=e
for slug,g in targets:
    for m in E[slug]['markets']:
        if m['groupItemTitle']==g:
            tok=json.loads(m['clobTokenIds'])[0]
            b=json.load(urllib.request.urlopen(urllib.request.Request(f'https://clob.polymarket.com/book?token_id={tok}',headers=H)))
            asks=sorted(b['asks'],key=lambda x:float(x['price']))[:4]; bids=sorted(b['bids'],key=lambda x:-float(x['price']))[:3]
            print(slug,'|',g,'| asks',[(x['price'],round(float(x['size']))) for x in asks],'| bids',[(x['price'],round(float(x['size']))) for x in bids],'| tok',tok)
