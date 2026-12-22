import os, sys, json, time, requests
from datetime import datetime, timezone
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from pools_config import POOLS

URL = "https://arb-pokt.nodies.app"
MC3 = "0xcA11bde05977b3631167028862bE2a173976CA11"
SEL = {
    "slot0": bytes.fromhex("3850c7bd"),
    "globalState": bytes.fromhex("e76c01e4"),
    "liquidity": bytes.fromhex("1a686502"),
    "fg0": bytes.fromhex("f3058399"),
    "fg1": bytes.fromhex("46141319"),
    "alg_fg0": bytes.fromhex("6378ae44"),
    "alg_fg1": bytes.fromhex("ecdecf42"),
}

def u256(n): return n.to_bytes(32, "big")

def encode_aggregate3(calls):
    n = len(calls)
    encoded_tuples = []
    for addr, allow, data in calls:
        addr_b = bytes.fromhex(addr[2:].rjust(64, "0"))
        allow_b = u256(1 if allow else 0)
        off_data = u256(96)
        len_data = u256(len(data))
        pad_len = ((len(data) + 31) // 32) * 32
        data_b = data + b"\x00" * (pad_len - len(data))
        encoded_tuples.append(addr_b + allow_b + off_data + len_data + data_b)
    head_size = n * 32
    offsets = []
    cur = head_size
    for t in encoded_tuples:
        offsets.append(u256(cur))
        cur += len(t)
    payload = bytes.fromhex("82ad56cb") + u256(32) + u256(n) + b"".join(offsets) + b"".join(encoded_tuples)
    return "0x" + payload.hex()

def decode_aggregate3(hex_res):
    raw = bytes.fromhex(hex_res[2:])
    arr_off = int.from_bytes(raw[0:32], "big")
    n = int.from_bytes(raw[arr_off:arr_off+32], "big")
    base = arr_off + 32
    out = []
    for i in range(n):
        t_off = int.from_bytes(raw[base + i*32 : base + (i+1)*32], "big")
        t_start = base + t_off
        succ = int.from_bytes(raw[t_start:t_start+32], "big") != 0
        b_off = int.from_bytes(raw[t_start+32:t_start+64], "big")
        b_start = t_start + b_off
        b_len = int.from_bytes(raw[b_start:b_start+32], "big")
        out.append((succ, raw[b_start+32 : b_start+32+b_len]))
    return out

def parse_slot0_bytes(raw, dex):
    sqrtP = int.from_bytes(raw[0:32], "big")
    tick_u = int.from_bytes(raw[32:64], "big")
    if tick_u >= 2**255: tick_u -= 2**256
    dyn_fee = int.from_bytes(raw[64:96], "big") if dex == "algebra" else 0
    return sqrtP, tick_u, dyn_fee

if __name__ == "__main__":
    t_end = int(datetime(2026, 12, 22, 0, 0, tzinfo=timezone.utc).timestamp())
    t_start = t_end - 360 * 86400
    ts_24h = list(range(t_start, t_end + 1, 24 * 3600))
    bm_arb = json.load(open(f"{BASE_DIR}/data/block_map_arbitrum.json"))
    meta = json.load(open(f"{BASE_DIR}/data/pool_meta.json"))

    # 12 flagship Arbitrum pools across all 3 regimes + UniV3 & Camelot v3
    keep_ids = [
        "arb_uni_usdc_usdt_1bp", "arb_uni_cbbtc_wbtc_1bp", "arb_uni_wsteth_weth_1bp",
        "arb_uni_eure_usdc_5bp", "arb_uni_weth_usdc_5bp",  "arb_uni_weth_usdc_30bp",
        "arb_uni_wbtc_usdc_5bp", "arb_uni_wbtc_weth_5bp",  "arb_cam_weth_usdc",
        "arb_uni_arb_weth_5bp",  "arb_uni_pendle_weth_5bp","arb_cam_gmx_weth",
    ]
    groups = [keep_ids[i:i+3] for i in range(0, len(keep_ids), 3)]
    S = requests.Session()
    t0 = time.time()

    for gi, gids in enumerate(groups):
        if all(os.path.exists(f"{BASE_DIR}/data/pools/{pid}.csv") for pid in gids):
            print(f"Group {gi+1}/{len(groups)} already cached", flush=True)
            continue
        gm = [meta[pid] for pid in gids]
        mc_calls = []
        for m in gm:
            sigs = ["globalState", "liquidity", "alg_fg0", "alg_fg1"] if m["dex"] == "algebra" else ["slot0", "liquidity", "fg0", "fg1"]
            for s in sigs: mc_calls.append((m["address"], True, SEL[s]))
        cd = encode_aggregate3(mc_calls)
        pool_rows = {pid: [] for pid in gids}

        for idx, t in enumerate(ts_24h):
            blk = bm_arb[str(t)]
            payload = {"jsonrpc":"2.0","method":"eth_call","params":[{"to":MC3,"data":cd}, hex(blk)],"id":1}
            for a in range(15):
                try:
                    r = S.post(URL, json=payload, timeout=20)
                    if r.status_code == 200:
                        j = r.json()
                        if "result" in j:
                            decoded = decode_aggregate3(j["result"])
                            break
                    if r.status_code == 429:
                        time.sleep(8.0)
                    else:
                        time.sleep(1.5)
                except Exception:
                    time.sleep(1.5)
            else:
                raise RuntimeError(f"Group {gi+1} failed at idx={idx}")

            for pi, m in enumerate(gm):
                s0_ok, s0_b = decoded[pi*4]
                lq_ok, lq_b = decoded[pi*4 + 1]
                f0_ok, f0_b = decoded[pi*4 + 2]
                f1_ok, f1_b = decoded[pi*4 + 3]
                if not s0_ok or len(s0_b) < 64:
                    pool_rows[m["id"]].append({"ts": t, "block": blk, "sqrtP": "0", "tick": 0, "dyn_fee": 0, "liq": "0", "sliq": "0", "fg0": "0", "fg1": "0", "rwg": "0"})
                    continue
                sqrtP, tick, dyn_fee = parse_slot0_bytes(s0_b, m["dex"])
                liq = int.from_bytes(lq_b, "big") if lq_ok and lq_b else 0
                fg0 = str(int.from_bytes(f0_b, "big")) if f0_ok and f0_b else "0"
                fg1 = str(int.from_bytes(f1_b, "big")) if f1_ok and f1_b else "0"
                pool_rows[m["id"]].append({"ts": t, "block": blk, "sqrtP": str(sqrtP), "tick": tick, "dyn_fee": dyn_fee, "liq": str(liq), "sliq": "0", "fg0": fg0, "fg1": fg1, "rwg": "0"})
            if idx % 100 == 0:
                print(f"  Group {gi+1}/4: {idx+1}/{len(ts_24h)} days ({time.time()-t0:.1f}s)", flush=True)

        for pid in gids:
            df = pd.DataFrame(pool_rows[pid])
            df.to_csv(f"{BASE_DIR}/data/pools/{pid}.csv", index=False)
            print(f"  Saved {pid:26s} valid={int((df['sqrtP']!='0').sum())}/{len(ts_24h)} ({time.time()-t0:.1f}s)", flush=True)

    print(f"ALL 12 ARBITRUM POOLS COMPLETE in {time.time()-t0:.1f}s!", flush=True)
