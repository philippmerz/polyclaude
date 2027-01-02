#!/bin/bash
# Minimal pilot supervisor: keeps telegram_listener.py + read-only paper loggers alive via keepalive.
# Scheduled weekly check is handled by crontab; all other watchers are retired.
# Singleton via flock. Start:  setsid nohup scripts/box_supervisor.sh >> logs/box_supervisor.log 2>&1 < /dev/null &
# Stop:   scripts/box_ctl.sh stop
set -u
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/box_env.sh"
cd "${POLYCLAUDE_REPO}" || exit 1
mkdir -p logs
exec 8>"${POLYCLAUDE_REPO}/logs/.box_supervisor.lock"
flock -n 8 || { echo "$(date -u +%FT%TZ) supervisor already running"; exit 0; }
echo $$ > "${POLYCLAUDE_REPO}/logs/.box_supervisor.pid"
echo "$(date -u +%FT%TZ) box_supervisor start pid=$$"
trap 'echo "$(date -u +%FT%TZ) box_supervisor got SIGTERM, exiting"; exit 0' TERM
trap 'echo "$(date -u +%FT%TZ) box_supervisor got SIGINT, exiting"; exit 0' INT
trap 'echo "$(date -u +%FT%TZ) box_supervisor got SIGHUP, ignoring"' HUP
trap 'rc=$?; echo "$(date -u +%FT%TZ) box_supervisor exit rc=$rc"' EXIT
last_keep=0
while :; do
    now=$(date +%s)
    touch logs/.box_supervisor.heartbeat
    if (( now - last_keep >= 600 )); then
        timeout 120 bash scripts/daemon_keepalive.sh 8>&- || echo "$(date -u +%FT%TZ) keepalive rc=$?"
        last_keep=$now
    fi
    sleep 20 8>&-
done
