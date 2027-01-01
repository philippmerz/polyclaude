#!/bin/bash
# Cron/manual wrapper for the continuous research swarm.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${REPO}/scripts/box_env.sh"
cd "${REPO}" || exit 1
mkdir -p logs/swarm
exec "${REPO}/.venv/bin/python" scripts/research_swarm.py "$@"
