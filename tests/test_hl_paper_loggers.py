#!/usr/bin/env python3
"""Unit tests for Hyperliquid zero-capital paper loggers."""
from __future__ import annotations

import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import hl_paper_common as C
import hl_unlock_paper as U
import hl_negfund_paper as N


def test_walk_l2_book_buy_and_sell_multilevel():
    book = {
        "levels": [
            # bids (descending)
            [{"px": "99.5", "sz": "0.5"}, {"px": "99.0", "sz": "2.0"}],
            # asks (ascending)
            [{"px": "100.5", "sz": "0.5"}, {"px": "101.0", "sz": "2.0"}],
        ]
    }
    # mid = 100.0, spread = 1.0 / 100.0 = 100 bps
    # Buy $100: takes 0.5 @ 100.5 ($50.25) + $49.75 @ 101.0 (0.4925742574 qty)
    b = C.walk_l2_book(book, "buy", 100.0)
    assert b["ok"] is True
    assert b["mid"] == pytest.approx(100.0)
    assert b["spread_bps"] == pytest.approx(100.0)
    expected_qty = 0.5 + (100.0 - 50.25) / 101.0
    expected_vwap = 100.0 / expected_qty
    assert b["vwap"] == pytest.approx(expected_vwap)
    assert b["slip_bps"] == pytest.approx((expected_vwap - 100.0) / 100.0 * 10000.0)
    assert b["slip_bps"] > 50.0  # worse than half-spread because it walked level 2

    # Sell $100: takes 0.5 @ 99.5 ($49.75) + $50.25 @ 99.0
    s = C.walk_l2_book(book, "sell", 100.0)
    assert s["ok"] is True
    exp_s_qty = 0.5 + (100.0 - 49.75) / 99.0
    exp_s_vwap = 100.0 / exp_s_qty
    assert s["vwap"] == pytest.approx(exp_s_vwap)
    assert s["slip_bps"] == pytest.approx((100.0 - exp_s_vwap) / 100.0 * 10000.0)
    assert s["slip_bps"] > 50.0


def test_walk_l2_book_insufficient_depth_and_empty():
    thin = {"levels": [[{"px": "10.0", "sz": "1.0"}], [{"px": "10.1", "sz": "1.0"}]]}
    res = C.walk_l2_book(thin, "buy", 100.0)
    assert res["ok"] is False
    assert res["error"] == "insufficient_depth"

    empty = {"levels": [[], []]}
    assert C.walk_l2_book(empty, "buy", 50.0)["ok"] is False


def test_compute_funding_pnl_signs_and_dedup():
    rows = [
        {"time": 1000, "fundingRate": 0.001},   # at since_ms -> excluded
        {"time": 2000, "fundingRate": 0.001},   # +0.1%: longs pay, shorts receive
        {"time": 3000, "fundingRate": -0.002},  # -0.2%: shorts pay, longs receive
        {"time": 4000, "fundingRate": 0.005},   # after until_ms -> excluded
    ]
    # Long $100: -0.001 + 0.002 = +0.001 (+$0.10)
    r_l, usd_l, hrs_l, last_l = C.compute_funding_pnl("long", 100.0, rows, 1000, 3000)
    assert hrs_l == 2
    assert last_l == 3000
    assert r_l == pytest.approx(0.001)
    assert usd_l == pytest.approx(0.10)

    # Short $100: +0.001 - 0.002 = -0.001 (-$0.10)
    r_s, usd_s, hrs_s, last_s = C.compute_funding_pnl("short", 100.0, rows, 1000, 3000)
    assert hrs_s == 2
    assert r_s == pytest.approx(-0.001)
    assert usd_s == pytest.approx(-0.10)

    # Incremental call with since_ms=last_l should accrue 0 hours for the same window
    r2, usd2, hrs2, _ = C.compute_funding_pnl("long", 100.0, rows, last_l, 3000)
    assert hrs2 == 0 and r2 == 0.0 and usd2 == 0.0


def test_extract_cliff_events_same_day_aggregation():
    # Day 1 (2026-12-28): unlocked=1000; Day 2 (2026-12-29): cliff of 40 + 25 = 65 -> 6.5% (primary)
    d1 = 1798416000  # 2026-12-28 00:00 UTC
    d2 = d1 + 86400  # 2026-12-29 00:00 UTC
    fake_dl = {
        "documentedData": {
            "data": [
                {"data": [{"timestamp": d1, "unlocked": 600.0}, {"timestamp": d2, "unlocked": 640.0}]},
                {"data": [{"timestamp": d1, "unlocked": 400.0}, {"timestamp": d2, "unlocked": 425.0}]},
            ]
        },
        "metadata": {
            "events": [
                {"timestamp": d2, "unlockType": "cliff", "category": "insiders", "noOfTokens": [40.0], "description": "team"},
                {"timestamp": d2 + 3600, "unlockType": "cliff", "category": "investors", "noOfTokens": [25.0], "description": "vc"},
                {"timestamp": d2, "unlockType": "linear", "category": "ecosystem", "noOfTokens": [10.0, 5.0]},
            ]
        },
    }
    evs = U.extract_cliff_events_from_dl("fake-slug", "FAKE", fake_dl, min_pct=3.0)
    assert len(evs) == 1
    e = evs[0]
    assert e["tokens"] == pytest.approx(65.0)
    assert e["pre_unlocked"] == pytest.approx(1000.0)
    assert e["pct_unlocked"] == pytest.approx(6.5)
    assert e["tier"] == "primary_5pct"
    assert e["event_date"] == "2026-12-29"
    assert e["entry_date"] == "2026-12-22"
    assert e["shadow_exit_date"] == "2026-12-28"


def test_signal_matches_variant_and_unlock_conflict():
    # Moderate negative funding (-120%/yr = -1.20)
    assert N.signal_matches_variant(-1.20, N.VARIANTS["primary_capped_filtered"], in_unlock_window=False) is True
    assert N.signal_matches_variant(-1.20, N.VARIANTS["primary_capped_filtered"], in_unlock_window=True) is False
    assert N.signal_matches_variant(-1.20, N.VARIANTS["primary_capped_raw"], in_unlock_window=True) is True

    # Extreme negative funding (-250%/yr = -2.50): excluded from capped, allowed in uncapped
    assert N.signal_matches_variant(-2.50, N.VARIANTS["primary_capped_raw"], in_unlock_window=False) is False
    assert N.signal_matches_variant(-2.50, N.VARIANTS["shadow_uncapped_filtered"], in_unlock_window=False) is True
    assert N.signal_matches_variant(-2.50, N.VARIANTS["shadow_uncapped_filtered"], in_unlock_window=True) is False
    assert N.signal_matches_variant(-2.50, N.VARIANTS["shadow_uncapped_raw"], in_unlock_window=True) is True

    # Mild negative funding (-50%/yr): excluded from all
    for v_cfg in N.VARIANTS.values():
        assert N.signal_matches_variant(-0.50, v_cfg, in_unlock_window=False) is False


def test_unlock_exit_metrics_decomposition():
    pos = {
        "notional_100": 100.0,
        "notional_50": 50.0,
        "coin_fund_rate": -0.005,   # short paid 50 bps funding
        "btc_fund_rate": -0.001,    # long BTC paid 10 bps funding
        "fund_hours_coin": 168,
        "fund_hours_btc": 168,
        "entry_coin_snap": {"mid": 10.0, "fills": {"100": {"ok": True, "vwap": 9.99}, "50": {"ok": True, "vwap": 9.995}}},
        "entry_btc_snap": {"mid": 100000.0, "fills": {"100": {"ok": True, "vwap": 100010.0}, "50": {"ok": True, "vwap": 100005.0}}},
    }
    # Coin drops 10% (mid 10 -> 9), BTC flat (100000 -> 100000)
    c_out = {"mid": 9.0, "fills": {"100": {"ok": True, "vwap": 9.01}, "50": {"ok": True, "vwap": 9.005}}}
    b_out = {"mid": 100000.0, "fills": {"100": {"ok": True, "vwap": 99990.0}, "50": {"ok": True, "vwap": 99995.0}}}
    m = U._compute_exit_metrics(pos, c_out, b_out)
    assert m["gross_hedged_ret_mid"] == pytest.approx(0.10)
    assert m["net_fund_rate"] == pytest.approx(-0.006)
    assert m["taker_fee_rate"] == pytest.approx(0.0018)
    assert m["net_maker_shadow_ret"] == pytest.approx(0.10 - 0.006 - 0.0006)
    assert m["net_taker_ret_100"] < m["net_taker_ret_50_pilot"] < m["net_maker_shadow_ret"]


# ---------------------------------------------------------------------------
# Non-spec hygiene fixes (26 Dec 2026): BAD_SLUGS 'stable', DeFiLlama identity
# guard (layerzero/Stargate collision), compact streaming DeFiLlama parser.
# ---------------------------------------------------------------------------
import json as _json


def _dl_payload(pid, token, gecko, cliff_ts, cliff_tokens, pre_unlocked):
    day = 86400
    return {
        "name": "X",
        "gecko_id": gecko,
        "pId": pid,
        "defillamaIds": [pid],
        "supplyMetrics": {"maxSupply": 1000},
        "unlockUsdChart": [[1, 2]],
        "documentedData": {"data": [
            {"label": "a", "data": [
                {"timestamp": cliff_ts - 3 * day, "unlocked": pre_unlocked / 2, "rawEmission": 1},
                {"timestamp": cliff_ts - day, "unlocked": pre_unlocked / 2},
            ]},
            {"label": "b", "data": [
                {"timestamp": cliff_ts - 3 * day, "unlocked": pre_unlocked / 2},
                {"timestamp": cliff_ts - day, "unlocked": pre_unlocked / 2},
            ]},
        ]},
        "metadata": {
            "token": token,
            "protocolIds": [pid],
            "events": [
                {"timestamp": cliff_ts, "unlockType": "cliff", "category": "insiders",
                 "noOfTokens": [cliff_tokens], "description": "team"},
            ],
        },
    }


def test_bad_slugs_blocks_stale_stable():
    assert "stable" in U.BAD_SLUGS
    assert "velodrome-v3" in U.BAD_SLUGS


def test_compact_parser_matches_full_json_extraction():
    payload = _dl_payload("4867", "coingecko:layerzero", "layerzero", 1798416000 + 5 * 86400, 65.0, 1000.0)
    raw = _json.dumps(payload, indent=1)
    comp = U.compact_dl_from_bytes(raw)
    assert U.COMPACT_DL_AGG_KEY in comp and "documentedData" not in comp
    assert U.dl_identity(comp) == U.dl_identity(payload)
    a = U.extract_cliff_events_from_dl("layerzero", "ZRO", payload, 3.0)
    b = U.extract_cliff_events_from_dl("layerzero", "ZRO", comp, 3.0)
    assert a == b
    assert len(a) == 1 and a[0]["pct_unlocked"] == pytest.approx(6.5)
    # escaped strings / nested skipped containers must not confuse the skipper
    weird = {"skip": {"s": 'quote " brace } ] {', "arr": [1, {"x": ["]"]}]}, **payload}
    assert U.extract_cliff_events_from_dl("layerzero", "ZRO", U.compact_dl_from_bytes(_json.dumps(weird)), 3.0) == a
    protos = [{"id": "1", "symbol": "AAA", "gecko_id": None, "name": "A", "slug": "a", "tvl": 3, "chains": ["x"]}]
    assert U.compact_protocols_from_bytes(_json.dumps(protos)) == [
        {"id": "1", "symbol": "AAA", "gecko_id": None, "name": "A", "slug": "a"}
    ]


def test_dl_identity_guard_detects_layerzero_stargate_collision():
    good = U.dl_identity(_dl_payload("4867", "coingecko:layerzero", "layerzero", 0, 1, 1))
    bad = U.dl_identity(_dl_payload("1571", "ethereum:0xaf5191b0de278c7286d6c7cc6ab6bb8a73ba2cd6", "layerzero", 0, 1, 1))
    owners = U._pinned_pid_owner()
    assert U.dl_identity_conflict("layerzero", good, None, owners) is None
    assert U.dl_identity_conflict("layerzero", bad, None, owners) is not None
    # another slug serving LayerZero's pinned protocol id is also a collision
    assert U.dl_identity_conflict("some-other-slug", good, None, owners) is not None
    # unpinned slug: drift vs last verified identity is rejected, stable identity passes
    base = {"pids": ["111"], "token": "coingecko:aave", "gecko_id": "aave"}
    same = {"pids": ["111"], "token": "coingecko:aave", "gecko_id": "aave"}
    drift = {"pids": ["222"], "token": "coingecko:aave", "gecko_id": "aave"}
    tok_drift = {"pids": ["111"], "token": "ethereum:0xdead", "gecko_id": "aave"}
    assert U.dl_identity_conflict("aave", same, base, owners) is None
    assert U.dl_identity_conflict("aave", drift, base, owners) is not None
    assert U.dl_identity_conflict("aave", tok_drift, base, owners) is not None


def test_refresh_guard_restores_zro_and_excludes_stable(tmp_path, monkeypatch):
    cliff = 1798416000 + 30 * 86400  # within 90d window of "today" only if today is near; use patched clock below
    payloads = {
        "layerzero": _dl_payload("1571", "ethereum:0xaf5191b0de278c7286d6c7cc6ab6bb8a73ba2cd6", "layerzero", cliff, 50.0, 1000.0),
        "stable": _dl_payload("7086", "coingecko:stable-2", "stable-2", cliff, 80.0, 1000.0),
        "eigencloud": _dl_payload("5291", "coingecko:eigencloud", "eigencloud", cliff, 40.0, 1000.0),
    }
    fetched = []

    def fake_fetch(slug, max_age_sec=0):
        fetched.append(slug)
        return U.compact_dl_from_bytes(_json.dumps(payloads[slug]))

    def fake_bytes(url, retries=4, timeout=25.0):
        if url == C.DL_PROTOCOLS_URL:
            return b"[]"
        if url == C.DL_EMISSIONS_LIST_URL:
            return _json.dumps(["layerzero", "stable", "eigencloud"]).encode()
        raise AssertionError(url)

    monkeypatch.setattr(U, "_fetch_dl_slug_compact", fake_fetch)
    monkeypatch.setattr(U, "_http_get_bytes", fake_bytes)
    snap = tmp_path / "snap.jsonl"
    monkeypatch.setattr(U, "SNAPSHOTS_PATH", snap)
    from datetime import datetime, timezone
    fixed_now = datetime.fromtimestamp(1798416000, tz=timezone.utc)
    monkeypatch.setattr(C, "utc_now", lambda: fixed_now)

    hl_univ = {c: {"is_delisted": False} for c in ("ZRO", "STABLE", "EIGEN", "BTC")}
    state = {"last_dl_refresh_epoch": 0, "last_schedule_map": {}, "schedule_diffs_detected": 0}
    U.refresh_defillama_schedules(state, hl_univ, force=True)

    assert "stable" not in fetched  # blocked before fetch
    keys = [e["event_key"] for e in state["upcoming_events"]]
    assert not any(k.startswith("STABLE:") for k in keys)
    zro = [e for e in state["upcoming_events"] if e["hl_coin"] == "ZRO"]
    # collided payload has no real ZRO cliff; audited fallback restores the real ones in window
    assert [e["event_key"] for e in zro] == ["ZRO:2027-01-19", "ZRO:2027-02-18", "ZRO:2027-03-21"]
    assert any(e["hl_coin"] == "EIGEN" for e in state["upcoming_events"])
    assert [r["slug"] for r in state["dl_identity_rejects"]] == ["layerzero"]
    assert "layerzero" not in state["dl_slug_identity"]  # bad identity never becomes baseline
