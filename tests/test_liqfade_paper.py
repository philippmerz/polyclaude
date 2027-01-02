"""Offline unit tests for the Lighter liquidation-fade read-only paper logger."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import liqfade_paper as L  # noqa: E402

T0 = 1_800_000_000_000  # exact 5m and 1h boundary
BAR = L.BAR_MS


class Clock:
    def __init__(self, t: int):
        self.t = t

    def __call__(self) -> int:
        return self.t


class FakeClient:
    def __init__(self):
        self.feed_pages = []
        self.books = {}
        self.candles = {}
        self.funding = {}
        self.recent_trades = []
        self.book_calls = []

    def fetch_liquidations(self, **kwargs):
        if self.feed_pages:
            return self.feed_pages.pop(0)
        return {"liquidations": [], "next_cursor": None}

    def fetch_order_book_details(self):
        rows = []
        for coin, spec in L.COIN_MAP.items():
            rows.append(
                {
                    "symbol": spec["symbol"],
                    "market_id": spec["market_id"],
                    "market_type": "perp",
                    "status": "active",
                    "taker_fee": "0.0000",
                    "maker_fee": "0.0000",
                    "is_taker_fee_enabled": True,
                    "is_maker_fee_enabled": True,
                    "min_quote_amount": "10.0",
                }
            )
        return rows

    def fetch_order_book(self, market_id, limit=100):
        self.book_calls.append(market_id)
        return self.books[market_id]

    def fetch_candles(self, market_id, resolution, start_ms, end_ms, count_back=20):
        key = (market_id, resolution)
        rows = self.candles.get(key, [])
        return [r for r in rows if start_ms <= r["t"] <= end_ms]

    def fetch_funding(self, market_id, start_ms, end_ms, resolution="1h", count_back=50):
        return self.funding.get(market_id, [])

    def fetch_recent_trades(self, market_id, limit=5):
        return self.recent_trades


def mk_book(best_bid: float, best_ask: float, depth_usd: float = 2000.0):
    bid_sz = depth_usd / best_bid
    ask_sz = depth_usd / best_ask
    return {
        "code": 200,
        "total_bids": 1,
        "total_asks": 1,
        "bids": [{"price": str(best_bid), "remaining_base_amount": str(bid_sz)}],
        "asks": [{"price": str(best_ask), "remaining_base_amount": str(ask_sz)}],
    }


def make_engine(tmp_path):
    clock = Clock(T0 - 200_000)
    fake = FakeClient()
    state = L.new_state("spec", clock.t)
    eng = L.Engine(fake, state, log_dir=tmp_path, clock_ms=clock, spec_sha="spec")
    return fake, clock, eng


def test_parse_book_aggregates_and_walk():
    payload = {
        "code": 200,
        "bids": [
            {"price": "100.0", "remaining_base_amount": "0.5"},
            {"price": "100.0", "remaining_base_amount": "0.5"},
            {"price": "99.0", "remaining_base_amount": "2.0"},
        ],
        "asks": [
            {"price": "100.5", "remaining_base_amount": "0.5"},
            {"price": "101.0", "remaining_base_amount": "2.0"},
        ],
    }
    book = L.parse_lighter_book(payload)
    assert book["ok"] and book["bids"][0] == [100.0, 1.0]
    b = L.walk_notional(book, "buy", 100.0)
    assert b["ok"]
    exp_qty = 0.5 + (100.0 - 50.25) / 101.0
    assert b["vwap"] == pytest.approx(100.0 / exp_qty)
    s = L.walk_notional(book, "sell", 100.0)
    assert s["ok"]
    assert s["vwap"] < book["mid"] < b["vwap"]
    diag = L.book_diagnostics(book)
    assert diag["100"]["round_trip_bp"] > 0


def test_burst_scheduling_and_reference_and_threshold(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    burst_start = T0 - BAR  # exact bar start; reference = bar starting T0-2*BAR
    fake.candles[(1, "5m")] = [
        {"t": T0 - 2 * BAR, "o": 99.0, "h": 101.0, "l": 98.0, "c": 100.0, "v": 1.0},
        {"t": T0 - BAR, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5, "v": 1.0},
    ]
    rows = []
    for i in range(3):
        rows.append(
            {
                "block_number": 1,
                "event_index": i,
                "leg_index": 0,
                "user": f"u{i}",
                "liquidated_user": f"0xu{i}",
                "coin": "BTC",
                "side": "A",
                "timestamp_ms": burst_start + 10_000 + i * 1000,
                "notional": "40000",
                "tid": 100 + i,
                "hash": f"0xh{i}",
            }
        )
    fake.feed_pages.append({"liquidations": rows, "next_cursor": None})
    clock.t = burst_start + 20_000  # feed poll while burst ongoing (last=+12s)
    eng.poll_once()
    # 120s quiet finalizes at last_fill+120s
    clock.t = burst_start + 12_000 + L.QUIET_MS + 1000
    eng.poll_once()
    assert len(eng.s["pending"]) == 1
    sig = eng.s["pending"][0]
    assert sig["notional"] == pytest.approx(120_000)
    assert sig["users"] == 3
    assert sig["entry_boundary_ms"] == T0  # next 5m boundary strictly after detection
    assert sig["reference"]["ok"]
    assert sig["reference"]["bar_start_ms"] == T0 - 2 * BAR
    assert sig["reference"]["reference_price"] == pytest.approx(100.0)


def test_entry_and_fixed_5m_exit_math(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    burst_start = T0 - BAR
    fake.candles[(1, "5m")] = [
        {"t": T0 - 2 * BAR, "o": 99.0, "h": 101.0, "l": 98.0, "c": 100.0, "v": 1.0},
    ]
    fake.candles[(1, "1m")] = [
        {"t": T0, "o": 99.0, "h": 99.2, "l": 98.8, "c": 99.0, "v": 1.0},
    ]
    rows = [
        {
            "block_number": 1, "event_index": i, "leg_index": 0,
            "user": f"u{i}", "liquidated_user": f"0xu{i}", "coin": "BTC", "side": "A",
            "timestamp_ms": burst_start + 10_000 + i * 1000, "notional": "40000",
            "tid": 100 + i, "hash": f"0xh{i}",
        }
        for i in range(3)
    ]
    fake.feed_pages.append({"liquidations": rows, "next_cursor": None})
    clock.t = burst_start + 20_000
    eng.poll_once()
    clock.t = burst_start + 12_000 + L.QUIET_MS + 1000
    eng.poll_once()
    assert len(eng.s["pending"]) == 1
    # At entry boundary T0, ask 99.0 vs reference 100 -> -100bp qualifies; rt ~0.5bp
    fake.books[1] = mk_book(98.96, 99.0)
    clock.t = T0
    eng.poll_once()
    assert len(eng.s["open_positions"]) == 1
    pos = eng.s["open_positions"]["BTC"]
    assert pos["direction"] == 1
    assert pos["entry_vwap"] == pytest.approx(99.0)
    assert pos["overshoot_bp"] == pytest.approx(-100.0)
    assert pos["exit_due_ms"] == T0 + BAR
    # Before due no exit
    clock.t = T0 + BAR - 1
    eng.poll_once()
    assert len(eng.s["open_positions"]) == 1
    # At due boundary, sell bid 99.5
    fake.books[1] = mk_book(99.5, 99.55)
    clock.t = T0 + BAR
    eng.poll_once()
    assert not eng.s["open_positions"]
    trades = [json.loads(x) for x in (Path(tmp_path) / "trades.jsonl").read_text().splitlines()]
    assert len(trades) == 1
    tr = trades[0]
    qty = 100.0 / 99.0
    exp_pnl = (99.5 - 99.0) * qty
    assert tr["price_pnl_usd"] == pytest.approx(exp_pnl)
    assert tr["net_usd"] == pytest.approx(exp_pnl)
    assert tr["net_bp"] == pytest.approx(exp_pnl / 100.0 * 10000.0)
    assert tr["exit_vwap"] == pytest.approx(99.5)


def test_funding_sign_and_boundary_crossing(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    # Long entered at 12:55-like 5m boundary, exits at 13:00 crossing one hour top.
    entry_ms = T0 - BAR  # 11:55? T0 exact hour; T0-BAR is 5m before hour top
    exit_ms = T0
    fake.funding[1] = [
        {"timestamp": (T0 - BAR) // 1000, "rate": "0.0001", "direction": "long"},
        {"timestamp": T0 // 1000, "rate": "0.0012", "direction": "long"},
    ]
    pos = {"coin": "BTC", "direction": 1, "entry_ms": entry_ms, "entry_vwap": 100.0, "qty": 1.0}
    fd = eng._funding_for_position(pos, exit_ms)
    assert fd["ok"] and fd["hour_boundaries_crossed"] == 1
    # rate 0.0012% = 0.12bp; long pays 0.12bp -> -$0.0012
    assert fd["funding_payment_bp"] == pytest.approx(-0.12)
    assert fd["funding_usd"] == pytest.approx(-0.0012)
    # Short would receive
    pos2 = dict(pos, direction=-1)
    fd2 = eng._funding_for_position(pos2, exit_ms)
    assert fd2["funding_payment_bp"] == pytest.approx(0.12)


def test_entry_rejects_overshoot_and_roundtrip(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    sig = {
        "signal_id": "s", "coin": "BTC", "side": "A", "direction": 1,
        "burst_start_ms": T0 - BAR, "entry_boundary_ms": T0,
        "reference": {"ok": True, "reference_price": 100.0},
    }
    book_ok = L.parse_lighter_book(mk_book(99.51, 99.55))
    res = eng._evaluate_entry(sig, book_ok, T0)
    assert res["qualifies"] is False
    assert res["reason"] == "overshoot_not_deep_enough"
    # Deep cheap but huge spread -> roundtrip >5bp
    book_wide = L.parse_lighter_book(mk_book(98.0, 99.0))
    res2 = eng._evaluate_entry(sig, book_wide, T0)
    assert res2["qualifies"] is False
    assert res2["reason"] == "round_trip_cost_above_5bp"


def test_top3_notional_allocation_and_one_per_coin(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    eng.s["meta"] = {
        c: {"ok": True, "market_id": spec["market_id"], "taker_fee": 0.0, "maker_fee": 0.0}
        for c, spec in L.COIN_MAP.items()
    }
    eng.s["meta_checked_day"] = L.utc_day(T0)
    for coin, mid, mid_id in [("BTC", 100.0, 1), ("ETH", 200.0, 0), ("SOL", 20.0, 2), ("XRP", 1.0, 7)]:
        fake.books[mid_id] = mk_book(mid * 0.99, mid * 0.99 * 1.0005)
    # make all reference 1% above entry -> overshoot -100bp
    refs = {"BTC": 100.0, "ETH": 200.0, "SOL": 20.0, "XRP": 1.0}
    pending = []
    for coin, notional in [("BTC", 900_000), ("ETH", 500_000), ("SOL", 300_000), ("XRP", 200_000)]:
        pending.append(
            {
                "signal_id": f"{coin}-sig", "status": "pending", "coin": coin, "side": "A", "direction": 1,
                "burst_start_ms": T0 - BAR, "burst_start_iso": L.utc_iso(T0 - BAR),
                "last_fill_ms": T0 - BAR, "signal_ms": T0 - 60_000, "signal_iso": L.utc_iso(T0 - 60_000),
                "detected_ms": T0 - 50_000, "detected_iso": L.utc_iso(T0 - 50_000),
                "detection_latency_ms": 10_000, "notional": notional, "users": 3, "legs": 3,
                "entry_boundary_ms": T0, "entry_boundary_iso": L.utc_iso(T0),
                "reference": {"ok": True, "reference_price": refs[coin]},
            }
        )
    eng.s["pending"] = pending
    clock.t = T0
    res = eng.process_pending(T0)
    assert res["entered"] == 3
    entered_coins = set(eng.s["open_positions"])
    assert entered_coins == {"BTC", "ETH", "SOL"}
    assert "XRP" not in entered_coins
    # check skip record for XRP max_concurrent
    lines = [json.loads(x) for x in (Path(tmp_path) / "signals.jsonl").read_text().splitlines()]
    skips = [x for x in lines if x.get("type") == "signal_skipped"]
    assert any(x["coin"] == "XRP" and x["reason"] == "max_concurrent_open" for x in skips)
