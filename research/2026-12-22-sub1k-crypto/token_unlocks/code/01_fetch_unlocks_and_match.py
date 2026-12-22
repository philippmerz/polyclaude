#!/usr/bin/env python3
"""
Step 1: Download DefiLlama emissions/unlocks dataset (367 protocols) and
Hyperliquid perp universe (active + delisted), map protocols to HL perps,
and extract all cliff unlock & linear emission-change events with zero-lookahead
pre-event circulating/unlocked supply.
"""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import requests
import pandas as pd
import numpy as np

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/token_unlocks"
DATA_DIR = os.path.join(BASE_DIR, "data")
DL_DIR = os.path.join(DATA_DIR, "dl_raw")
os.makedirs(DL_DIR, exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "polyclaude-quant-research/1.0"})

def fetch_json(url, method="GET", payload=None, retries=10):
    import random
    for i in range(retries):
        try:
            if method == "GET":
                r = requests.get(url, timeout=25, headers={"User-Agent": "polyclaude-quant-research/1.0"})
            else:
                r = requests.post(url, json=payload, timeout=25, headers={"Content-Type": "application/json"})
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(20.0, 1.0 * (1.6 ** i)) + random.uniform(0.1, 0.7)
                if i >= 2:
                    print(f"HTTP {r.status_code} for {url}, retry {i+1} in {wait:.1f}s", flush=True)
                time.sleep(wait)
                continue
            print(f"HTTP {r.status_code} for {url}: {r.text[:150]}", flush=True)
            return None
        except Exception as e:
            print(f"Err {e} for {url} (try {i+1})", flush=True)
            time.sleep(1.0 * (i + 1))
    return None

def fetch_dl_protocol(slug):
    out_path = os.path.join(DL_DIR, f"{slug}.json")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 10:
        with open(out_path, "r") as f:
            return slug, json.load(f)
    data = fetch_json(f"https://defillama-datasets.llama.fi/emissions/{slug}")
    if data is not None:
        with open(out_path, "w") as f:
            json.dump(data, f)
    return slug, data

def main():
    t0 = time.time()
    # 1. Fetch HL universe
    hl_meta = fetch_json("https://api.hyperliquid.xyz/info", method="POST", payload={"type": "metaAndAssetCtxs"})
    univ = hl_meta[0]["universe"]
    ctxs = hl_meta[1]
    hl_rows = []
    for u, c in zip(univ, ctxs):
        hl_rows.append({
            "coin": u["name"],
            "is_delisted": bool(u.get("isDelisted", False)),
            "max_leverage": u.get("maxLeverage"),
            "mark_px": float(c.get("markPx") or 0),
            "day_ntl_vlm": float(c.get("dayNtlVlm") or 0),
            "open_interest": float(c.get("openInterest") or 0),
            "funding": float(c.get("funding") or 0),
        })
    hl_df = pd.DataFrame(hl_rows)
    hl_df.to_csv(os.path.join(DATA_DIR, "hl_universe.csv"), index=False)
    print(f"HL universe: {len(hl_df)} perps ({hl_df['is_delisted'].sum()} delisted)")

    # Test if delisted perps still return historical candles & funding on HL
    delisted_sample = hl_df[hl_df["is_delisted"]]["coin"].head(5).tolist()
    delisted_ok = 0
    for c in delisted_sample:
        res = fetch_json("https://api.hyperliquid.xyz/info", method="POST", payload={
            "type": "candleSnapshot",
            "req": {"coin": c, "interval": "1d", "startTime": 1672531200000, "endTime": int(time.time()*1000)}
        })
        if res and len(res) > 0:
            delisted_ok += 1
    print(f"Delisted HL candle availability check: {delisted_ok}/{len(delisted_sample)} returned history ({delisted_sample})")

    # 2. Fetch DefiLlama protocols list (for symbol / gecko_id lookup) + emissionsProtocolsList
    dl_protocols = fetch_json("https://api.llama.fi/protocols")
    pid_to_sym = {}
    gecko_to_sym = {}
    name_to_sym = {}
    slug_to_sym = {}
    if dl_protocols:
        for p in dl_protocols:
            sym = (p.get("symbol") or "").upper().strip()
            if not sym or sym == "-":
                continue
            if p.get("id"):
                pid_to_sym[str(p["id"])] = sym
            if p.get("gecko_id"):
                gecko_to_sym[str(p["gecko_id"]).lower()] = sym
            if p.get("name"):
                name_to_sym[str(p["name"]).lower().strip()] = sym
            if p.get("slug"):
                slug_to_sym[str(p["slug"]).lower().strip()] = sym
    print(f"Loaded {len(dl_protocols or [])} DefiLlama protocol metadata rows")

    slugs = fetch_json("https://defillama-datasets.llama.fi/emissionsProtocolsList")
    print(f"Fetching {len(slugs)} DefiLlama emissions JSONs...")

    # Parallel download
    all_dl = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(fetch_dl_protocol, s) for s in slugs]
        for f in as_completed(futs):
            slug, data = f.result()
            if data is not None:
                all_dl[slug] = data
    print(f"Downloaded {len(all_dl)}/{len(slugs)} emissions JSONs in {time.time()-t0:.1f}s")

    # 3. Map DL protocols to HL coins
    hl_coins = set(hl_df["coin"].tolist())
    # Also map k-prefixed HL coins (kPEPE -> PEPE, kBONK -> BONK, etc.)
    hl_norm_to_coin = {}
    for c in hl_coins:
        hl_norm_to_coin[c.upper()] = c
        if c.startswith("k") and len(c) > 1 and c[1:].isupper():
            hl_norm_to_coin[c[1:]] = c

    # Explicit known rebrand/slug->HL ticker overrides (audited)
    MANUAL_MAP = {
        "celestia": "TIA",
        "arbitrum": "ARB",
        "optimism": "OP",
        "starknet": "STRK",
        "sui": "SUI",
        "aptos": "APT",
        "dydx": "DYDX",
        "ethena": "ENA",
        "eigencloud": "EIGEN",
        "ether.fi": "ETHFI",
        "worldcoin": "WLD",
        "pyth-network": "PYTH",
        "jupiter": "JUP",
        "jito": "JTO",
        "wormhole": "W",
        "layerzero": "ZRO",
        "zksync": "ZK",
        "blast": "BLAST",
        "sei": "SEI",
        "ondo-finance": "ONDO",
        "pendle": "PENDLE",
        "hyperliquid": "HYPE",
        "movement": "MOVE",
        "berachain": "BERA",
        "story": "IP",
        "kaia": "KAIA",
        "sonic": "S",
        "fantom": "FTM",
        "polygon": "MATIC",
        "render": "RNDR",
        "sky": "MKR",
        "frax-share": "FXS",
        "apecoin": "APE",
        "blur": "BLUR",
        "immutable-x": "IMX",
        "immutable": "IMX",
        "avalanche": "AVAX",
        "solana": "SOL",
        "near": "NEAR",
        "injective-orderbook": "INJ",
        "injective": "INJ",
        "polkadot": "DOT",
        "polkadot-treasury": "DOT",
        "cosmos": "ATOM",
        "filecoin": "FIL",
        "the-graph": "GRT",
        "chainlink": "LINK",
        "aave": "AAVE",
        "uniswap": "UNI",
        "lido": "LDO",
        "curve-dex": "CRV",
        "gmx": "GMX",
        "synthetix": "SNX",
        "makerdao": "MKR",
        "compound-finance": "COMP",
        "sushi": "SUSHI",
        "1inch-network": "1INCH",
        "dodo": "DODO",
        "stepn": "GMT",
        "axelar": "AXL",
        "manta-network": "MANTA",
        "altlayer": "ALT",
        "pixels": "PIXEL",
        "portal": "PORTAL",
        "aevo": "AEVO",
        "saga": "SAGA",
        "omni-network": "OMNI",
        "rez": "REZ",
        "renzo": "REZ",
        "notcoin": "NOT",
        "io.net": "IO",
        "taiko": "TAIKO",
        "lista-dao": "LISTA",
        "bouncebit": "BB",
        "zetachain": "ZETA",
        "arkham": "ARKM",
        "cyberconnect": "CYBER",
        "space-id": "ID",
        "galxe": "GAL",
        "mav": "MAV",
        "maverick-protocol": "MAV",
        "stargate-finance": "STG",
        "radiant": "RDNT",
        "magic": "MAGIC",
        "treasure": "MAGIC",
        "gala": "GALA",
        "sandbox": "SAND",
        "decentraland": "MANA",
        "axie-infinity": "AXS",
        "illuvium": "ILV",
        "beam": "BEAM",
        "ronin": "RON",
        "ronin-bridge": "RON",
        "metis": "METIS",
        "mantle": "MNT",
        "scroll": "SCR",
        "linea": "LINEA",
        "virtuals-protocol": "VIRTUAL",
        "grass": "GRASS",
        "drift": "DRIFT",
        "kamino": "KMNO",
        "parcl": "PRCL",
        "tensor": "TNSR",
        "kaito": "KAITO",
        "plume": "PLUME",
        "initia": "INIT",
        "morpho": "MORPHO",
        "cowswap": "COW",
        "fluid": "FLUID",
        "usuala": "USUAL",
        "usual": "USUAL",
        "pudgy-penguins": "PENGU",
        "melania": "MELANIA",
        "trump": "TRUMP",
        "official-trump": "TRUMP",
        "ton": "TON",
        "bittensor": "TAO",
        "hedera": "HBAR",
        "algorand": "ALGO",
        "flow": "FLOW",
        "celo": "CELO",
        "mina": "MINA",
        "kava": "KAVA",
        "osmo": "OSMO",
        "osmosis": "OSMO",
        "dydx-v4": "DYDX",
        "aevo": "AEVO",
        "memecoin": "MEME",
        "myria": "MYRIA",
        "vana": "VANA",
        "solv-protocol": "SOLV",
        "redstone-finance": "RED",
        "doublezero": "2Z",
        "deepbook": "DEEP",
        "bluefin": "BLUE",
        "carv": "CARV",
        "flare": "FLR",
        "euler": "EUL",
        "balancer": "BAL",
        "convex-finance": "CVX",
        "hashflow": "HFT",
        "goldfinch": "GFI",
        "gearbox": "GEAR",
        "yearn-finance": "YFI",
        "pancakeswap": "CAKE",
        "raydium": "RAY",
        "orca": "ORCA",
        "meteora": "MET",
        "pump.fun": "PUMP",
        "monad": "MON",
        "aster": "ASTER",
        "lighter": "LIT",
        "megaeth": "MEGA",
        "zora": "ZORA",
        "somnia": "SOMI",
        "sahara": "SAHARA",
        "newton": "NEWT",
        "succinct": "PROVE",
        "wlfi": "WLFI",
        "world-liberty-financial": "WLFI",
        "plasma": "XPL",
        "avantis": "AVNT",
        "0g": "0G",
        "hemi": "HEMI",
        "apex": "APEX",
        "stable": "STABLE",
        "falcon-finance": "FF",
        "canton": "CC",
    }

    matched_protocols = []
    unmatched_sample = []

    for slug, d in all_dl.items():
        meta = d.get("metadata") or {}
        name = (d.get("name") or slug).strip()
        gecko_id = (d.get("gecko_id") or "").lower().strip()
        if not gecko_id and isinstance(meta.get("token"), str) and meta["token"].startswith("coingecko:"):
            gecko_id = meta["token"].split(":", 1)[1].lower().strip()
        pids = [str(x) for x in (d.get("defillamaIds") or meta.get("protocolIds") or [])]

        cand_syms = []
        if slug in MANUAL_MAP:
            cand_syms.append(MANUAL_MAP[slug])
        for pid in pids:
            if pid in pid_to_sym:
                cand_syms.append(pid_to_sym[pid])
        if gecko_id in gecko_to_sym:
            cand_syms.append(gecko_to_sym[gecko_id])
        if slug.lower() in slug_to_sym:
            cand_syms.append(slug_to_sym[slug.lower()])
        if name.lower() in name_to_sym:
            cand_syms.append(name_to_sym[name.lower()])
        # Try slug itself as ticker
        cand_syms.append(slug.upper().replace("-", ""))

        hl_coin = None
        for s in cand_syms:
            if s in hl_coins:
                hl_coin = s
                break
            if s.upper() in hl_norm_to_coin:
                hl_coin = hl_norm_to_coin[s.upper()]
                break

        if hl_coin:
            matched_protocols.append({
                "slug": slug,
                "name": name,
                "gecko_id": gecko_id,
                "hl_coin": hl_coin,
                "is_delisted": bool(hl_df.loc[hl_df["coin"] == hl_coin, "is_delisted"].iloc[0]),
                "n_events": len(meta.get("events") or []),
                "n_buckets": len((d.get("documentedData") or {}).get("data") or []),
            })
        else:
            unmatched_sample.append((slug, name, cand_syms[:3]))

    match_df = pd.DataFrame(matched_protocols).drop_duplicates(subset=["slug"])
    # Check duplicate hl_coin mappings (keep the one with most events/buckets)
    dups = match_df[match_df.duplicated("hl_coin", keep=False)].sort_values(["hl_coin", "n_events"], ascending=[True, False])
    if len(dups) > 0:
        print("Duplicate HL coin mappings (keeping highest n_events):")
        print(dups[["slug", "name", "hl_coin", "n_events"]].to_string(index=False))
        match_df = match_df.sort_values(["hl_coin", "n_events"], ascending=[True, False]).drop_duplicates("hl_coin", keep="first")

    match_df.to_csv(os.path.join(DATA_DIR, "dl_hl_mapping.csv"), index=False)
    print(f"\nMatched {len(match_df)} unique HL perps to DefiLlama emissions ({match_df['is_delisted'].sum()} delisted)!")
    print("Matched coins:", sorted(match_df["hl_coin"].tolist()))

    # 4. Extract events & daily unlocked supply series for all matched protocols
    cliff_events = []
    linear_events = []

    for _, row in match_df.iterrows():
        slug = row["slug"]
        hl_coin = row["hl_coin"]
        d = all_dl[slug]
        dd = (d.get("documentedData") or {}).get("data") or []
        meta = d.get("metadata") or {}
        events = meta.get("events") or []

        # Build daily total unlocked supply series from documentedData
        # Each bucket has data: [{timestamp, unlocked}, ...]
        ts_totals = {}
        max_supply_est = 0.0
        for b in dd:
            bdata = b.get("data") or []
            if not bdata:
                continue
            max_b = max(float(pt.get("unlocked") or 0) for pt in bdata)
            max_supply_est += max_b
            for pt in bdata:
                ts = int(pt["timestamp"])
                day_ts = (ts // 86400) * 86400
                ts_totals[day_ts] = ts_totals.get(day_ts, 0.0) + float(pt.get("unlocked") or 0)

        if not ts_totals:
            continue
        sorted_days = sorted(ts_totals.keys())
        sorted_vals = np.array([ts_totals[t] for t in sorted_days], dtype=float)

        def get_unlocked_before(ev_ts):
            # Strict ex-ante: total unlocked at day strictly before event day (T-2d to avoid UTC boundary bleed)
            ev_day = (int(ev_ts) // 86400) * 86400
            target = ev_day - 86400
            idx = np.searchsorted(sorted_days, target, side="right") - 1
            if idx < 0:
                return 0.0
            return float(sorted_vals[idx])

        for ev in events:
            ev_ts = ev.get("timestamp")
            if ev_ts is None:
                continue
            ev_ts = int(ev_ts)
            utype = (ev.get("unlockType") or "").lower()
            cat = (ev.get("category") or "uncategorized").lower()
            desc = ev.get("description") or ""
            no_tok = ev.get("noOfTokens") or []
            pre_unlocked = get_unlocked_before(ev_ts)

            if utype == "cliff" and len(no_tok) >= 1:
                tok = float(no_tok[0] or 0)
                if tok <= 0:
                    continue
                cliff_events.append({
                    "slug": slug,
                    "hl_coin": hl_coin,
                    "is_delisted": row["is_delisted"],
                    "event_ts": ev_ts,
                    "event_date": datetime.fromtimestamp(ev_ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                    "category": cat,
                    "tokens": tok,
                    "pre_unlocked": pre_unlocked,
                    "max_supply": max_supply_est,
                    "pct_unlocked": (tok / pre_unlocked * 100.0) if pre_unlocked > 0 else np.nan,
                    "pct_max_supply": (tok / max_supply_est * 100.0) if max_supply_est > 0 else np.nan,
                    "description": desc[:200],
                })
            elif utype == "linear" and len(no_tok) >= 2:
                old_r = float(no_tok[0] or 0)
                new_r = float(no_tok[1] or 0)
                if old_r == new_r:
                    continue
                linear_events.append({
                    "slug": slug,
                    "hl_coin": hl_coin,
                    "is_delisted": row["is_delisted"],
                    "event_ts": ev_ts,
                    "event_date": datetime.fromtimestamp(ev_ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                    "category": cat,
                    "old_rate_wk": old_r,
                    "new_rate_wk": new_r,
                    "delta_rate_wk": new_r - old_r,
                    "pct_rate_change": ((new_r - old_r) / old_r * 100.0) if old_r > 0 else np.nan,
                    "delta_wk_pct_unlocked": ((new_r - old_r) / pre_unlocked * 100.0) if pre_unlocked > 0 else np.nan,
                    "pre_unlocked": pre_unlocked,
                    "max_supply": max_supply_est,
                    "description": desc[:200],
                })

    cliff_df = pd.DataFrame(cliff_events)
    lin_df = pd.DataFrame(linear_events)
    cliff_df.to_csv(os.path.join(DATA_DIR, "dl_cliff_events_raw.csv"), index=False)
    lin_df.to_csv(os.path.join(DATA_DIR, "dl_linear_events_raw.csv"), index=False)

    # Filter to 2023-01-01 to 2026-12-22
    c_win = cliff_df[(cliff_df["event_date"] >= "2023-01-01") & (cliff_df["event_date"] <= "2026-12-22")]
    l_win = lin_df[(lin_df["event_date"] >= "2023-01-01") & (lin_df["event_date"] <= "2026-12-22")]
    print(f"\nRaw cliff events (all time): {len(cliff_df)}, in 2023-2026: {len(c_win)} across {c_win['hl_coin'].nunique()} HL coins")
    print("Cliff categories in 2023-2026:\n", c_win["category"].value_counts().head(12))
    print(f"\nRaw linear rate-change events (all time): {len(lin_df)}, in 2023-2026: {len(l_win)} across {l_win['hl_coin'].nunique()} HL coins")
    print("Linear step-downs (new_rate < old_rate) in 2023-2026:", (l_win["delta_rate_wk"] < 0).sum())
    print("Linear step-ups (new_rate > old_rate) in 2023-2026:", (l_win["delta_rate_wk"] > 0).sum())

if __name__ == "__main__":
    main()
