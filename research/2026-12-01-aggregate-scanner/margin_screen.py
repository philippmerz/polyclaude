"""Screen every Polymarket US margin-of-victory bracket event against callthemap
(civicAPI aggregate of official state/county counts). Finds the bracket that contains
the current count margin and compares its ask to ~1. Screen only; verify each flag
against the official SOS and the event rules before acting."""
import json,re,urllib.request,time
H={'User-Agent':'Mozilla/5.0'}
ST={'alabama':'AL','alaska':'AK','arizona':'AZ','arkansas':'AR','california':'CA','colorado':'CO','connecticut':'CT','delaware':'DE','florida':'FL','georgia':'GA','hawaii':'HI','idaho':'ID','illinois':'IL','indiana':'IN','iowa':'IA','kansas':'KS','kentucky':'KY','louisiana':'LA','maine':'ME','maryland':'MD','massachusetts':'MA','michigan':'MI','minnesota':'MN','mississippi':'MS','missouri':'MO','montana':'MT','nebraska':'NE','nevada':'NV','new-hampshire':'NH','new-jersey':'NJ','new-mexico':'NM','new-york':'NY','north-carolina':'NC','north-dakota':'ND','ohio':'OH','oklahoma':'OK','oregon':'OR','pennsylvania':'PA','rhode-island':'RI','south-carolina':'SC','south-dakota':'SD','tennessee':'TN','texas':'TX','utah':'UT','vermont':'VT','virginia':'VA','washington':'WA','west-virginia':'WV','wisconsin':'WI','wyoming':'WY'}
def f(x):
    try: return float(x)
    except: return None
def rid(slug):
    m=re.match(r'([a-z]{2})-(\d{2})-house-margin-of-victory-2026$',slug)
    if m: return f'{m[1].upper()}-{m[2]}'
    m=re.match(r'([a-z-]+?)-(senate|governor)-(?:election-)?margin-of-victory',slug)
    if m and m[1] in ST: return ('SEN-' if m[2]=='senate' else 'GOV-')+ST[m[1]]
out=[]
for line in open('/tmp/events_slim.jsonl'):
    ev=json.loads(line); r=rid(ev['slug'])
    if not r or 'runoff' in ev['slug'] or 'first-round' in ev['slug']: continue
    try: d=json.load(urllib.request.urlopen(urllib.request.Request(f'https://www.callthemap.com/api/results/v1/race/{r}',headers=H),timeout=20))
    except Exception as e: out.append({'slug':ev['slug'],'err':str(e)}); continue
    c=d['candidates']; tot=d['total_votes'] or 1
    c=sorted(c,key=lambda x:-x['votes'])
    party={x['name'].split()[-1].lower():x['party'] for x in c}
    vd=sum(x['votes'] for x in c if x['party']=='D'); vr=sum(x['votes'] for x in c if x['party']=='R')
    md=100*(vd-vr)/tot  # D minus R share of all votes
    top2=100*(c[0]['votes']-(c[1]['votes'] if len(c)>1 else 0))/tot
    best=None
    for m in ev['markets']:
        if not m.get('acceptingOrders'): continue
        g=m['groupItemTitle']; who=g.split()[0].lower()
        p={'democrat':'D','republican':'R'}.get(who) or party.get(who)
        if not p: continue
        sm= md if p=='D' else -md
        if 'Wins' in g: lo,hi=0,999
        else:
            mm=re.search(r'(\d+)%?\s*-\s*(\d+)%',g); pl=re.search(r'(\d+)%\+',g); lt=re.search(r'<\s*(\d+)%',g)
            if mm: lo,hi=float(mm[1]),float(mm[2])
            elif pl: lo,hi=float(pl[1]),999
            elif lt: lo,hi=0,float(lt[1])
            else: continue
        if lo<=sm<hi:
            dist=min(sm-lo, hi-sm)
            if best is None or ('Wins' not in g): best=(g,dist,m.get('bestBid'),m.get('bestAsk'),json.loads(m['clobTokenIds'])[0])
    out.append({'slug':ev['slug'],'race':r,'md':round(md,3),'top2':round(top2,3),'tot':tot,'upd':d.get('updated_utc'),'pct':(d.get('reporting') or {}).get('percent_reporting'),'bracket':best,'vol':ev.get('volume')})
    time.sleep(0.15)
json.dump(out,open('margin_screen.json','w'),indent=1)
for o in out:
    b=o.get('bracket')
    if not b: print('NOMATCH',o.get('slug'),o.get('race'),o.get('md'),o.get('err','')); continue
    a=f(b[3]) or 1
    if a<=0.95 or b[1]<0.5: print(f"{o['slug']:<45} md={o['md']:>8} top2={o['top2']:>7} pct={o['pct']} upd={o['upd'][:10]} | {b[0]} dist={b[1]:.2f} bid={b[2]} ask={b[3]}")
