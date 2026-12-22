#!/usr/bin/env python3
"""Gentle ETH archive pull (every 2 days, 3 threads, 0.12s pacing) for Lido unfinalizedStETH, sENA 7d silo, sENA totalAssets, EigenStrat totalShares, stkAAVE totalSupply."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
RC = [
    0x0000000000000001,0x0000000000008082,0x800000000000808A,0x8000000080008000,
    0x000000000000808B,0x0000000080000001,0x8000000080008081,0x8000000000008009,
    0x000000000000008A,0x0000000000000088,0x0000000080008009,0x000000008000000A,
    0x000000008000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,
    0x8000000000008002,0x8000000000000080,0x000000000000800A,0x800000008000000A,
    0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008,
]
R = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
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
    padded = bytearray(data); padded.append(0x01)
    while len(padded) % rate != rate - 1: padded.append(0x00)
    padded.append(0x80)
    s = [[0]*5 for _ in range(5)]
    for i in range(0, len(padded), rate):
        block = padded[i:i+rate]
        for j in range(rate // 8):
            s[j % 5][j // 5] ^= int.from_bytes(block[j*8:(j+1)*8], "little")
        keccak_f(s)
    out = bytearray()
    for j in range(4): out.extend(s[j % 5][j // 5].to_bytes(8, "little"))
    return bytes(out)
def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()[:8]

LIDO_WQ = "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1"
SENA = "0x8be3460a480c80728a8c4d7a5d5303c85ba7b3b9"
SENA_SILO = "0x4655b6a10c83d6beff1dc7116436cfd8b4f8d48a"
ENA_TOK = "0x57e114B691Db790C35207b2e685D4A43181e6061"
EIGEN_STRAT = "0xaCB55C530Acdb2849e6d4f36992Cd8c9D50ED8F7"
STKAAVE = "0x4da27a545c0c5B758a6BA100e3a049001de870f5"
BAL_SEL = sel("balanceOf(address)")

CALLS = [
    ("lido_unfin", LIDO_WQ, sel("unfinalizedStETH()")),
    ("sena_queued", ENA_TOK, BAL_SEL + SENA_SILO[2:].rjust(64, "0")),
    ("sena_staked", SENA, sel("totalAssets()")),
    ("eigen_staked", EIGEN_STRAT, sel("totalShares()")),
    ("stkaave_supply", STKAAVE, sel("totalSupply()")),
]

RPCS = ["https://eth.drpc.org", "https://eth-pokt.nodies.app", "https://eth.merkle.io", "https://mainnet.gateway.tenderly.co", "https://rpc.mevblocker.io"]
_rpc_i = 0
def rpc_post(payload, retries=6):
    global _rpc_i
    for attempt in range(retries):
        _rpc_i += 1
        url = RPCS[(_rpc_i + attempt) % len(RPCS)]
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "curl/8.5.0"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.loads(r.read().decode())
                if "result" in j:
                    return j["result"]
        except Exception as e:
            time.sleep(0.5 * (attempt + 1))
    return None

head_blk = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":["latest", False]})
head_num = int(head_blk["number"], 16)
head_ts = int(head_blk["timestamp"], 16)
print(f"ETH head: {head_num}", flush=True)

# Sanity test 1 call at latest
t_lido = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":LIDO_WQ,"data":CALLS[0][2]},"latest"]})
assert t_lido and t_lido != "0x", f"Sanity failed: {t_lido}"
print(f"Sanity Lido unfin: {int(t_lido, 16)/1e18:,.1f} stETH", flush=True)

# Pull every 2 days for 760 days = 381 snapshots (interp daily afterwards!)
blocks_per_day = 7160
days_list = list(range(760, -1, -2))

# Anchor timestamps
anchors = []
for d in range(0, 761, 152):
    b = head_num - d * blocks_per_day
    r = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":[hex(b), False]})
    if r:
        anchors.append((b, int(r["timestamp"], 16)))
anchors.sort()
def interp_ts(b):
    for i in range(len(anchors) - 1):
        b0, t0 = anchors[i]; b1, t1 = anchors[i+1]
        if b0 <= b <= b1:
            return int(t0 + (t1 - t0) * (b - b0) / (b1 - b0))
    return head_ts - int((head_num - b) * 12.06)

def fetch_snap(d):
    blk = head_num - d * blocks_per_day
    bhex = hex(blk)
    row = {"block": blk, "ts": interp_ts(blk)}
    for name, to, data in CALLS:
        time.sleep(0.03)
        res = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":to,"data":data}, bhex]})
        row[name] = int(res, 16) / 1e18 if (res and res != "0x" and len(res) >= 4) else None
    return row

t0 = time.time()
rows = []
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = [ex.submit(fetch_snap, d) for d in days_list]
    for k, fut in enumerate(as_completed(futs), 1):
        rows.append(fut.result())
        if k % 100 == 0 or k == len(futs):
            ok_l = sum(1 for x in rows if x["lido_unfin"] is not None)
            print(f"  ETH {k}/{len(futs)} (lido_ok={ok_l}, {time.time()-t0:.1f}s)", flush=True)

df_eth = pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)
df_eth["date"] = pd.to_datetime(df_eth["ts"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
# Forward-fill onto complete daily grid (strictly causal: no future interpolation!)
full_dates = pd.date_range(df_eth["date"].min(), df_eth["date"].max(), freq="D").strftime("%Y-%m-%d")
df_daily = pd.DataFrame({"date": full_dates}).merge(df_eth.drop_duplicates("date", keep="last"), on="date", how="left").ffill()
df_daily.to_csv(f"{OUT}/eth_unbonding_daily.csv", index=False)
print(f"Saved eth_unbonding_daily.csv: {len(df_daily)} daily rows, non-null={df_daily.notnull().sum().to_dict()}", flush=True)
