"""Loader for log/candidates.jsonl used by the v2 offline scorer: keeps the FIRST row per (slot, market_id, mode).
Reason: a scan interrupted by a box suspend is re-run (slot 00:00Z live was scanned at 00:02 and 00:05, 39 duplicate
rows); the first row is the one closest to the slot time and the later row must not be used as a second observation."""
import json
from pathlib import Path
LOG = Path(__file__).resolve().parent / "log"
def load_dedup(name="candidates.jsonl"):
    seen, out, dup = set(), [], 0
    p = LOG / name
    if not p.exists(): return out, 0
    for l in p.read_text().splitlines():
        try: r = json.loads(l)
        except json.JSONDecodeError: continue
        k = (r.get("slot"), r.get("market_id"), r.get("mode"))
        if k in seen: dup += 1; continue
        seen.add(k); out.append(r)
    return out, dup
if __name__ == "__main__":
    rows, dup = load_dedup(); print(f"candidates: {len(rows)} unique (slot, market_id, mode) rows, {dup} duplicate rows dropped")
