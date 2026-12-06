"""Polymarket network path: optional SOCKS5 exit + fail-closed geoblock gate.

Config (env, normally in ~/.polyclaude/env, never in the repo):
    POLYCLAUDE_PROXY=socks5h://127.0.0.1:18080   # local wireproxy -> NL exit

Only traffic to polymarket.com hosts is routed through the proxy; everything
else (RPC nodes, news, Hyperliquid, Telegram, ...) stays on the box's own
network.  The proxy is the owner's own VPN account exiting in his country of
residence (NL); it restores his real jurisdiction, it does not hide it.

``install()`` is idempotent and is called from ``_paths`` on import, so every
script that already imports ``_paths`` (httpx and requests users alike) picks
it up.  ``require_nl()`` is the pre-order gate: it asks
https://polymarket.com/api/geoblock over the *same* path the orders use and
raises ``GeoblockError`` unless the country is NL (or POLYCLAUDE_ALLOWED_COUNTRIES).
``blocked:true`` with NL is the known frontend state and is not a failure.
"""
from __future__ import annotations

import json
import os
import time
from urllib.parse import urlparse

GEO_URL = "https://polymarket.com/api/geoblock"
_CACHE_TTL = 45.0
_geo_cache: dict = {"t": 0.0, "v": None}
_installed = False


class GeoblockError(RuntimeError):
    """Raised when orders must not be sent (fail closed)."""


def proxy_url() -> str | None:
    return os.environ.get("POLYCLAUDE_PROXY") or None


def is_pm_host(host: str | None) -> bool:
    h = (host or "").lower().rstrip(".")
    return h == "polymarket.com" or h.endswith(".polymarket.com")


def install() -> None:
    """Route polymarket.com requests through POLYCLAUDE_PROXY (httpx + requests)."""
    global _installed
    url = proxy_url()
    if _installed or not url:
        return
    _installed = True
    try:
        import httpx
    except ImportError:
        httpx = None
    if httpx is not None:
        def _wrap(cls, transport_cls):
            orig = cls.__init__

            def __init__(self, *a, **kw):
                if not any(kw.get(k) for k in ("proxy", "proxies", "mounts", "transport")):
                    kw["mounts"] = {
                        "all://polymarket.com": transport_cls(proxy=url),
                        "all://*.polymarket.com": transport_cls(proxy=url),
                    }
                orig(self, *a, **kw)
            cls.__init__ = __init__
        _wrap(httpx.Client, httpx.HTTPTransport)
        _wrap(httpx.AsyncClient, httpx.AsyncHTTPTransport)
    try:
        import requests
    except ImportError:
        requests = None
    if requests is not None:
        orig_req = requests.Session.request

        def request(self, method, url_, *a, **kw):
            if is_pm_host(urlparse(str(url_)).hostname) and not kw.get("proxies"):
                kw["proxies"] = {"http": url, "https": url}
            return orig_req(self, method, url_, *a, **kw)
        requests.Session.request = request


def geoblock(timeout: float = 15.0) -> dict:
    """Raw geoblock reply via the same path as orders (proxy if configured)."""
    install()
    import httpx
    r = httpx.get(GEO_URL, timeout=timeout)
    r.raise_for_status()
    return r.json()


def require_nl(*, force: bool = False) -> str:
    """Fail closed unless Polymarket sees an allowed country (default NL)."""
    allowed = {c.strip().upper() for c in
               os.environ.get("POLYCLAUDE_ALLOWED_COUNTRIES", "NL").split(",") if c.strip()}
    now = time.time()
    if not force and _geo_cache["v"] and now - _geo_cache["t"] < _CACHE_TTL:
        country = _geo_cache["v"]
    else:
        try:
            country = str(geoblock().get("country") or "").upper()
        except Exception as exc:  # proxy down, DNS, 5xx, bad JSON -> no orders
            raise GeoblockError(
                f"geoblock check failed via {'proxy' if proxy_url() else 'direct'} "
                f"({type(exc).__name__}); refusing to send orders") from None
        _geo_cache.update(t=now, v=country)
    if country not in allowed:
        raise GeoblockError(
            f"geoblock country {country or '?'} not in {sorted(allowed)}; "
            "refusing to send orders (no VPN/proxy to other jurisdictions)")
    return country


if __name__ == "__main__":  # python scripts/pm_net.py -> prints country only (no IP)
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import _paths  # noqa: F401  (autoload env + install)
    try:
        info = geoblock()
        print(json.dumps({"country": info.get("country"), "region": info.get("region"),
                          "blocked": info.get("blocked"),
                          "via_proxy": bool(proxy_url())}))
        sys.exit(0 if str(info.get("country")).upper() == "NL" else 2)
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__, "via_proxy": bool(proxy_url())}))
        sys.exit(3)
