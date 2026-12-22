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
