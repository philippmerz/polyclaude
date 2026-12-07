# Step 1: fairs from Polymarket consensus (mid) for HL HIP-4 sports/FOMC legs; written BEFORE HL books are read.
# Step 2 (--books): pull HL books and compare.
import requests,json,sys,difflib,time,datetime as dt
G="https://gamma-api.polymarket.com"; H="https://api.hyperliquid.xyz/info"
d=json.load(open('/tmp/hl_outcomes.json')); O={o['outcome']:o for o in d['outcomes']}
S=json.load(open('research/2026-12-08-n2/pm_search.json'))
manual={198:None,199:'uefa-champions-league-2027-champion-20260701202025549',200:'pro-football-2027-champion-20260729185915366',430:'nba-2027-champion',545:'fed-decision-in-december-20260729232808632',810:'zuffa-fury-joshu-2026-12-11'}
def pm_event(slug):
    e=requests.get(G+"/events",params={"slug":slug},timeout=20).json()
    return e[0] if e else None
def norm(s): return s.lower().replace('fc ','').replace(' fc','').replace('afc','').strip()
fairs=[]
if '--books' not in sys.argv:
    slugs=set(v[0][0] for v in S.values() if v)
    for q in d['questions']:
        kv=dict(x.split(':',1) for x in q['description'].split('|') if ':' in x)
        slug=manual.get(q['question'])
        if slug is None and 'participantA' in kv:
            a,b=norm(kv['participantA']),norm(kv['participantB'])
            for k,v in S.items():
                if v and all(w.lower() in (kv['participantA']+' '+kv['participantB']).lower() for w in k.split()[:1]) and v[0][0].split('-')[0] in('ucl','uel','zuffa') and v[0][1]==kv.get('scheduledStart','')[:4]+'-'+kv.get('scheduledStart','')[4:6]+'-'+kv.get('scheduledStart','')[6:8]:
                    slug=v[0][0]; break
        if not slug: continue
        e=pm_event(slug)
        if not e: continue
        mk=[(m.get('groupItemTitle') or m['question'],m) for m in e['markets'] if not m.get('closed')]
        for n in q['namedOutcomes']:
            o=O.get(n); 
            if not o: continue
            nm=o['description'].replace('participant:','') or ('Draw' if 'Draw' in o['name'] else o['name'].replace('template:policyRate',''))
            if 'Draw' in o['name']: nm='Draw'
            names=[t for t,_ in mk]
            # map policy legs
            alias={'NoChange':'No change','Decrease':'decrease','Increase':'increase'}
            target=alias.get(nm,nm)
            best=None;sc=0
            for t,m in mk:
                r=difflib.SequenceMatcher(None,norm(target),norm(t)).ratio()
                if norm(target) in norm(t) or norm(t) in norm(target): r+=0.5
                if r>sc: sc,best=r,(t,m)
            if not best or sc<0.6: continue
            t,m=best
            bb,ba=m.get('bestBid'),m.get('bestAsk')
            if bb is None or ba is None: continue
            fairs.append(dict(question=q['question'],outcome=n,hl_name=nm,pm_slug=slug,pm_title=t,pm_bid=float(bb),pm_ask=float(ba),fair=round((float(bb)+float(ba))/2,4),score=round(sc,2)))
    json.dump(fairs,open('research/2026-12-08-n2/fairs_pm.json','w'),indent=1)
    print(len(fairs),"fairs at",dt.datetime.now().isoformat())
    for f in fairs: print(f['question'],f['hl_name'],'<-',f['pm_title'][:50],f['fair'],f['score'])
else:
    fairs=json.load(open('research/2026-12-08-n2/fairs_pm.json'))
    for f in fairs:
        bk={}
        for side in (0,1):
            b=requests.post(H,json={"type":"l2Book","coin":f"#{10*f['outcome']+side}"},timeout=20).json()
            lv=b.get('levels',[[],[]]) if b else [[],[]]
            bk[side]=([(float(x['px']),float(x['sz'])) for x in lv[0][:3]],[(float(x['px']),float(x['sz'])) for x in lv[1][:3]])
        yb=[p for p,_ in bk[0][0][:1]]+[1-p for p,_ in bk[1][1][:1]]
        ya=[p for p,_ in bk[0][1][:1]]+[1-p for p,_ in bk[1][0][:1]]
        f['hl_bid']=max(yb) if yb else None; f['hl_ask']=min(ya) if ya else None; f['hl_book']=bk
        be=(f['fair']-f['hl_ask']) if f['hl_ask'] else None; se=(f['hl_bid']-f['fair']) if f['hl_bid'] else None
        fl='**' if max(be or -1,se or -1)>=0.04 else ''
        print(f"{fl}{f['question']} {f['hl_name'][:22]:22} PM {f['pm_bid']:.3f}/{f['pm_ask']:.3f} HL {f['hl_bid'] and round(f['hl_bid'],3)}/{f['hl_ask'] and round(f['hl_ask'],3)} buyE={be and round(be,3)} sellE={se and round(se,3)} depth={bk[0][1][:1]} {bk[1][1][:1]}")
        time.sleep(0.05)
    json.dump(fairs,open('research/2026-12-08-n2/xvenue_books.json','w'),indent=1)
