#!/bin/bash
# Keep the local wireproxy (WireGuard -> SOCKS5, Mullvad NL exit) alive.
# Idempotent + cheap; safe to call from boot_ensure.sh and the supervisor loop.
# Paths come from env (defaults below); config/keys live OUTSIDE the repo and are
# never read, printed or logged by this script.
#   POLYCLAUDE_VPN_DIR   dir with `wireproxy` binary + `wireproxy.conf` (mode 600)
#   POLYCLAUDE_VPN_PORT  local SOCKS5 port (default 18080)
set -u
DIR="${POLYCLAUDE_VPN_DIR:-$HOME/vpn}"
PORT="${POLYCLAUDE_VPN_PORT:-18080}"
[[ -x "$DIR/wireproxy" && -f "$DIR/wireproxy.conf" ]] || exit 0   # not configured: no-op
listening() { (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; }
alive() { local p; p=$(cat "$DIR/wireproxy.pid" 2>/dev/null) && [[ -n "$p" ]] \
    && grep -q wireproxy "/proc/$p/cmdline" 2>/dev/null; }
# IPv4-pinning SOCKS shim in front of wireproxy (see scripts/socks_pin.py; 12 Dec 2026).
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if ! (exec 3<>/dev/tcp/127.0.0.1/18081) 2>/dev/null; then
    ( cd "$REPO_DIR" && setsid nohup python3 scripts/socks_pin.py >> logs/socks_pin.log 2>&1 < /dev/null 9>&- 8>&- 7>&- 6>&- & echo $! > logs/socks_pin.pid )
fi
if alive && listening; then exit 0; fi
exec 9>"$DIR/.ensure.lock"; flock -n 9 || exit 0
alive && listening && exit 0
if alive; then kill "$(cat "$DIR/wireproxy.pid")" 2>/dev/null; sleep 1; fi
cd "$DIR" || exit 1
setsid nohup ./wireproxy -s -c wireproxy.conf >> wireproxy.log 2>&1 < /dev/null 9>&- 8>&- 7>&- 6>&- &
echo $! > wireproxy.pid
for _ in 1 2 3 4 5 6 7 8; do sleep 1; listening && exit 0; done
exit 1
