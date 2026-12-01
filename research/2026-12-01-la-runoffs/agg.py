import openpyxl,sys,json,collections
def agg(f):
    wb=openpyxl.load_workbook(f,read_only=True)
    hdr=None; tot=collections.defaultdict(lambda: collections.Counter()); par=collections.defaultdict(lambda: collections.Counter())
    for ws in wb.worksheets:
        parish=None
        for r in ws.iter_rows(values_only=True):
            r=list(r)
            if r and r[0]=='WD': hdr=r; continue
            if r and isinstance(r[0],str) and '-' in r[0] and r[0][-2:].isdigit() and all(c in (None,'') for c in r[1:]): parish=r[0]; continue
            if hdr and r and isinstance(r[0],str) and r[0] not in ('SUM',) and len(r)>=25 and isinstance(r[9],(int,float)):
                cg=r[3]
                keys=['TOT','WHITE','BLACK','OTH_R','MALE','FEMALE','DEM','REP','NOP','OTH_P','IN','OUT','INPER','ABS']
                for k,v in zip(keys,r[9:23]): tot[cg][k]+=v or 0; par[(cg,parish)][k]+=v or 0
    return tot,par
for f in sys.argv[1:]:
    t,p=agg(f)
    print('==',f)
    for cg in sorted(t):
        c=t[cg]; n=c['TOT']
        print(cg,n,'W%.1f B%.1f | D%.1f R%.1f N%.1f'%(100*c['WHITE']/n,100*c['BLACK']/n,100*c['DEM']/n,100*c['REP']/n,100*c['NOP']/n))
    json.dump({f'{k[0]}|{k[1]}':v for k,v in p.items()},open(f+'.parish.json','w'))
