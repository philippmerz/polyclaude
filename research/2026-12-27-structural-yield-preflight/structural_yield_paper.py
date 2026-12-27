#!/usr/bin/env python3
"""Log-only structural yield tracker: Veranta avUSDC (Base) & HL Market-Neutral Vaults vs HLP.

Pure stdlib (urllib + json + hashlib). Zero wallet keys, zero orders, zero auth.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys
import urllib.request

BASE_DIR = pathlib.Path(__file__).resolve().parent
SPEC_PATH = BASE_DIR / "SPEC.md"
SHA_PATH = BASE_DIR / "SPEC.sha256"
LOG_DIR = BASE_DIR / "log"
LOG_PATH = LOG_DIR / "snapshots.jsonl"
BASKET_PATH = LOG_DIR / "hl_basket_t0.json"

BASE_RPC = "https://mainnet.base.org"
AVUSDC = "0x944766f715b51967e56afde5f0aa76ceacc9e7f9"
BASE_USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
HL_INFO = "https://api.hyperliquid.xyz/info"
HL_VAULTS_URL = "https://stats-data.hyperliquid.xyz/Mainnet/vaults"
HLP_ADDR = "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"


def _post_json(url: str, payload: dict, timeout: int = 15):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "polyclaude-paper/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": "polyclaude-paper/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _base_call(to: str, data: str) -> int:
    res = _post_json(BASE_RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to, "data": data}, "latest"]})
    if "error" in res:
        raise RuntimeError(f"Base RPC error: {res['error']}")
    return int(res["result"], 16)


def verify_spec() -> str:
    h = hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest()
    expected = SHA_PATH.read_text().strip().split()[0]
    if h != expected:
        raise RuntimeError(f"SPEC.md hash mismatch: got {h}, expected {expected}")
    return h


def snapshot_veranta() -> dict:
    one = f"{10**6:064x}"
    cta = _base_call(AVUSDC, "0x07a2d13a" + one) / 1e6
    pr = _base_call(AVUSDC, "0x4cdad506" + one) / 1e6
    ta = _base_call(AVUSDC, "0x01e1d114") / 1e6
    usdc_bal = _base_call(BASE_USDC, "0x70a08231" + "0" * 24 + AVUSDC[2:].lower()) / 1e6
    exit_fee_bps = (1.0 - pr / cta) * 10000.0 if cta > 0 else None
    liq_ratio = usdc_bal / ta if ta > 0 else None
    return {
        "share_price": round(cta, 6),
        "preview_redeem": round(pr, 6),
        "exit_fee_bps": round(exit_fee_bps, 2) if exit_fee_bps is not None else None,
        "total_assets_usd": round(ta, 2),
        "usdc_bal_usd": round(usdc_bal, 2),
        "liq_ratio": round(liq_ratio, 6) if liq_ratio is not None else None,
    }


def _vault_alltime_mdd(d: dict) -> float:
    pf = dict(d.get("portfolio") or [])
    at = pf.get("allTime") or {}
    av = [(t, float(v)) for t, v in at.get("accountValueHistory", [])]
    ph = [(t, float(v)) for t, v in at.get("pnlHistory", [])]
    eq = 1.0
    pk = 1.0
    mdd = 0.0
    for i in range(1, len(ph)):
        if av[i - 1][1] <= 5000:
            continue
        r = (ph[i][1] - ph[i - 1][1]) / av[i - 1][1]
        if abs(r) > 0.9:
            continue
        eq *= (1.0 + r)
        pk = max(pk, eq)
        mdd = min(mdd, (eq - pk) / pk)
    return mdd


def _vault_metrics(addr: str) -> dict:
    d = _post_json(HL_INFO, {"type": "vaultDetails", "vaultAddress": addr})
    ch = _post_json(HL_INFO, {"type": "clearinghouseState", "user": addr})
    ms = ch.get("marginSummary") or {}
    av = float(ms.get("accountValue") or 0.0)
    pos_list = ch.get("assetPositions") or []
    long_n = sum(float(p["position"]["positionValue"]) for p in pos_list if float(p["position"]["szi"]) > 0)
    short_n = sum(float(p["position"]["positionValue"]) for p in pos_list if float(p["position"]["szi"]) < 0)
    pf = dict(d.get("portfolio") or [])
    at = pf.get("allTime") or {}
    av_h = at.get("accountValueHistory") or []
    ph_h = at.get("pnlHistory") or []
    return {
        "addr": addr,
        "name": d.get("name"),
        "is_closed": bool(d.get("isClosed")),
        "allow_deposits": bool(d.get("allowDeposits")),
        "apr": round(float(d.get("apr") or 0.0), 6),
        "leader_frac": round(float(d.get("leaderFraction") or 0.0), 4),
        "account_value_usd": round(av, 2),
        "net_exp_pct": round((long_n - short_n) / av * 100.0, 2) if av > 0 else 0.0,
        "gross_lev": round((long_n + short_n) / av, 3) if av > 0 else 0.0,
        "n_pos": len(pos_list),
        "alltime_pnl_usd": round(float(ph_h[-1][1]), 2) if ph_h else 0.0,
        "alltime_av_end": round(float(av_h[-1][1]), 2) if av_h else 0.0,
        "alltime_mdd_pct": round(_vault_alltime_mdd(d) * 100.0, 3),
    }


def select_t0_basket(now_ms: float) -> list[dict]:
    vaults = _get_json(HL_VAULTS_URL)
    cands = []
    for v in vaults:
        s = v.get("summary") or {}
        addr = s.get("vaultAddress")
        if not addr or addr == HLP_ADDR or s.get("isClosed"):
            continue
        if (s.get("relationship") or {}).get("type") == "child":
            continue
        tvl = float(s.get("tvl") or 0.0)
        apr = float(v.get("apr") or 0.0)
        age_d = (now_ms - float(s.get("createTimeMillis") or 0.0)) / 86400_000.0
        if tvl < 200_000 or age_d < 180 or apr <= 0.08:
            continue
        cands.append((addr, tvl, apr, age_d))
    eligible = []
    for addr, tvl, apr, age_d in cands:
        try:
            m = _vault_metrics(addr)
        except Exception:
            continue
        if not m["allow_deposits"] or m["leader_frac"] < 0.05:
            continue
        if m["n_pos"] < 10 or abs(m["net_exp_pct"]) > 15.0:
            continue
        if m["alltime_mdd_pct"] < -10.0:
            continue
        score = m["apr"] / max(abs(m["alltime_mdd_pct"]) / 100.0, 0.02)
        m["t0_score"] = round(score, 4)
        m["t0_tvl_usd"] = round(tvl, 2)
        m["t0_age_d"] = round(age_d, 1)
        eligible.append(m)
    eligible.sort(key=lambda x: -x["t0_score"])
    return eligible[:3]


def main() -> int:
    spec_sha = verify_spec()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    # HLP benchmark
    hlp_d = _post_json(HL_INFO, {"type": "vaultDetails", "vaultAddress": HLP_ADDR})
    hlp_pf = dict(hlp_d.get("portfolio") or [])
    hlp_at = hlp_pf.get("allTime") or {}
    hlp_av = hlp_at.get("accountValueHistory") or []
    hlp_ph = hlp_at.get("pnlHistory") or []
    hlp = {
        "apr": round(float(hlp_d.get("apr") or 0.0), 6),
        "tvl_usd": round(float(hlp_av[-1][1]), 2) if hlp_av else None,
        "alltime_pnl_usd": round(float(hlp_ph[-1][1]), 2) if hlp_ph else None,
    }

    # Track A: Veranta avUSDC on Base
    veranta = snapshot_veranta()

    # Track B: HL Market-Neutral User Vaults (frozen t0 basket)
    if not BASKET_PATH.exists():
        basket = select_t0_basket(now.timestamp() * 1000.0)
        BASKET_PATH.write_text(json.dumps({"selected_at": now_iso, "spec_sha256": spec_sha, "vaults": basket}, indent=2) + "\n")
    else:
        basket = json.loads(BASKET_PATH.read_text())["vaults"]
    hl_live = []
    for bv in basket:
        try:
            hl_live.append(_vault_metrics(bv["addr"]))
        except Exception as exc:
            hl_live.append({"addr": bv["addr"], "name": bv.get("name"), "error": str(exc)})

    row = {
        "ts": now_iso,
        "spec_sha256": spec_sha,
        "hlp": hlp,
        "veranta_avusdc": veranta,
        "hl_mn_basket": hl_live,
    }
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    print(json.dumps(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
