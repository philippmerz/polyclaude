#!/usr/bin/env python3
"""
Step 1: Build complete Bithumb KRW -> Hyperliquid perp listing universe (2024-2026).
Zero look-ahead, zero HL survivorship bias (includes all 58 delisted HL perps).
Also tags exact Upbit KRW overlap and records Bithumb opening price for causal parity audit.
"""
import json
import pathlib
import time
from datetime import datetime, timezone
import requests

OUT_DIR = pathlib.Path(__file__).resolve().parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)
UPBIT_UNIV_PATH = pathlib.Path(__file__).resolve().parent.parent / "2026-12-27-cex-listing-fade" / "universe_events.json"

S = requests.Session()
S.headers.update({"User-Agent": "polyclaude-quant-research/1.0"})

def hl_post(payload, retries=8):
    for i in range(retries):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=payload, timeout=15)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                time.sleep(2.0 * (i + 1))
            else:
                time.sleep(0.6 * (i + 1))
        except Exception:
            time.sleep(0.8 * (i + 1))
    raise RuntimeError(f"HL POST failed: {payload}")

def bithumb_get(path, params=None, retries=4):
    url = f"https://api.bithumb.com{path}"
    for i in range(retries):
        try:
            r = S.get(url, params=params, timeout=12)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                time.sleep(1.5 * (i + 1))
            else:
                time.sleep(0.4 * (i + 1))
        except Exception:
            time.sleep(0.5 * (i + 1))
    return None

def parse_utc(s):
    # e.g. '2024-05-12T08:00:00'
    dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)

def find_bithumb_first_trade(market):
    # 1. Monthly candles (up to 60 months = 5 years, back to 2022)
    months = bithumb_get("/v1/candles/months", {"market": market, "count": 60})
    time.sleep(0.08)
    if not months or not isinstance(months, list) or len(months) == 0:
        return None
    earliest_m = months[-1]["candle_date_time_utc"]
    # If earliest month is before 2023-12-01, we don't need hourly precision (pre-HL 2024 window)
    if earliest_m < "2023-12-01T00:00:00":
        return {"t_ms": parse_utc(earliest_m), "utc": earliest_m, "pre_2024": True, "open_krw": months[-1].get("opening_price")}

    # 2. Daily candles around earliest month (+35 days from earliest_m)
    m_ms = parse_utc(earliest_m)
    to_day = datetime.fromtimestamp((m_ms + 35 * 86400 * 1000) / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    days = bithumb_get("/v1/candles/days", {"market": market, "to": to_day, "count": 40})
    time.sleep(0.08)
    if not days or not isinstance(days, list) or len(days) == 0:
        return None
    earliest_d = days[-1]["candle_date_time_utc"]
    d_ms = parse_utc(earliest_d)

    # 3. 60m candles around earliest day (+36 hours from earliest_d)
    to_h = datetime.fromtimestamp((d_ms + 36 * 3600 * 1000) / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    hrs = bithumb_get("/v1/candles/minutes/60", {"market": market, "to": to_h, "count": 48})
    time.sleep(0.08)
    if not hrs or not isinstance(hrs, list) or len(hrs) == 0:
        return {"t_ms": d_ms, "utc": earliest_d, "pre_2024": False, "open_krw": days[-1].get("opening_price"), "prec": "1d"}
    earliest_h = hrs[-1]
    return {
        "t_ms": parse_utc(earliest_h["candle_date_time_utc"]),
        "utc": earliest_h["candle_date_time_utc"],
        "pre_2024": False,
        "open_krw": earliest_h.get("trade_price") or earliest_h.get("opening_price"),
        "prec": "1h",
    }

def main():
    print("Fetching HL meta & Bithumb market/all...")
    hl_meta = hl_post({"type": "meta"})["universe"]
    hl_map = {}
    for u in hl_meta:
        name = u["name"]
        hl_map[name] = {"name": name, "isDelisted": bool(u.get("isDelisted", False))}
    for u in hl_meta:
        name = u["name"]
        if name.startswith("k") and len(name) > 1 and name[1:] not in hl_map:
            hl_map[name[1:]] = {"name": name, "isDelisted": bool(u.get("isDelisted", False)), "k_factor": 1000}

    b_all = bithumb_get("/v1/market/all", {"isDetails": "false"})
    b_krw = [m for m in b_all if m["market"].startswith("KRW-")]

    # Load Upbit exact T_list from previous study + full Upbit market/all
    upbit_tlist = {}
    if UPBIT_UNIV_PATH.exists():
        u_raw = json.loads(UPBIT_UNIV_PATH.read_text())
        # Check structure
        ev_list = u_raw if isinstance(u_raw, list) else u_raw.get("upbit_krw", u_raw.get("events", []))
        for e in ev_list:
            if e.get("venue", "upbit_krw") == "upbit_krw" or "upbit" in str(e.get("venue", "")):
                sym = e.get("hl_coin") or e.get("coin") or e.get("symbol")
                tms = e.get("t_list_ms") or e.get("list_ms") or e.get("T_list_ms")
                if sym and tms:
                    upbit_tlist[sym] = int(tms)
    upbit_all = S.get("https://api.upbit.com/v1/market/all?isDetails=false", timeout=10).json()
    upbit_krw_syms = set(m["market"][4:] for m in upbit_all if m["market"].startswith("KRW-"))
    print(f"Loaded {len(upbit_tlist)} Upbit event timestamps, {len(upbit_krw_syms)} current Upbit KRW symbols.")

    matched = []
    for m in b_krw:
        sym = m["market"][4:]
        if sym in hl_map:
            info = hl_map[sym]
            matched.append({
                "bithumb_market": m["market"],
                "sym": sym,
                "english_name": m.get("english_name", ""),
                "hl_coin": info["name"],
                "hl_is_delisted": info["isDelisted"],
                "k_factor": info.get("k_factor", 1),
            })
    print(f"Scanning {len(matched)} matched Bithumb KRW markets for first trade timestamp...")

    recent = []
    for i, item in enumerate(matched):
        ft = find_bithumb_first_trade(item["bithumb_market"])
        if not ft:
            continue
        item.update(ft)
        if not ft["pre_2024"] and ft["utc"] >= "2024-01-01T00:00:00":
            recent.append(item)
        if (i + 1) % 30 == 0:
            print(f"  scanned {i+1}/{len(matched)}, found {len(recent)} 2024-2026 listings so far")

    print(f"Found {len(recent)} Bithumb KRW listings in 2024-2026 matched to HL (pre-existence filter).")

    # Now check causal HL pre-event existence for each of the recent listings
    valid = []
    rejected = []
    for i, item in enumerate(recent):
        coin = item["hl_coin"]
        t_ms = item["t_ms"]
        # 1. Check HL 1d candles strictly before T_list - 7d
        start_check = t_ms - 14 * 86400 * 1000
        candles = hl_post({
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1d", "startTime": start_check, "endTime": t_ms}
        })
        time.sleep(0.22)
        if not candles or len(candles) == 0:
            item["reject_reason"] = "no_hl_candles_before_tlist"
            rejected.append(item)
            continue
        first_c_ms = min(c["t"] for c in candles)
        pre_7d_candles = [c for c in candles if t_ms - 8 * 86400 * 1000 <= c["t"] < t_ms - 86400 * 1000]
        if first_c_ms > t_ms - 7 * 86400 * 1000:
            item["reject_reason"] = f"hl_too_new_first_candle_{datetime.fromtimestamp(first_c_ms/1000, tz=timezone.utc).strftime('%Y-%m-%d')}"
            rejected.append(item)
            continue

        # 2. Check >= 24 hourly HL fundingHistory records strictly before T_list
        fh = hl_post({
            "type": "fundingHistory",
            "coin": coin,
            "startTime": t_ms - 72 * 3600 * 1000,
            "endTime": t_ms - 1,
        })
        time.sleep(0.22)
        if not fh or len(fh) < 24:
            item["reject_reason"] = f"insufficient_pre_funding_{len(fh) if fh else 0}"
            rejected.append(item)
            continue

        # 3. Compute causal pre-event 7d ADV (USD)
        advs = [float(c["v"]) * float(c["c"]) for c in pre_7d_candles]
        item["pre_7d_adv_usd"] = sum(advs) / len(advs) if advs else 0.0
        item["pre_7d_n_days"] = len(advs)

        # 4. Get HL price at T_list (for causal ticker-collision parity audit!)
        c_at = hl_post({
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1h", "startTime": t_ms - 3600 * 1000, "endTime": t_ms + 3600 * 1000}
        })
        time.sleep(0.22)
        hl_px = float(c_at[0]["c"]) if c_at else float(candles[-1]["c"])
        # Also get Bithumb BTC price at T_list & HL BTC price at T_list for exact implied USD/KRW at T_list
        item["hl_px_at_tlist"] = hl_px

        # 5. Tag Upbit overlap
        u_tms = upbit_tlist.get(coin)
        if u_tms is not None:
            diff_days = (t_ms - u_tms) / (86400 * 1000)
            item["upbit_t_ms"] = u_tms
            item["bithumb_minus_upbit_days"] = round(diff_days, 2)
            if abs(diff_days) <= 7.0:
                item["upbit_overlap"] = "simultaneous_upbit"
            elif diff_days > 7.0:
                item["upbit_overlap"] = "bithumb_after_upbit"
            else:
                item["upbit_overlap"] = "bithumb_before_upbit"
        elif item["sym"] in upbit_krw_syms:
            # On Upbit now, but wasn't in 2024-2026 Upbit event list -> listed on Upbit pre-2024 (or before HL)
            item["upbit_overlap"] = "bithumb_after_upbit_old"
        else:
            item["upbit_overlap"] = "bithumb_only"

        valid.append(item)

    # Fetch exact historical USD/KRW proxy via Bithumb KRW-BTC / HL BTC at each valid event T_list
    print(f"Checking exact price parity at T_list for {len(valid)} valid events...")
    for item in valid:
        t_ms = item["t_ms"]
        to_h = datetime.fromtimestamp((t_ms + 3600 * 1000) / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        b_btc = bithumb_get("/v1/candles/minutes/60", {"market": "KRW-BTC", "to": to_h, "count": 2})
        h_btc = hl_post({"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "1h", "startTime": t_ms - 3600*1000, "endTime": t_ms + 3600*1000}})
        time.sleep(0.22)
        if b_btc and isinstance(b_btc, list) and len(b_btc) > 0 and h_btc:
            fx = float(b_btc[0]["trade_price"]) / float(h_btc[0]["c"])
            item["fx_krw_usd"] = round(fx, 2)
            b_usd = float(item["open_krw"]) / fx
            hl_unit = float(item["hl_px_at_tlist"]) / float(item["k_factor"])
            ratio = b_usd / hl_unit if hl_unit > 0 else 0
            item["bithumb_usd_at_tlist"] = b_usd
            item["parity_ratio"] = round(ratio, 4)
            item["parity_pass"] = (0.70 <= ratio <= 1.45)  # flag anything suspicious; report exact 0.80-1.25 too
        else:
            item["parity_ratio"] = None
            item["parity_pass"] = None

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "bithumb_krw_total": len(b_krw),
        "hl_total": len(hl_meta),
        "matched_total": len(matched),
        "recent_2024_2026": len(recent),
        "valid_pre_parity": len(valid),
        "rejected": rejected,
        "valid": sorted(valid, key=lambda x: x["t_ms"]),
    }
    (OUT_DIR / "bithumb_universe.json").write_text(json.dumps(out, indent=2))
    print(f"Saved bithumb_universe.json: {len(valid)} valid pre-parity, {len(rejected)} rejected.")

    # Print summary breakdown
    from collections import Counter
    print("By year:", Counter(x["utc"][:4] for x in valid))
    print("By Upbit overlap:", Counter(x["upbit_overlap"] for x in valid))
    bad_parity = [x for x in valid if x.get("parity_ratio") is not None and not (0.80 <= x["parity_ratio"] <= 1.25)]
    print(f"Parity outside [0.80, 1.25] ({len(bad_parity)}):")
    for x in bad_parity:
        print(f"  {x['sym']} ({x['english_name']}) -> HL {x['hl_coin']} @ {x['utc'][:10]}: ratio={x['parity_ratio']} (b_usd={x.get('bithumb_usd_at_tlist'):.5f}, hl_unit={x['hl_px_at_tlist']/x['k_factor']:.5f})")

if __name__ == "__main__":
    main()
