"""Region C: read-only Pinnacle (public guest odds) vs Polymarket moneyline logger. NO ORDERS.
Every LOOP s: Pinnacle matchups+straight moneylines (pre-game, full game) for basketball/hockey/football/soccer,
PM moneyline markets for matching leagues (gamma) + books (CLOB, [redacted]). Match on start time (+-20 min) and team-name tokens.
Writes data/sharp_snaps.jsonl: one row per matched outcome per snapshot."""
import sys, json, time, re, math, datetime as dt
sys.path.insert(0,'/workspace/polyclaude-live/scripts'); import _paths, httpx
PK={'X-API-Key':open('/home/box/.polyclaude/pinnacle_guest_key.txt').read().strip()}  # Pinnacle public guest web key, kept out of the repo
PB='https://guest.api.arcadia.pinnacle.com/0.1'
SPORTS={4:'basketball',19:'hockey',15:'football',29:'soccer'}
TAGS=['nba','nhl','nfl','epl','la-liga','serie-a','bundesliga','ligue-1','ucl','uel','ncaab','cbb','ncaaf','cfb']
OUT='/workspace/polyclaude-live/research/2026-12-16-deep/data/sharp_snaps.jsonl'
LOOP=int(sys.argv[1]) if len(sys.argv)>1 else 300
STOP={'fc','cf','afc','sc','the','of','de','club','united','city','state','university','st','u'}
def toks(s): return {w for w in re.sub(r'[^a-z0-9 ]',' ',s.lower()).split() if w not in STOP and len(w)>1}
def iso(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00').replace(' ','T').replace('+00','+00:00') if s.endswith('+00') else s.replace('Z','+00:00').replace(' ','T')).timestamp()
def am2p(a): return 100/(a+100) if a>0 else -a/(-a+100)
def pinnacle():
    rows={}
    for sid in SPORTS:
        try:
            mu={m['id']:m for m in httpx.get(f'{PB}/sports/{sid}/matchups',params={'withSpecials':'false'},headers=PK,timeout=30).json()}
            mk=httpx.get(f'{PB}/sports/{sid}/markets/straight',params={'primaryOnly':'true'},headers=PK,timeout=30).json()
        except Exception as e: print('pin err',sid,repr(e)[:100],file=sys.stderr); continue
        for x in mk:
            if x.get('type')!='moneyline' or x.get('period')!=0 or x.get('status')!='open': continue
            m=mu.get(x['matchupId'])
            if not m or m.get('isLive') or m.get('parentId'): continue
            names={p['alignment']:p['name'] for p in m.get('participants',[])}
            pr={p['designation']:am2p(p['price']) for p in x['prices']}
            s=sum(pr.values())
            if s<=0 or len(pr)<2: continue
            rows[x['matchupId']]=dict(sport=SPORTS[sid],league=m['league']['name'],start=iso(m['startTime']),names=names,fair={k:v/s for k,v in pr.items()},vig=s-1,limit=max([l['amount'] for l in x.get('limits',[])] or [0]))
    return rows
def pm_markets():
    out=[]
    for tag in TAGS:
        try: r=httpx.get('https://gamma-api.polymarket.com/events',params={'tag_slug':tag,'active':'true','closed':'false','limit':100,'order':'startDate','ascending':'false'},timeout=30).json()
        except Exception: continue
        for e in r:
            for m in e.get('markets') or []:
                if m.get('sportsMarketType')!='moneyline' or m.get('closed') or not m.get('clobTokenIds'): continue
                gst=m.get('gameStartTime')
                if not gst: continue
                out.append(dict(tag=tag,ev=e['slug'],title=e.get('title'),q=m['question'],outs=json.loads(m['outcomes']),toks=json.loads(m['clobTokenIds']),start=iso(gst),cid=m['conditionId'],fee=m.get('feeType')))
    return out
def books(tids):
    B={}
    for i in range(0,len(tids),400):
        r=httpx.post('https://clob.polymarket.com/books',json=[{'token_id':t} for t in tids[i:i+400]],timeout=60); r.raise_for_status()
        for b in r.json(): B[b['asset_id']]=b
    return B
def best(b,side):
    lv=[(float(l['price']),float(l['size'])) for l in b.get(side,[])]
    if not lv: return None,0
    p=min(lv)[0] if side=='asks' else max(lv)[0]
    return p,sum(s for q,s in lv if q==p)
def once():
    P=pinnacle(); M=pm_markets(); now=time.time()
    pairs=[]
    for m in M:
        if m['start']<now: continue
        cand=[(k,v) for k,v in P.items() if abs(v['start']-m['start'])<=1200]
        tt=toks(re.split(r' - ',m['title'] or '')[0])
        for k,v in cand:
            if not all(len(tt&toks(n))>0 for n in v['names'].values()): continue   # both teams must appear in the PM event title
            # map each PM outcome to a Pinnacle designation
            mp={}
            for i,o in enumerate(m['outs']):
                if o.lower() in ('yes','no'):
                    # soccer style "Will X win?" -> the YES token maps to the team in the question; draw market
                    qt=toks(m['q'])
                    if 'draw' in m['q'].lower(): d='draw'
                    else:
                        sc={a:len(qt&toks(n)) for a,n in v['names'].items()}; d=max(sc,key=sc.get) if max(sc.values())>0 else None
                    if d is None or d not in v['fair']: break
                    mp[i]=(d,o.lower()=='yes')
                else:
                    sc={a:len(toks(o)&toks(n)) for a,n in v['names'].items()}
                    if max(sc.values())==0: break
                    d=max(sc,key=sc.get); mp[i]=(d,True)
            if len(mp)==len(m['outs']) and (len(set(d for d,_ in mp.values()))==len(mp) or all(o.lower() in ('yes','no') for o in m['outs'])):
                pairs.append((m,v,mp)); break
    tids=[t for m,_,_ in pairs for t in m['toks']]
    B=books(tids) if tids else {}
    with open(OUT,'a') as f:
        for m,v,mp in pairs:
            for i,t in enumerate(m['toks']):
                d,isyes=mp[i]; fair=v['fair'][d] if isyes else 1-v['fair'][d]
                b=B.get(t,{}); a,asz=best(b,'asks'); bd,bsz=best(b,'bids')
                f.write(json.dumps(dict(t=now,ev=m['ev'],cid=m['cid'],tok=t,out=m['outs'][i],q=m['q'],sport=v['sport'],league=v['league'],tts=m['start']-now,fair=round(fair,4),vig=round(v['vig'],4),limit=v['limit'],ask=a,asz=asz,bid=bd,bsz=bsz,fee=m['fee']))+'\n')
    print(time.strftime('%H:%M:%S'),'pin',len(P),'pm',len(M),'matched',len(pairs),file=sys.stderr,flush=True)
while True:
    try: once()
    except Exception as e: print('ERR',repr(e)[:200],file=sys.stderr,flush=True)
    time.sleep(LOOP)
