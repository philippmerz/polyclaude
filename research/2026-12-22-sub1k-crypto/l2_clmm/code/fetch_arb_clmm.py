import os, sys, json, time, requests
from datetime import datetime, timezone
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from pools_config import POOLS

URL = "https://arb-pokt.nodies.app"
SEL = {
    "slot0": "0x3850c7bd",
    "globalState": "0xe76c01e4",
    "liquidity": "0x1a686502",
    "fg0": "0xf3058399",
    "fg1": "0x46141319",
    "alg_fg0": "0x6378ae44",
    "alg_fg1": "0xecdecf42",
}

S = requests.Session()

def post_rpc(payload, retries=10):
    for a in range(retries):
        try:
            r = S.post(URL, json=payload, timeout=20)
            if r.status_code == 200:
                j = r.json()
                if isinstance(j, list) and len(j) == len(payload):
                    transient = [x for x in j if "error" in x and any(k in str(x["error"]).lower() for k in ["rate", "limit", "429", "timeout", "busy", "overloaded", "502", "503"])]
                    if not transient:
                        return j
            time.sleep(min(5.0, 0.4 * (1.5 ** a)))
        except Exception:
            time.sleep(min(5.0, 0.4 * (1.5 ** a)))
    raise RuntimeError(f"Arbitrum RPC failed after {retries} attempts")

def parse_slot0(hex_str, dex):
    raw = bytes.fromhex(hex_str[2:])
    sqrtP = int.from_bytes(raw[0:32], "big")
    tick_u = int.from_bytes(raw[32:64], "big")
    if tick_u >= 2**255: tick_u -= 2**256
    dyn_fee = int.from_bytes(raw[64:96], "big") if dex == "algebra" else 0
    return sqrtP, tick_u, dyn_fee

def fetch_pool(pmeta, timestamps, bmap):
    pid = pmeta["id"]
    out_path = f"{BASE_DIR}/data/pools/{pid}.csv"
    if os.path.exists(out_path):
        df = pd.read_csv(out_path)
        if len(df) >= 360:
            return pid, len(df), "cached"
    addr, dex = pmeta["address"], pmeta["dex"]
    sigs = ["globalState", "liquidity", "alg_fg0", "alg_fg1"] if dex == "algebra" else ["slot0", "liquidity", "fg0", "fg1"]

    rows = []
    for i in range(0, len(timestamps), 2):
        chunk = timestamps[i:i+2]
        calls = []
        cid = 1
        for t in chunk:
            blk = hex(bmap[str(t)])
            for s in sigs:
                calls.append({"jsonrpc":"2.0","method":"eth_call","params":[{"to":addr,"data":SEL[s]}, blk],"id":cid})
                cid += 1
        resp = post_rpc(calls)
        by_id = {x["id"]: x.get("result","") for x in resp}
        k = 1
        for t in chunk:
            r_s0, r_liq, r_fg0, r_fg1 = by_id[k], by_id[k+1], by_id[k+2], by_id[k+3]; k += 4
            if not r_s0 or len(r_s0) < 130:
                rows.append({"ts": t, "block": bmap[str(t)], "sqrtP": "0", "tick": 0, "dyn_fee": 0, "liq": "0", "sliq": "0", "fg0": "0", "fg1": "0", "rwg": "0"})
                continue
            sqrtP, tick, dyn_fee = parse_slot0(r_s0, dex)
            liq = int(r_liq, 16) if r_liq and len(r_liq) > 2 else 0
            fg0 = str(int(r_fg0, 16)) if r_fg0 and len(r_fg0) > 2 else "0"
            fg1 = str(int(r_fg1, 16)) if r_fg1 and len(r_fg1) > 2 else "0"
            rows.append({"ts": t, "block": bmap[str(t)], "sqrtP": str(sqrtP), "tick": tick, "dyn_fee": dyn_fee, "liq": str(liq), "sliq": "0", "fg0": fg0, "fg1": fg1, "rwg": "0"})

    df = pd.DataFrame(rows)
    df.to_csv(out_path, index=False)
    return pid, int((df["sqrtP"] != "0").sum()), "fetched"

if __name__ == "__main__":
    t_end = int(datetime(2026, 12, 22, 0, 0, tzinfo=timezone.utc).timestamp())
    t_start = t_end - 360 * 86400
    ts_24h = list(range(t_start, t_end + 1, 24 * 3600))
    bm_arb = json.load(open(f"{BASE_DIR}/data/block_map_arbitrum.json"))
    meta = json.load(open(f"{BASE_DIR}/data/pool_meta.json"))
    arb_pools = [meta[p["id"]] for p in POOLS if p["chain"] == "arbitrum"]

    print(f"Fetching {len(arb_pools)} Arbitrum pools x {len(ts_24h)} daily snapshots (sequential)...", flush=True)
    t0 = time.time()
    for m in arb_pools:
        pid, valid, st = fetch_pool(m, ts_24h, bm_arb)
        print(f"  [{st:7s}] {pid:26s} valid={valid}/{len(ts_24h)} ({time.time()-t0:.1f}s)", flush=True)
    print(f"ALL ARBITRUM DONE in {time.time()-t0:.1f}s!")
