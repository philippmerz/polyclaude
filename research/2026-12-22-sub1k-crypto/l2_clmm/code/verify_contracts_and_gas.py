import requests, json, time

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
S = requests.Session()

def rpc(url, method, params, timeout=15):
    return S.post(url, json={"jsonrpc":"2.0","method":method,"params":params,"id":1}, timeout=timeout).json()

def keccak256(data: bytes) -> bytes:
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
    M = (1<<64)-1
    def rot(x,n): return ((x<<n)|(x>>(64-n)))&M
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    S_arr = [[0]*5 for _ in range(5)]
    for off in range(0, len(padded), rate):
        block = padded[off:off+rate]
        for i in range(rate//8):
            lane = int.from_bytes(block[i*8:(i+1)*8], "little")
            S_arr[i%5][i//5] ^= lane
        for rc in RC:
            C = [S_arr[x][0]^S_arr[x][1]^S_arr[x][2]^S_arr[x][3]^S_arr[x][4] for x in range(5)]
            D = [C[(x-1)%5]^rot(C[(x+1)%5],1) for x in range(5)]
            for x in range(5):
                for y in range(5): S_arr[x][y] ^= D[x]
            B = [[0]*5 for _ in range(5)]
            for x in range(5):
                for y in range(5): B[y][(2*x+3*y)%5] = rot(S_arr[x][y], R[x][y])
            for x in range(5):
                for y in range(5): S_arr[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y])
            S_arr[0][0] ^= rc
    out = bytearray()
    for i in range(4):
        out.extend(S_arr[i%5][i//5].to_bytes(8, "little"))
    return bytes(out)

def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()[:8]

assert sel("slot0()") == "0x3850c7bd", f"keccak mismatch: {sel('slot0()')}"
print("Keccak256 verified! slot0() =", sel("slot0()"))

BASE_RPC = "https://mainnet.base.org"
ARB_RPC = "https://arb-pokt.nodies.app"

print("\n=== SLIPSTREAM SELECTORS ===")
slip_pool = "0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59"
for sig in ["slot0()", "liquidity()", "stakedLiquidity()", "fee()", "unstakedFee()", "tickSpacing()",
            "feeGrowthGlobal0X128()", "feeGrowthGlobal1X128()", "rewardGrowthGlobalX128()",
            "gauge()", "rewardRate()", "token0()", "token1()"]:
    res = rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel(sig)}, "latest"])
    ok = "result" in res and len(res["result"]) > 2
    v = res.get("result","")
    val_str = str(int(v, 16))[:30] if ok and len(v) == 66 else v[:40]
    print(f"  {sig:26s} {sel(sig)} ok={ok} val={val_str}")

g_res = rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("gauge()")}, "latest"])
gauge = "0x" + g_res["result"][-40:]
print("  Gauge address:", gauge)
for sig in ["rewardRate()", "rewardToken()", "stakedLiquidity()", "periodFinish()", "fees0()", "fees1()"]:
    res = rpc(BASE_RPC, "eth_call", [{"to": gauge, "data": sel(sig)}, "latest"])
    ok = "result" in res and len(res["result"]) > 2
    v = res.get("result","")
    val_str = str(int(v, 16))[:30] if ok and len(v) == 66 else v[:40]
    print(f"    Gauge {sig:20s} ok={ok} val={val_str}")

b_head = int(rpc(BASE_RPC, "eth_blockNumber", [])["result"], 16)
b_7d = b_head - 3_024_000
ts_now = int(rpc(BASE_RPC, "eth_getBlockByNumber", [hex(b_head), False])["result"]["timestamp"], 16)
ts_7d = int(rpc(BASE_RPC, "eth_getBlockByNumber", [hex(b_7d), False])["result"]["timestamp"], 16)
rwg_now = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("rewardGrowthGlobalX128()")}, hex(b_head)])["result"], 16)
rwg_7d = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("rewardGrowthGlobalX128()")}, hex(b_7d)])["result"], 16)
fg0_now = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("feeGrowthGlobal0X128()")}, hex(b_head)])["result"], 16)
fg0_7d = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("feeGrowthGlobal0X128()")}, hex(b_7d)])["result"], 16)
sliq = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("stakedLiquidity()")}, hex(b_head)])["result"], 16)
liq = int(rpc(BASE_RPC, "eth_call", [{"to": slip_pool, "data": sel("liquidity()")}, hex(b_head)])["result"], 16)
dt_days = (ts_now - ts_7d) / 86400
d_rwg = (rwg_now - rwg_7d) / (2**128)
d_fg0 = (fg0_now - fg0_7d) / (2**128)
print(f"  Slipstream delta over {dt_days:.2f}d: d_rwg={d_rwg:.6e} (AERO/L), d_fg0={d_fg0:.6e} (tok0/L), staked/total L={sliq/liq if liq else 0:.3f}")

print("\n=== CAMELOT V3 (ALGEBRA) SELECTORS ===")
cam_pool = "0xb1026b8e7276e7ac75410f1fcbbe21796e8f7526"
for sig in ["globalState()", "liquidity()", "tickSpacing()", "totalFeeGrowth0Token()", "totalFeeGrowth1Token()", "token0()", "token1()"]:
    res = rpc(ARB_RPC, "eth_call", [{"to": cam_pool, "data": sel(sig)}, "latest"])
    ok = "result" in res and len(res["result"]) > 2
    v = res.get("result","")
    val_str = str(int(v, 16))[:30] if ok and len(v) == 66 else v[:40]
    print(f"  {sig:26s} {sel(sig)} ok={ok} val={val_str}")

print("\n=== REAL L2 GAS PRICES ===")
arb_gp = int(rpc(ARB_RPC, "eth_gasPrice", [])["result"], 16)
base_gp = int(rpc(BASE_RPC, "eth_gasPrice", [])["result"], 16)
eth_p = S.get("https://coins.llama.fi/prices/current/coingecko:ethereum", timeout=10).json()["coins"]["coingecko:ethereum"]["price"]
print(f"ETH price: USD {eth_p:,.2f}")
print(f"Arbitrum gasPrice: {arb_gp/1e9:.4f} gwei -> 450k gas (mint+burn+swap) = USD {450000*arb_gp/1e18*eth_p:.5f}")
print(f"Base gasPrice:     {base_gp/1e9:.4f} gwei -> 450k gas (mint+burn+swap) = USD {450000*base_gp/1e18*eth_p:.5f}")
