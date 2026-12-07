# O21 PM "<TICKER> above $K on Dec 11" vs listed-options digital probabilities (Nasdaq public option chain, Dec 11 expiry).
# Fair = -dC/dK from call mids (central difference over adjacent listed strikes), cross-checked with puts. Written BEFORE reading PM books.
import requests, json, sys, math
H={'User-Agent':'Mozilla/5.0','Accept':'application/json'}
def chain(tk):
    r=requests.get(f'https://api.nasdaq.com/api/quote/{tk}/option-chain',params={'assetclass':'stocks','limit':400,'fromdate':'2026-12-11','todate':'2026-12-11','excode':'oprac','callput':'callput','money':'all','type':'all'},headers=H,timeout=30).json()
    rows=r['data']['table']['rows']; last=r['data'].get('lastTrade')
    out=[]
    for x in rows:
        try:
            k=float(x['strike']); cb=float(x['c_Bid']); ca=float(x['c_Ask']); pb=float(x['p_Bid']) if x['p_Bid'] not in ('--',None) else 0.0; pa=float(x['p_Ask'])
        except Exception: continue
        out.append((k,(cb+ca)/2,(pb+pa)/2,ca-cb,pa-pb))
    return last,sorted(out)
def digital(ch,K):
    ks=[c[0] for c in ch]
    # pick nearest strikes below/above K
    lo=max([c for c in ch if c[0]<=K],key=lambda c:c[0],default=None); hi=min([c for c in ch if c[0]>K],key=lambda c:c[0],default=None)
    if lo is None or hi is None: return None
    # digital at K approx by call spread lo->hi (prob S>mid) ; use put spread too
    pc=(lo[1]-hi[1])/(hi[0]-lo[0]); pp=1-(hi[2]-lo[2])/(hi[0]-lo[0])
    return round((pc+pp)/2,4), round(pc,4), round(pp,4), (lo[0],hi[0])
tickers=sys.argv[1:] or ['NVDA','TSLA','META','MU','AAPL','MSFT','AMZN','GOOGL']
res={}
for tk in tickers:
    try:
        last,ch=chain(tk)
    except Exception as e:
        print(tk,'ERR',e); continue
    ev=requests.get('https://gamma-api.polymarket.com/events',params={'slug':f'{tk.lower()}-above-on-december-11-2026'}).json()
    if not ev: print(tk,'no PM event'); continue
    strikes=[float(m['groupItemTitle'].replace('$','').replace(',','')) for m in ev[0]['markets']]
    res[tk]={'last':last,'fair':{}}
    for K in strikes:
        # PM: close > K. Digital at K needs strikes straddling K; use K-step..K+step centered
        d=digital(ch,K-0.01)
        res[tk]['fair'][K]=d
    print(tk,last,{k:(v[0] if v else None) for k,v in res[tk]['fair'].items()})
json.dump(res,open('opt_fairs.json','w'),indent=1,default=str)
