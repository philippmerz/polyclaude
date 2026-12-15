
"""Build point-in-time snapshot rows for the calibration study (WS2) from cached Gamma + 12h price histories.
Only information available at snapshot time t is used as features; the label is the final resolution.
Final volume is NOT used as a feature (it is look-ahead); the >=$5k-volume universe filter is a known selection."""
import json, re, datetime as dt, numpy as np, collections
R='/workspace/polyclaude-live/research/2026-11-30-niche-hunt/'
M={x['id']:x for x in json.load(open(R+'closed_5k.json'))}
def P(s):
    if not s: return None
    try: return dt.datetime.fromisoformat(s.replace('Z','+00:00').replace(' ','T')[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: return None
evsize=collections.Counter(x['ev_slug'] for x in M.values())
CATS_SPORTS=('sports',r'\b(beat|vs\.?|match|game|cup|league|championship|nba|nfl|nhl|mlb|ufc|fc|open|win|grand prix|o/u|spread)\b')
CATS=[
      ('politics',r'(election|president|prime minister|senate|parliament|party|vote|governor|trump|congress|minister|referendum)'),
      ('crypto',r'(bitcoin|ethereum|solana|crypto|token|btc|eth|airdrop|fdv|coin)'),
      ('geo',r'(war|ceasefire|strike|invade|israel|iran|russia|ukraine|china|military|nato)'),
      ('econ',r'(fed|rate|cpi|inflation|gdp|recession|tariff|unemployment|bps)'),
      ('tech',r'(openai|gpt|ai |model|apple|google|tesla|spacex|launch|release)'),
      ('culture',r'(album|movie|box office|song|billboard|oscar|grammy|netflix|spotify|tweet|post)'),CATS_SPORTS]
def cat(q):
    ql=q.lower()
    for c,p in CATS:
        if re.search(p,ql): return c
    return 'other'
CUTOFF=dt.datetime(2026,11,28,tzinfo=dt.timezone.utc).timestamp()  # dump ends 1 Dec: drop markets that could only appear because they resolved EARLY
rows=[]
HZ=[1,3,7,14,30,60]
for line in open(R+'hist_all.jsonl'):
    o=json.loads(line); x=M.get(o['id'])
    if not x: continue
    try: y=1 if float(json.loads(x['outcomePrices'])[0])>0.5 else 0
    except Exception: continue
    end=P(x['endDate']); cl=P(x['closedTime']) or end; cr=P(x['createdAt'])
    if not end or not cl or not cr: continue
    if end>CUTOFF: continue
    h=np.array(o['h'],dtype=float)
    if len(h)<3: continue
    q=x['question']; fs=x.get('feeSchedule') or {}
    deadline=int(bool(re.search(r'\b(by|before)\b',q.lower())))
    for hz in HZ:
        t=end-hz*86400
        if t>=cl-6*3600 or t<cr+86400: continue   # must still be open (no look-ahead on early resolution)
        i=np.searchsorted(h[:,0],t,side='right')-1
        if i<1 or t-h[i,0]>86400: continue
        p=h[i,1]
        if not (0.02<=p<=0.98): continue
        j=np.searchsorted(h[:,0],t-7*86400,side='right')-1
        p7=h[max(j,0),1]
        seg=h[max(0,i-14):i+1,1]
        rows.append(dict(id=o['id'],ev=x['ev_slug'],t=t,cl=cl,hz=hz,p=p,dp7=p-p7,vol_p=float(np.std(np.diff(seg))) if len(seg)>2 else 0.0,
                         age=(t-cr)/86400,evn=evsize[x['ev_slug']],neg=int(bool(x.get('negRisk'))),deadline=deadline,cat=cat(q),
                         end=end,cid=x['conditionId'],rate=float(fs.get('rate') or 0),expo=float(fs.get('exponent') or 1),y=y,lock=(cl-t)/86400))
print(len(rows), len({r['id'] for r in rows}))
json.dump(rows,open('data_local/calib_rows.json','w'))
c=collections.Counter(r['cat'] for r in rows); print(c)
