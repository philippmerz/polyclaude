import requests, json, time

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
S = requests.Session()
S.headers.update({"Accept": "application/json", "User-Agent": "polyclaude-research/1.0"})

# 1. Discover exact DEX slugs on GeckoTerminal for arbitrum and base
for net in ["arbitrum", "base"]:
    r = S.get(f"https://api.geckoterminal.com/api/v2/networks/{net}/dexes?page=1", timeout=15)
    dexes = [d["id"] for d in r.json().get("data", [])]
    clmm_dexes = [d for d in dexes if any(k in d for k in ["uniswap", "aerodrome", "camelot", "pancake"])]
    print(f"{net} CLMM dexes:", clmm_dexes)
    time.sleep(0.5)

# 2. Fetch top pools (pages 1-3) for target DEXes
dex_queries = [
    ("arbitrum", "uniswap_v3_arbitrum"),
    ("arbitrum", "camelot-v3"),
    ("base", "uniswap-v3-base"),
    ("base", "aerodrome-slipstream"),
]

all_gt_pools = []
for net, dex in dex_queries:
    for page in [1, 2, 3]:
        url = f"https://api.geckoterminal.com/api/v2/networks/{net}/dexes/{dex}/pools?page={page}"
        r = S.get(url, timeout=15)
        if r.status_code != 200:
            print(f"WARN {net}/{dex} p{page}: {r.status_code} {r.text[:100]}")
            break
        data = r.json().get("data", [])
        if not data:
            break
        for p in data:
            a = p["attributes"]
            all_gt_pools.append({
                "network": net,
                "dex": dex,
                "address": a["address"],
                "name": a["name"],
                "reserve_usd": float(a.get("reserve_in_usd") or 0),
                "vol_24h": float((a.get("volume_usd") or {}).get("h24") or 0),
                "created_at": a.get("pool_created_at"),
                "base_token": p["relationships"]["base_token"]["data"]["id"],
                "quote_token": p["relationships"]["quote_token"]["data"]["id"],
            })
        time.sleep(0.6)

print(f"\nFetched {len(all_gt_pools)} GeckoTerminal pools")
with open(f"{BASE_DIR}/data/gt_top_pools.json", "w") as f:
    json.dump(all_gt_pools, f, indent=2)

for net, dex in dex_queries:
    sub = [p for p in all_gt_pools if p["network"]==net and p["dex"]==dex]
    print(f"\n=== {net} / {dex} (n={len(sub)}) ===")
    for p in sorted(sub, key=lambda x: x["vol_24h"], reverse=True)[:15]:
        print(f"  {p['name']:28s} tvl={p['reserve_usd']:11,.0f} vol24h={p['vol_24h']:11,.0f} created={str(p['created_at'])[:10]} addr={p['address']}")

# 3. Check 365-day archive depth and Slipstream / Algebra selectors
def eth_call(rpc, to, data, blk="latest"):
    r = S.post(rpc, json={"jsonrpc":"2.0","method":"eth_call","params":[{"to":to,"data":data},blk],"id":1}, timeout=15).json()
    return r

print("\n=== ARCHIVE 365D & ABI CHECK ===")
# Base head & 365d back (365*86400/2 = 15,768,000 blocks)
base_rpc = "https://mainnet.base.org"
b_head = int(S.post(base_rpc, json={"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}, timeout=10).json()["result"], 16)
b_365 = b_head - 15_768_000
b_ts_now = int(S.post(base_rpc, json={"jsonrpc":"2.0","method":"eth_getBlockByNumber","params":[hex(b_head),False],"id":1}, timeout=10).json()["result"]["timestamp"], 16)
b_ts_365 = int(S.post(base_rpc, json={"jsonrpc":"2.0","method":"eth_getBlockByNumber","params":[hex(b_365),False],"id":1}, timeout=10).json()["result"]["timestamp"], 16)
print(f"Base head={b_head} ({b_ts_now}) -365d={b_365} ({b_ts_365}) diff_days={(b_ts_now-b_ts_365)/86400:.1f}")

# Arbitrum head & 365d back (approx 0.25s/blk => 126M blocks, let's verify timestamp)
arb_rpc = "https://1rpc.io/arb"
a_head = int(S.post(arb_rpc, json={"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}, timeout=10).json()["result"], 16)
a_365 = a_head - 125_000_000
a_ts_now = int(S.post(arb_rpc, json={"jsonrpc":"2.0","method":"eth_getBlockByNumber","params":[hex(a_head),False],"id":1}, timeout=10).json()["result"]["timestamp"], 16)
a_ts_365 = int(S.post(arb_rpc, json={"jsonrpc":"2.0","method":"eth_getBlockByNumber","params":[hex(a_365),False],"id":1}, timeout=10).json()["result"]["timestamp"], 16)
r_arb_365 = eth_call(arb_rpc, "0xC6962004f452bE9203591991D15f6b388e09E8D0", "0xf3058399", hex(a_365))
print(f"Arb head={a_head} ({a_ts_now}) -125M={a_365} ({a_ts_365}) diff_days={(a_ts_now-a_ts_365)/86400:.1f} arch_ok={'result' in r_arb_365}")

# Test Aerodrome Slipstream selectors on WETH/USDC CL100 (0xb2cc224c1c9feE385f8ad6a55b4d94E92359DC59)
# gauge() = 0xa6f19c84, stakedLiquidity() = 0x521d8b5c?, rewardGrowthGlobalX128() = 0x05e733b0?
# Let's compute exact 4-byte keccak selectors using python hashlib or eth_abi/pycryptodome if available, or test known ones
try:
    from Crypto.Hash import keccak
    def sel(sig):
        k = keccak.new(digest_bits=256); k.update(sig.encode()); return "0x" + k.hexdigest()[:8]
except ImportError:
    sel = None
print("keccak available:", sel is not None)
if sel:
    slip_pool = "0xb2cc224c1c9feE385f8ad6a55b4d94E92359DC59"
    for sig in ["slot0()", "liquidity()", "stakedLiquidity()", "fee()", "tickSpacing()", "feeGrowthGlobal0X128()", "feeGrowthGlobal1X128()", "rewardGrowthGlobalX128()", "gauge()", "rewardRate()", "unstakedFee()"]:
        res = eth_call(base_rpc, slip_pool, sel(sig))
        ok = "result" in res and len(res["result"]) > 2
        val = res.get("result", "")[:34] if ok else res.get("error", {}).get("message", "")[:40]
        print(f"  Slipstream {sig:26s} {sel(sig)} ok={ok} val={val}")
    # Also check gauge contract if found
    g_res = eth_call(base_rpc, slip_pool, sel("gauge()"))
    if "result" in g_res and len(g_res["result"]) >= 66:
        gauge_addr = "0x" + g_res["result"][-40:]
        print("  Slipstream gauge:", gauge_addr)
        for sig in ["rewardRate()", "rewardGrowthInside(int24,int24,uint256)", "rewardToken()", "stakedLiquidity()", "periodFinish()"]:
            res = eth_call(base_rpc, gauge_addr, sel(sig))
            ok = "result" in res and len(res["result"]) > 2
            print(f"    Gauge {sig:26s} ok={ok} val={res.get('result','')[:40] if ok else ''}")
