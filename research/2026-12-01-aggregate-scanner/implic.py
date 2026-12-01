import json,re,sys,collections
sys.path.insert(0,'/workspace/polyclaude-live/scripts')
from pm_fees import fee_per_share
def f(x):
    try: return float(x)
    except: return None
E={}
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line); E[ev['slug']]=ev
def find(prefix):
    c=[s for s in E if s.startswith(prefix)]
    return c[0] if c else None
CH=[
 ('pro-football-2027-champion','pro-football-2027-afc-champion'),('pro-football-2027-champion','pro-football-2027-nfc-champion'),
 ('pro-football-2027-afc-champion','pro-football-team-to-advance-to-afc-championship-game'),('pro-football-2027-nfc-champion','pro-football-team-to-advance-to-nfc-championship-game'),
 ('pro-football-team-to-advance-to-afc-championship-game','pro-football-afc-team-to-advance-to-divisional-round'),('pro-football-team-to-advance-to-nfc-championship-game','pro-football-nfc-team-to-advance-to-divisional-round'),
 ('pro-football-afc-team-to-advance-to-divisional-round','nfl-team-to-make-postseason'),('pro-football-nfc-team-to-advance-to-divisional-round','nfl-team-to-make-postseason'),
]+[(f'pro-football-{c}-{d}-champion','nfl-team-to-make-postseason') for c in ('afc','nfc') for d in ('east','west','north','south')]+[
 ('nba-2027-champion','nba-2027-eastern-conference-champion'),('nba-2027-champion','nba-2027-western-conference-champion'),
 ('nba-2027-eastern-conference-champion','nba-playoffs-team-to-advance-to-eastern-conference-finals'),('nba-2027-western-conference-champion','nba-playoffs-team-to-advance-to-western-conference-finals'),
 ('nba-playoffs-team-to-advance-to-eastern-conference-finals','nba-playoffs-team-to-advance-to-eastern-conference-semifinals'),('nba-playoffs-team-to-advance-to-western-conference-finals','nba-playoffs-team-to-advance-to-western-conference-semifinals'),
 ('nba-playoffs-team-to-advance-to-eastern-conference-semifinals','nba-team-to-make-playoffs'),('nba-playoffs-team-to-advance-to-western-conference-semifinals','nba-team-to-make-playoffs'),
 ('nba-2026-27-eastern-conference-1-seed','nba-team-to-make-playoffs'),('nba-2026-27-western-conference-1-seed','nba-team-to-make-playoffs'),
 ('nhl-2027-champion','nhl-2027-eastern-conference-champion'),('nhl-2027-champion','nhl-2027-western-conference-champion'),
 ('nhl-2027-eastern-conference-champion','nhl-playoffs-team-to-advance-to-eastern-conference-finals'),('nhl-2027-western-conference-champion','nhl-playoffs-team-to-advance-to-western-conference-finals'),
 ('nhl-playoffs-team-to-advance-to-eastern-conference-finals','nhl-playoffs-eastern-conference-team-to-advance-to-second-round'),('nhl-playoffs-team-to-advance-to-western-conference-finals','nhl-playoffs-western-conference-team-to-advance-to-second-round'),
 ('nhl-playoffs-eastern-conference-team-to-advance-to-second-round','which-teams-will-make-the-nhl-playoffs'),('nhl-playoffs-western-conference-team-to-advance-to-second-round','which-teams-will-make-the-nhl-playoffs'),
 ('ncaa-football-2026-national-champion','ncaa-football-cfb-playoffs-team-to-make-semis'),('ncaa-football-cfb-playoffs-team-to-make-semis','ncaa-football-cfb-playoffs-team-to-make-quarters'),
 ('ncaa-football-cfb-playoffs-team-to-make-quarters','ncaa-football-team-to-make-college-football-playoffs'),('ncaa-football-cfb-playoff-top-4-seeds','ncaa-football-cfb-playoffs-team-to-make-quarters'),
 ('uefa-champions-league-2027-champion','uefa-champions-league-team-to-advance-to-2027-semis'),('uefa-champions-league-2027-2nd-place','uefa-champions-league-team-to-advance-to-2027-semis'),
 ('uefa-champions-league-team-to-advance-to-2027-semis','uefa-champions-league-team-to-advance-to-2027-quarters'),('uefa-champions-league-team-to-advance-to-2027-quarters','uefa-champions-league-team-to-advance-to-2027-round-of-16'),
 ('uefa-champions-league-league-phase-winner','uefa-champions-league-team-to-finish-top-8-in-league-phase'),('uefa-champions-league-team-to-finish-top-8-in-league-phase','uefa-champions-league-team-to-advance-to-2027-round-of-16'),
 ('epl-2027-champion','epl-team-to-qualify-for-the-2027-28-uefa-champions-league'),('serie-a-2027-champion','serie-a-team-to-qualify-for-the-2027-28-uefa-champions-league'),
 ('bundesliga-2027-champion','bundesliga-team-to-qualify-for-the-2027-28-uefa-champions-league'),('ligue-1-2027-champion','ligue-1-team-to-qualify-for-the-2027-28-uefa-champions-league'),
]
def norm(m):
    g=(m.get('groupItemTitle') or '').lower()
    if not g:
        g=(m.get('question') or '').lower()
    g=re.sub(r'^(will (the )?)','',g); g=re.sub(r'[^a-z0-9 ]','',g)
    return re.sub(r'\b(fc|cf|afc|the|sc|ac|club)\b','',g).strip()
def teams(ev):
    d={}
    for m in ev['markets']:
        if m.get('acceptingOrders') and f(m.get('bestAsk')) is not None: d[norm(m)]=m
    return d
out=[];missing=[]
for a,b in CH:
    sa,sb=find(a),find(b)
    if not sa or not sb: missing.append((a,b,sa,sb)); continue
    ta,tb=teams(E[sa]),teams(E[sb])
    # fuzzy: match if one key contained in the other
    for ka,ma in ta.items():
        kb=next((k for k in tb if k and ka and (k==ka or (len(ka)>3 and (ka in k or k in ka)))),None)
        if not kb: continue
        mb=tb[kb]
        bid_sub=f(ma.get('bestBid')) or 0; ask_sup=f(mb.get('bestAsk'))
        cost=ask_sup+(1-bid_sub)+fee_per_share(mb,ask_sup)+fee_per_share(ma,1-bid_sub)
        gap=1-cost
        if gap>-0.005: out.append((round(gap,3),sa,ka,bid_sub,sb,kb,ask_sup))
print('missing',missing)
out.sort(reverse=True)
for o in out[:40]: print(o)
print('n pairs flagged',len(out))
