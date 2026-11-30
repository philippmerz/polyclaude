import json,httpx,sys
C={"ETH1600":"0xb7fe442c015c0eaf92728a9b6dd9154f9776e16edd82b4f11af02cf35e53a678","AAPL352L":"0xc65bc6d68beb2c75b4d822e7ddb62f5a6d5fd8b9f528503dbebd61c6c036abf8","META650H":"0xfa15858754270ce6cc0ff3c32d939d1832253db67e7bcc56e1e35477ca731c69","META620L":"0xe28e45d94bd83401b65a078e7d022fabb4582b1a66b1429fb781891b01bc8f4b","MSFT480L":"0xf9d2448efcccc8fdbb72108828c03a61026c41aaaba66ccc9ccf40de9296816b","PLTR177H":"0x6751537668e17682158da3a69156f0e1f197de9ac5c5465d6a26919ea0fc21a3","HOOD72.5H":"0x04ef2fe73d1cfff81ff43f15b1d0a990007636d124f911105dc83c1f4b5ef015","COIN100L":"0x97a6d24a0c0d335120d35a3bcb32d27aa59c09dbbe7e9dafa9f5806639f62745","MSTR85H":"0x9f118b346c1384cf901da468b08fd68d86d4f489da00ba634d2370baf6d5cd62"}
c=httpx.Client(timeout=30); out={}
for k,cid in C.items():
    m=c.get("https://gamma-api.polymarket.com/markets",params={"condition_ids":cid}).json()[0]
    tok=json.loads(m["clobTokenIds"]); 
    out[k]=dict(cid=cid,slug=m["slug"],q=m["question"],yes_tok=tok[0],no_tok=tok[1],end=m["endDate"],desc=m["description"],fs=m.get("feeSchedule"),tick=m.get("orderPriceMinTickSize"),minsz=m.get("orderMinSize"),neg=m.get("negRisk"),closed=m.get("closed"))
    if "rules" in sys.argv: print("=====",k,m["question"],m["endDate"],m.get("feeSchedule"),m.get("orderPriceMinTickSize"),m.get("orderMinSize"),m.get("negRisk")); print(m["description"])
json.dump(out,open("research/2026-11-30-niche-hunt/audit_legs.json","w"),indent=1)
