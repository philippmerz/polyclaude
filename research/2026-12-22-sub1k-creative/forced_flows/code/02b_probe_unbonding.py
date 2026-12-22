#!/usr/bin/env python3
"""Probe historical on-chain unbonding queue queries:
1) ETH Lido WithdrawalQueueERC721.unfinalizedStETH() via eth_call at historical blocks
2) Cosmos LCD historical /cosmos/staking/v1beta1/pool (not_bonded_tokens = unbonding!)
"""
import json, urllib.request

def post_json(url, payload, timeout=12):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "curl/8.5.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

# 1. Test Lido unfinalizedStETH() selector: keccak256("unfinalizedStETH()")[:4] = 0x5c36b186? Let's compute or use eth_call with known selector
# Actually compute keccak or use web3/eth_hash if installed, else test known selectors
try:
    from Crypto.Hash import keccak
    def sel(sig):
        k = keccak.new(digest_bits=256); k.update(sig.encode()); return "0x" + k.hexdigest()[:8]
except Exception:
    try:
        from eth_utils import keccak
        def sel(sig): return "0x" + keccak(text=sig).hex()[:8]
    except Exception:
        def sel(sig):
            # known selectors
            m = {
                "unfinalizedStETH()": "0x2708c815",
                "getLastRequestId()": "0xc6e2e49d",
                "getLastFinalizedRequestId()": "0x82b47c18",
            }
            return m[sig]

s_unfin = sel("unfinalizedStETH()")
s_last = sel("getLastRequestId()")
s_fin = sel("getLastFinalizedRequestId()")
print("Selectors:", s_unfin, s_last, s_fin)

lido_wq = "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1"
rpcs = [
    "https://ethereum-rpc.publicnode.com",
    "https://1rpc.io/eth",
    "https://eth.drpc.org",
    "https://rpc.ankr.com/eth",
    "https://eth-mainnet.public.blastapi.io",
    "https://mainnet.gateway.tenderly.co",
    "https://eth.meowrpc.com",
]
for rpc in rpcs:
    try:
        bn = int(post_json(rpc, {"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]})["result"], 16)
        cur = post_json(rpc, {"jsonrpc":"2.0","id":2,"method":"eth_call","params":[{"to": lido_wq, "data": s_unfin}, "latest"]})
        hist = post_json(rpc, {"jsonrpc":"2.0","id":3,"method":"eth_call","params":[{"to": lido_wq, "data": s_unfin}, hex(bn - 2600000)]})
        c_val = int(cur["result"], 16) / 1e18 if "result" in cur else cur.get("error")
        h_val = int(hist["result"], 16) / 1e18 if "result" in hist else hist.get("error")
        print(f"  {rpc}: bn={bn} | cur_unfin={c_val} | hist_1yr={h_val}")
    except Exception as e:
        print(f"  {rpc}: ERR {str(e)[:100]}")

# 2. Test Cosmos LCD endpoints for historical staking pool (not_bonded_tokens)
print("\n=== Probing Cosmos LCD Endpoints ===")
chains = [
    ("celestia", "https://celestia-rest.publicnode.com"),
    ("cosmoshub", "https://cosmos-rest.publicnode.com"),
    ("injective", "https://injective-rest.publicnode.com"),
    ("dydx", "https://dydx-rest.publicnode.com"),
    ("sei", "https://sei-rest.publicnode.com"),
]
for name, base in chains:
    try:
        req = urllib.request.Request(f"{base}/cosmos/staking/v1beta1/pool", headers={"User-Agent": "curl/8.5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            j = json.loads(r.read().decode())
        req2 = urllib.request.Request(f"{base}/cosmos/base/tendermint/v1beta1/blocks/latest", headers={"User-Agent": "curl/8.5.0"})
        with urllib.request.urlopen(req2, timeout=10) as r:
            h = int(json.loads(r.read().decode())["block"]["header"]["height"])
        # Test archive query 500k blocks ago
        req3 = urllib.request.Request(f"{base}/cosmos/staking/v1beta1/pool", headers={"User-Agent": "curl/8.5.0", "x-cosmos-block-height": str(h - 500000)})
        try:
            with urllib.request.urlopen(req3, timeout=10) as r:
                j_old = json.loads(r.read().decode())
            arch = f"OK ({j_old['pool']})"
        except Exception as e3:
            arch = f"NO_ARCH ({str(e3)[:50]})"
        print(f"  {name}: h={h} | cur={j['pool']} | archive={arch}")
    except Exception as e:
        print(f"  {name}: ERR {str(e)[:90]}")
