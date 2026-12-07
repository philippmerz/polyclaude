import json,sys
d=json.load(open('raw_events.json'))
d=[e for e in d if isinstance(e,dict)]
want=sys.argv[1:]
for e in d:
    if e['slug'] in want:
        print("=====",e['title'],e['slug'],"end",e['endDate'])
        print((e.get('description') or '')[:1500])
        for m in e.get('markets',[]):
            print("  -",m.get('groupItemTitle') or m.get('question'),"| liq",round(float(m.get('liquidity') or 0)),"| end",(m.get('endDate') or '')[:10], "| closed",m.get('closed'))
