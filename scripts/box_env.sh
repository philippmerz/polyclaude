# VPS-host environment for polyclaude daemons (sourced by box_supervisor.sh).
# Runtime state lives in the service user's real home (~/.polyclaude/env,
# ~/secrets, ~/.polyclaude_* state), outside the public repo.
POLYCLAUDE_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export POLYCLAUDE_REPO
export POLYCLAUDE_OPERATOR_MODE=opencode
export POLYCLAUDE_AGENT_RUNNER="${POLYCLAUDE_REPO}/scripts/opencode_runner.py"
export POLYCLAUDE_OPENCODE_BIN="${HOME}/.opencode/bin/opencode"
export POLYCLAUDE_OPENCODE_SESSION="polyclaude"
export GIT_SSH_COMMAND="ssh -i ${HOME}/.ssh/id_ed25519 -o IdentitiesOnly=yes"
export PATH="${HOME}/.opencode/bin:${HOME}/.local/bin:${POLYCLAUDE_REPO}/.venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
umask 077
export POLYCLAUDE_TELEGRAM_OUTBOUND=1  # default enabled; 0/false/no/off routes to wake_webhook
export POLYCLAUDE_WAKE_LOCAL=1
