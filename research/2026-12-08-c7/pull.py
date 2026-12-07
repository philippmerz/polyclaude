import httpx, json, time, os
c=httpx.Client(timeout=60)
hl=c.post("https://api.hyperliquid.xyz/info",json={"type":"meta"}).json()['universe']
hlnames={u['name'] for u in hl}
lst=c.get("https://defillama-datasets.llama.fi/emissionsProtocolsList").json()
cglist=c.get("https://api.coingecko.com/api/v3/coins/list").json()
id2sym={x['id']:x['symbol'].upper() for x in cglist}
out={}
def one(slug):
    try:
        d=c.get(f"https://defillama-datasets.llama.fi/emissions/{slug}").json()
        if 'documentedData' not in d: return
    except Exception: return
    gid=d.get('gecko_id'); sym=id2sym.get(gid or '','')
    cand=[s for s in (sym,'k'+sym,'K'+sym) if s in hlnames]
    if not cand: return
    # total unlocked per day
    tot={}
    for lab in d['documentedData']['data']:
        for p in lab['data']:
            try: t=int(float(p['timestamp'])); tot[t]=tot.get(t,0)+float(p['unlocked'] or 0)
            except Exception: pass
    evs=[]
    for e in (d.get('metadata') or {}).get('events',[]) or []:
        if e.get('unlockType')!='cliff': continue
        try: ts=int(float(e['timestamp']))
        except Exception: continue
        if not (1735689600<=ts<=1774000000): continue
        n=sum(x for x in e.get('noOfTokens',[]) if isinstance(x,(int,float)))
        prev=max([v for t,v in tot.items() if t<ts-3600] or [0])
        evs.append(dict(ts=ts,n=n,prev=prev,cat=e.get('category')))
    out[slug]=dict(gid=gid,hl=cand[0],events=evs)
    print(slug,gid,cand[0],len(evs),flush=True)
for slug in lst:
    try: one(slug)
    except Exception as ex: print('ERR',slug,ex,flush=True)
json.dump(out,open('unlock_events.json','w'))
