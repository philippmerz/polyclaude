#!/bin/bash
# Minimal weekly pilot status: authoritative bankroll, positions, open orders.
# Read-only. No scans, no orders.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 1
PY="$REPO/.venv/bin/python"

echo "== bankroll =="
"$PY" scripts/bankroll.py || echo "bankroll.py failed rc=$?"
echo "== positions =="
"$PY" scripts/positions.py || echo "positions.py failed rc=$?"
echo "== open orders =="
"$PY" scripts/clob_v2.py orders || echo "orders failed rc=$?"
