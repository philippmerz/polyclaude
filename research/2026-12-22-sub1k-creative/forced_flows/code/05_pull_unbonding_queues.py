#!/usr/bin/env python3
"""Mechanism 1 — Stage 1: Direct archive eth_call for ETH unbonding queues (every 2 days for 2.2y = 400 pts -> 100% clean, fast) + all 521 Solana Trillium epochs."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import pandas as pd

OUT = "/workspace/polyclaude-live/research/2026-12-22-sub1k-creative/forced_flows/data"
os.makedirs(OUT, exist_ok=True)

RC = [
    0x0000000000000001,0x0000000000008082,0x800000000000808A,0x8000000080008000,
    0x000000000000808B,0x0000000080000001,0x8000000080008081,0x0000000000008009,
    0x000000000000008A,0x0000000000000088,0x0000000080008009,0x000000008000000A,
    0x000000008000808B,0x000000000000008B,0x0000000000008089,0x0000000000008003,
    0x0000000000008002,0x0000000000000080,0x000000000000800A,0x800000008000000A,
    0x8000000080008081,0x0000000000008080,0x0000000080000001,0x8000000080008008,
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

RPCS = ["https://mainnet.gateway.tenderly.co", "https://eth.drpc.org"]
def rpc_post(payload, rpc_idx=0, retries=3):
    for attempt in range(retries):
        url = RPCS[(rpc_idx + attempt) % len(RPCS)]
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "curl/8.5.0"},
            )
            with urllib.request.urlopen(req, timeout=12) as r:
                j = json.loads(r.read().decode())
                if "result" in j:
                    return j["result"]
        except Exception:
            time.sleep(0.25 * (attempt + 1))
    return None

head_blk = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":["latest", False]})
head_num = int(head_blk["number"], 16)
head_ts = int(head_blk["timestamp"], 16)
print(f"ETH head: block={head_num}, ts={pd.to_datetime(head_ts, unit='s', utc=True)}", flush=True)

# Calibrate exact block->timestamp linearly with 10 anchor points (blocks are ~12.06s, exact to <10 minutes!)
# Pull DAILY points for 760 days (2.08 years: Nov 2024 - Dec 2026) — 760 * 5 = 3800 tiny calls across 12 threads -> ~40s!
# Even better: pull every 1 day for 760 days!
blocks_per_day = 7160
days_back = 760

# Calibrate timestamps at 10 anchor blocks
anchors = []
for d in range(0, days_back + 1, 95):
    b = head_num - d * blocks_per_day
    r = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":[hex(b), False]})
    if r:
        anchors.append((b, int(r["timestamp"], 16)))
anchors.sort()
def interp_ts(b):
    for i in range(len(anchors) - 1):
        b0, t0 = anchors[i]
        b1, t1 = anchors[i + 1]
        if b0 <= b <= b1:
            return int(t0 + (t1 - t0) * (b - b0) / (b1 - b0))
    return head_ts - int((head_num - b) * 12.06)

def fetch_day(d):
    blk = head_num - d * blocks_per_day
    bhex = hex(blk)
    row = {"block": blk, "ts": interp_ts(blk)}
    for j, (name, to, data) in enumerate(CALLS):
        res = rpc_post({"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":to,"data":data}, bhex]}, rpc_idx=(d + j) % 2)
        if res and res != "0x" and len(res) >= 4:
            row[name] = int(res, 16) / 1e18
        else:
            row[name] = None
    return row

t0 = time.time()
eth_rows = []
with ThreadPoolExecutor(max_workers=12) as ex:
    futs = [ex.submit(fetch_day, d) for d in range(days_back, -1, -1)]
    for k, fut in enumerate(as_completed(futs), 1):
        eth_rows.append(fut.result())
        if k % 250 == 0 or k == len(futs):
            print(f"  ETH direct {k}/{len(futs)} ({time.time()-t0:.1f}s)", flush=True)

df_eth = pd.DataFrame(eth_rows).sort_values("ts").reset_index(drop=True)
df_eth["date"] = pd.to_datetime(df_eth["ts"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
df_eth.to_csv(f"{OUT}/eth_unbonding_daily.csv", index=False)
print(f"Saved eth_unbonding_daily.csv: {len(df_eth)} rows ({df_eth['date'].iloc[0]} to {df_eth['date'].iloc[-1]})", flush=True)
print("Non-null:", df_eth.notnull().sum().to_dict(), flush=True)

# Part 2: Solana Trillium epochs 600..1120
print("\nPulling Solana Trillium epochs 600..1120...", flush=True)
def fetch_sol_epoch(ep):
    url = f"https://api.trillium.so/epoch_data/{ep}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.loads(r.read().decode())
            return {
                "epoch": j["epoch"],
                "min_ts": j.get("min_block_time"),
                "max_ts": j.get("max_block_time"),
                "min_cal": j.get("min_block_time_calendar"),
                "max_cal": j.get("max_block_time_calendar"),
                "total_active_stake": j.get("total_active_stake"),
                "total_from_stake_pools": j.get("total_from_stake_pools"),
                "total_not_from_stake_pools": j.get("total_not_from_stake_pools"),
                "sol_price_usd": j.get("sol_price_usd"),
            }
        except Exception:
            time.sleep(0.3 * (attempt + 1))
    return None

t1 = time.time()
sol_rows = []
with ThreadPoolExecutor(max_workers=12) as ex:
    futs = [ex.submit(fetch_sol_epoch, ep) for ep in range(600, 1121)]
    for k, fut in enumerate(as_completed(futs), 1):
        r = fut.result()
        if r:
            sol_rows.append(r)
        if k % 200 == 0 or k == len(futs):
            print(f"  SOL {k}/{len(futs)} ({len(sol_rows)} ok, {time.time()-t1:.1f}s)", flush=True)

df_sol = pd.DataFrame(sol_rows).sort_values("epoch").reset_index(drop=True)
df_sol.to_csv(f"{OUT}/sol_trillium_epochs.csv", index=False)
print(f"Saved sol_trillium_epochs.csv: {len(df_sol)} epochs ({df_sol['min_cal'].iloc[0]} to {df_sol['max_cal'].iloc[-1]})", flush=True)
