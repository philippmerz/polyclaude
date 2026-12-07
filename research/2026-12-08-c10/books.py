import httpx,json
c=httpx.Client(timeout=30)
slugs=["what-will-the-bitcoin-implied-volatility-index-hit-by-december-31-2026","what-will-the-ethereum-implied-volatility-index-hit-by-december-31-2026","what-will-the-bitcoin-volatility-index-hit-in-2026","what-value-will-total-crypto-market-cap-hit-in-2026-20260721191725233","what-will-hyperliquid-hip-3-open-interest-reach-2026","how-high-will-bitcoins-fee-share-get-in-december-2026","will-the-aave-usdc-yield-hit-in-2026","will-pumpswap-monthly-volume-hit-in-2026","will-fomo-fees-hit-in-2026","will-stablecoins-hit-500b-before-2027","will-usdt-market-cap-hit-by-december-31","will-usdc-hit-50-of-usdt-market-cap-by-december-31","will-united-stables-hit-4b-in-2026","stablecoins-depeg-before-2027","will-bitcoin-dominance-hit-70-before-2027","will-el-salvador-hold-1b-of-btc-by-by"]
for s in slugs:
    try: e=c.get("https://gamma-api.polymarket.com/events",params={"slug":s}).json()[0]
    except Exception as ex: print('ERR',s,ex); continue
    for m in e['markets']:
        if m.get('closed'): continue
        try: toks=json.loads(m['clobTokenIds'])
        except Exception: continue
        row=[]
        for name,t in zip(json.loads(m['outcomes']),toks):
            b=c.get("https://clob.polymarket.com/book",params={"token_id":t}).json()
            a=sorted([(float(x['price']),float(x['size'])) for x in b.get('asks',[])])[:2]
            row.append(f"{name} ask {a}")
        print(f"{m['question'][:62]:62s} | {' | '.join(row)} | uma={m.get('umaResolutionStatus')}")
