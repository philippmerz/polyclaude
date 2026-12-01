import json,re,urllib.request,time
def f(x):
    try: return float(x)
    except: return None
H={'User-Agent':'Mozilla/5.0'}
ev={}
for line in open('/tmp/events_slim.jsonl'):
    e=json.loads(line); m=re.match(r'^ca-(\d\d)-house-margin-of-victory-2026$',e['slug'])
    if m: ev[int(m.group(1))]=e
res={}
for d in sorted(ev):
    try:
        j=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.sos.ca.gov/returns/us-rep/district/{d}',headers=H),timeout=30))
    except Exception as x: print(d,'err',x); continue
    c=j.get('candidates',[]); v=sorted([(int(x['Votes'].replace(',','')),x['Party'],x['Name']) for x in c],reverse=True); tot=sum(x[0] for x in v)
    mg=100*(v[0][0]-v[1][0])/tot if len(v)>1 else 100
    res[d]=dict(margin=mg,win=v[0][1],second=v[1][1] if len(v)>1 else None,tot=tot,rep=j.get('Reporting'))
    e=ev[d]
    # bracket boundaries from titles
    rows=[]
    for m in e['markets']:
        if not m.get('acceptingOrders'): continue
        g=m.get('groupItemTitle') or ''
        rows.append((g,f(m.get('bestBid')),f(m.get('bestAsk'))))
    nums=[float(x) for g,_,_ in rows for x in re.findall(r'(\d+)%',g)]
    dist=min([abs(mg-n) for n in nums]) if nums else None
    print(f"CA-{d:02d} {v[0][1]} margin {mg:.2f} (2nd {res[d]['second']}) tot {tot} nearest-boundary {dist if dist is None else round(dist,2)} | "+'; '.join(f'{g} {b}/{a}' for g,b,a in rows if (b or 0)>0.02 or (a or 1)<0.98))
    time.sleep(0.2)
json.dump(res,open('ca_results.json','w'))
