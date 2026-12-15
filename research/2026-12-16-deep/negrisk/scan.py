"""Read-only negRisk scanner ([redacted]). Every loop: all active negRisk events -> books for every outcome.
Logs per event: buy-all-YES cost and buy-all-NO cost (payout N-1) at 5 and 20 shares, incl. taker fees.
Usage: scan.py [loops] [sleep_s]"""
import sys, os, json, time
sys.path.insert(0,'/workspace/polyclaude-live/research/2026-12-15-algo/copytrade')
from common import GAMMA, get_json, RateLimiter, client
FEE={'sports_fees_v3':.05,'sports_fees_v2':.05,'crypto_fees_v2':.01,'politics_fees':.01,'politics_elections_fees':.05,'tech_fees':.05,'finance_prices_fees':.05,'economics_fees':.01,'culture_fees':.01,'weather_fees':.01,'mentions_fees':.01,'zero_fees':0.0}
lim=RateLimiter(8)
OUT='/workspace/polyclaude-live/research/2026-12-16-deep/data/negrisk_scan.jsonl'
def _iso(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t))
def _walk(a,b,ev):
    off=0;got=[]
    while True:
        r=get_json(f'{GAMMA}/events',dict(active='true',closed='false',limit=100,offset=off,end_date_min=_iso(a),end_date_max=_iso(b)),lim)
        got+=r; off+=len(r)
        if len(r)<100: break
        if off>=1800:
            m=(a+b)/2; _walk(a,m,ev); _walk(m,b,ev); return
    ev+=got
def events():
    ev=[]; t=time.time()-30*86400; edges=[t+86400*d for d in (0,30,31,33,36,40,50,70,100,150,250,400,700,1500,4000)]
    for a,b in zip(edges[:-1],edges[1:]): _walk(a,b,ev)
    seen=set(); out=[]
    for e in ev:
        if e.get('negRisk') and e['id'] not in seen: seen.add(e['id']); out.append(e)
    return out
def books(tids):
    out={}
    for i in range(0,len(tids),400):
        lim.wait()
        r=client().post('https://clob.polymarket.com/books',json=[{'token_id':t} for t in tids[i:i+400]],timeout=60)
        r.raise_for_status()
        for b in r.json(): out[b['asset_id']]=b
    return out
def walk(levels,sh,side):
    lv=sorted(((float(l['price']),float(l['size'])) for l in levels),reverse=(side=='bid'))
    need=sh;cost=0.0
    for p,s in lv:
        t=min(s,need);cost+=t*p;need-=t
        if need<=1e-9: return cost
    return None
def run_once():
    ev=events(); legs=[]
    for e in ev:
        ms=[m for m in e.get('markets') or [] if m.get('active') and not m.get('closed') and m.get('clobTokenIds')]
        allm=e.get('markets') or []
        if len(ms)<2: continue
        legs.append((e,ms,len(allm)))
    tids=[]
    for e,ms,_ in legs:
        for m in ms:
            t=json.loads(m['clobTokenIds']); tids+=t
    B=books(tids); now=time.time(); rec=[]
    for e,ms,nall in legs:
        r=dict(t=now,slug=e.get('slug'),n=len(ms),nall=nall,aug=bool(e.get('negRiskAugmented') or e.get('enableNegRisk')),vol=e.get('volume'),liq=e.get('liquidity'))
        ok=True
        for sh in (5,20):
            yc=0;nc=0;fy=0;fn=0;good=True
            for m in ms:
                ty,tn=json.loads(m['clobTokenIds'])[:2]
                rate=FEE.get(m.get('feeType'),0.05) if m.get('feesEnabled') else 0.0
                by,bn=B.get(ty),B.get(tn)
                if not by or not bn: good=False;break
                cy=walk(by.get('asks',[]),sh,'ask'); cn=walk(bn.get('asks',[]),sh,'ask')
                if cy is None: yc=None
                elif yc is not None: yc+=cy; fy+=rate*sh*(cy/sh)*(1-cy/sh)
                if cn is None: nc=None
                elif nc is not None: nc+=cn; fn+=rate*sh*(cn/sh)*(1-cn/sh)
            if not good: ok=False;break
            r[f'yes{sh}']=None if yc is None else round((yc+fy)/sh,4)          # cost per set, payout 1
            r[f'no{sh}']=None if nc is None else round((nc+fn)/sh-(len(ms)-1),4) # cost minus payout N-1 per set
        if ok: rec.append(r)
    with open(OUT,'a') as f:
        for r in rec: f.write(json.dumps(r)+'\n')
    yes=[r for r in rec if r.get('yes5') is not None and r['yes5']<1]; no=[r for r in rec if r.get('no5') is not None and r['no5']<0]
    print(time.strftime('%H:%M:%S'),'events',len(rec),'yes<1:',len(yes),'no<0:',len(no),file=sys.stderr,flush=True)
    for r in sorted(yes,key=lambda r:r['yes5'])[:5]: print('  YES',r['slug'],r['n'],r['nall'],r['yes5'],r.get('yes20'),file=sys.stderr)
    for r in sorted(no,key=lambda r:r['no5'])[:5]: print('  NO ',r['slug'],r['n'],r['nall'],r['no5'],r.get('no20'),file=sys.stderr)
loops=int(sys.argv[1]) if len(sys.argv)>1 else 1; sl=float(sys.argv[2]) if len(sys.argv)>2 else 180
for i in range(loops):
    try: run_once()
    except Exception as ex: print('ERR',repr(ex)[:200],file=sys.stderr,flush=True)
    if i<loops-1: time.sleep(sl)
