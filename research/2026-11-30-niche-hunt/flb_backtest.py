"""Price-history calibration backtest on resolved one-off PM binaries (no series).
Entry at scheduled endDate - k days (no lookahead: market must still be open then).
Cluster-robust SE by event (bootstrap). Fee = takerBaseFee/1e4 * min(p,1-p) + half-spread proxy."""
import json, datetime as dt, re, random, sys, collections, math
K=[float(x) for x in (sys.argv[1] if len(sys.argv)>1 else "1,3,7,14,30").split(",")]
M={m["id"]:m for m in json.load(open("closed_5k.json"))}
H={}
for l in open("hist_all.jsonl"):
    r=json.loads(l); 
    if r["h"]: H[r["id"]]=r["h"]
def ts(t):
    try: return dt.datetime.fromisoformat(t.replace("Z","+00:00").replace(" ","T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
    except: return None
DEADLINE=re.compile(r"\b(by|before|until|in (january|february|march|april|may|june|july|august|september|october|november|december|20\d\d|q[1-4]))\b|by end of|by \.\.\.|\?$",re.I)
def cat(q,ev):
    s=(q+" "+(ev or "")).lower()
    if re.search(r"\b(vs\.?|win the|champion|cup|league|nba|nfl|mlb|nhl|ufc|f1|grand prix|open|masters|series|bowl|playoff|mvp|draft|transfer|sign with)\b",s): return "sports"
    if re.search(r"bitcoin|btc|ethereum|eth\b|solana|xrp|crypto|token|fdv|airdrop|coin|price of|above \$|below \$|hit \$|reach \$|market cap|ipo|stock|s&p|nasdaq",s): return "crypto/fin"
    if re.search(r"election|president|senate|house|governor|mayor|prime minister|parliament|vote|party|trump|biden|minister|congress|nominee|poll|approval",s): return "politics"
    if re.search(r"war|ceasefire|invade|strike|israel|iran|ukraine|russia|china|military|attack|nuclear|missile|troops",s): return "geopol"
    if re.search(r"tweet|post|say|mention|elon|musk",s): return "social"
    if re.search(r"temperature|weather|hurricane|earthquake|snow|rain",s): return "weather"
    if re.search(r"openai|gpt|ai\b|model|anthropic|google|apple|release|launch|announce",s): return "tech"
    return "other"
def deadline(q):
    return bool(re.search(r"\b(by|before)\b .*(\d{4}|january|february|march|april|may|june|july|august|september|october|november|december|\?)",q,re.I))
rows=[]
for mid,h in H.items():
    m=M.get(mid)
    if not m: continue
    op=[float(x) for x in json.loads(m["outcomePrices"])]
    yes=1 if op[0]==1.0 else 0
    end=ts(m["endDate"] or ""); close=ts(m["closedTime"] or "") or end; created=ts(m["createdAt"] or "")
    if not end or not created: continue
    fee=(m.get("takerBaseFee") or 0)/1e4
    for k in K:
        t=min(end,close+1e9)-k*86400
        if t>close or t<created+86400: continue
        pts=[p for (tt,p) in h if tt<=t]
        if not pts: continue
        last=[(tt,p) for (tt,p) in h if tt<=t][-1]
        if t-last[0]>3*86400: continue
        p=last[1]
        rows.append(dict(id=mid,k=k,p=p,yes=yes,fee=fee,ev=m.get("ev_slug") or mid,cat=cat(m["question"],m.get("ev_title")),dl=deadline(m["question"]),neg=bool(m.get("negRisk")),end=end,vol=m.get("volumeNum") or 0,q=m["question"]))
json.dump(rows,open("flb_rows.json","w"))
print("rows",len(rows))
