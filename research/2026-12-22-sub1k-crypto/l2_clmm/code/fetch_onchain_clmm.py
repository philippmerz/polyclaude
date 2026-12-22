import os, sys, json, time, threading, requests
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from pools_config import POOLS

os.makedirs(f"{BASE_DIR}/data/pools", exist_ok=True)

RPCS = {
    "base": "https://mainnet.base.org",
    "arbitrum": "https://arb-pokt.nodies.app",
}

SEL = {
    "slot0": "0x3850c7bd",
    "globalState": "0xe76c01e4",
    "liquidity": "0x1a686502",
    "stakedLiquidity": "0x3ab04b20",
    "fg0": "0xf3058399",
    "fg1": "0x46141319",
    "alg_fg0": "0x6378ae44",
    "alg_fg1": "0xecdecf42",
    "rwg": "0x57806ada",
}

_tls = threading.local()
def get_session():
    if not hasattr(_tls, "s"):
        _tls.s = requests.Session()
    return _tls.s

def post_rpc(chain, payload, timeout=20, retries=8):
    url = RPCS[chain]
    s = get_session()
    for attempt in range(retries):
        try:
            r = s.post(url, json=payload, timeout=timeout)
            if r.status_code == 200:
                j = r.json()
                if isinstance(payload, list):
                    if isinstance(j, list) and len(j) == len(payload):
                        errs = [x for x in j if "error" in x and any(k in str(x["error"]).lower() for k in ["rate", "limit", "429", "timeout", "busy"])]
                        if not errs:
                            return j
                elif "result" in j:
                    return j
            time.sleep(0.4 * (1.5 ** attempt))
        except Exception:
            time.sleep(0.4 * (1.5 ** attempt))
    raise RuntimeError(f"RPC failed on {chain} after {retries} attempts")

def parse_slot0(hex_str, dex):
    raw = bytes.fromhex(hex_str[2:])
    sqrtP = int.from_bytes(raw[0:32], "big")
    tick_u = int.from_bytes(raw[32:64], "big")
    if tick_u >= 2**255: tick_u -= 2**256
    dyn_fee = int.from_bytes(raw[64:96], "big") if dex == "algebra" else 0
    return sqrtP, tick_u, dyn_fee

def fetch_pool_history(pmeta, timestamps, bmap):
    pid = pmeta["id"]
    out_path = f"{BASE_DIR}/data/pools/{pid}.csv"
    if os.path.exists(out_path):
        df = pd.read_csv(out_path)
        if len(df) >= 360:
            return pid, len(df), "cached"
    ch, addr, dex = pmeta["chain"], pmeta["address"], pmeta["dex"]

    if ch == "arbitrum":
        batch_ts = 2  # 8 calls <= 10 max on arb-pokt.nodies.app
    else:
        batch_ts = 4 if dex == "slipstream" else 6  # 24 calls/batch on mainnet.base.org

    rows = []
    for i in range(0, len(timestamps), batch_ts):
        chunk = timestamps[i:i+batch_ts]
        calls = []
        cid = 1
        for t in chunk:
            blk = hex(bmap[str(t)])
            if dex == "univ3":
                sigs = ["slot0", "liquidity", "fg0", "fg1"]
            elif dex == "slipstream":
                sigs = ["slot0", "liquidity", "stakedLiquidity", "fg0", "fg1", "rwg"]
            else:
                sigs = ["globalState", "liquidity", "alg_fg0", "alg_fg1"]
            for s in sigs:
                calls.append({"jsonrpc":"2.0","method":"eth_call","params":[{"to":addr,"data":SEL[s]}, blk],"id":cid})
                cid += 1
        resp = post_rpc(ch, calls, timeout=25)
        by_id = {x["id"]: x.get("result","") for x in resp}
        k = 1
        for t in chunk:
            if dex == "univ3":
                r_s0, r_liq, r_fg0, r_fg1 = by_id[k], by_id[k+1], by_id[k+2], by_id[k+3]; k += 4
                r_sliq, r_rwg = "", ""
            elif dex == "slipstream":
                r_s0, r_liq, r_sliq, r_fg0, r_fg1, r_rwg = by_id[k], by_id[k+1], by_id[k+2], by_id[k+3], by_id[k+4], by_id[k+5]; k += 6
            else:
                r_s0, r_liq, r_fg0, r_fg1 = by_id[k], by_id[k+1], by_id[k+2], by_id[k+3]; k += 4
                r_sliq, r_rwg = "", ""
            if not r_s0 or len(r_s0) < 130:
                rows.append({"ts": t, "block": bmap[str(t)], "sqrtP": "0", "tick": 0, "dyn_fee": 0, "liq": "0", "sliq": "0", "fg0": "0", "fg1": "0", "rwg": "0"})
                continue
            sqrtP, tick, dyn_fee = parse_slot0(r_s0, dex)
            liq = int(r_liq, 16) if r_liq and len(r_liq) > 2 else 0
            sliq = int(r_sliq, 16) if r_sliq and len(r_sliq) > 2 else 0
            fg0 = str(int(r_fg0, 16)) if r_fg0 and len(r_fg0) > 2 else "0"
            fg1 = str(int(r_fg1, 16)) if r_fg1 and len(r_fg1) > 2 else "0"
            rwg = str(int(r_rwg, 16)) if r_rwg and len(r_rwg) > 2 else "0"
            rows.append({"ts": t, "block": bmap[str(t)], "sqrtP": str(sqrtP), "tick": tick, "dyn_fee": dyn_fee, "liq": str(liq), "sliq": str(sliq), "fg0": fg0, "fg1": fg1, "rwg": rwg})

    df = pd.DataFrame(rows)
    df.to_csv(out_path, index=False)
    valid = int((df["sqrtP"].astype(str) != "0").sum())
    return pid, valid, "fetched"

def run_chain(chain, pool_list, timestamps, bmap, workers):
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(fetch_pool_history, m, timestamps, bmap) for m in pool_list]
        for f in as_completed(futs):
            pid, valid, status = f.result()
            print(f"  [{chain:8s} {status:7s}] {pid:26s} valid={valid}/{len(timestamps)} ({time.time()-t0:.1f}s)", flush=True)

if __name__ == "__main__":
    t_end = int(datetime(2026, 12, 22, 0, 0, tzinfo=timezone.utc).timestamp())
    t_start = t_end - 360 * 86400
    ts_12h = list(range(t_start, t_end + 1, 12 * 3600))
    ts_24h = list(range(t_start, t_end + 1, 24 * 3600))

    with open(f"{BASE_DIR}/data/block_map_base.json") as f: bm_base = json.load(f)
    with open(f"{BASE_DIR}/data/block_map_arbitrum.json") as f: bm_arb = json.load(f)
    with open(f"{BASE_DIR}/data/pool_meta.json") as f: meta = json.load(f)

    base_pools = [meta[p["id"]] for p in POOLS if p["chain"] == "base"]
    arb_pools  = [meta[p["id"]] for p in POOLS if p["chain"] == "arbitrum"]

    print(f"Running Base ({len(base_pools)} pools @ 12h, 4 workers) & Arbitrum ({len(arb_pools)} pools @ 24h, 2 workers) in parallel...", flush=True)
    t_base = threading.Thread(target=run_chain, args=("base", base_pools, ts_12h, bm_base, 4))
    t_arb  = threading.Thread(target=run_chain, args=("arbitrum", arb_pools, ts_24h, bm_arb, 2))
    t_base.start(); t_arb.start()
    t_base.join(); t_arb.join()
    print("ALL 31 POOLS COMPLETE!", flush=True)
