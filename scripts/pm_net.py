"""Polymarket direct network path and fail-closed geoblock gate.

Requests go directly to Polymarket over the host's own network. ``require_nl()``
is the pre-order gate: it asks https://polymarket.com/api/geoblock directly and
raises ``GeoblockError`` unless the country is NL (or POLYCLAUDE_ALLOWED_COUNTRIES).
``blocked:true`` with NL is the known frontend state and is not a failure.
"""
from __future__ import annotations

import json
import os
import time

GEO_URL = "https://polymarket.com/api/geoblock"
_CACHE_TTL = 45.0
_geo_cache: dict = {"t": 0.0, "v": None}


class GeoblockError(RuntimeError):
    """Raised when orders must not be sent (fail closed)."""


def geoblock(timeout: float = 15.0) -> dict:
    """Raw geoblock reply over the host's direct network path."""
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
        except Exception as exc:  # DNS, 5xx, bad JSON -> no orders
            raise GeoblockError(
                f"geoblock check failed ({type(exc).__name__}); refusing to send orders") from None
        _geo_cache.update(t=now, v=country)
    if country not in allowed:
        raise GeoblockError(
            f"geoblock country {country or '?'} not in {sorted(allowed)}; "
            "refusing to send orders")
    return country


if __name__ == "__main__":  # python scripts/pm_net.py -> prints country only (no IP)
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import _paths  # noqa: F401  (autoload env)
    try:
        info = geoblock()
        print(json.dumps({"country": info.get("country"), "region": info.get("region"),
                          "blocked": info.get("blocked")}))
        sys.exit(0 if str(info.get("country")).upper() == "NL" else 2)
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__}))
        sys.exit(3)
