import re,html,sys,json
def parse(path):
    t=open(path).read()
    tables=re.findall(r'<table[^>]*>(.*?)</table>',t,flags=re.S)
    res=[]
    for tb in tables:
        hdr=[html.unescape(re.sub('<[^>]+>','',h)).strip() for h in re.findall(r'<th[^>]*>(.*?)</th>',tb,flags=re.S)]
        if 'US' not in hdr: continue
        ui=hdr.index('US')
        rows=[]
        for r in re.findall(r'<tr[^>]*>(.*?)</tr>',tb,flags=re.S):
            cells=[html.unescape(re.sub('<[^>]+>','',c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>',r,flags=re.S)]
            if len(cells)>ui: rows.append((cells[0],cells[ui]))
        res.append((hdr[:4],rows))
    return res
tracks={'Brenda Lee':'2EjXfH91m7f8HiJN1yQg97','Bobby Helms':'7vQbuQcyTflfCIOu3Uzzya','Mariah Carey':'0bYg9bo50gSsH3LtXe2SQn','Wham':'2FRnf9qhLbvw8fu4IBXx78'}
for n,tid in tracks.items():
    for hdr,rows in parse(f'/tmp/kw_{tid}.html'):
        print(n,hdr,len(rows)); 
        for d,v in rows[:6]: print('   ',d,v)
        sel=[(d,v) for d,v in rows if d.startswith('2025/12/0') or d.startswith('2025/12/1') or d.startswith('2025/11/2')]
        for d,v in sel[:20]: print('  LY',d,v)
print('---- daily US last 12 days')
for n,tid in tracks.items():
    tabs=parse(f'/tmp/kw_{tid}.html')
    rows=tabs[1][1]
    print(n,[ (d[5:],v.split('(')[-1].rstrip(')')) for d,v in rows if d.startswith('2026/1')][-12:])
