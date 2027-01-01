#!/bin/bash
# Polyclaude weekly pilot check driver.
# Cron: Sunday 15:00 UTC. Also runnable by hand for the same short weekly check.
# Queues the prompt into the live operator session; never starts another model.

set -euo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
POLYCLAUDE_DIR="$(dirname "${SCRIPT_DIR}")"
LOG_DIR="${POLYCLAUDE_DIR}/logs/cron"
mkdir -p "${LOG_DIR}"
TS=$(date -u +%Y%m%dT%H%M%SZ)

write_dispatch_receipt() {
    local status="$1" why="$2" rc="$3" receipt="${POLYCLAUDE_DISPATCH_RECEIPT:-}" tmp
    [[ -n "${receipt}" ]] || return 0
    tmp=$(mktemp "${receipt}.tmp.XXXXXX" 2>/dev/null) || return 0
    if ! printf '{"status":"%s","why":"%s","tick_id":"%s","returncode":%s}\n' \
        "${status}" "${why}" "${TS}" "${rc}" >"${tmp}"; then
        rm -f -- "${tmp}" 2>/dev/null || true
        return 0
    fi
    chmod 600 "${tmp}" 2>/dev/null || true
    mv -f -- "${tmp}" "${receipt}" 2>/dev/null || rm -f -- "${tmp}" 2>/dev/null || true
}

# Exclusive cross-tick lock (no blocking; a concurrent run is deferred).
LOCK_FILE="${POLYCLAUDE_DIR}/.checkin.lock"
exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
    echo "$(date -u +%Y%m%dT%H%M%SZ) checkin: lock held by another tick, exiting" \
        >> "${LOG_DIR}/peer_skips.log"
    write_dispatch_receipt "deferred" "checkin_lock_held" 0
    exit 0
fi

REASON_SUFFIX=""
if [[ -n "${1:-}" ]]; then REASON_SUFFIX=" [$1]"; fi

# Policy gate: scheduled_tick vs event_wake vs other. Missing policy file =
# legacy allow; corrupt policy fails safe for scheduled work.
case "${1:-}" in
  "NEWS REVIEW REQUEST:"*|"REVALIDATION REQUEST FROM OPPORTUNITY WATCH:"*) CHECKIN_SOURCE="event_wake" ;;
  *) CHECKIN_SOURCE="scheduled_tick" ;;
esac
export POLYCLAUDE_PROMPT_SOURCE="${CHECKIN_SOURCE}"
POLICY_RC=0
if [[ -f "${POLYCLAUDE_DIR}/notes/operator_autoprompt.json" ]]; then
    python3 "${SCRIPT_DIR}/autoprompt_policy.py" "${CHECKIN_SOURCE}" || POLICY_RC=$?
fi
if (( POLICY_RC == 1 )) || { (( POLICY_RC != 0 )) && [[ "${CHECKIN_SOURCE}" =~ ^(scheduled_tick|self_followup|goal_set)$ ]]; }; then
    echo "$(date -u +%Y%m%dT%H%M%SZ) checkin: ${CHECKIN_SOURCE} suppressed by operator auto-prompt policy; not queued${REASON_SUFFIX}" \
        >> "${LOG_DIR}/peer_skips.log"
    write_dispatch_receipt "suppressed" "operator_autoprompt_policy" 0
    exit 0
fi

# Minimal weekly runbook: no hunts, scans, or new trades. Hard halt stays on.
CRON_MSG="Cron tick ${TS}. Weekly pilot check. Read AGENTS.md and notes/current_context.md, then run bash scripts/pilot_check.sh. If the paper VPS is reachable, check Upbit KRW paper status; otherwise note VPS unreachable. Act only on genuine exit/redemption/maintenance needs; hard entry halt remains (no new Polymarket buys, no scans, no hunts). Append one concise notes/journal.md entry, refresh notes/current_context.md with source hashes after doc edits, then commit and push after a secret check. Material-only Telegram; stop when done.${REASON_SUFFIX}"

if [[ "${POLYCLAUDE_FORCE_HEADLESS:-}" == "1" ]]; then
    echo "$(date -u +%Y%m%dT%H%M%SZ) checkin: FORCE_HEADLESS ignored; the live session is the only operator" \
        >> "${LOG_DIR}/peer_skips.log"
fi

INJECT_RC=0
"${SCRIPT_DIR}/inject_prompt.sh" "${CRON_MSG}" >/dev/null 2>&1 || INJECT_RC=$?
case "${INJECT_RC}" in
  0)
    echo "$(date -u +%Y%m%dT%H%M%SZ) cron: queued to operator; exiting" \
        >> "${LOG_DIR}/peer_skips.log"
    write_dispatch_receipt "queued" "operator_queue_accepted" 0
    exit 0
    ;;
  69)
    echo "$(date -u +%Y%m%dT%H%M%SZ) cron: no live operator — not starting a second model" \
        >> "${LOG_DIR}/peer_skips.log"
    write_dispatch_receipt "failed" "operator_absent" 69
    exit 69
    ;;
  *)
    echo "$(date -u +%Y%m%dT%H%M%SZ) cron: queue failed rc=${INJECT_RC}; no headless fallback (exact-one safety)" \
        >> "${LOG_DIR}/peer_skips.log"
    write_dispatch_receipt "failed" "operator_queue_failed" "${INJECT_RC}"
    exit "${INJECT_RC}"
    ;;
esac
