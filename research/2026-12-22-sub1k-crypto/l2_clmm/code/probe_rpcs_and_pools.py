import requests, json, time

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
S = requests.Session()
S.headers.update({"Accept": "application/json", "User-Agent": "polyclaude-research/1.0"})

def rpc_call(url, method, params, timeout=12):
    r = S.post(url, json={"jsonrpc":"2.0","method":method,"params":params,"id":1}, timeout=timeout)
    return r.json()

# 1. Test Arbitrum archive RPC candidates for 365d back (Dec 2025, ts ~ 1766368800)
print("=== ARBITRUM ARCHIVE RPC CANDIDATES ===")
arb_candidates = [
    ("arb_1rpc", "https://1rpc.io/arb"),
    ("arb_subquery", "https://arbitrum.rpc.subquery.network/public"),
    ("arb_nodies", "https://arb-pokt.nodies.app"),
    ("arb_therpc", "https://arbitrum.therpc.io"),
    ("arb_lava", "https://g.w.lavanet.xyz:443/gateway/arb1/rpc-http/f7ee0000000000000000000000000000"),
    ("arb_tatum", "https://arbitrum-one.gateway.tatum.io"),
    ("arb_drpc", "https://arbitrum.drpc.org"),
    ("arb_publicnode", "https://arbitrum-one-rpc.publicnode.com"),
]
for name, url in arb_candidates:
    try:
        res = rpc_call(url, "eth_blockNumber", [], timeout=8)
        if "result" not in res:
            print(f"{name:16s} no head: {str(res)[:70]}")
            continue
        bn = int(res["result"], 16)
        # Test 100M blocks back (~290d at 0.25s/blk)
        old = hex(bn - 100_000_000)
        b_old = rpc_call(url, "eth_getBlockByNumber", [old, False], timeout=8)
        ts_old = int(b_old["result"]["timestamp"], 16) if b_old.get("result") else 0
        c_old = rpc_call(url, "eth_call", [{"to":"0xC6962004f452bE9203591991D15f6b388e09E8D0","data":"0xf3058399"}, old], timeout=8)
        ok = "result" in c_old and len(c_old["result"]) > 2
        print(f"{name:16s} head={bn} old_ts={ts_old} arch_ok={ok} err={str(c_old.get('error',{}).get('message',''))[:60]}")
    except Exception as e:
        print(f"{name:16s} FAIL: {str(e)[:60]}")

# 2. Check Base archive depth (1 year back: target ts = now - 365*86400)
print("\n=== BASE ARCHIVE DEPTH (365D) ===")
for name, url in [("base_official", "https://mainnet.base.org"), ("base_drpc", "https://base.drpc.org")]:
    try:
        head = int(rpc_call(url, "eth_blockNumber", [])["result"], 16)
        ts_head = int(rpc_call(url, "eth_getBlockByNumber", [hex(head), False])["result"]["timestamp"], 16)
        target = ts_head - 365*86400
        # binary search
        lo, hi = 1, head
        for _ in range(30):
            mid = (lo + hi) // 2
            b = rpc_call(url, "eth_getBlockByNumber", [hex(mid), False])
            ts = int(b["result"]["timestamp"], 16)
            if ts < target: lo = mid + 1
            else: hi = mid
            if hi - lo <= 10: break
        blk_365 = lo
        c_old = rpc_call(url, "eth_call", [{"to":"0xd0b53D9277642d899DF5C87A3966A349A798F224","data":"0xf3058399"}, hex(blk_365)])
        c_slip = rpc_call(url, "eth_call", [{"to":"0xb2cc224c1c9feE385f8ad6a55b4d94E92359DC59","data":"0xf3058399"}, hex(blk_365)])
        print(f"{name:16s} blk_365d={blk_365} uni_ok={'result' in c_old} slip_ok={'result' in c_slip} err={str(c_old.get('error',{}).get('message',''))[:60]}")
    except Exception as e:
        print(f"{name:16s} FAIL: {str(e)[:60]}")

# 3. Check Slipstream selectors on Base WETH/USDC CL100 (0xb2cc224c1c9feE385f8ad6a55b4d94E92359DC59)
# Known selectors (verified keccak256):
# slot0() = 0x3850c7bd
# liquidity() = 0x1a686502
# stakedLiquidity() = 0x2a866801 (wait let's compute via eth_hash or sha3 or pure python keccak)
# Let's check if eth_utils / web3 / sha3 / pysha3 is installed, else use tiny pure-python keccak256
print("\n=== SLIPSTREAM ON-CHAIN STATE ===")
# Use python3 to compute keccak256? Let's check known selectors:
# slot0() 0x3850c7bd, liquidity() 0x1a686502, fee() 0xddca3f43, tickSpacing() 0xd0c93a7c
# feeGrowthGlobal0X128() 0xf3058399, feeGrowthGlobal1X128() 0x46141319
# gauge() 0xa6f19c84, stakedLiquidity() 0x765e827f?, rewardGrowthGlobalX128() 0x414842f8?
# Wait: let's test via node/cast/python! Check if cast or node is available, or implement keccak in 25 lines.
import subprocess
for tool in ["cast", "node"]:
    r = subprocess.run(["which", tool], capture_output=True, text=True)
    if r.returncode == 0:
        print(f"Found {tool}: {r.stdout.strip()}")

# 4. Fetch GeckoTerminal top pools for Base UniV3, Base Aerodrome Slipstream, Arbitrum Camelot V3 with 3.5s sleep
print("\n=== GECKOTERMINAL POOLS (SPACED) ===")
with open(f"{BASE_DIR}/data/gt_top_pools.json") as f:
    existing = json.load(f)
existing_keys = {(p["network"], p["dex"], p["address"]) for p in existing}

for net, dex in [("base", "uniswap-v3-base"), ("base", "aerodrome-slipstream"), ("arbitrum", "camelot-v3")]:
    for page in [1, 2]:
        time.sleep(3.5)
        url = f"https://api.geckoterminal.com/api/v2/networks/{net}/dexes/{dex}/pools?page={page}"
        r = S.get(url, timeout=15)
        if r.status_code != 200:
            print(f"WARN {net}/{dex} p{page}: {r.status_code}")
            break
        data = r.json().get("data", [])
        added = 0
        for p in data:
            a = p["attributes"]
            key = (net, dex, a["address"])
            if key not in existing_keys:
                existing.append({
                    "network": net, "dex": dex, "address": a["address"], "name": a["name"],
                    "reserve_usd": float(a.get("reserve_in_usd") or 0),
                    "vol_24h": float((a.get("volume_usd") or {}).get("h24") or 0),
                    "created_at": a.get("pool_created_at"),
                    "base_token": p["relationships"]["base_token"]["data"]["id"],
                    "quote_token": p["relationships"]["quote_token"]["data"]["id"],
                })
                existing_keys.add(key)
                added += 1
        print(f"  {net}/{dex} p{page}: +{added} pools")

with open(f"{BASE_DIR}/data/gt_top_pools.json", "w") as f:
    json.dump(existing, f, indent=2)

for net, dex in [("base", "uniswap-v3-base"), ("base", "aerodrome-slipstream"), ("arbitrum", "camelot-v3")]:
    sub = [p for p in existing if p["network"]==net and p["dex"]==dex]
    print(f"\n--- {net} / {dex} (n={len(sub)}) ---")
    for p in sorted(sub, key=lambda x: x["vol_24h"], reverse=True)[:12]:
        print(f"  {p['name']:30s} tvl={p['reserve_usd']:11,.0f} vol24h={p['vol_24h']:11,.0f} created={str(p['created_at'])[:10]} addr={p['address']}")
