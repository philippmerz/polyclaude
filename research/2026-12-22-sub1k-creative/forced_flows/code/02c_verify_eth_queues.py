#!/usr/bin/env python3
"""Pure-Python Keccak-256 + verify exact Ethereum archive eth_call for on-chain unbonding queues."""
import json, urllib.request

# Pure-Python Keccak-256 (Ethereum uses original Keccak, padding 0x01, NOT NIST SHA3-256 0x06)
RC = [
    0x0000000000000001,0x0000000000008082,0x800000000000808A,0x8000000080008000,
    0x000000000000808B,0x0000000080000001,0x8000000080008081,0x8000000000008009,
    0x000000000000008A,0x0000000000000088,0x0000000080008009,0x000000008000000A,
    0x000000008000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,
    0x8000000000008002,0x8000000000000080,0x000000000000800A,0x800000008000000A,
    0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008,
]
R = [
    [0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]
]
MASK64 = (1 << 64) - 1
def rot64(x, n): return ((x << n) | (x >> (64 - n))) & MASK64
def keccak_f(s):
    for rc in RC:
        C = [s[x][0]^s[x][1]^s[x][2]^s[x][3]^s[x][4] for x in range(5)]
        D = [C[(x-1)%5] ^ rot64(C[(x+1)%5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5): s[x][y] ^= D[x]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rot64(s[x][y], R[x][y])
        for x in range(5):
            for y in range(5): s[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y])
        s[0][0] ^= rc
def keccak256(data: bytes) -> bytes:
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    s = [[0]*5 for _ in range(5)]
    for i in range(0, len(padded), rate):
        block = padded[i:i+rate]
        for j in range(rate // 8):
            lane = int.from_bytes(block[j*8:(j+1)*8], "little")
            s[j % 5][j // 5] ^= lane
        keccak_f(s)
    out = bytearray()
    for j in range(4):
        out.extend(s[j % 5][j // 5].to_bytes(8, "little"))
    return bytes(out)

def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()[:8]

# Sanity check: transfer(address,uint256) == 0xa9059cbb
assert sel("transfer(address,uint256)") == "0xa9059cbb", f"Bad keccak: {sel('transfer(address,uint256)')}"
print("Keccak-256 verified OK!")

RPC = "https://mainnet.gateway.tenderly.co"
def eth_call(to, data, block="latest"):
    req = urllib.request.Request(
        RPC,
        data=json.dumps({"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":to,"data":data}, block]}).encode(),
        headers={"Content-Type":"application/json","User-Agent":"curl/8.5.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())

def get_bn():
    req = urllib.request.Request(
        RPC,
        data=json.dumps({"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}).encode(),
        headers={"Content-Type":"application/json","User-Agent":"curl/8.5.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return int(json.loads(r.read().decode())["result"], 16)

bn = get_bn()
b_1yr = hex(bn - 2600000)

# 1. Lido WithdrawalQueueERC721
lido_wq = "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1"
for fn in ["unfinalizedStETH()", "getLastRequestId()", "getLastFinalizedRequestId()"]:
    r_now = eth_call(lido_wq, sel(fn), "latest")
    r_1yr = eth_call(lido_wq, sel(fn), b_1yr)
    v_now = int(r_now["result"], 16) / (1e18 if "StETH" in fn else 1) if "result" in r_now else r_now.get("error")
    v_1yr = int(r_1yr["result"], 16) / (1e18 if "StETH" in fn else 1) if "result" in r_1yr else r_1yr.get("error")
    print(f"Lido {fn}: now={v_now} | 1yr_ago={v_1yr}")

# 2. Ethena sENA (0x8be3460a480c80728a8c4d7a5d5303c85ba7b3b9) -> silo() -> ENA.balanceOf(silo)
sena = "0x8be3460a480c80728a8c4d7a5d5303c85ba7b3b9"
ena_tok = "0x57e114B691Db790C35207b2e685D4A43181e6061"
silo_r = eth_call(sena, sel("silo()"), "latest")
if "result" in silo_r and len(silo_r["result"]) >= 66:
    silo_addr = "0x" + silo_r["result"][-40:]
    cd_r = eth_call(sena, sel("cooldownDuration()"), "latest")
    cd_days = int(cd_r["result"], 16) / 86400 if "result" in cd_r else None
    bal_data = sel("balanceOf(address)") + silo_addr[2:].rjust(64, "0")
    b_now = int(eth_call(ena_tok, bal_data, "latest")["result"], 16) / 1e18
    b_1yr_r = eth_call(ena_tok, bal_data, b_1yr)
    b_1yr_v = int(b_1yr_r["result"], 16) / 1e18 if "result" in b_1yr_r else b_1yr_r.get("error")
    tot_now = int(eth_call(sena, sel("totalAssets()"), "latest")["result"], 16) / 1e18
    print(f"Ethena sENA: silo={silo_addr}, cooldown={cd_days}d | queued_ENA now={b_now:,.0f}, 1yr_ago={b_1yr_v:,.0f} | total_staked={tot_now:,.0f}")

# 3. Ether.fi LiquidityPool (0x308861A430be4cce5502d0A12724771Fc6DaF216) -> ethAmountLockedForWithdrawal()
ef_lp = "0x308861A430be4cce5502d0A12724771Fc6DaF216"
for fn in ["ethAmountLockedForWithdrawal()", "getTotalPooledEther()"]:
    rn = eth_call(ef_lp, sel(fn), "latest")
    r1 = eth_call(ef_lp, sel(fn), b_1yr)
    vn = int(rn["result"], 16) / 1e18 if "result" in rn else rn.get("error")
    v1 = int(r1["result"], 16) / 1e18 if "result" in r1 else r1.get("error")
    print(f"Ether.fi {fn}: now={vn} | 1yr_ago={v1}")

# 4. EigenLayer EIGEN Strategy (0xaCB55C530Acdb2849e6d4f36992Cd8c9D50ED8F7) & bEIGEN (0x83E9115d334D248Ce39a6f36144aEaB5b3456e75)
eig_strat = "0xaCB55C530Acdb2849e6d4f36992Cd8c9D50ED8F7"
beigen = "0x83E9115d334D248Ce39a6f36144aEaB5b3456e75"
eig_tok = "0xec53bF9167f50cDEB3Ae105f56099aaaB9061F83"
for label, addr, fn in [
    ("EigenStrat totalShares", eig_strat, "totalShares()"),
    ("bEIGEN totalSupply", beigen, "totalSupply()"),
]:
    rn = eth_call(addr, sel(fn), "latest")
    r1 = eth_call(addr, sel(fn), b_1yr)
    vn = int(rn["result"], 16) / 1e18 if "result" in rn else rn.get("error")
    v1 = int(r1["result"], 16) / 1e18 if "result" in r1 else r1.get("error")
    print(f"{label}: now={vn} | 1yr_ago={v1}")
bal_beig = sel("balanceOf(address)") + eig_strat[2:].rjust(64, "0")
rn = eth_call(beigen, bal_beig, "latest")
r1 = eth_call(beigen, bal_beig, b_1yr)
print(f"bEIGEN.balanceOf(EigenStrat): now={int(rn['result'],16)/1e18:,.0f} | 1yr_ago={int(r1['result'],16)/1e18:,.0f}")
