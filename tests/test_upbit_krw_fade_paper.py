"""Unit tests for the Upbit KRW listing-fade zero-capital paper logger (offline, fake client)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import upbit_krw_fade_paper as L  # noqa: E402

H = L.HOUR_MS
D = L.DAY_MS
T0 = 1_798_000_000_000  # arbitrary fixed detection time (ms)
FX = 1350.0


def book(mid: float, spread_bps: float = 2.0, depth_usd: float = 1e9):
    half = mid * spread_bps / 2 / 10000.0
    bb, ba = mid - half, mid + half
    return {"levels": [
        [{"px": str(bb), "sz": str(depth_usd / bb)}],
        [{"px": str(ba), "sz": str(depth_usd / ba)}],
    ]}


def daily_candles(t_detect: int, usd_per_day: float, n_days: int = 10):
    out = []
    day0 = (t_detect // D) * D
    for k in range(n_days, -1, -1):
        t = day0 - k * D
        out.append({"t": t, "T": t + D - 1, "o": "1", "c": "2.0", "h": "2", "l": "1",
                    "v": str(usd_per_day / 2.0)})
    return out


class Fake:
    def __init__(self):
        self.markets = ["KRW-BTC", "KRW-ETH", "KRW-SOL", "KRW-USDT", "KRW-XRP", "KRW-PEPE", "KRW-AI"]
        self.meta = {
            "BTC": {"is_delisted": False, "mid": 50000.0},
            "ETH": {"is_delisted": False, "mid": 2000.0},
            "SOL": {"is_delisted": False, "mid": 100.0},
            "XRP": {"is_delisted": False, "mid": 1.0},
            "kPEPE": {"is_delisted": False, "mid": 0.0040},   # price per 1000 PEPE
            "AI": {"is_delisted": True, "mid": 0.1256},        # delisted collision (Sleepless AI)
        }
        self.tick = {
            "KRW-BTC": 50000.0 * FX, "KRW-ETH": 2000.0 * FX, "KRW-SOL": 100.0 * FX, "KRW-USDT": FX,
            "KRW-PEPE": 0.0000040 * FX,
            "KRW-AI": 0.0122 * FX,
        }
        self.mids = {"BTC": 50000.0}
        self.adv = {}
        self.funding = {}
        self.fail_markets = False

    def upbit_markets(self):
        if self.fail_markets:
            raise RuntimeError("simulated upbit outage")
        return list(self.markets)

    def upbit_tickers(self, markets):
        return {m: self.tick[m] for m in markets if m in self.tick}

    def hl_meta(self):
        return {k: dict(v) for k, v in self.meta.items()}

    def hl_daily_candles(self, coin, start_ms, end_ms):
        return daily_candles(end_ms, self.adv.get(coin, 5_000_000.0))

    def hl_l2(self, coin):
        return book(self.mids.get(coin, self.meta.get(coin, {}).get("mid", 1.0)))

    def hl_funding(self, coin, start_ms, end_ms):
        return [r for r in self.funding.get(coin, []) if start_ms <= r["time"] <= end_ms]


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def make():
    fake = Fake()
    clock = Clock(T0 - H)
    eng = L.Engine(fake, L.new_state("test"), clock=clock, emit=False)
    eng.poll()  # seed
    return fake, clock, eng


def add_listing(fake, market, krw_price, hl_coin=None, hl_mid=None):
    fake.markets.append(market)
    fake.tick[market] = krw_price
    if hl_coin:
        fake.meta[hl_coin] = {"is_delisted": False, "mid": hl_mid}
        fake.mids[hl_coin] = hl_mid


def detect_new(fake, clock, eng, market="KRW-NEW", usd=10.0, hl="NEW"):
    add_listing(fake, market, usd * FX, hl, usd)
    clock.t = T0
    eng.poll()


# ---------------------------------------------------------------------------------------
def test_initial_seeding_no_false_triggers():
    fake = Fake()
    clock = Clock(T0)
    st = L.new_state("test")
    eng = L.Engine(fake, st, clock=clock, emit=False)
    s = eng.poll()
    assert st["seeded_at"] is not None
    assert len(st["known_krw_markets"]) == 7
    assert st["events"] == {}
    for pf in st["portfolios"].values():
        assert pf["pending"] == [] and pf["open"] == []
    assert s["new_markets"] == []
    clock.t += 15 * 60 * 1000
    eng.poll()
    assert st["events"] == {}


def test_failed_first_poll_does_not_seed():
    fake = Fake()
    fake.fail_markets = True
    st = L.new_state("test")
    eng = L.Engine(fake, st, clock=Clock(T0), emit=False)
    s = eng.poll()
    assert st["seeded_at"] is None and s["errors"]
    fake.fail_markets = False
    eng.poll()
    assert st["seeded_at"] is not None and st["events"] == {}


def test_new_listing_detection_and_existing_ignored():
    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    ev = eng.s["events"]
    assert list(ev) == ["KRW-NEW"]
    assert ev["KRW-NEW"]["status"] == "eligible"
    assert ev["KRW-NEW"]["t_detect_ms"] == T0
    assert "KRW-NEW" in eng.s["known_krw_markets"]
    clock.t += 15 * 60 * 1000
    s = eng.poll()
    assert s["new_markets"] == []


def test_k_prefix_normalization_and_1000x_parity():
    meta = {"kBONK": {"is_delisted": False, "mid": 0.02}}
    assert L.hl_candidates("BONK", meta) == [("kBONK", 1000.0)]
    # Upbit BONK at $0.00002 -> kBONK mid 0.02 / 1000 = 0.00002 -> ratio 1.0
    r = L.parity_ratio(0.00002 * FX, FX, 0.02, 1000.0)
    assert r == pytest.approx(1.0)
    # without the 1000x factor the ratio would be ~0.001 and wrongly rejected
    assert not L.parity_ok(L.parity_ratio(0.00002 * FX, FX, 0.02, 1.0))

    fake, clock, eng = make()
    add_listing(fake, "KRW-BONK", 0.00002 * FX)
    fake.meta["kBONK"] = {"is_delisted": False, "mid": 0.02}
    fake.mids["kBONK"] = 0.02
    clock.t = T0
    eng.poll()
    e = eng.s["events"]["KRW-BONK"]
    assert e["status"] == "eligible" and e["hl_coin"] == "kBONK" and e["price_factor"] == 1000.0


def test_price_parity_collision_rejected():
    fake, clock, eng = make()
    # HL AI (Sleepless AI) active again; Upbit lists KRW-AIAI? Use a fresh symbol "AIC" colliding with HL "AIC".
    add_listing(fake, "KRW-AIC", 0.0122 * FX, "AIC", 0.1256)
    clock.t = T0
    eng.poll()
    e = eng.s["events"]["KRW-AIC"]
    assert e["status"] == "rejected" and e["reject_reason"] == "ticker_collision_or_parity_fail"
    assert e["parity"]["candidates"][0]["ratio"] < 0.2
    assert all(pf["pending"] == [] for pf in eng.s["portfolios"].values())
    assert L.parity_ok(0.80) and L.parity_ok(1.25)
    assert not L.parity_ok(0.7999) and not L.parity_ok(1.2501)


def test_delisted_hl_perp_not_matched():
    fake, clock, eng = make()
    # KRW-AI2 is new; only delisted HL AI exists for AI, so AI2 has no perp; use AI itself removed from known
    eng.s["known_krw_markets"].remove("KRW-AI")
    clock.t = T0
    eng.poll()
    e = eng.s["events"]["KRW-AI"]
    assert e["status"] == "rejected" and e["reject_reason"] == "no_active_hl_perp"


def test_fx_median_and_fallback():
    meta = {"BTC": {"mid": 50000.0}, "ETH": {"mid": 2000.0}, "SOL": {"mid": 100.0}}
    fx, parts = L.implied_usd_krw({"KRW-BTC": 50000 * 1350, "KRW-ETH": 2000 * 1360, "KRW-SOL": 100 * 1400}, meta)
    assert fx == pytest.approx(1360)
    fx2, _ = L.implied_usd_krw({"KRW-BTC": 50000 * 1350, "KRW-USDT": 1349.0}, meta)
    assert fx2 == pytest.approx(1349.0)


def test_adv_below_250k_rejected_and_window_is_causal():
    fake, clock, eng = make()
    fake.adv["THIN"] = 100_000.0
    add_listing(fake, "KRW-THIN", 5.0 * FX, "THIN", 5.0)
    clock.t = T0
    eng.poll()
    e = eng.s["events"]["KRW-THIN"]
    assert e["status"] == "rejected" and e["reject_reason"] == "pre_event_adv_below_250k"

    # window [T-8d, T-24h): candles in the last 24h before detection and older than 8d are excluded
    cs = [
        {"t": T0 - 9 * D, "T": T0 - 8 * D - 1, "v": "1", "c": "1e9"},
        {"t": T0 - 12 * H, "T": T0 - 1, "v": "1", "c": "1e9"},
    ]
    for k in range(2, 9):
        t = ((T0 // D) * D) - k * D
        cs.append({"t": t, "T": t + D - 1, "v": "1000", "c": "300"})
    adv, n = L.pre_event_adv(cs, T0)
    assert adv == pytest.approx(300_000.0)
    assert n >= 5


def test_entry_scheduling_primary_12h_shadow_4h():
    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    P = eng.s["portfolios"]
    assert P["primary_d12_h168"]["pending"][0]["t_entry_sched_ms"] == T0 + 12 * H
    assert P["shadow_d4_h168"]["pending"][0]["t_entry_sched_ms"] == T0 + 4 * H
    clock.t = T0 + 4 * H - 15 * 60 * 1000
    eng.poll()
    assert P["shadow_d4_h168"]["open"] == [] and P["primary_d12_h168"]["open"] == []
    clock.t = T0 + 4 * H
    eng.poll()
    assert len(P["shadow_d4_h168"]["open"]) == 1 and P["primary_d12_h168"]["open"] == []
    clock.t = T0 + 12 * H
    eng.poll()
    pos = P["primary_d12_h168"]["open"][0]
    assert pos["t_entry_ms"] == T0 + 12 * H
    assert pos["t_exit_sched_ms"] == T0 + 12 * H + 168 * H
    assert pos["books"]["ref_1000"]["leg_notional"] == pytest.approx(250.0)
    assert pos["books"]["shadow_120"]["leg_notional"] == pytest.approx(30.0)


def test_l2_book_walk_and_fee():
    b = {"levels": [
        [{"px": "99.5", "sz": "0.5"}, {"px": "99.0", "sz": "2.0"}],
        [{"px": "100.5", "sz": "0.5"}, {"px": "101.0", "sz": "2.0"}],
    ]}
    s = L.walk_book_notional(b, "sell", 100.0)
    exp_qty = 0.5 + (100.0 - 49.75) / 99.0
    assert s["vwap"] == pytest.approx(100.0 / exp_qty)
    q = L.walk_book_qty(b, "buy", 1.0)
    exp_usd = 0.5 * 100.5 + 0.5 * 101.0
    assert q["vwap"] == pytest.approx(exp_usd)
    assert L.walk_book_qty({"levels": [[], []]}, "buy", 1.0)["ok"] is False

    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    clock.t = T0 + 12 * H
    eng.poll()
    clock.t = T0 + 12 * H + 168 * H
    eng.poll()
    c = eng.s["portfolios"]["primary_d12_h168"]["closed"][0]
    ref = c["books"]["ref_1000"]
    assert c["exit_reason"] == "time_exit_168h"
    assert ref["fees_usd"] == pytest.approx(4 * 4.5e-4 * 250.0, rel=1e-3)
    assert ref["net_ret_on_leg"] < 0
    assert ref["net_ret_on_leg"] > -(18e-4 + 4 * 2e-4) - 1e-6
    # short alt sold into bid (below mid), long BTC bought at ask (above mid)
    assert c["alt_entry_vwap"] < c["alt_entry_mid"]
    assert c["btc_entry_vwap"] > c["btc_entry_mid"]


def test_funding_sign_including_extreme_negative():
    rows_alt = [{"time": 100, "fundingRate": -0.02}, {"time": 200, "fundingRate": -0.0249},
                {"time": 50, "fundingRate": 0.5}, {"time": 300, "fundingRate": 0.5}]
    rate, usd, n = L.funding_pnl_usd("short", 250.0, rows_alt, 100 - 1, 200)
    assert n == 2
    assert rate == pytest.approx(-0.0449)          # short PAYS when alt funding < 0
    assert usd == pytest.approx(-0.0449 * 250.0)
    rate_pos, _, _ = L.funding_pnl_usd("short", 250.0, [{"time": 150, "fundingRate": 0.001}], 100, 200)
    assert rate_pos > 0                             # short RECEIVES when alt funding > 0
    rb, ub, _ = L.funding_pnl_usd("long", 250.0, [{"time": 150, "fundingRate": 0.0001}], 100, 200)
    assert ub == pytest.approx(-0.025)              # long PAYS when BTC funding > 0
    rb2, ub2, _ = L.funding_pnl_usd("long", 250.0, [{"time": 150, "fundingRate": -0.0001}], 100, 200)
    assert ub2 == pytest.approx(0.025)              # long RECEIVES when BTC funding < 0

    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    ent = T0 + 12 * H
    fake.funding["NEW"] = [{"time": ent + k * H, "fundingRate": -0.01} for k in range(1, 49)]
    fake.funding["BTC"] = [{"time": ent + k * H, "fundingRate": 0.0000125} for k in range(1, 200)]
    clock.t = ent
    eng.poll()
    clock.t = ent + 168 * H
    eng.poll()
    ref = eng.s["portfolios"]["primary_d12_h168"]["closed"][0]["books"]["ref_1000"]
    assert ref["alt_funding_usd"] == pytest.approx(-0.48 * 250.0)
    assert ref["btc_funding_usd"] < 0


def test_stop_loss_50pct_triggers():
    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    clock.t = T0 + 12 * H
    eng.poll()
    P = eng.s["portfolios"]["primary_d12_h168"]
    fake.mids["NEW"] = 10.0 * 1.45   # alt +45% -> pair ~ -45%, no stop
    clock.t += H
    eng.poll()
    assert len(P["open"]) == 1
    fake.mids["NEW"] = 10.0 * 1.55   # alt +55% -> pair ~ -55%, stop
    clock.t += H
    eng.poll()
    assert P["open"] == []
    c = P["closed"][0]
    assert c["exit_reason"] == "stop_loss_50pct"
    assert c["books"]["ref_1000"]["net_ret_on_leg"] < -0.50


def test_max_3_concurrent_cap():
    fake, clock, eng = make()
    for sym in ["AAA", "BBB", "CCC", "DDD"]:
        add_listing(fake, f"KRW-{sym}", 3.0 * FX, sym, 3.0)
    clock.t = T0
    eng.poll()
    assert all(eng.s["events"][f"KRW-{s}"]["status"] == "eligible" for s in ["AAA", "BBB", "CCC", "DDD"])
    clock.t = T0 + 4 * H
    eng.poll()
    clock.t = T0 + 12 * H
    eng.poll()
    P = eng.s["portfolios"]["primary_d12_h168"]
    assert len(P["open"]) == 3
    assert [s["reason"] for s in P["skipped"]] == ["skipped_max_concurrent"]
    S = eng.s["portfolios"]["shadow_d4_h168"]
    assert len(S["open"]) == 3 and len(S["skipped"]) == 1


def test_168h_clean_exit_and_equity_update():
    fake, clock, eng = make()
    detect_new(fake, clock, eng)
    clock.t = T0 + 4 * H
    eng.poll()
    ent = T0 + 12 * H
    clock.t = ent
    eng.poll()
    fake.mids["NEW"] = 9.0   # alt -10% => short gains ~10%
    clock.t = ent + 168 * H - 15 * 60 * 1000
    eng.poll()
    P = eng.s["portfolios"]["primary_d12_h168"]
    assert len(P["open"]) == 1 and P["closed"] == []
    clock.t = ent + 168 * H
    eng.poll()
    assert P["open"] == [] and len(P["closed"]) == 1
    c = P["closed"][0]
    assert c["exit_reason"] == "time_exit_168h"
    ref = c["books"]["ref_1000"]
    assert ref["net_ret_on_leg"] == pytest.approx(0.10, abs=0.003)
    assert P["books"]["ref_1000"]["equity"] == pytest.approx(1000.0 + 250.0 * ref["net_ret_on_leg"], abs=1e-4)
    assert P["books"]["shadow_120"]["equity"] == pytest.approx(120.0 + 30.0 * ref["net_ret_on_leg"], abs=1e-4)
    S = eng.s["portfolios"]["shadow_d4_h168"]
    assert len(S["closed"]) == 1
    assert S["closed"][0]["t_entry_ms"] == T0 + 4 * H
