import json, math, time, urllib.request, statistics
def get(u): return json.load(urllib.request.urlopen(u))
def post(b): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",json.dumps(b).encode(),{"Content-Type":"application/json"})))
N=lambda x: 0.5*(1+math.erf(x/math.sqrt(2)))
now=time.time(); Tend=time.mktime((2027,1,1,1,0,0,0,0,0))  # 00:00 UTC = 01:00 CET (box local)
T=(Tend-now)/365/86400
S=get("https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd")['result']['index_price']
bs=get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option")['result']
def smile(exp):
    out={}
    for x in bs:
        n=x['instrument_name'].split('-')
        if n[1]==exp and x.get('mark_iv'):
            k=float(n[2]); 
            if (n[3]=='C' and k>=S) or (n[3]=='P' and k<S): out[k]=x['mark_iv']/100
    return out
def iv_at(sm,k):
    ks=sorted(sm); 
    if k<=ks[0]: return sm[ks[0]]
    if k>=ks[-1]: return sm[ks[-1]]
    for a,b in zip(ks,ks[1:]):
        if a<=k<=b: return sm[a]+(sm[b]-sm[a])*(k-a)/(b-a)
s1,s2=smile("25DEC26"),smile("29JAN27")
t1=(time.mktime((2026,12,25,9,0,0,0,0,0))-now)/365/86400; t2=(time.mktime((2027,1,29,9,0,0,0,0,0))-now)/365/86400
res={"S_btc":S,"T_years":T,"btc":{},"hype":{}}
for H in [40000,45000,50000,55000,60000,65000,70000,75000]:
    v1,v2=iv_at(s1,H),iv_at(s2,H)
    w1,w2=v1*v1*t1,v2*v2*t2; w=w1+(w2-w1)*(T-t1)/(t2-t1); v=math.sqrt(w/T)
    p=2*N(-abs(math.log(H/S))/(v*math.sqrt(T)))
    res["btc"][H]=(round(v,3),round(p,4))
# HYPE realized vol (30d daily, HL)
k=post({"type":"candleSnapshot","req":{"coin":"HYPE","interval":"1h","startTime":int((now-30*86400)*1000)}})
c=[float(x['c']) for x in k]; r=[math.log(b/a) for a,b in zip(c,c[1:])]
rv=statistics.pstdev(r)*math.sqrt(24*365); Sh=c[-1]
v=rv*1.1  # small premium for jumps
res["S_hype"]=Sh; res["hype_rv30"]=round(rv,3)
for H in [50,55,60,65,70,75,80]:
    res["hype"][H]=round(2*N(-abs(math.log(H/Sh))/(v*math.sqrt(T))),4)
json.dump(res,open("blind_fair.json","w"),indent=1); print(json.dumps(res,indent=1))
