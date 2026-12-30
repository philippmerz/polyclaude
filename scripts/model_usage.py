#!/usr/bin/env python3
"""Read model usage headroom from local OpenCode telemetry.

The kimi-for-coding backend exposes no provider quota API, so this probe is
deliberately read-only and non-conversational: it aggregates token usage from
the local OpenCode session database instead of asking the model for a ``/usage``
style turn. It never reads auth files and never injects a model turn.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB = Path.home() / ".local" / "share" / "opencode" / "opencode.db"
DAY_MS = 24 * 60 * 60 * 1000
TOKEN_KEYS = (("input", "input"), ("output", "output"), ("reasoning", "reasoning"))
CACHE_KEYS = (("read", "cache_read"), ("write", "cache_write"))


class UsageProbeError(RuntimeError):
    """The local usage snapshot could not be produced."""


def _number(value: Any) -> str:
    try:
        amount = int(value)
    except (TypeError, ValueError):
        return "unknown"
    for divisor, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if amount >= divisor:
            return f"{amount / divisor:.2f}{suffix}"
    return str(amount)


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _message_rows(db_path: Path) -> list[tuple[int, str]]:
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
        try:
            return conn.execute("SELECT time_created, data FROM message").fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise UsageProbeError(f"could not read opencode database: {exc}") from exc


def summarize(
    rows: list[tuple[int, str]], *, now_ms: int | None = None
) -> dict[str, Any]:
    """Aggregate (time_created_ms, message_json) rows into per-model totals."""
    now = now_ms if now_ms is not None else int(time.time() * 1000)
    models: dict[str, dict[str, Any]] = {}
    for created_ms, raw in rows:
        try:
            msg = json.loads(raw)
        except (TypeError, ValueError):
            continue
        if not isinstance(msg, dict):
            continue
        tokens = msg.get("tokens")
        if not isinstance(tokens, dict):
            continue
        model = str(msg.get("modelID") or "unknown")
        cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
        bucket = models.setdefault(
            model,
            {
                "tokens": {target: 0 for _src, target in TOKEN_KEYS + CACHE_KEYS},
                "total": {target: 0 for _src, target in TOKEN_KEYS + CACHE_KEYS},
            },
        )
        amounts = {
            target: _int(tokens.get(source)) for source, target in TOKEN_KEYS
        }
        amounts.update(
            {target: _int(cache.get(source)) for source, target in CACHE_KEYS}
        )
        for target, amount in amounts.items():
            bucket["total"][target] += amount
            if now - int(created_ms or 0) <= DAY_MS:
                bucket["tokens"][target] += amount
    return {"fetchedAt": datetime.now(timezone.utc).isoformat(), "models": models}


def format_snapshot(snapshot: dict[str, Any], *, brief: bool = False) -> str:
    models = snapshot.get("models")
    if not isinstance(models, dict) or not models:
        raise UsageProbeError("no model usage rows found")
    lines = [
        "Model usage headroom (local OpenCode telemetry; the kimi backend "
        "exposes no provider quota API):"
    ]
    for model in sorted(models):
        lines.append(f"  {model}: no provider quota exposed")
        if brief:
            continue
        totals = models[model]["tokens"]
        lines.append(
            "  24h tokens: "
            f"{_number(totals['input'])} in / {_number(totals['output'])} out / "
            f"{_number(totals['reasoning'])} reasoning "
            f"(cache {_number(totals['cache_read'])} read / "
            f"{_number(totals['cache_write'])} write)"
        )
    return "\n".join(lines)


def _opencode_bin() -> str | None:
    candidate = os.environ.get("POLYCLAUDE_OPENCODE_BIN")
    if candidate and Path(candidate).is_file():
        return candidate
    for p in (
        Path.home() / ".opencode" / "bin" / "opencode",
        Path.home() / ".local" / "bin" / "opencode",
    ):
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return shutil.which("opencode")


def fetch_go_limits(timeout: float = 15.0) -> dict[str, Any] | None:
    """Read real OpenCode Go rolling/weekly/monthly limits from the server."""
    binary = _opencode_bin()
    if not binary:
        return None
    try:
        r = subprocess.run(
            [binary, "api", "get", "/api/experimental/usage/limits"],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
        if r.returncode != 0:
            return None
        payload = json.loads(r.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    data = payload.get("data") if isinstance(payload, dict) else None
    go = data.get("go") if isinstance(data, dict) else None
    return go if isinstance(go, dict) else None


def _iso_ms(ms: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ms) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OverflowError, OSError):
        return "unknown"


def format_go_limits(go: dict[str, Any]) -> str:
    lines = ["OpenCode Go usage limits:"]
    for key, label in (("rolling", "5-hour"), ("weekly", "weekly"), ("monthly", "monthly")):
        meter = go.get(key)
        if not isinstance(meter, dict):
            continue
        pct = meter.get("percent", "?")
        limited = " LIMITED" if meter.get("limited") else ""
        lines.append(f"  {label}: {pct}% used{limited} (resets {_iso_ms(meter.get('resetsAt'))})")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--brief", action="store_true", help="omit token totals")
    parser.add_argument(
        "--json", action="store_true", help="emit the raw normalized snapshot"
    )
    parser.add_argument(
        "--no-token-usage",
        action="store_true",
        help="accepted for CLI compatibility; token totals are local-only",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="OpenCode usage API timeout in seconds",
    )
    parser.add_argument(
        "--db",
        default=None,
        help="opencode session database path (explicit path skips the live Go probe)",
    )
    args = parser.parse_args()

    explicit_db = args.db is not None
    db_path = Path(args.db) if explicit_db else Path(
        os.environ.get("POLYCLAUDE_OPENCODE_DB", str(DEFAULT_DB))
    )
    if explicit_db and not db_path.is_file():
        print(f"ERROR: opencode database not found: {db_path}", file=sys.stderr)
        return 2

    go = None if explicit_db else fetch_go_limits(args.timeout)
    if go is not None:
        if args.json:
            print(json.dumps({"go": go, "source": "opencode-api"}, indent=2, sort_keys=True))
        else:
            print(format_go_limits(go))
        return 0

    if not db_path.is_file():
        print(f"ERROR: opencode database not found: {db_path}", file=sys.stderr)
        return 2

    try:
        snapshot = summarize(_message_rows(db_path))
        print(
            json.dumps(snapshot, indent=2, sort_keys=True)
            if args.json
            else format_snapshot(snapshot, brief=args.brief)
        )
        return 0
    except UsageProbeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
