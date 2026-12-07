# Price-blind mechanical fairs for HL HIP-4 crypto/commodity outcomes.
# Inputs: underlying perp marks + vol (Deribit DVOL for BTC/ETH, 14d realized for others). Does NOT read any outcome book.
import json,requests,math,time,datetime as dt
from statistics import pstdev
H="https://api.hyperliquid.xyz/info"
spot=json.loads(open('research/2026-12-08-n1/spot.json').read())
def rv(coin,days=14):
    now=int(time.time()*1000)
    c=requests.post(H,json={"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":now-days*86400000,"endTime":now}},timeout=20).json()
    cl=[float(k["c"]) for k in c]
    r=[math.log(b/a) for a,b in zip(cl,cl[1:])]
    return pstdev(r)*math.sqrt(24*365)
vol={"BTC":0.773,"ETH":0.821}
for k in ["HYPE","SOL","xyz:CL","xyz:ANT","xyz:XYZ100"]:
    try: vol[k]=rv(k)
    except Exception as e: print("rv fail",k,e)
# realized BTC/ETH for comparison
for k in ["BTC","ETH"]: vol[k+"_rv"]=rv(k)
print({k:round(v,3) for k,v in vol.items()})
N=lambda x:0.5*(1+math.erf(x/math.sqrt(2)))
def T(t):
    e=dt.datetime.strptime(t,"%Y%m%d-%H%M").replace(tzinfo=dt.timezone.utc)
    return max((e-dt.datetime.now(dt.timezone.utc)).total_seconds(),1)/(365*86400)
def p_above(S,K,s,t): 
    return 1-N(math.log(K/S)/(s*math.sqrt(t))+0.5*s*math.sqrt(t))
def p_touch(S,K,s,t):
    # exact GBM barrier-hit prob, martingale price (log drift nu=-s^2/2)
    nu=-0.5*s*s; b=math.log(K/S); st=s*math.sqrt(t)
    if K>S:  # P(max>=K)
        return N((-b+nu*t)/st)+(S/K)*N((-b-nu*t)/st)
    return N((b-nu*t)/st)+(S/K)*N((b+nu*t)/st)
d=json.load(open('/tmp/hl_outcomes.json'))
rows=[]
for o in d['outcomes']:
    kv=dict(x.split(':',1) for x in o['description'].split('|') if ':' in x)
    perp=kv.get('perp') or kv.get('underlying')
    if not perp or perp not in spot: continue
    S=spot[perp]; s=vol.get(perp)
    if o['name'] in('template:binaryPrice','Recurring'):
        K=float(kv.get('threshold') or kv.get('targetPrice')); t=T(kv.get('time') or kv['expiry'])
        f=p_above(S,K,s,t)
    elif o['name']=='template:priceTouch':
        K=float(kv['target']); t=T(kv['time']); f=p_touch(S,K,s,t)
    elif o['name']=='template:scalarPrice':
        lo,hi=float(kv['low']),float(kv['high']); t=T(kv['time']); K=(lo,hi)
        f=None  # scalar payoff = clip((P-lo)/(hi-lo)); expected value
        import random
        n=20000; acc=0
        for i in range(n):
            z=random.gauss(0,1); P=S*math.exp(-0.5*s*s*t+s*math.sqrt(t)*z)
            acc+=min(1,max(0,(P-lo)/(hi-lo)))
        f=acc/n
    else: continue
    rows.append(dict(outcome=o['outcome'],name=o['name'],perp=perp,K=K,days=round(t*365,2),S=S,vol=round(s,3),fair=round(f,4),desc=o['description'][:120]))
json.dump(rows,open('research/2026-12-08-n1/blind_fairs.json','w'),indent=1)
print(len(rows),"fairs written",dt.datetime.now().isoformat())
