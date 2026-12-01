import openpyxl,re,csv,collections,json,sys
import numpy as np
CD=sys.argv[1] if len(sys.argv)>1 else '06'
RACE={'06':'70200','05':'70199'}[CD]
def norm(p,w,pr): return (re.sub(r'[^A-Z]','',p.upper()), w.zfill(2), pr.replace(' ','').upper().lstrip('0') or '0')
def early(f):
    wb=openpyxl.load_workbook(f,read_only=True); out=collections.defaultdict(collections.Counter); hdr=None
    for ws in wb.worksheets:
        parish=None
        for r in ws.iter_rows(values_only=True):
            r=list(r)
            if r and isinstance(r[0],str) and re.match(r'^[A-Z. ]+-\d\d$',r[0]): parish=r[0].rsplit('-',1)[0]; continue
            if parish and r and len(r)>=23 and r[3]==CD and isinstance(r[9],(int,float)):
                k=norm(parish,r[0],r[1])
                for name,v in zip(['TOT','W','B','O','M','F','D','R','N','OP','IN','OUT','INP','ABS'],r[9:23]): out[k][name]+=v or 0
    return out
def post(f):
    wb=openpyxl.load_workbook(f,read_only=True); out={}
    for ws in wb.worksheets:
        parish=None; cur=None
        for r in ws.iter_rows(values_only=True):
            r=[c for c in r if c not in (None,'')]
            if not r: continue
            if len(r)==1 and isinstance(r[0],str) and re.match(r'^[A-Z. ]+$',r[0]) and r[0] not in ('PAR',): parish=r[0]; continue
            m=re.match(r'^PAR \d+ W (\S+) P (\S+)$',str(r[0]))
            if m and parish: cur=norm(parish,m.group(1),m.group(2)); continue
            if r[0]=='# VOTING' and cur:
                v=[int(x) for x in r[1:17]]
                out[cur]=dict(TOT=v[0],W=v[1],B=v[2],O=v[3],D=v[4],R=v[8],N=v[12]); cur=None
    return out
res={}
with open(f'prec_{RACE}.csv') as fh:
    rd=csv.reader(fh); h=next(rd)
    for r in rd:
        if len(r)<5: continue
        k=norm(r[1],r[2],r[3]); vals=list(map(int,r[4:]))
        rep=sum(v for c,v in zip(h[4:],vals) if '(REP)' in c); dem=sum(v for c,v in zip(h[4:],vals) if '(DEM)' in c)
        res[k]=(rep,dem)
sen={}
with open('prec_67997.csv') as fh:
    rd=csv.reader(fh); next(rd)
    for r in rd:
        if len(r)<6: continue
        sen[norm(r[1],r[2],r[3])]=(int(r[5]),int(r[4]))
P=post('post1103.xlsx'); E12=early('2026_1212_ParishStats.xlsx'); E11=early('2026_1103_ParishStats.xlsx')
keys=[k for k in res if k in P and sum(res[k])>0]
print('precincts',len(res),'matched post',len(keys),'early12 keys',len(E12),'matched',sum(1 for k in E12 if k in res))
# fit: Rshare ~ fracB + fracD + fracR (weights = votes)
X=[];y=[];w=[]
for k in keys:
    p=P[k]; t=p['TOT']
    if t<20: continue
    X.append([1,p['B']/t,p['D']/t,p['R']/t]); rr,dd=res[k]; y.append(rr/(rr+dd)); w.append(rr+dd)
X=np.array(X);y=np.array(y);w=np.array(w)
W=np.sqrt(w); beta=np.linalg.lstsq(X*W[:,None],y*W,rcond=None)[0]
print('beta [c,B,D,R]',beta.round(3),'wR2',1-np.sum(w*(y-X@beta)**2)/np.sum(w*(y-np.average(y,weights=w))**2))
def comp(src):
    t=collections.Counter()
    for k,v in src.items():
        for a in ('TOT','W','B','D','R','N'): t[a]+=v[a]
    return {a:round(100*t[a]/t['TOT'],1) for a in ('W','B','D','R','N')}|{'n':t['TOT']}
print('Nov total electorate', comp({k:P[k] for k in keys}))
print('Nov early', comp({k:v for k,v in E11.items() if k in res}))
print('Dec early', comp({k:v for k,v in E12.items() if k in res}))
def pred(src,label):
    num=den=0; nums=0
    for k,v in src.items():
        if k not in res or k not in P or v['TOT']==0: continue
        p=P[k]; t=p['TOT']
        if t==0: continue
        rr,dd=res[k]; act=rr/(rr+dd) if rr+dd else 0.5
        d=np.array([0,v['B']/v['TOT']-p['B']/t,v['D']/v['TOT']-p['D']/t,v['R']/v['TOT']-p['R']/t])
        s=min(max(act+d@beta,0),1)
        num+=s*v['TOT']; den+=v['TOT']
        if k in sen and sum(sen[k]): sr,sd=sen[k]; nums+=(sr/(sr+sd)+d@beta)*v['TOT']
    print(label,'pred R two-party (House-R-combined base) %.3f | Senate base %.3f | n %d'%(num/den,nums/den,den))
pred(E11,'Nov early electorate')
pred(E12,'Dec early electorate')
pred({k:P[k] for k in keys},'Nov total (identity check)')
rr=sum(res[k][0] for k in res); dd=sum(res[k][1] for k in res)
sr=sum(sen[k][0] for k in res if k in sen); sd=sum(sen[k][1] for k in res if k in sen)
print('Nov actual House R comb %.3f, Senate R in district %.3f'%(rr/(rr+dd),sr/(sr+sd)))
# by parish & absentee share
for lab,src in (('Nov early',E11),('Dec early',E12)):
    t=collections.defaultdict(collections.Counter)
    for k,v in src.items():
        if k in res:
            for a in ('TOT','B','D','R','ABS'): t[k[0]][a]+=v[a]
    tt=sum(x['TOT'] for x in t.values()); ta=sum(x['ABS'] for x in t.values())
    print(lab,'ABS share %.1f%%'%(100*ta/tt))
    for p,x in sorted(t.items(),key=lambda z:-z[1]['TOT']): print('   %-22s n=%6d share=%.1f B%.1f D%.1f R%.1f abs%.0f'%(p,x['TOT'],100*x['TOT']/tt,100*x['B']/x['TOT'],100*x['D']/x['TOT'],100*x['R']/x['TOT'],100*x['ABS']/x['TOT']))
