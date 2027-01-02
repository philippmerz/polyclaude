#!/bin/bash
# Minimal pilot keepalive — revives telegram_listener plus the two read-only
# forward paper loggers (no orders/wallet; added with explicit 2027-01-02 approval).
# Former watchers are retired from the active supervisor; do not re-add them
# here without Philipp's request. Identity check is /proc/<pid>/cmdline-based
# via daemonctl.sh (positional argv match; PID files can go stale).

set -u
REPO="${POLYCLAUDE_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PY="${REPO}/.venv/bin/python3"
LOG="${REPO}/logs/daemon_keepalive.log"

exec 9>"/tmp/daemon_keepalive.lock"
flock -n 9 || exit 0

alive() {  # alive <script-abs-path> — a live daemon running "<python> <script> start"?
    # Share daemonctl's positional /proc argv matching so relative script paths
    # count without matching parent command text. Status also exits zero when
    # nothing is running, so inspect the PID field rather than its exit code.
    local script="$1" output pids
    output=$("${REPO}/scripts/daemonctl.sh" status "${script##*/}" 2>/dev/null) || return 1
    pids="${output#*: }"
    [[ "$pids" =~ ^[0-9]+([[:space:]]+[0-9]+)*$ ]]
}

revive() {  # revive <needle> <python> <script-abs-path> start
    local needle="$1"; shift
    local script="$2"
    if alive "$script"; then
        return 0
    fi
    echo "$(date -u +%Y%m%dT%H%M%SZ) reviving: $needle" >> "$LOG"
    local logname="${needle%%.py*}.log"
    [[ "$needle" == "heartbeat_watch.py" ]] && logname="heartbeat.log"
    # 9>&- : do NOT let the daemon inherit the flock FD — an inherited lock
    # FD is held for the daemon's lifetime and every later keepalive run
    # would silently exit at flock -n (bit us within minutes of shipping).
    setsid nohup "$@" >> "${REPO}/logs/${logname}" 2>&1 < /dev/null 9>&- &
}

revive "telegram_listener.py"  "$PY" "${REPO}/scripts/telegram_listener.py" start
revive "liqfade_paper.py"      "$PY" "${REPO}/scripts/liqfade_paper.py" start
revive "hip4_basis_paper.py"   "$PY" "${REPO}/scripts/hip4_basis_paper.py" start
exit 0
