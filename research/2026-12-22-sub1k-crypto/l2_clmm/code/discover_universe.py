import requests, json
from collections import Counter

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"

# 1. DefiLlama Yields pools for Arbitrum & Base CLMMs
r = requests.get("https://yields.llama.fi/pools", timeout=30)
pools = r.json()["data"]
target_projects = {"uniswap-v3", "aerodrome-slipstream", "camelot-v3"}
target_chains = {"Arbitrum", "Base"}
clmm = [p for p in pools if p.get("project") in target_projects and p.get("chain") in target_chains]
print(f"Total DefiLlama CLMM pools (Arb/Base, UniV3/AeroSlip/CamelotV3): {len(clmm)}")
print("By (chain, project):", Counter((p["chain"], p["project"]) for p in clmm))

with open(f"{BASE_DIR}/data/llama_clmm_pools.json", "w") as f:
    json.dump(clmm, f)

for (ch, proj) in sorted(set((p["chain"], p["project"]) for p in clmm)):
    sub = sorted([p for p in clmm if p["chain"]==ch and p["project"]==proj], key=lambda x: x.get("tvlUsd") or 0, reverse=True)
    print(f"\n--- {ch} / {proj} (count={len(sub)}) ---")
    for p in sub[:12]:
        tvl = p.get("tvlUsd") or 0
        ab = p.get("apyBase") or 0
        ar = p.get("apyReward") or 0
        print(f"  {p['symbol']:22s} tvl={tvl:11,.0f} apyBase={ab:6.1f}% apyRew={ar:6.1f}% meta={p.get('poolMeta')} id={p['pool'][:12]}")

# 2. Test archive eth_call on Arbitrum and Base RPCs
SLOT0 = "0x3850c7bd"
LIQ   = "0x1a686502"
FG0   = "0xf3058399"
FG1   = "0x46141319"

print("\n=== ARCHIVE ETH_CALL TEST ===")
arb_rpcs = [
    ("arb_publicnode", "https://arbitrum-one-rpc.publicnode.com"),
    ("arb_drpc", "https://arbitrum.drpc.org"),
    ("arb_official", "https://arb1.arbitrum.io/rpc"),
    ("arb_1rpc", "https://1rpc.io/arb"),
    ("arb_meowrpc", "https://arbitrum.meowrpc.com"),
]
for name, url in arb_rpcs:
    try:
        bn = int(requests.post(url, json={"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}, timeout=8).json()["result"], 16)
        old = hex(bn - 60_000_000) # ~173d ago
        res_now = requests.post(url, json={"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0xC6962004f452bE9203591991D15f6b388e09E8D0","data":FG0},"latest"],"id":2}, timeout=8).json()
        res_old = requests.post(url, json={"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0xC6962004f452bE9203591991D15f6b388e09E8D0","data":FG0},old],"id":3}, timeout=8).json()
        print(f"{name:18s} head={bn} latest={'result' in res_now} old(-60M)={'result' in res_old} err={str(res_old.get('error',{}).get('message',''))[:70]}")
    except Exception as e:
        print(f"{name:18s} FAIL: {str(e)[:70]}")

base_rpcs = [
    ("base_publicnode", "https://base-rpc.publicnode.com"),
    ("base_drpc", "https://base.drpc.org"),
    ("base_official", "https://mainnet.base.org"),
]
for name, url in base_rpcs:
    try:
        bn = int(requests.post(url, json={"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}, timeout=8).json()["result"], 16)
        old = hex(bn - 15_000_000) # ~347d ago
        res_old = requests.post(url, json={"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0xd0b53D9277642d899DF5C87A3966A349A798F224","data":FG0},old],"id":3}, timeout=8).json()
        res_slip = requests.post(url, json={"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0xb2cc224c1c9feE385f8ad6a55b4d94E92359DC59","data":FG0},old],"id":4}, timeout=8).json()
        print(f"{name:18s} head={bn} old(-15M) uni={'result' in res_old} slip={'result' in res_slip} err={str(res_old.get('error',{}).get('message',''))[:70]}")
    except Exception as e:
        print(f"{name:18s} FAIL: {str(e)[:70]}")
