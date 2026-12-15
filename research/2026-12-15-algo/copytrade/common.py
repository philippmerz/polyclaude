"""Shared helpers for the copy-trade study (read-only public data via the [redacted])."""
from __future__ import annotations
import os, sys, time, json, threading
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'scripts'))
import _paths  # noqa: F401  autoload env + pm_net.install() (polymarket.com -> [redacted])
import httpx

DATA = os.path.join(HERE, 'data')          # gitignored raw cache
os.makedirs(DATA, exist_ok=True)
DAPI = 'https://data-api.polymarket.com/v2'
GAMMA = 'https://gamma-api.polymarket.com'

class RateLimiter:
    def __init__(self, per_sec: float):
        self.dt = 1.0 / per_sec; self.lock = threading.Lock(); self.next = 0.0
    def wait(self):
        with self.lock:
            now = time.monotonic(); t = max(now, self.next); self.next = t + self.dt
        if t > now: time.sleep(t - now)

_local = threading.local()
def client() -> httpx.Client:
    c = getattr(_local, 'c', None)
    if c is None:
        c = _local.c = httpx.Client(timeout=40)
    return c

def get_json(url, params, limiter: RateLimiter | None = None, attempts=6):
    err = None
    for a in range(attempts):
        if limiter: limiter.wait()
        try:
            r = client().get(url, params=params)
        except httpx.TransportError as e:
            err = e; time.sleep(1.5 * (a + 1)); continue
        if r.status_code == 429 or r.status_code >= 500:
            ra = r.headers.get('retry-after')
            time.sleep(float(ra) if ra and ra.replace('.', '').isdigit() else 2.0 * (a + 1)); err = r.status_code; continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f'GET {url} failed: {err}')
