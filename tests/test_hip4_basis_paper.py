"""Offline unit tests for the HIP-4 cross-deployer binary basis paper logger."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import hip4_basis_paper as H  # noqa: E402

EXPIRY = "20270102-2100"
EXPIRY_MS = H.parse_expiry_ms(EXPIRY)
T0 = EXPIRY_MS - 3_600_000  # 1h before expiry


def outcome(oid, venue, asset="BTC", threshold=47000, expiry=EXPIRY, seconds=60, scale="1.0", name="template:binaryPrice"):
    d = f"perp:{asset}|priceDescription:source-{venue}|seconds:{seconds}|threshold:{threshold}|time:{expiry}"
    o = {
        "outcome": oid,
        "name": name,
        "description": d,
        "sideSpecs": [{"name": "template:Yes"}, {"name": "template:No"}],
        "quoteToken": "USDC",
        "venue": venue,
    }
    if scale is not None:
        o["deployerFeeScale"] = scale
    return o


def book_payload(time_ms, bid, ask, bid_sz=100.0, ask_sz=100.0):
    return {
        "coin": "x",
        "time": time_ms,
        "levels": [
            [{"px": str(bid), "sz": str(bid_sz), "n": 1}],
            [{"px": str(ask), "sz": str(ask_sz), "n": 1}],
        ],
    }


class FakeHL:
    def __init__(self):
        self.meta = {"outcomes": [], "feeScale": "1.0"}
        self.books = {}
        self.settled = {}
        self.meta_calls = 0
        self.book_calls = []

    def outcome_meta(self):
        self.meta_calls += 1
        return self.meta

    def l2_book(self, coin):
        self.book_calls.append(coin)
        if coin in self.books:
            return self.books[coin]
        return {"error": "missing"}

    def l2_books(self, coins, max_workers=16):
        return {c: self.l2_book(c) for c in sorted(set(coins))}

    def settled_outcome(self, outcome_id):
        return self.settled.get(outcome_id)

    def close(self):
        pass


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def make_engine(tmp_path):
    clock = Clock(T0)
    fake = FakeHL()
    state = H.new_state("spec", T0)
    eng = H.Engine(fake, state, log_dir=tmp_path, clock_ms=clock, spec_sha="spec")
    return fake, clock, eng


def setup_pair(fake):
    # fox missing fee scale (real metadata quirk); out has scale 1.0; prices cross:
    # fox YES ask 0.40, out YES bid 0.58 -> NO ask = 1-0.58 = 0.42; cost=0.82
    fake.meta = {
        "feeScale": "1.0",
        "outcomes": [
            outcome(100, "fox", scale=None),
            outcome(200, "out", scale="1.0"),
        ],
    }
    fake.books[H.outcome_coin(100, 0)] = book_payload(T0, 0.38, 0.40, bid_sz=200, ask_sz=100)
    fake.books[H.outcome_coin(200, 0)] = book_payload(T0, 0.58, 0.62, bid_sz=120, ask_sz=100)
    # direct NO side book for out: deposits: NO bid=0.42? Direct NO ask = 0.42 = 1 - YES bid 0.58
    fake.books[H.outcome_coin(200, 1)] = book_payload(T0, 0.40, 0.42, bid_sz=120, ask_sz=80)


def test_parse_and_discover_pairs_strict_key():
    meta = {
        "feeScale": "1.0",
        "outcomes": [
            outcome(100, "fox"),
            outcome(200, "out"),
            outcome(300, "skew"),
            outcome(401, "fox", asset="ETH", threshold=1600, seconds=60, scale=None),
            outcome(402, "skew", asset="ETH", threshold=1600, seconds=90),
            outcome(501, "out", asset="xyz:CL", threshold=80),
            outcome(601, "fox", name="template:priceTouch"),
            outcome(701, "out", threshold=47000, expiry="20270103-2100"),
        ],
    }
    pairs, summary = H.discover_pairs(meta)
    # BTC exact group has 3 venues -> 3 venue pairs; ETH seconds mismatch excluded
    assert summary["pairs"] == 3
    venues = {p["venue_pair"] for p in pairs}
    assert venues == {"fox-out", "fox-skew", "out-skew"}
    assert all(p["key"]["asset"] == "BTC" for p in pairs)
    assert all(p["a"]["seconds"] == 60 for p in pairs)
    parsed = H.parse_binary_perp_outcome(outcome(401, "fox", asset="ETH", threshold=1600, scale=None))
    assert parsed["asset"] == "ETH" and parsed["fee_scale_known"] is False
    assert H.parse_binary_perp_outcome(outcome(501, "out", asset="xyz:CL")) is None
    assert H.parse_binary_perp_outcome(outcome(402, "skew", asset="ETH", threshold=1600, seconds=90)) is None


def test_quote_orientation_mirror_skew_and_depth():
    pair = {
        "pair_id": "p", "venue_pair": "fox-out",
        "key": {"asset": "BTC", "seconds": 60, "expiry": EXPIRY, "expiry_ms": EXPIRY_MS, "threshold": 47000.0},
        "a": H.parse_binary_perp_outcome(outcome(100, "fox", scale=None)),
        "b": H.parse_binary_perp_outcome(outcome(200, "out", scale="1.0")),
    }
    books = {
        H.outcome_coin(100, 0): H.parse_hl_book(book_payload(T0, 0.38, 0.40, ask_sz=100), T0),
        H.outcome_coin(200, 0): H.parse_hl_book(book_payload(T0, 0.58, 0.62, bid_sz=120, ask_sz=100), T0),
    }
    q = H.quote_orientation(pair, "a_yes_b_no", books, T0)
    assert q["valid"] and q["is_candidate_mirror"]
    assert q["yes_ask"] == pytest.approx(0.40)
    assert q["no_ask_mirror"] == pytest.approx(0.42)
    assert q["cost_per_share_mirror"] == pytest.approx(0.82)
    assert q["shares_at_50usd_mirror"] == 60  # floor(50/0.82)=60, min depth=100/120
    # timestamp skew >2s invalid
    books2 = dict(books)
    books2[H.outcome_coin(200, 0)] = H.parse_hl_book(book_payload(T0 + 2001, 0.58, 0.62), T0)
    q2 = H.quote_orientation(pair, "a_yes_b_no", books2, T0)
    assert not q2["valid"] and q2["error"] == "book_timestamp_skew_gt_2000ms"
    # empty side invalid
    empty = {"time": T0, "levels": [[], [{"px": "0.4", "sz": "1"}]]}
    books3 = dict(books)
    books3[H.outcome_coin(100, 0)] = H.parse_hl_book(empty, T0)
    q3 = H.quote_orientation(pair, "a_yes_b_no", books3, T0)
    assert not q3["valid"] and q3["error"].startswith("yes_book")


def test_entry_unique_key_fee_flag_and_settlement(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    setup_pair(fake)
    res = eng.scan_once(force_meta=True)
    sc = res["scan"]
    assert sc["pairs"] == 1
    assert sc["candidates"] == 1
    assert len(eng.s["positions"]) == 1
    key, pos = next(iter(eng.s["positions"].items()))
    assert pos["orientation"] == "a_yes_b_no"
    assert pos["shares"] == 60
    assert pos["cost_per_share"] == pytest.approx(0.82)
    assert pos["entry_cost_usd"] == pytest.approx(49.2)
    # fox fee scale missing => unclean signal, conservative 0.14% fee
    assert pos["fee_metadata_clean"] is False
    assert any("fee_scale_missing" in r for r in pos["fee_unclean_reasons"])
    assert pos["fee_yes"]["settlement_fee_rate_used"] == pytest.approx(0.0014)
    # Second scan must not create a duplicate position for same key
    clock.t = T0 + 3000
    eng.scan_once()
    assert len(eng.s["positions"]) == 1
    # Windows tracked
    assert len(eng.s["active_windows"]) == 1
    # Let it disappear and close window
    fake.books[H.outcome_coin(100, 0)] = book_payload(T0 + 6000, 0.41, 0.42)
    clock.t = T0 + 6000
    eng.scan_once()
    assert len(eng.s["active_windows"]) == 0
    wlines = [json.loads(x) for x in (Path(tmp_path) / "windows.jsonl").read_text().splitlines()]
    assert any(x["type"] == "window_close" for x in wlines)
    # Settle at expiry; parity both YES=1.0 -> YES leg pays 60, NO leg pays 0; fee 0.14%*60
    fake.settled[100] = {"settleFraction": "1.0", "spec": {}}
    fake.settled[200] = {"settleFraction": "1.0", "spec": {}}
    clock.t = EXPIRY_MS + H.SETTLE_INITIAL_DELAY_MS + 1000
    eng.scan_once()
    assert len(eng.s["positions"]) == 0
    rows = [json.loads(x) for x in (Path(tmp_path) / "settlements.jsonl").read_text().splitlines()]
    assert len(rows) == 1
    s = rows[0]
    assert s["mismatch"] is False
    assert s["payout_yes_usd"] == pytest.approx(60.0)
    assert s["payout_no_usd"] == pytest.approx(0.0)
    assert s["settlement_fee_total_usd"] == pytest.approx(60.0 * 0.0014)
    assert s["net_usd"] == pytest.approx(60.0 - 49.2 - 0.084)
    assert s["net_bp"] == pytest.approx((60.0 - 49.2 - 0.084) / 49.2 * 10000)
    assert s["clean_signal"] is False


def test_mismatch_settlement_and_fee_clean():
    # Unit test settlement math via engine with a minimal position on out/out clean scale
    pair = {
        "pair_id": "p", "venue_pair": "out-out2",
        "key": {"asset": "BTC", "seconds": 60, "expiry": EXPIRY, "expiry_ms": EXPIRY_MS, "threshold": 47000.0},
        "a": H.parse_binary_perp_outcome(outcome(100, "out", scale="1.0")),
        "b": H.parse_binary_perp_outcome(outcome(200, "out2", scale="1.0")),
    }
    fee_a = H.fee_metadata_for_leg(pair["a"])
    fee_b = H.fee_metadata_for_leg(pair["b"])
    assert fee_a["fee_metadata_clean"] and fee_b["fee_metadata_clean"]
    assert fee_a["settlement_fee_rate_used"] == pytest.approx(0.0014)
    # scale >1 unclean and higher fee
    high = H.parse_binary_perp_outcome(outcome(300, "out", scale="2.0"))
    fee_high = H.fee_metadata_for_leg(high)
    assert fee_high["fee_metadata_clean"] is False
    assert fee_high["settlement_fee_rate_used"] == pytest.approx(0.0007 * 4.0)

    class Fake:
        def settled_outcome(self, oid):
            # both venues settle YES=0 -> both legs win? NO leg payout shares*(1-0)=shares, YES=0 => parity.
            # Use mismatch: yes settle=1, no underlying settle=1 -> YES pays shares, NO pays 0 (no mismatch).
            # For mismatch both win: f_yes=1, f_no=0 -> YES pays shares and NO pays shares = 2*shares.
            return {"settleFraction": "1.0" if oid == 100 else "0.0", "spec": {}}

    paths_dir = Path("/tmp/opencode/test_hip4_mismatch")
    paths_dir.mkdir(parents=True, exist_ok=True)
    eng = H.Engine(Fake(), H.new_state("spec", T0), log_dir=paths_dir, clock_ms=Clock(T0), spec_sha="spec")
    pos = {
        "position_id": "x", "position_key": "k", "shares": 100,
        "cost_per_share": 0.90, "entry_cost_usd": 90.0,
        "yes_outcome": 100, "no_outcome": 200,
        "expiry_ms": T0, "settle_next_check_ms": T0,
        "fee_yes": fee_a, "fee_no": fee_b, "fee_metadata_clean": True,
    }
    eng.s["positions"]["k"] = pos
    eng.process_settlements(T0 + 1)
    rows = [json.loads(x) for x in (paths_dir / "settlements.jsonl").read_text().splitlines()]
    s = rows[-1]
    assert s["mismatch"] is True
    assert s["payout_yes_usd"] == pytest.approx(100.0)
    assert s["payout_no_usd"] == pytest.approx(100.0)
    assert s["total_payout_usd"] == pytest.approx(200.0)
    assert s["settlement_fee_total_usd"] == pytest.approx(200.0 * 0.0014)
    assert s["net_usd"] == pytest.approx(200.0 - 90.0 - 200.0 * 0.0014)


def test_aggregate_cap_and_direct_reject(tmp_path):
    fake, clock, eng = make_engine(tmp_path)
    # three accepted entries consume $150 then 4th same scan candidate skipped
    # Build 4 pairs with different strikes; fox missing scale, out scale 1
    outs = []
    for i in range(4):
        thr = 40000 + i * 1000
        outs.append(outcome(1000 + i * 2, "fox", threshold=thr, scale=None))
        outs.append(outcome(1001 + i * 2, "out", threshold=thr, scale="1.0"))
        oid_f, oid_o = 1000 + i * 2, 1001 + i * 2
        fake.books[H.outcome_coin(oid_f, 0)] = book_payload(T0, 0.38, 0.40, bid_sz=200, ask_sz=100)
        fake.books[H.outcome_coin(oid_o, 0)] = book_payload(T0, 0.58, 0.62, bid_sz=120, ask_sz=100)
        fake.books[H.outcome_coin(oid_o, 1)] = book_payload(T0, 0.40, 0.42, bid_sz=120, ask_sz=80)
    fake.meta = {"feeScale": "1.0", "outcomes": outs}
    res = eng.scan_once(force_meta=True)
    assert len(eng.s["positions"]) == 3
    # each position ~$49.2 so aggregate $147.6 <150; 4th would exceed -> skipped
    assert sum(p["entry_cost_usd"] for p in eng.s["positions"].values()) <= 150.0 + 1e-9
    assert any(a.get("action") == "skipped" and a.get("reason") == "aggregate_cap_150usd" for a in res["scan"]["actions"])
