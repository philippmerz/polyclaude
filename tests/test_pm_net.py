import httpx
import pytest

import pm_net


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    pm_net._geo_cache.update(t=0.0, v=None)
    monkeypatch.delenv("POLYCLAUDE_ALLOWED_COUNTRIES", raising=False)


def test_pm_host_matching():
    assert pm_net.is_pm_host("clob.polymarket.com")
    assert pm_net.is_pm_host("polymarket.com")
    assert not pm_net.is_pm_host("evilpolymarket.com")
    assert not pm_net.is_pm_host("polygon.drpc.org")


def test_nl_passes_even_when_frontend_blocked(monkeypatch):
    monkeypatch.setattr(pm_net, "geoblock", lambda *a, **k: {"blocked": True, "country": "NL"})
    assert pm_net.require_nl() == "NL"


@pytest.mark.parametrize("country", ["US", "PL", "", None])
def test_non_nl_fails_closed(monkeypatch, country):
    monkeypatch.setattr(pm_net, "geoblock", lambda *a, **k: {"blocked": True, "country": country})
    with pytest.raises(pm_net.GeoblockError):
        pm_net.require_nl()


def test_proxy_down_fails_closed(monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(pm_net, "geoblock", boom)
    with pytest.raises(pm_net.GeoblockError):
        pm_net.require_nl()


def test_non_nl_result_is_not_cached_as_pass(monkeypatch):
    calls = iter([{"country": "NL"}, {"country": "US"}])
    monkeypatch.setattr(pm_net, "geoblock", lambda *a, **k: next(calls))
    assert pm_net.require_nl() == "NL"
    with pytest.raises(pm_net.GeoblockError):
        pm_net.require_nl(force=True)


def test_post_order_calls_gate(monkeypatch):
    import clob_v2
    def deny(*a, **k):
        raise pm_net.GeoblockError("x")
    monkeypatch.setattr(pm_net, "require_nl", deny)
    with pytest.raises(pm_net.GeoblockError):
        clob_v2.post_order({"side": "SELL", "tokenId": "1"})
